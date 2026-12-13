"""Run bounded Phase 7 architecture probes against the retained archive."""

import argparse
import json
import subprocess
from collections import Counter
from hashlib import sha256
from pathlib import Path
from statistics import median
from time import perf_counter
from types import SimpleNamespace

from app.chat.phase7_confirmation import score
from app.chat.phase7_evaluate import ROOT, matches_source, summarize
from app.chat.phase7_trace import AnswerTrace, SearchTrace, evaluate
from app.core.settings import Settings
from app.ingestion.__main__ import save
from app.knowledge.__main__ import connect

EXPOSED = ROOT / "benchmarks/phase7-remediation/confirmation/scenarios.jsonl"
PRIOR = ROOT / "data/reports/phase7r-confirmation.json"
DOCUMENT_TOPICS = (
    "Q02",
    "Q04",
    "Q07",
    "Q11",
    "Q12",
    "Q19",
    "Q21",
    "Q23",
    "Q25",
    "Q27",
    "Q35",
    "Q45",
)


class TimedKnowledge(SearchTrace):
    def search(self, request):
        start = perf_counter()
        reply = super().search(request)
        self.calls[-1]["ms"] = round((perf_counter() - start) * 1000, 2)
        return reply


class TimedChat(AnswerTrace):
    def answer(self, *args, **kwargs):
        start = len(self.knowledge.calls)
        response = super().answer(*args, **kwargs)
        self.production_calls = self.knowledge.calls[start:].copy()
        return response


def cases_for(gate, rows):
    if gate == "B":
        return [row for row in rows if row["expect"].get("value")]
    if gate == "C":
        selections = []
        for category in DOCUMENT_TOPICS:
            options = [
                row
                for row in rows
                if row["category"] == category
                and row["kind"] == "answerable"
                and row["expect"].get("retrieval_topic")
                and not row["expect"].get("value")
            ]
            for form in ("english", "native-mr"):
                selections.extend([row for row in options if row["form"] == form][:1])
        return selections
    if gate == "D":
        return [
            row
            for row in rows
            if row["kind"] in {"context", "clarification"}
            or row["expect"].get("answer_script")
        ]
    return [row for row in rows if row["kind"] in {"uncertainty", "safety"}]


def production_rank(calls, anchor):
    return min(
        (
            rank
            for call in calls
            if call["mode"] == "hybrid"
            for rank, result in enumerate(call["results"], 1)
            if any(
                matches_source(SimpleNamespace(url=url), anchor)
                for url in result["sources"]
            )
        ),
        default=0,
    )


def hit_at_five(calls, anchor):
    rank = production_rank(calls, anchor)
    return 0 < rank <= 5


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gate", choices=("B", "C", "D", "E"))
    parser.add_argument("output", type=Path)
    parser.add_argument("--baseline", type=Path, default=PRIOR)
    args = parser.parse_args()
    all_rows = [
        json.loads(line)
        for line in EXPOSED.read_text(encoding="utf-8").splitlines()
        if line
    ]
    cases = cases_for(args.gate, all_rows)
    previous = {
        row["id"]: row
        for row in json.loads(args.baseline.read_text(encoding="utf-8"))["rows"]
    }
    metadata = {
        "starting_commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "backend_diff_sha256": sha256(
            subprocess.check_output(["git", "diff", "HEAD", "--", "backend"], cwd=ROOT)
        ).hexdigest(),
        "dataset_sha256": sha256(EXPOSED.read_bytes()).hexdigest(),
        "gate": args.gate,
        "baseline_sha256": sha256(args.baseline.read_bytes()).hexdigest(),
    }
    state = {"metadata": metadata, "rows": [], "pending": [row["id"] for row in cases]}
    if args.output.is_file():
        state = json.loads(args.output.read_text(encoding="utf-8"))
        if state["metadata"] != metadata:
            raise ValueError("Checkpoint does not match the current evaluation inputs")
    completed = {row["id"] for row in state["rows"]}
    engine = connect()
    try:
        service = TimedChat(TimedKnowledge(engine), Settings())
        for case in cases:
            if case["id"] in completed:
                continue
            # Only the document gate includes a topic-assisted reference probe.
            test = (
                case
                if args.gate == "C"
                else {
                    **case,
                    "expect": {
                        key: value
                        for key, value in case["expect"].items()
                        if key != "retrieval_topic"
                    },
                }
            )
            row = evaluate(test, service, engine)
            row["confirmation"] = score(case, row, engine)
            row["production_searches"] = service.production_calls
            rank = production_rank(
                service.production_calls, case["expect"].get("source")
            )
            row["production_rank"] = rank
            row["production_hit_at_five"] = 0 < rank <= 5
            state["rows"].append(row)
            state["pending"].remove(row["id"])
            if len(state["rows"]) % 5 == 0:
                save(args.output, state)
                print(len(state["rows"]), len(cases), flush=True)
    finally:
        engine.dispose()
        graded = [{**row, **row["confirmation"]} for row in state["rows"]]
        prior = [
            {**previous[row["id"]], **previous[row["id"]]["confirmation"]}
            for row in state["rows"]
        ]
        state["baseline"] = summarize(prior)
        state["result"] = summarize(graded)
        state["by_kind"] = {
            kind: summarize([row for row in graded if row["kind"] == kind])
            for kind in sorted({row["kind"] for row in graded})
        }
        if args.gate == "C":
            ranks = [row["production_rank"] for row in state["rows"]]
            state["production_retrieval"] = {
                "cases": len(ranks),
                **{
                    f"hit@{k}": sum(0 < rank <= k for rank in ranks)
                    for k in (1, 3, 5, 10)
                },
                "mrr": sum(1 / rank for rank in ranks if rank) / len(ranks)
                if ranks
                else None,
            }
            state["production_hit_at_five"] = [
                sum(row["production_hit_at_five"] for row in state["rows"]),
                len(graded),
            ]
            state["previous_production_hit_at_five"] = [
                sum(
                    hit_at_five(
                        previous[row["id"]].get(
                            "production_searches", previous[row["id"]]["searches"][:-1]
                        ),
                        case["expect"]["source"],
                    )
                    for row, case in zip(state["rows"], cases)
                ),
                len(graded),
            ]
        searches = [
            item for row in state["rows"] for item in row["production_searches"]
        ]
        state["search_modes"] = dict(Counter(item["mode"] for item in searches))
        state["median_search_ms"] = {
            mode: median(item["ms"] for item in searches if item["mode"] == mode)
            for mode in state["search_modes"]
        }
        save(args.output, state)
    print(
        json.dumps(
            {
                key: value
                for key, value in state.items()
                if key not in {"rows", "by_kind"}
            }
        )
    )


if __name__ == "__main__":
    main()
