"""Score one frozen local implementation, with a separate oracle-free query interface."""

import sys
from collections import Counter
from unittest.mock import patch

import full_confirmation as prior
from app.ingestion.__main__ import save
from excerpts import META, index
from full_confirmation import check_recovery, summary
from integrated import Integrated
from local_archive import snapshot
from models import load_encoder
from pilot import HERE, connect, evaluate, integrity
from scorecard import load
from selector_inputs import digest


def revision():
    return digest(
        b"".join(
            (HERE / n).read_bytes()
            for n in (
                "integrated.py",
                "concepts.py",
                "excerpts.py",
                "scope_selection.py",
                "local_archive.py",
                "selection.py",
                "supplement.py",
                "full_confirmation.py",
            )
        )
    )


class Replay:
    """Cache query encodings inside the development ablations only."""

    def __init__(self, model):
        self.model = model
        self.memo = {}

    def encode(self, values, prefix):
        missing = [x for x in values if x not in self.memo]
        if missing:
            self.memo.update(zip(missing, self.model.encode(missing, prefix), strict=True))
        return [self.memo[x] for x in values]


def measure(cases, service, variant="all"):
    rows = [evaluate(c, lambda req: service(req, variant)) for c in cases]
    return {**summary(rows), "rows": rows}


def pilot_gates(group):
    """The development fixture has its own 42-case thresholds."""
    assert group["total"]["cases"] == 42
    limits = {"doc30": 40, "doc5": 38, "pool": 40, "package": 40, "p5": 36}
    return {
        **{k: group["total"][k] >= n for k, n in limits.items()},
        **{k: group["gates"][k] for k in ("scope_and_privacy", "no_errors")},
        "p95": group["ms"]["p95"] < 2000,
    }


def checked_recovery(engine, service):
    """Bind the historical probe's exact_rows flag to verified evidence in this selector."""
    evidence = {}

    def recorded(request):
        package, trace, pool = service(request)
        verified = (
            trace.get("decision") == "exact_row"
            and bool(package.results)
            and all(
                item.evidence.row.verification == "VERIFIED"
                and item.evidence.row.academic_year == "2024-25"
                and item.evidence.source.academic_year == "2024-25"
                and item.evidence.row.programme == "B.Tech"
                and item.evidence.source.source == "MAHA_FRA"
                for item in package.results
            )
        )
        evidence.update(trace=trace, verified_rows=verified, count=len(package.results))
        return package, {**trace, "exact_rows": verified}, pool

    return {**check_recovery(engine, recorded), **evidence}


def delta(before, after):
    old = {r["id"]: r for r in before}
    diff = {}
    for metric, n in [
        ("document_rank", 5),
        ("passage_rank", 24),
        ("passage_rank", 5),
        ("pool_rank", 100000),
    ]:

        def change(r):
            return int(0 < r[metric] <= n) - int(0 < old[r["id"]][metric] <= n)

        diff[f"{metric}-{n}"] = {
            name: [r["id"] for r in after if change(r) == v]
            for v, name in [(1, "gained"), (-1, "lost")]
        }
    return diff


def run(mode):
    engine = connect()
    try:
        opening = integrity(engine)
        if opening != load(HERE / "selector-results.json")["snapshot"]:
            raise ValueError("Archive changed")
        entries, vectors, mask = snapshot()
        clean = index(entries, mask)
        encoder, _ = load_encoder("C")
        service = Integrated(engine, entries, vectors, mask, encoder, clean)
        print(
            "active",
            len(service.spans),
            "restored",
            service.restored,
            "derived",
            service.safe_clips,
            flush=True,
        )
        code = revision()
        target = HERE / "integrated-results.json"
        result = (
            load(target)
            if target.exists()
            else dict(
                code=code,
                active=len(service.spans),
                clean=load(META),
                restored=service.restored,
                cost=0,
            )
        )
        if result["code"] != code:
            raise ValueError(
                "Different revision. Preserve previous measurements separately before running."
            )
        if mode == "development":
            if "pilot" in result:
                raise ValueError("Already recorded")
            for name, fixture, old in [
                ("pilot", "pilot-fixture", "scope-pilot"),
                ("exposed", "fresh-confirmation", "full-results"),
            ]:
                cases = load(HERE / (fixture + ".json"))["cases"]
                result[name] = group = measure(cases, service)
                if name == "pilot":
                    group["gates"] = pilot_gates(group)
                group["changes"] = delta(load(HERE / (old + ".json"))["rows"], group["rows"])
                print(name, group["total"], group["ms"], flush=True)
                for r in group["rows"]:
                    if not 0 < r["passage_rank"] <= 5 or "date-" in r["id"]:
                        print(
                            r["id"],
                            r["document_rank"],
                            r["pool_rank"],
                            r["passage_rank"],
                            r["trace"],
                            flush=True,
                        )
                save(target, result)
            controls = group["rows"]
            result["paired_family_both_at_5"] = sum(
                all(0 < r["passage_rank"] <= 5 for r in controls[i : i + 2])
                for i in range(0, len(controls), 2)
            )
            service.encoder = Replay(encoder)
            result["ablations"] = {}
            for mode in ("raw", "no_metadata", "global", "no_clause"):
                test = measure(cases, service, mode)
                result["ablations"][mode] = {
                    "scores": test["total"],
                    "delta_vs_full": delta(controls, test["rows"]),
                }
                print(mode, test["total"], flush=True)
                save(target, result)
        elif mode == "reliability":
            if "recovery" in result:
                raise ValueError("Already recorded")
            result.setdefault("runs", {})
            from sqlalchemy import event

            def observe(ctx):
                result.setdefault("sql_errors", []).append(
                    getattr(ctx.original_exception, "sqlstate", None)
                )

            event.listen(engine, "handle_error", observe)
            with patch.object(prior, "OUTPUT", target):
                prior.reliability(engine, service, result)
            event.remove(engine, "handle_error", observe)
            result["recovery"] = checked_recovery(engine, service)
            print(result["recovery"], flush=True)
        elif mode == "confirm":
            fixture = HERE / "engineering-confirmation.json"
            data = load(fixture)
            frozen = load(HERE / "engineering-freeze.json")
            if (
                digest(fixture.read_bytes()) != frozen["fixture"]
                or frozen["revision"] != code
                or data["gates"] != prior.GATES
            ):
                raise ValueError("Freeze mismatch")
            if "confirmation" in result:
                raise ValueError("Already scored")
            cases = data["cases"]
            if (
                Counter(c["form"] for c in cases) != dict.fromkeys(prior.FORMS, 10)
                or len({c["authority"] for c in cases}) != 5
            ):
                raise ValueError("Unbalanced fixture")
            result["confirmation"] = group = measure(cases, service)
            print(group["total"], group["ms"], group["gates"], flush=True)
            save(target, result)
        else:
            raise ValueError(mode)
        result["snapshot_matches"] = integrity(engine) == opening
        result["pool_after"] = engine.pool.checkedout()
        save(target, result)
    finally:
        engine.dispose()


if __name__ == "__main__":
    run(sys.argv[1])
