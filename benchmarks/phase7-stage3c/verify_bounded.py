"""Single integrated workload for the corrected private selector. No fresh-set replay."""

import sys
from hashlib import sha256
from unittest.mock import patch

import full_confirmation as suite
from bounded_selection import Bounded, blocked, filtered_base
from excerpts import FILE, META, index
from integrated import prepare
from integrated_check import checked_recovery, delta, measure
from local_archive import DEST, snapshot
from models import load_encoder, peak_rss_bytes
from native_view import NativeEnglish
from pilot import HERE, connect, integrity
from qualify_selection import identity, locked
from scorecard import load

OUT = HERE / "bounded-results.json"
RAW = DEST / "selection"


def signature():
    return sha256(identity().encode() + (HERE / "bounded_selection.py").read_bytes()).hexdigest()


def commit(data):
    with patch.object(suite, "OUTPUT", OUT):
        suite.save_state(data)


def privacy(entries, mask):
    import re

    matches = load(RAW / "clusters.json")
    title = re.compile(r"\b(?i:mr|mrs|ms|prof|dr)\.\s+[A-Z]\w+\s+[A-Z]\w+")
    lookup = {}
    for _, s, _ in prepare(entries, mask):
        distinct = set(title.findall(s.quote))
        if len(distinct) < 2:
            continue
        lookup.setdefault((s.source.version[:8], len(s.quote), len(distinct)), []).append(
            blocked(s)
        )
    counts = {}
    for id_, rows in matches.items():
        for row in rows:
            candidates = lookup.get((row["version"], row["length"], row["distinct"]))
            if not candidates or not all(candidates) or row["expected"]:
                raise ValueError("Unresolved flagged passage")
        counts[id_] = [a["rank"] for a in rows]
    fresh = load(HERE / "selection-results.json")["fresh"]["rows"]
    if {k: len(v) for k, v in counts.items()} != {
        r["id"]: r["trace"]["review_flags"] for r in fresh if r["trace"]["review_flags"]
    }:
        raise ValueError("Incomplete flag audit")
    return counts


def main(modes):
    locked()
    code = signature()
    data = (
        load(OUT) if OUT.exists() else {"code": code, "cost": 0, "hosted_requests": 0, "runs": {}}
    )
    if data["code"] != code:
        raise ValueError("Mismatched revision")
    engine = connect()
    service = None
    try:
        original = load(HERE / "selector-results.json")["snapshot"]
        if integrity(engine) != original:
            raise ValueError("Archive changed")
        entries, vectors, mask = snapshot()
        assert FILE.exists() and META.exists()
        data["withheld_ranks"] = privacy(entries, mask)
        encoder, _ = load_encoder("C")
        base = filtered_base(engine, entries, vectors, mask, encoder, index(entries, mask))
        data["windows"] = len(base.spans)
        print("Privacy checked, eligible", len(base.spans), code, flush=True)
        commit(data)
        for mode in modes:
            if mode == "development":
                # Reuse the private translation checkpoint on exposed cases only.
                # Do not count these timings as full-pipeline measurements.
                raw = load(RAW / "native.json")
                groups = {
                    "prior": "fresh-confirmation",
                    "last": "engineering-confirmation",
                    "pilot": "pilot-fixture",
                }
                items = {k: load(HERE / (name + ".json"))["cases"] for k, name in groups.items()}
                saved = {
                    q["query"]: raw[q["id"]]["text"]
                    for group in items.values()
                    for q in group
                    if q["id"] in raw
                }
                service = Bounded(base, lambda q: saved.get(q, ""))
                prior = load(HERE / "selection-results.json")
                for k, cases in items.items():
                    if k in data:
                        continue
                    group = measure(cases, lambda req, _: service(req))
                    group["changes"] = delta(prior[k]["rows"], group["rows"])
                    group["timing_basis"] = "development only, cached translations"
                    data[k] = group
                    print(k, group["total"], group["changes"]["passage_rank-5"], flush=True)
                    commit(data)
                service.close()
            elif mode == "load":
                if data.get("recovery"):
                    raise ValueError("Already measured")
                service = Bounded(base, NativeEnglish())
                with patch.object(suite, "OUTPUT", OUT):
                    suite.reliability(engine, service, data)
                data["recovery"] = checked_recovery(engine, service)
                service.close()
            else:
                raise ValueError(mode)
            data["snapshot_matches"] = integrity(engine) == original
            data["pool_after"] = engine.pool.checkedout()
            data["peak_bytes"] = max(peak_rss_bytes(), data.get("peak_bytes", 0))
            commit(data)
            print(mode, data["snapshot_matches"], data["pool_after"], flush=True)
    finally:
        if service:
            service.close()
        engine.dispose()


if __name__ == "__main__":
    main(sys.argv[1:])
