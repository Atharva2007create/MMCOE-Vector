"""Stage 3 local verification. Fixtures live on the evaluation side only."""

import re
import sys
from collections import Counter
from hashlib import sha256
from unittest.mock import patch

import full_confirmation as previous
from app.ingestion.__main__ import save
from excerpts import index
from indic_convert import ROOT
from integrated import Integrated
from integrated_check import checked_recovery, delta, measure, pilot_gates, revision
from local_archive import DEST, snapshot
from models import load_encoder, peak_rss_bytes
from native_view import NativeEnglish
from pair_models import DATA, PairModel
from passage_choice import PassageChoice
from pilot import HERE, connect, integrity
from scorecard import load
from sqlalchemy import event

TARGET = HERE / "selection-results.json"
FROZEN = HERE / "selection-freeze.json"
QUESTIONS = HERE / "selection-confirmation.json"
DEVELOPMENT = (
    ("last", "engineering-confirmation", "confirmation"),
    ("prior", "fresh-confirmation", "exposed"),
    ("pilot", "pilot-fixture", "pilot"),
)


def identity():
    files = [
        HERE / (f + ".py")
        for f in ("passage_choice", "pair_models", "native_view", "indic_convert")
    ]
    files.extend([ROOT / "ct2-checks.json", DATA / "stage3-l2" / "manifest.json"])
    return sha256(revision().encode() + b"".join(f.read_bytes() for f in files)).hexdigest()


def locked():
    guard = load(FROZEN)
    if (
        identity() != guard["candidate"]
        or guard["fixture"] != sha256(QUESTIONS.read_bytes()).hexdigest()
    ):
        raise ValueError("Qualification signature changed")
    doc = load(QUESTIONS)
    cases = doc["cases"]
    if doc["gates"] != previous.GATES or Counter(x["form"] for x in cases) != dict.fromkeys(
        previous.FORMS, 10
    ):
        raise ValueError("Confirmation rubric changed")
    if len({x["authority"] for x in cases}) != 5 or len({x["id"] for x in cases}) != 70:
        raise ValueError("Missing authority or duplicate")
    return cases


def monitor(service):
    """Count possible name clusters for review without exporting any passage text."""
    title = re.compile(r"\b(?i:mr|mrs|ms|prof|dr)\.\s+[A-Z]\w+\s+[A-Z]\w+")

    def observed(request):
        package, trace, spans = service(request)
        flagged = sum(len(set(title.findall(p.evidence.quote))) >= 2 for p in package.results)
        return package, {**trace, "review_flags": flagged}, spans

    return observed


def run(modes):
    code = identity()
    result = load(TARGET) if TARGET.exists() else dict(code=code, cost=0, hosted_requests=0)
    if code != result["code"]:
        raise ValueError("Keep incompatible results separate")
    engine = connect()
    try:
        snapshot_before = integrity(engine)
        if snapshot_before != load(HERE / "selector-results.json")["snapshot"]:
            raise ValueError("Archive changed")
        entries, vectors, mask = snapshot()
        encoder, _ = load_encoder("C")
        base = Integrated(engine, entries, vectors, mask, encoder, index(entries, mask))
        service = PassageChoice(base, PairModel("l2", tokens=96), NativeEnglish(), budget=18)
        print("ready", code, len(service.denied), peak_rss_bytes(), flush=True)
        result.update(
            eligible=len(base.spans) - len(service.denied), quarantined=len(service.denied)
        )
        for mode in modes:
            if mode == "development":
                reference = load(HERE / "integrated-results.json")
                for k, n, ref in DEVELOPMENT:
                    if k in result:
                        continue
                    cases = load(HERE / (n + ".json"))["cases"]
                    result[k] = group = measure(cases, lambda request, _: service(request))
                    if k == "pilot":
                        group["gates"] = pilot_gates(group)
                    group["changes"] = delta(reference[ref]["rows"], group["rows"])
                    print(k, group["total"], group["ms"], flush=True)
                    save(TARGET, result)
            elif mode == "load":
                if "recovery" in result:
                    raise ValueError("Already measured")
                result.setdefault("runs", {})

                def capture(ctx):
                    result.setdefault("errors", []).append(
                        getattr(ctx.original_exception, "sqlstate", None)
                    )

                event.listen(engine, "handle_error", capture)
                with patch.object(previous, "OUTPUT", TARGET):
                    previous.reliability(engine, service, result)
                event.remove(engine, "handle_error", capture)
                result["recovery"] = checked_recovery(engine, service)
                print("recovery", result["recovery"], flush=True)
            elif mode == "fresh":
                if "fresh" in result:
                    raise ValueError("First attempt is final")
                cases = locked()
                attempt = DEST / "selection" / "first-attempt.jsonl"
                if attempt.exists():
                    raise ValueError("Previous attempt exists")
                from pilot import evaluate

                rows = []
                observed = monitor(service)
                with attempt.open("x", encoding="utf8") as f:
                    import json

                    for c in cases:
                        row = evaluate(c, observed)
                        f.write(json.dumps(row) + "\n")
                        f.flush()
                        rows.append(row)
                group = {**previous.summary(rows), "rows": rows}
                result["fresh"] = group
                print("fresh", group["total"], group["ms"], flush=True)
            else:
                raise ValueError(mode)
            result["snapshot_matches"] = integrity(engine) == snapshot_before
            result["pool_after"] = engine.pool.checkedout()
            result["peak_bytes"] = max(peak_rss_bytes(), result.get("peak_bytes", 0))
            save(TARGET, result)
    finally:
        engine.dispose()


if __name__ == "__main__":
    run(sys.argv[1:])
