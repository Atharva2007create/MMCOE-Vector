"""Once-only diagnostic on unused source versions. Does not replace the 70-case gate."""

import json
from hashlib import sha256

from app.ingestion.__main__ import save
from bounded_selection import Bounded, filtered_base
from excerpts import FILE, META, index
from full_confirmation import summary
from local_archive import snapshot
from models import load_encoder, peak_rss_bytes
from native_view import NativeEnglish
from pilot import HERE, connect, evaluate, integrity, supports
from scorecard import load
from verify_bounded import RAW, signature

FIXTURE = HERE / "unused-probe.json"
STAMP = "c4dffd7410714a1f063b289179062c512ebd9947256ba54eaf6a85a4a952902c"
TARGET = HERE / "unused-results.json"


def run():
    sample = load(FIXTURE)
    if sha256(FIXTURE.read_bytes()).hexdigest() != STAMP or sample["code"] != signature():
        raise ValueError("Changed probe or implementation")
    if TARGET.exists():
        raise ValueError("Probe already scored")
    engine = connect()
    service = None
    try:
        stamp = load(HERE / "selector-results.json")["snapshot"]
        if integrity(engine) != stamp or not FILE.exists() or not META.exists():
            raise ValueError("Checkpoint unavailable")
        entries, vectors, mask = snapshot()
        encoder, _ = load_encoder("C")
        base = filtered_base(engine, entries, vectors, mask, encoder, index(entries, mask))
        service = Bounded(base, NativeEnglish())
        cases = sample["cases"]
        expected = [c["expect"]["evidence"][0]["version_id"] for c in cases]
        for file in (
            "engineering-confirmation",
            "fresh-confirmation",
            "pilot-fixture",
            "selection-confirmation",
        ):
            used = {
                a["version_id"]
                for c in load(HERE / (file + ".json"))["cases"]
                for a in c["expect"]["evidence"]
            }
            if used.intersection(expected):
                raise ValueError("Version already used")
        ledger = RAW / "unused-attempt.jsonl"
        rows = []
        if ledger.exists():
            rows = [json.loads(row) for row in ledger.read_text(encoding="utf8").splitlines()]
            if [r["id"] for r in rows] != [c["id"] for c in cases[: len(rows)]]:
                raise ValueError("Incomplete prior trace")
        with ledger.open("a", encoding="utf8") as f:
            for c in cases[len(rows) :]:
                row = evaluate(c, service)
                row["eligible_support"] = any(
                    supports(s, c)
                    for s in base.original.get(c["expect"]["evidence"][0]["version_id"], [])
                )
                f.write(json.dumps(row) + "\n")
                f.flush()
                rows.append(row)
        group = summary(rows)
        # No extrapolated 70-case gates.
        group.pop("gates", None)
        save(
            TARGET,
            dict(
                code=signature(),
                fixture=STAMP,
                rows=rows,
                **group,
                peak_bytes=peak_rss_bytes(),
                snapshot_matches=integrity(engine) == stamp,
                pool_after=engine.pool.checkedout(),
            ),
        )
        print(group["total"], group["ms"])
    finally:
        if service:
            service.close()
        engine.dispose()


if __name__ == "__main__":
    run()
