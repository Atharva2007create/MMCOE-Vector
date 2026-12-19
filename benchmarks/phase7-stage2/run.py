"""Run the Phase 7 Stage 2 retrieval checks against the retained local database."""

import argparse
import json
import logging
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from contextvars import ContextVar
from hashlib import sha256
from pathlib import Path
from statistics import median, quantiles
from time import monotonic
from uuid import uuid4

from app.chat.contracts import Context
from app.chat.service import ChatService
from app.core.settings import Settings
from app.ingestion.__main__ import save
from app.knowledge.__main__ import connect
from app.knowledge.evaluate import QueryVectors
from app.knowledge.execution import LOGGER, request_window
from app.knowledge.retrieval import KnowledgeService, SearchFilters, SearchRequest
from sqlalchemy import event, text

ROOT = Path(__file__).resolve().parents[2]
REPORTS = ROOT / "data/reports"
sys.path.insert(0, str(ROOT / "benchmarks/phase7h"))
import run_components as components

EXPOSED = REPORTS / "phase7h-component-scenarios.json"
EXPOSED_SHA256 = "9d911b07940812dff6dff889ca02cc06be68924df2e6ee2caef5d47fe62910a6"
HISTORICAL = {
    "documents-36",
    "grounding-12",
    "grounding-22",
    "grounding-30",
    "grounding-37",
}
LIBRARY = "https://mmcoe.edu.in/facilities/library/"
_current = ContextVar("stage_2_diagnostics", default=None)
_path = ContextVar("stage_2_diagnostic_path", default="normal")


class Capture(logging.Handler):
    def emit(self, record):
        if (current := _current.get()) is not None:
            current.append({**json.loads(record.getMessage()), "path": _path.get()})


@contextmanager
def diagnostics():
    started = monotonic()
    output = {"retrieval": []}
    token = _current.set(output["retrieval"])
    try:
        with request_window():
            yield output
    finally:
        output["duration_ms"] = round((monotonic() - started) * 1000, 2)
        _current.reset(token)


@contextmanager
def diagnostic_window():
    token = _path.set("wide_diagnostic")
    try:
        with request_window():
            yield
    finally:
        _path.reset(token)


def load_exposed():
    content = EXPOSED.read_bytes()
    if sha256(content).hexdigest() != EXPOSED_SHA256:
        raise ValueError(
            "Exposed 350-case fixture differs from its original frozen bytes"
        )
    return json.loads(content)


def code_fingerprint():
    digest = sha256()
    for name in (
        "chat/sessions.py",
        "db/session.py",
        "knowledge/execution.py",
        "knowledge/retrieval.py",
    ):
        digest.update((ROOT / "backend/app" / name).read_bytes())
    return digest.hexdigest()


def library_version(engine):
    with engine.connect() as conn:
        version = conn.scalar(
            text("""SELECT v.id FROM kb_version v JOIN kb_resource r ON r.id=v.resource_id
                    WHERE r.url=:url AND v.active ORDER BY v.id LIMIT 1"""),
            {"url": LIBRARY},
        )
    if version is None:
        raise ValueError("The retained official library version is unavailable")
    return version


def build_cases(rows):
    exact = SearchFilters(
        fact_kind="approved_fee", programme="M.Tech", academic_year="2026-27"
    )
    queries = [
        ("exact", SearchRequest(mode="structured", filters=exact), "evidence"),
        (
            "future",
            SearchRequest(
                mode="structured",
                filters=exact.model_copy(update={"academic_year": "2027-28"}),
            ),
            "year_unavailable",
        ),
        ("keyword", SearchRequest(mode="keyword", query="reading hall"), "evidence"),
        ("semantic", SearchRequest(mode="semantic", query="reading hall"), "evidence"),
        ("hybrid", SearchRequest(mode="hybrid", query="reading hall"), "evidence"),
        ("repeat", SearchRequest(mode="hybrid", query="reading hall"), "evidence"),
        (
            "no-evidence",
            SearchRequest(mode="keyword", query="xylophonentropyzyq"),
            "no_match",
        ),
        (
            "catalog",
            SearchRequest(
                mode="hybrid",
                query="library reading hall",
                document_first=True,
                filters=SearchFilters(topic="institution"),
            ),
            "evidence",
        ),
    ]
    chat = [
        ("english", "What facilities are available in the MMCOE library?", "en"),
        ("native-hi", "एमएमसीओई के पुस्तकालय में कौन सी सुविधाएँ हैं?", "hi"),
        ("native-mr", "एमएमसीओईच्या ग्रंथालयात कोणत्या सुविधा आहेत?", "mr"),
        ("roman-hi", "MMCOE ke pustakalay mein kaun si suvidhayein hain?", "hi"),
        ("roman-mr", "MMCOE chya granthalayat kontya suvidha ahet?", "mr"),
    ]
    return [
        *(
            ("historical", row["id"], row, None)
            for row in rows
            if row["id"] in HISTORICAL
        ),
        *(("search", name, query, expected) for name, query, expected in queries),
        ("pinned", "pinned", "reading hall", "evidence"),
        *(("chat", name, query, lang) for name, query, lang in chat),
    ]


def run_case(chat, knowledge, version, case):
    scenario, name, argument, expected = case
    with diagnostics() as execution:
        if scenario in {"chat", "historical"}:
            query = argument["query"] if scenario == "historical" else argument
            conversation = uuid4()
            context = Context()
            if scenario == "historical":
                for message in argument.get("setup", []):
                    _, context = chat.answer(
                        message, context, conversation, response_language="auto"
                    )
            answer, _ = chat.answer(
                query, context, conversation, response_language="auto"
            )
            status = answer.status
            signature = [status, [citation.url for citation in answer.citations]]
            accepted = status not in {"service_unavailable", "internal_error"} and (
                expected is None or answer.answer_language == expected
            )
        else:
            response = (
                knowledge.passages_in_versions([version], SearchFilters(), argument)
                if scenario == "pinned"
                else knowledge.search(argument)
            )
            status = response.availability
            signature = [status, [item.id for item in response.results]]
            accepted = (
                bool(response.results) if expected == "evidence" else expected == status
            )
    observed = execution["retrieval"]
    return {
        "id": name,
        "status": status,
        "signature": signature,
        "execution": execution,
        "passed": accepted
        and not any(
            call["status"] == "service_unavailable"
            or any("category" in attempt for attempt in call["attempts"])
            for call in observed
        ),
    }


def metrics(rows):
    durations = [r["execution"]["duration_ms"] for r in rows]
    calls = [c for r in rows for c in r["execution"]["retrieval"]]
    failures = [a for c in calls for a in c["attempts"] if "category" in a]
    return {
        "passed": sum(r.get("passed", False) for r in rows),
        "total": len(rows),
        "median_ms": median(durations),
        "p95_ms": round(quantiles(durations, n=20, method="inclusive")[-1], 2),
        "max_ms": max(durations),
        "retrieval_calls": len(calls),
        "completed_calls": sum(c["status"] != "service_unavailable" for c in calls),
        "statement_timeout": sum(
            a["category"] == "statement_timeout" for a in failures
        ),
        "connection_failure": sum(
            a["category"] == "connection_failure" for a in failures
        ),
        "pool_timeout": sum(a["category"] == "pool_timeout" for a in failures),
        "retrieval_deadline": sum(
            a["category"] == "retrieval_deadline" for a in failures
        ),
    }


def reliability(engine, frozen, output, fingerprint):
    spec = build_cases(frozen)
    version = library_version(engine)
    knowledge = KnowledgeService(engine, QueryVectors())
    chat = ChatService(knowledge, Settings())
    state = {
        "run_id": fingerprint,
        "dataset_sha256": EXPOSED_SHA256,
        "runs": {},
        "pending": [
            "sequential-1",
            "sequential-2",
            "sequential-3",
            "users-1",
            "users-3",
            "users-5",
        ],
    }
    if output.exists():
        state = json.loads(output.read_bytes())
        if state["run_id"] != fingerprint or state["dataset_sha256"] != EXPOSED_SHA256:
            raise ValueError("Reliability checkpoint differs in code or fixture")

    high_water = 0

    def on_checkout(*_):
        nonlocal high_water
        high_water = max(high_water, engine.pool.checkedout())

    event.listen(engine, "checkout", on_checkout)
    try:
        for name in state["pending"][:]:
            high_water = 0
            users = int(name[-1]) if name.startswith("users-") else 1

            def run(case):
                return run_case(chat, knowledge, version, case)

            with ThreadPoolExecutor(max_workers=users) as workers:
                rows = list(workers.map(run, spec))
            previous = state["runs"].get("sequential-1", {}).get("results", rows)
            differences = [
                row["id"]
                for row, prior in zip(rows, previous, strict=True)
                if row["signature"] != prior["signature"]
            ]
            state["runs"][name] = {
                "results": rows,
                "metrics": metrics(rows),
                "signature_differences": differences,
                "pool_peak": high_water,
                "pool_after": engine.pool.checkedout(),
            }
            state["pending"].remove(name)
            save(output, state)
            print(
                name,
                metrics(rows),
                "different",
                differences,
                "pool_peak",
                high_water,
                flush=True,
            )
    finally:
        event.remove(engine, "checkout", on_checkout)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("reliability", "exposed"))
    parser.add_argument("checkpoint", type=Path)
    args = parser.parse_args()
    frozen = load_exposed()
    fingerprint = code_fingerprint()
    engine = connect()
    handler = Capture()
    LOGGER.addHandler(handler)
    LOGGER.setLevel(logging.INFO)
    try:
        if args.mode == "reliability":
            reliability(engine, frozen, args.checkpoint, fingerprint)
        else:
            components.evaluate(
                engine,
                frozen,
                args.checkpoint,
                EXPOSED_SHA256,
                case_scope=diagnostics,
                diagnostic_window=diagnostic_window,
                run_id=fingerprint,
            )
    finally:
        LOGGER.removeHandler(handler)
        engine.dispose()


if __name__ == "__main__":
    main()
