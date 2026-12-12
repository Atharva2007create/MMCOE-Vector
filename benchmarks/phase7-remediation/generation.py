"""Check genuine generation on a fixed public-description subset of the sealed set."""

import argparse
import json
from collections import Counter
from pathlib import Path
from time import monotonic, perf_counter, sleep
from uuid import uuid4

from app.chat.contracts import Context
from app.chat.document_support import public_topic
from app.chat.language import canonical_query
from app.chat.live_evaluate import MeteredProvider, verify_citations
from app.chat.phase7_evaluate import matches_source
from app.chat.phase7_generation import MODEL, is_ready, start_runtime
from app.chat.service import ChatService
from app.core.settings import Settings
from app.ingestion.__main__ import save
from app.knowledge.__main__ import connect
from app.knowledge.retrieval import KnowledgeService


def select(cases):
    """Take up to two cases per form and official description before seeing outputs."""
    eligible = []
    for case in cases:
        if (
            case["kind"] == "answerable"
            and not case.get("setup")
            and not case["expect"].get("value")
            and case["expect"].get("source")
            and (topic := public_topic(canonical_query(case["query"])))
        ):
            eligible.append((case, topic[0]))
    forms = Counter()
    subjects = Counter()
    selected = []
    selected_ids = set()
    # Seed each reply language before dividing remaining slots by input form.
    for preferred in ("english", "native-hi", "native-mr"):
        candidate = next(
            (
                (case, topic)
                for case, topic in eligible
                if case["form"] == preferred and subjects[topic] < 2
            ),
            None,
        )
        if candidate:
            case, topic = candidate
            selected.append(case)
            selected_ids.add(case["id"])
            forms[case["form"]] += 1
            subjects[topic] += 1
    for target_count in (1, 2):
        for case, topic in eligible:
            if (
                case["id"] in selected_ids
                or forms[case["form"]] >= target_count
                or subjects[topic] >= 2
            ):
                continue
            selected.append(case)
            selected_ids.add(case["id"])
            forms[case["form"]] += 1
            subjects[topic] += 1
    return selected


def run(case, service, provider, engine):
    start = perf_counter()
    calls = provider.calls
    answer, _ = service.answer(
        case["query"], Context(), uuid4(), response_language="auto"
    )
    verified = verify_citations(engine, answer, answer.blocks)
    linked = {
        c.id
        for c in answer.citations
        if verified.get(c.id) and matches_source(c, case["expect"]["source"])
    }
    generated = [b for b in answer.blocks if b.kind == "model_summary"]
    attempts = provider.calls - calls
    grounded = (
        answer.provider_status == "validated_generation"
        and attempts == 1
        and bool(generated)
        and all(
            linked.intersection(b.citations)
            and all(verified.get(c) for c in b.citations)
            and any(
                p.kind != "model_summary"
                and p.text == b.text
                and p.citations == b.citations
                for p in answer.blocks
            )
            for b in generated
        )
        and answer.answer_language == case["language"]
    )
    return {
        "id": case["id"],
        "form": case["form"],
        "status": answer.provider_status,
        "calls": attempts,
        "grounded": grounded,
        "latency_ms": round((perf_counter() - start) * 1000, 2),
        "evidence_ids": [c.evidence_id for c in answer.citations],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("checkpoint", type=Path)
    args = parser.parse_args()
    cases = select(
        [
            json.loads(line)
            for line in args.dataset.read_text(encoding="utf-8").splitlines()
            if line
        ]
    )
    plan = [row["id"] for row in cases]
    print("Frozen selections:", plan, flush=True)
    if not plan:
        raise ValueError(
            "The sealed dataset has no automatically eligible public descriptions"
        )
    state = {"plan": plan, "rows": []}
    if args.checkpoint.exists():
        state = json.loads(args.checkpoint.read_text(encoding="utf-8"))
        if state["plan"] != plan:
            raise ValueError("Generation checkpoint picks differ from the frozen plan")
    completed = {row["id"] for row in state["rows"]}
    settings = Settings(
        llm_provider="llama_cpp",
        llm_enabled=True,
        llm_model=MODEL,
        llm_timeout_seconds=35,
    )
    engine = connect()
    provider = MeteredProvider(settings)
    service = ChatService(KnowledgeService(engine), settings, provider)
    runtime = None
    with args.checkpoint.with_suffix(".runtime.log").open("ab") as log:
        try:
            if not is_ready():
                runtime = start_runtime(log)
                deadline = monotonic() + 55
                while not is_ready():
                    if runtime.poll() is not None or monotonic() > deadline:
                        raise RuntimeError(
                            "The retained Qwen runtime did not become ready"
                        )
                    sleep(1)
            for case in cases:
                if case["id"] not in completed:
                    row = run(case, service, provider, engine)
                    state["rows"].append(row)
                    save(args.checkpoint, state)
                    print(
                        row["id"],
                        row["calls"],
                        row["status"],
                        row["grounded"],
                        flush=True,
                    )
        finally:
            if runtime is not None and runtime.poll() is None:
                runtime.terminate()
                runtime.wait(timeout=10)
            engine.dispose()


if __name__ == "__main__":
    main()
