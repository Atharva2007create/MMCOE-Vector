"""Read-only seven-case behaviour check, separate from literal score."""

import json
from hashlib import sha256
from unittest.mock import patch

from app.chat import service
from candidate import refined_form
from cards import proof
from compare import read
from edition import EditionNavigator, cycles, filename
from replay import HERE, Capture, key, rc


def run():
    src = HERE.parents[1] / "data/reports"
    raw = (src / "phase7h-component-scenarios.json").read_bytes()
    assert (
        sha256(raw).hexdigest()
        == json.loads((src / "phase7root-components350.json").read_bytes())[
            "dataset_sha256"
        ]
    )
    reference = {r["id"]: r for r in read("edition_final")}
    db = rc.connect()
    trace = Capture(db)
    app = EditionNavigator(trace, rc.Settings())
    results = {}
    try:
        for row in json.loads(raw):
            case = row["id"]
            if case not in {f"grounding-{n}" for n in [20, 21, 36, 43, 48, 54, 60]}:
                continue
            ref = reference[case]
            trace.calls.clear()
            trace.items = []
            trace.elapsed = 0
            rc.evaluate_case(
                {
                    **row,
                    "expect": {
                        k: v for k, v in row["expect"].items() if k != "retrieval_topic"
                    },
                },
                app,
                db,
            )
            a = app.last_answer
            assert ref["question"] == key(row["query"]) and ref["status"] == a["status"]
            blocks = [x.get("original_text") or x["text"] for x in a["blocks"]]
            assert [key(t) for t in blocks] == [x[0] for x in ref["claims"]]
            urls = [x["url"] for x in a["citations"]]
            with db.connect() as conn:
                linkage = proof(conn, a)
            if urls:
                assert linkage == "all quotations linked"
            if case.endswith("20"):
                assert len(urls) == 1 and cycles(filename(urls[0])) == {"2024-25"}
                assert (
                    "DSE" in blocks[0]
                    and "2024-25" in blocks[0].split("“")[-1]
                    and "2025-26" not in a["answer"]
                )
            elif case.endswith(("21", "36", "43")):
                assert (
                    not urls and not blocks and a["status"] == "clarification_required"
                )
                assert app.audit["edition_guard"] == (
                    "title conflict" if case.endswith("21") else "other course"
                )
            elif case.endswith("48"):
                assert any("/departments/computer/" in url for url in urls)
                assert not any("/mba/" in url for url in urls)
                assert "MBA" not in a["answer"]
            elif case.endswith("54"):
                assert len(urls) == 1 and "/departments/ai-ds/" in urls[0]
            else:
                assert len(blocks) == 1 and blocks[0].split("“")[-1].strip(
                    "”"
                ).endswith("Employer Feedback Form")
                assert "About the Company" not in blocks[0] and "Dct" not in blocks[0]
            results[case] = [a["status"], len(urls), linkage]
            print(case, results[case], flush=True)
    finally:
        db.dispose()
    assert len(results) == 7


if __name__ == "__main__":
    with patch.object(service, "detect", refined_form):
        run()
