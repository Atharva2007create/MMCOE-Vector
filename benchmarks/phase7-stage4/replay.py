"""Local exposed replay. Only IDs, checks, hashed provenance and timing leave memory."""

import json
import sys
from hashlib import sha256
from time import perf_counter

from app.chat import service
from app.chat.query import Context, plan_query
from paired import HERE, rc


def key(value):
    return sha256(str(value).encode()).hexdigest()[:16]


class Capture(rc.SearchTrace):
    def search(self, request):
        start = perf_counter()
        result = super().search(request)
        self.elapsed += perf_counter() - start
        self.items.extend(result.results)
        return result


def run(label):
    src = HERE.parents[1] / "data/reports"
    raw = (src / "phase7h-component-scenarios.json").read_bytes()
    assert (
        sha256(raw).hexdigest()
        == json.loads((src / "phase7root-components350.json").read_bytes())[
            "dataset_sha256"
        ]
    )
    old = {x["id"]: x for x in json.loads((HERE / "paired.json").read_bytes())}
    engine = rc.connect()
    trace = Capture(engine)
    assert rc.Settings().intelligence_route == "baseline"
    cls = rc.ProductionTrace
    if label not in (
        "control",
        "trial",
        "section",
        "scoped",
        "clauses",
        "review",
        "verified",
        "navigator",
        "scoped_nav",
        "edition_final",
        "title_scope",
        "directory",
        "portal",
        "evidence",
        "publication",
        "precise",
        "lineage",
        "indexes",
        "guide",
        "reader",
        "scope4",
        "links4",
        "cited4",
        "section4",
    ):
        raise ValueError(label)
    if label in (
        "scoped",
        "clauses",
        "review",
        "verified",
        "navigator",
        "scoped_nav",
        "edition_final",
        "title_scope",
        "directory",
        "portal",
        "evidence",
        "publication",
        "precise",
        "lineage",
        "indexes",
        "guide",
        "reader",
        "scope4",
        "links4",
        "cited4",
        "section4",
    ):
        from candidate import refined_form
        from locator import ArchiveReview, Locator, Resolution, SectionReview

        if label == "clauses":
            Locator = Resolution
        elif label == "review":
            Locator = ArchiveReview
        elif label == "verified":
            Locator = SectionReview
        elif label == "navigator":
            from navigator import Navigator

            Locator = Navigator
        elif label == "scoped_nav":
            from navigator import ScopedNavigator

            Locator = ScopedNavigator
        elif label == "edition_final":
            from edition import EditionNavigator

            Locator = EditionNavigator
        elif label == "title_scope":
            from runtime import ReadyNavigator

            Locator = ReadyNavigator
        elif label == "directory":
            from directory_nav import DirectoryNavigator

            Locator = DirectoryNavigator
        elif label == "portal":
            from portal_nav import PortalNavigator

            Locator = PortalNavigator
        elif label == "evidence":
            from bound_nav import BoundNavigator

            Locator = BoundNavigator
        elif label == "publication":
            from publication import PublicationNavigator

            Locator = PublicationNavigator
        elif label == "precise":
            from precise import ClauseNavigator

            Locator = ClauseNavigator
        elif label == "lineage":
            from context_nav import LineageNavigator

            Locator = LineageNavigator
        elif label == "indexes":
            from public_index import IndexNavigator

            Locator = IndexNavigator
        elif label == "guide":
            from course_guide import GuideNavigator

            Locator = GuideNavigator
        elif label == "reader":
            from reader import Reader

            Locator = Reader
        elif label == "scope4":
            from scope4 import Scope as Locator
        elif label == "links4":
            from links4 import Links as Locator
        elif label == "cited4":
            from cited4 import Cited as Locator
        elif label == "section4":
            from cited4 import Section as Locator

        cls = Locator
        service.detect = refined_form
    if label == "section":
        from candidate import SectionCandidate, refined_form

        cls = SectionCandidate
        service.detect = refined_form
    if label == "trial":
        from candidate import Candidate, classify

        cls = Candidate
        service.detect = classify  # Dedicated offline process only.
    s = cls(trace, rc.Settings())
    with (HERE / f"{label}.jsonl").open("x", encoding="utf8") as out:
        for row in json.loads(raw):
            if row["id"] not in old:
                continue
            trace.calls.clear()
            trace.items = []
            trace.elapsed = 0
            if row["component"] == "intent":
                r = rc.evaluate_row(row, s, engine)
                answer = {}
            else:
                base = {
                    **row,
                    "expect": {
                        k: v for k, v in row["expect"].items() if k != "retrieval_topic"
                    },
                }
                r = rc.evaluate_case(base, s, engine)
                answer = s.last_answer
                r.update(answer=answer, effective_context=s.last_context)
                r.update(rc.score(row, r, engine))
            expected = row["expect"]
            versions = {e["version_id"] for e in expected.get("evidence", [])}
            ids = [
                x
                for x in trace.items
                if any(c.version in versions for c in x.citations)
            ]
            bad = [k for k, v in r["checks"].items() if v is False]
            blocks = answer.get("blocks", [])
            p = plan_query(row["query"], Context()).context
            cites = answer.get("citations", [])
            claim = expected.get("claim", "")
            result = {
                "question": key(row["query"]),
                "setup": len(row.get("setup", [])),
                "id": row["id"],
                "before": old[row["id"]]["after"],
                "passed": not bad,
                "failed": bad,
                "status": r.get("status"),
                "intents": answer.get("intents"),
                "slots": sorted(p.parameters.model_dump(exclude_defaults=True)),
                "retained": sorted(
                    getattr(s, "last_context", {}).get("parameters", {})
                ),
                "form": answer.get("input_form"),
                "expected": sorted(map(key, versions)),
                "pool": list(
                    dict.fromkeys(
                        key(c.version) for x in trace.items for c in x.citations
                    )
                ),
                "matched": list({x.verification for x in ids}),
                "literal_in_pool": bool(
                    claim
                    and any(rc.fold(claim) in rc.fold(x.content or "") for x in ids)
                ),
                "citations": [
                    (
                        sorted(
                            {
                                key(y.version)
                                for x in trace.items
                                if x.id == c["evidence_id"]
                                for y in x.citations
                                if y.url == c["url"]
                            }
                        ),
                        key(c["evidence_id"]),
                    )
                    for c in cites
                ],
                "claims": [
                    (key(x.get("original_text") or x["text"]), x["citations"])
                    for x in blocks
                ],
                "search_ms": round(trace.elapsed * 1000, 2),
                "ms": r.get("latency_ms"),
                "checks": r["checks"],
            }
            if row["component"] != "intent" and hasattr(s, "audit"):
                result["audit"] = s.audit
            print(json.dumps(result), file=out, flush=True)
            if row["component"] == "grounding":
                print(
                    row["id"],
                    result["status"],
                    result["matched"],
                    result["literal_in_pool"],
                    bad,
                    flush=True,
                )
    engine.dispose()


if __name__ == "__main__":
    from unittest.mock import patch

    with patch.object(service, "detect", service.detect):
        run(sys.argv[1])
