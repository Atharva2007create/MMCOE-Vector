"""Capture factual and retrieval evidence for Phase 7 remediation QA."""

import argparse
import json
import subprocess
from collections import Counter
from hashlib import sha256
from pathlib import Path

from app.chat import phase7_confirmation
from app.chat import phase7_evaluate as historical
from app.chat.language import canonical_query, detect
from app.chat.query import parsed
from app.chat.service import ChatService
from app.core.settings import Settings
from app.ingestion.__main__ import save
from app.knowledge.__main__ import connect
from app.knowledge.evaluate import QueryVectors
from app.knowledge.retrieval import KnowledgeService


class SearchTrace(KnowledgeService):
    def __init__(self, engine):
        super().__init__(engine, QueryVectors())
        self.calls = []

    def search(self, request):
        response = super().search(request)
        self.calls.append(
            {
                "mode": request.mode,
                "query": request.query,
                "filters": request.filters.model_dump(mode="json", exclude_none=True),
                "availability": response.availability,
                "results": [
                    {
                        "id": item.id,
                        "ranks": item.ranks,
                        "sources": [cite.url for cite in item.citations],
                    }
                    for item in response.results
                ],
            }
        )
        return response


class AnswerTrace(ChatService):
    def answer(self, *args, **kwargs):
        answer, context = super().answer(*args, **kwargs)
        self.last_answer = answer.model_dump(
            mode="json", exclude={"conversation_id", "message_id", "timestamp"}
        )
        self.last_context = context.model_dump(mode="json", exclude_none=True)
        return answer, context


def evaluate(row, service, engine):
    service.knowledge.calls.clear()
    result = historical.evaluate_case(row, service, engine)
    result.update(
        domain=row["domain"],
        difficulty=row["difficulty"],
        normalized=canonical_query(row["query"]),
        detected_language=detect(row["query"]).language,
        extracted=parsed(row["query"]),
        effective_context=service.last_context,
        answer=service.last_answer,
        searches=service.knowledge.calls.copy(),
    )
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=historical.DATASET)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--confirmation", action="store_true")
    args = parser.parse_args()
    if args.confirmation:
        cases = [
            json.loads(line)
            for line in args.dataset.read_text(encoding="utf-8").splitlines()
            if line
        ]
        if (
            len({row["id"] for row in cases}) != 350
            or len(cases) != 350
            or len({historical.fold(row["query"]) for row in cases}) != 350
            or Counter(row["form"] for row in cases) != dict.fromkeys(historical.FORMS, 50)
            or len({row["domain"] for row in cases}) != 15
            or len({row["category"] for row in cases}) != 47
        ):
            raise ValueError("Confirmation coverage does not match the locked specification")
    else:
        cases = historical.load_cases(args.dataset)
    root = historical.ROOT
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    patch = subprocess.check_output(["git", "diff", "HEAD", "--", "backend", "config"], cwd=root)
    meta = {
        "commit": head,
        "source_diff_sha256": sha256(patch).hexdigest(),
        "dataset_sha256": sha256(args.dataset.read_bytes()).hexdigest(),
        "grading": "phase7-confirmation-v1" if args.confirmation else "phase7-historical",
    }
    destination = args.checkpoint
    destination.parent.mkdir(parents=True, exist_ok=True)
    state = (
        json.loads(destination.read_text(encoding="utf-8"))
        if destination.exists()
        else {"metadata": meta, "rows": []}
    )
    if state["metadata"] != meta:
        raise ValueError("Checkpoint does not match the dataset and source revision")
    seen = {row["id"] for row in state["rows"]}
    engine = connect()
    try:
        service = AnswerTrace(SearchTrace(engine), Settings())
        for row in cases:
            if row["id"] not in seen:
                result = evaluate(row, service, engine)
                if args.confirmation:
                    result["confirmation"] = phase7_confirmation.score(row, result, engine)
                state["rows"].append(result)
                seen.add(row["id"])
                if len(seen) % 10 == 0:
                    state["pending"] = [case["id"] for case in cases if case["id"] not in seen]
                    save(destination, state)
                    print(f"{len(seen)}/{len(cases)}", flush=True)
    finally:
        state["pending"] = [row["id"] for row in cases if row["id"] not in seen]
        graded = (
            [{**row, **row["confirmation"]} for row in state["rows"]]
            if args.confirmation
            else state["rows"]
        )
        state["summary"] = historical.summarize(graded)
        save(destination, state)
        engine.dispose()
    print(json.dumps(state["summary"]))


if __name__ == "__main__":
    main()
