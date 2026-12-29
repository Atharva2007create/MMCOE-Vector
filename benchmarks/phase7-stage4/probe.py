"""Condition on already cited source versions only. No answer generation."""

import json
from time import perf_counter

from app.knowledge.retrieval import KnowledgeService, SearchFilters
from candidate import tokens, window
from replay import HERE, key, rc
from sqlalchemy import text


def choose(rows, question):
    terms = tokens(question)
    choices = []
    for r in rows:
        c = r.citations[0]
        if not c.active or r.verification in {
            "CONFLICTING",
            "SUPERSEDED",
            "NOT_AVAILABLE",
        }:
            continue
        section = tokens(c.section or "")
        body = window(r.content or "", terms, True)
        if not body:
            continue
        rank = (
            bool(section and section <= terms),
            len(section & terms),
            len(terms & tokens(body)),
        )
        if any(rank):
            choices.append((rank, body))
    return max(choices, key=lambda x: x[0], default=(None, ""))[1]


def run():
    engine = rc.connect()
    knowledge = KnowledgeService(engine)
    questions = {
        q["id"]: q
        for q in json.loads(
            (
                HERE.parents[1] / "data/reports/phase7h-component-scenarios.json"
            ).read_bytes()
        )
    }
    with engine.connect() as conn:
        ids = {
            key(x): x
            for x in conn.scalars(text("SELECT id FROM kb_version WHERE active"))
        }
    out = []
    for r in map(json.loads, (HERE / "section.jsonl").read_bytes().splitlines()):
        if not r["id"].startswith("grounding") or not r["checks"]["supporting_source"]:
            continue
        versions = list(dict.fromkeys(ids[v] for vs, _ in r["citations"] for v in vs))
        if len(versions) != 1:  # Cannot attribute a shared chunk to one source.
            continue
        q = questions[r["id"]]
        start = perf_counter()
        res = knowledge.passages_in_versions(
            versions, SearchFilters(), query=q["query"][:320]
        )
        selected = choose(res.results, q["query"])
        ms = round(1000 * (perf_counter() - start), 2)
        literal = rc.fold(q["expect"]["claim"])
        out.append(
            {
                "id": r["id"],
                "strict_claim": r["checks"]["claim"],
                "status": res.availability,
                "rows": len(res.results),
                "in_bounded_read": any(
                    literal in rc.fold(x.content or "") for x in res.results
                ),
                "selected_literal": literal in rc.fold(selected),
                "ms": ms,
            }
        )
    engine.dispose()
    with (HERE / "probe.json").open("x") as f:
        json.dump(out, f, indent=2)
    print(len(out))


if __name__ == "__main__":
    run()
