"""Verify retained data and the Phase 2–4 protected benchmarks."""

import json
from pathlib import Path

from app.chat import evaluate as phase3
from app.chat import multilingual_evaluate as phase4
from app.core.settings import Settings
from app.ingestion.__main__ import save
from app.knowledge.__main__ import connect
from app.knowledge.evaluate import QueryVectors, evaluate_structured
from app.knowledge.phase7_integrity import inspect
from app.knowledge.remediation import evaluate_validation, frozen_cases
from app.knowledge.retrieval import KnowledgeService
from sqlalchemy import text


def main():
    reports = Path(__file__).resolve().parents[2] / "data/reports"
    out = {"route": Settings().intelligence_route}
    target = reports / f"phase7j-protected-{out['route']}.json"
    database = connect()
    try:
        opening = json.loads((reports / "phase7j-opening-integrity.json").read_bytes())
        latest = inspect(database)
        out["integrity"] = {
            "tables_match": opening["tables"] == latest["tables"],
            "current": latest,
        }
        with database.connect() as connection:
            out["documentary_facts"] = connection.scalar(
                text("SELECT count(*) FROM kb_documentary_fact WHERE status='VERIFIED'")
            )
        save(target, out)
        knowledge = KnowledgeService(database, QueryVectors())
        p2 = evaluate_validation(knowledge, frozen_cases())
        exact = evaluate_structured(knowledge)
        out["phase2"] = {
            "retrieval": [sum(row["passed"] for row in p2), len(p2)],
            "exact": [
                sum(
                    row["correct"] and row["year_isolated"] and row["citation_complete"]
                    for row in exact
                ),
                len(exact),
            ],
            "failures": [
                {"id": r["id"], "availability": r["availability"]} for r in p2 if not r["passed"]
            ],
        }
        save(target, out)
        print(out["route"], "phase2", out["phase2"], flush=True)
        p3 = phase3.evaluate(database)
        out["phase3"] = [p3["passed"], p3["total"]]
        save(target, out)
        p4 = phase4.deterministic(database)
        out["phase4"] = p4["metrics"]
        save(target, out)
        print(out["route"], "phase3", out["phase3"], "phase4", out["phase4"]["overall"], flush=True)
    finally:
        database.dispose()


if __name__ == "__main__":
    main()
