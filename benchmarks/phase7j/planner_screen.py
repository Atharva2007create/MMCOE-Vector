"""Compare unchanged rules, semantic taxonomy retrieval, and integrated chat routes."""

import json
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
from time import perf_counter
from uuid import uuid4

from app.chat.contracts import Context
from app.chat.query import plan_query
from app.chat.service import ChatService
from app.chat.task_plan import SemanticInterpreter, build_task_plan
from app.core.settings import Settings
from app.ingestion.__main__ import save
from app.knowledge.__main__ import connect
from app.knowledge.retrieval import KnowledgeService

ROOT = Path(__file__).resolve().parents[2]
REPORTS = ROOT / "data/reports"
sys.path.insert(0, str(ROOT / "benchmarks/phase7i"))
from retrieval_experiment import FORMS, MATCHED  # noqa: E402


def main():
    inputs = REPORTS / "phase7h-component-scenarios.json"
    cases = [r for r in json.loads(inputs.read_bytes()) if r["component"] == "intent"]
    model = SemanticInterpreter()
    rows = []
    for case in cases:
        original = plan_query(case["query"], Context())
        interpreted = model.rank(original.question, original.normalized)
        validated = build_task_plan(original, Context())
        rows.append(
            {
                "id": case["id"],
                "form": case["form"],
                "expected_intent": case["category"],
                "baseline_member": case["category"] in original.context.intents,
                "semantic_top1": interpreted.intent,
                "similarity": interpreted.similarity,
                "margin": interpreted.margin,
                "validated_member": case["category"] in validated.query.context.intents,
                "task": validated.route.value,
            }
        )
    out = {
        "dataset_sha256": sha256(inputs.read_bytes()).hexdigest(),
        "rows": rows,
        "baseline": sum(row["baseline_member"] for row in rows),
        "semantic_top1": sum(row["semantic_top1"] == row["expected_intent"] for row in rows),
        "validated": sum(row["validated_member"] for row in rows),
        "denominator": len(rows),
        "matched_locator": [],
    }
    target = REPORTS / "phase7j-planner-screen.json"
    save(target, out)
    print({key: value for key, value in out.items() if isinstance(value, int)}, flush=True)

    engine = connect()
    try:
        knowledge = KnowledgeService(engine)
        services = {
            "baseline": ChatService(knowledge, Settings(intelligence_route="baseline")),
            "task_aware": ChatService(knowledge, Settings(intelligence_route="task_aware")),
        }
        for suffix, queries in MATCHED:
            for form, question in zip(FORMS, queries, strict=True):
                row = {"family": suffix, "form": form}
                for mode, service in services.items():
                    begin = perf_counter()
                    answer, context = service.answer(question, Context(), uuid4())
                    row[mode] = {
                        "status": answer.status,
                        "right_source": any(
                            c.url.rstrip("/").endswith(suffix.rstrip("/")) for c in answer.citations
                        ),
                        "has_citations": bool(answer.citations),
                        "primary_intent": next(iter(context.intents), None),
                        "reply_language": answer.answer_language,
                        "input_form": answer.input_form,
                        "ms": round((perf_counter() - begin) * 1000, 2),
                    }
                out["matched_locator"].append(row)
                save(target, out)
    finally:
        engine.dispose()
    print(
        Counter(
            k
            for row in out["matched_locator"]
            for k in ("baseline", "task_aware")
            if row[k]["right_source"]
        ),
        flush=True,
    )


if __name__ == "__main__":
    main()
