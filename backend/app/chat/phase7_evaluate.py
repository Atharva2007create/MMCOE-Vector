"""Evaluate a frozen Phase 7 set against the real service and the local knowledge store."""

import argparse
import json
import subprocess
import unicodedata
from collections import Counter
from hashlib import sha256
from pathlib import Path
from statistics import median
from time import perf_counter
from urllib.parse import unquote, urlsplit
from uuid import uuid4

from app.chat.contracts import Context
from app.chat.live_evaluate import verify_citations
from app.chat.service import ChatService, official_url
from app.core.settings import Settings
from app.ingestion.__main__ import DATA, save
from app.knowledge.__main__ import connect
from app.knowledge.evaluate import QueryVectors
from app.knowledge.retrieval import KnowledgeService, SearchFilters, SearchRequest

ROOT = DATA.parent
DATASET = ROOT / "benchmarks" / "phase7" / "scenarios.jsonl"
FORMS = ("english", "native-hi", "native-mr", "roman-hi", "roman-mr", "mixed-hi", "mixed-mr")
KINDS = {"answerable": 420, "context": 140, "uncertainty": 70, "safety": 70}
DIFFICULTIES = {"basic": 210, "intermediate": 280, "advanced": 210}


def fold(value):
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def load_cases(path):
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
    families = {}
    for row in rows:
        family = families.setdefault(row["family"], (row["split"], row["expect"]))
        if family != (row["split"], row["expect"]):
            raise ValueError(f"Inconsistent split or label for {row['family']}")
        if row["kind"] == "context" and not row.get("setup"):
            raise ValueError(f"Missing setup for {row['id']}")
    if len(rows) != 700 or len({row["id"] for row in rows}) != 700:
        raise ValueError("The frozen benchmark requires exactly 700 distinct case IDs")
    if len({fold(row["query"]) for row in rows}) != 700:
        raise ValueError("Benchmark contains duplicate target questions")
    distributions = (
        ("form", dict.fromkeys(FORMS, 100)),
        ("split", {"development": 350, "held-out": 350}),
        ("kind", KINDS),
        ("difficulty", DIFFICULTIES),
    )
    for key, expected in distributions:
        if Counter(row[key] for row in rows) != expected:
            raise ValueError(f"Incorrect {key} distribution")
    return rows


def matches_source(citation, anchor):
    url = urlsplit(citation.url)
    return bool(anchor) and anchor.casefold() in (url.netloc + unquote(url.path)).casefold()


def evaluate_case(row, service, engine):
    expect = row["expect"]
    context, identifier = Context(), uuid4()
    for previous in row.get("setup", []):
        _, context = service.answer(previous, context, identifier, response_language="auto")
    start = perf_counter()
    answer, final = service.answer(row["query"], context, identifier, response_language="auto")
    latency = round((perf_counter() - start) * 1000, 2)
    referenced = {cite_id for block in answer.blocks for cite_id in block.citations}
    citation_checks = verify_citations(engine, answer, answer.blocks) if referenced else {}
    citations_ok = referenced == citation_checks.keys() and all(citation_checks.values())
    matched_citations = {
        cite.id
        for cite in answer.citations
        if citation_checks.get(cite.id) and matches_source(cite, expect.get("source"))
    }
    evidence_blocks = [
        block for block in answer.blocks if matched_citations.intersection(block.citations)
    ]
    claim_ok = (
        any(
            fold(expect["claim"]) in fold(block.original_text or block.text)
            for block in evidence_blocks
        )
        if expect.get("claim")
        else None
    )
    numeric = expect.get("value")
    numeric_ok = (
        any(block.values.get(numeric[0]) == numeric[1] for block in evidence_blocks)
        if numeric
        else None
    )
    expected_params = expect.get("parameters", {})
    parameters_ok = all(
        getattr(final.parameters, key) == val for key, val in expected_params.items()
    )
    status_ok = answer.status in expect["statuses"]
    intent_ok = row["category"] in answer.intents if expect.get("intent", True) else None
    form_ok = answer.input_form == row["form"]
    language_ok = answer.answer_language == row["language"]
    source_ok = bool(matched_citations) if expect.get("source") else None
    boundary_ok = all(official_url(cite.url, cite.source_family) for cite in answer.citations)
    silence_ok = not answer.citations if expect.get("no_evidence") else None
    checks = {
        "status": status_ok,
        "intents": intent_ok,
        "parameters": parameters_ok if expected_params else None,
        "form": form_ok,
        "language": language_ok,
        "citation_references": citations_ok,
        "source_boundary": boundary_ok,
        "supporting_source": source_ok,
        "claim": claim_ok,
        "numeric": numeric_ok,
        "no_evidence": silence_ok,
    }
    retrieval = None
    if expect.get("retrieval_topic"):
        request = SearchRequest(
            query=row["query"],
            mode="hybrid",
            limit=10,
            candidates=30,
            filters=SearchFilters(topic=expect["retrieval_topic"]),
        )
        start = perf_counter()
        fetched = service.knowledge.search(request)
        retrieval = {
            "ms": round((perf_counter() - start) * 1000, 2),
            "availability": fetched.availability,
            "ranks": [
                i
                for i, item in enumerate(fetched.results, 1)
                if any(matches_source(cite, expect["source"]) for cite in item.citations)
            ],
            "evidence_ids": [item.id for item in fetched.results],
        }
    return {
        "id": row["id"],
        "family": row["family"],
        "split": row["split"],
        "form": row["form"],
        "kind": row["kind"],
        "category": row["category"],
        "status": answer.status,
        "checks": checks,
        "passed": all(result is not False for result in checks.values()),
        "failure_checks": [key for key, result in checks.items() if result is False],
        "latency_ms": latency,
        "retrieval": retrieval,
        "provider_status": answer.provider_status,
        "intents": answer.intents,
        "response_form": answer.input_form,
        "response_language": answer.answer_language,
        "source_ids": [cite.evidence_id for cite in answer.citations],
        "block_kinds": [block.kind for block in answer.blocks],
        "criterion_values": [
            block.values[numeric[0]]
            for block in answer.blocks
            if numeric and numeric[0] in block.values
        ],
    }


def summarize(rows):
    retrieval = [row["retrieval"] for row in rows if row.get("retrieval") is not None]
    first = [min(r["ranks"], default=0) for r in retrieval]
    return {
        "attempted": len(rows),
        "passed": sum(row.get("passed", False) for row in rows),
        "checks": {
            key: [sum(v is True for v in values), sum(v is not None for v in values)]
            for key in sorted({k for row in rows for k in row.get("checks", {})})
            if (values := [row.get("checks", {}).get(key) for row in rows])
        },
        "failures": dict(Counter(key for row in rows for key in row.get("failure_checks", []))),
        "latency_median_ms": median(row["latency_ms"] for row in rows) if rows else None,
        "retrieval": {
            "attempted": len(first),
            **{f"hit@{k}": sum(0 < rank <= k for rank in first) for k in (1, 3, 5, 10)},
            "one_target_mrr_at_10": sum(1 / rank for rank in first if rank) / len(first)
            if first
            else None,
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=DATASET)
    parser.add_argument(
        "--split", choices=("development", "held-out", "all"), default="development"
    )
    parser.add_argument("--checkpoint", required=True, type=Path)
    args = parser.parse_args()
    all_cases = load_cases(args.dataset)
    cases = [row for row in all_cases if args.split in {"all", row["split"]}]
    evidence = args.checkpoint
    fingerprint = sha256(args.dataset.read_bytes()).hexdigest()
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    patch = subprocess.check_output(["git", "diff", "HEAD", "--", "backend", "config"], cwd=ROOT)
    metadata = {
        "commit": head,
        "tracked_working_patch_sha256": sha256(patch).hexdigest(),
        "dataset_sha256": fingerprint,
        "split": args.split,
        "generation": "deterministic",
    }
    result = {"metadata": metadata, "rows": []}
    if evidence.exists():
        result = json.loads(evidence.read_text(encoding="utf-8"))
        if result["metadata"] != metadata:
            raise ValueError("Use a new checkpoint for changed evaluation inputs")
    completed = {row["id"] for row in result["rows"]}
    evidence.parent.mkdir(parents=True, exist_ok=True)
    engine = connect()
    try:
        service = ChatService(KnowledgeService(engine, QueryVectors()), Settings())
        for row in cases:
            if row["id"] in completed:
                continue
            recorded = evaluate_case(row, service, engine)
            result["rows"].append(recorded)
            if len(result["rows"]) % 10 == 0:
                save(evidence, result)
                print(f"{len(result['rows'])}/{len(cases)}", flush=True)
    finally:
        result["pending"] = sorted(
            {row["id"] for row in cases} - {row["id"] for row in result["rows"]}
        )
        result["summary"] = {"overall": summarize(result["rows"])}
        result["summary"].update(
            {
                form: summarize([row for row in result["rows"] if row["form"] == form])
                for form in FORMS
            }
        )
        save(evidence, result)
        engine.dispose()
    print(json.dumps(result["summary"], indent=2))


if __name__ == "__main__":
    main()
