"""Post-selection audit. Conservative quotation checks are separate from semantic review."""

import json
from collections import Counter
from hashlib import sha256
from unittest.mock import patch

from app.chat import service
from candidate import refined_form
from compare import read
from locator import EVIDENCE_JOIN, SectionReview, official_url
from navigator import ScopedNavigator
from replay import HERE, Capture, key, rc
from sqlalchemy import text


def proof(conn, answer):
    cites = {c["id"]: c for c in answer["citations"]}
    if not cites:
        return "no citation"
    rows = conn.execute(
        text(f"""SELECT c.id,c.body,r.url,r.source_id,v.title,v.final_url,e.page,e.section
        FROM kb_evidence e JOIN kb_chunk c ON c.id=e.chunk_id {EVIDENCE_JOIN}
        WHERE c.id=ANY(:ids) AND e.active AND v.active AND c.active"""),
        {"ids": [x["evidence_id"] for x in cites.values()]},
    ).all()
    tested = 0
    for block in answer["blocks"]:
        original = block.get("original_text") or block["text"]
        _, marker, quotation = original.partition("Official source excerpt: “")
        if not marker or not quotation.endswith("”") or not block["citations"]:
            return "manual review"
        for ref in block["citations"]:
            c = cites[ref]
            eligible = [
                x
                for x in rows
                if x.id == c["evidence_id"]
                and x.url == c["url"]
                and x.page == c.get("page")
                and x.section == c.get("section")
                and x.title == c["title"]
                and official_url(x.url, x.source_id)
                and (not x.final_url or official_url(x.final_url, x.source_id))
            ]

            def covers(body, quotation=quotation):
                body = " ".join(body.split())
                for segment in quotation[:-1].split(" […] "):
                    segment = " ".join(segment.split())
                    if not segment or segment not in body:
                        return False
                    body = body[body.index(segment) + len(segment) :]
                return True

            if not any(covers(x.body) for x in eligible):
                return "unconfirmed quotation"
            tested += 1
    return "all quotations linked" if tested else "manual review"


def audit():
    src = HERE.parents[1] / "data/reports"
    raw = (src / "phase7h-component-scenarios.json").read_bytes()
    assert (
        sha256(raw).hexdigest()
        == json.loads((src / "phase7root-components350.json").read_bytes())[
            "dataset_sha256"
        ]
    )
    questions = [r for r in json.loads(raw) if r["component"] == "grounding"]
    assert len(questions) == 70 and rc.Settings().intelligence_route == "baseline"
    db = rc.connect()
    result = {}
    try:
        for label, cls in (
            ("verified", SectionReview),
            ("scoped_nav", ScopedNavigator),
        ):
            reference = {r["id"]: r for r in read(label)}
            trace = Capture(db)
            app = cls(trace, rc.Settings())
            cases = {}
            for row in questions:
                ref = reference[row["id"]]
                assert ref["question"] == key(row["query"])
                trace.calls.clear()
                trace.items = []
                trace.elapsed = 0
                rc.evaluate_case(
                    {
                        **row,
                        "expect": {
                            k: v
                            for k, v in row["expect"].items()
                            if k != "retrieval_topic"
                        },
                    },
                    app,
                    db,
                )
                answer = app.last_answer
                blocks = [
                    [key(x.get("original_text") or x["text"]), x["citations"]]
                    for x in answer["blocks"]
                ]
                assert blocks == ref["claims"], row["id"]
                with db.connect() as conn:
                    semantic = proof(conn, answer)
                checks = ref["checks"]
                urls = {c["url"] for c in answer["citations"]}
                if all(
                    checks[k]
                    for k in [
                        "supporting_source",
                        "form",
                        "language",
                        "source_boundary",
                        "citation_references",
                        "status",
                    ]
                ):
                    task = (
                        "single expected link"
                        if len(urls) == 1
                        else "expected link among alternatives"
                    )
                else:
                    task = ref["status"]
                cases[row["id"]] = {
                    "strict": ref["passed"],
                    "quotation": semantic,
                    "navigation": task,
                }
            result[label] = {
                k: Counter(v[k] for v in cases.values())
                for k in ("quotation", "navigation")
            }
            print(label, result[label], flush=True)
            result[label]["cases"] = cases
    finally:
        db.dispose()
    with (HERE / "navigation-cards.json").open("x") as f:
        json.dump(result, f, indent=2)


if __name__ == "__main__":
    with patch.object(service, "detect", refined_form):
        audit()
