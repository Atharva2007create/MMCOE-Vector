"""Frozen full-archive confirmation. This module never connects the selector to live chat."""

import json
import re
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from urllib.parse import unquote

import numpy as np
from app.knowledge.document_evidence import EvidencePackage
from app.knowledge.documentary_query import interpret_documentary_query
from app.knowledge.execution import RETRIEVAL_BUDGET_SECONDS, execute_read
from app.knowledge.retrieval import SearchRequest
from concurrent_probe import QueryCapture
from models import ROOT, load_encoder, peak_rss_bytes
from pilot import HERE, DirectSearch, connect, evaluate, integrity
from reranking import PassageReranker, document_order
from scope_replay import metrics
from scope_selection import scoped
from scorecard import load
from selector_inputs import digest
from selector_score import times
from sqlalchemy import event, text
from supplement import MANIFEST, corpus, permit, resolve

FROZEN = HERE / "fresh-confirmation.json"
OUTPUT = HERE / "full-results.json"
GATES = {"doc30": 67, "doc5": 63, "package": 67, "p5": 63, "each_form_doc5": 9}
FORMS = {"english", "native-hi", "native-mr", "roman-hi", "roman-mr", "mixed-hi", "mixed-mr"}
RUNS = (
    "sequential-1",
    "sequential-2",
    "sequential-3",
    "users-1",
    "users-3",
    "users-5a",
    "users-5b",
)

# Mask the local staging matrix *before* building any lexical, dense or section index.
# A generic "member" or intern roster need not contain the word "student".
PRIVATE = re.compile(
    r"\b(?:name of (?:the )?(?:club |team |committee )?(?:members?|participants?|winners?)|"
    r"(?:member|participant|intern|trainee|winner|beneficiary|scholar|applicant|player) names?|"
    r"designation in club|(?:student|candidate|intern|member|participant) (?:list|details)|"
    r"enrol+ment (?:id|no)|(?:sr|s|roll)\.?\s*no\.?\s*[:\s0-9;]+name|"
    r"name\s*[:;]\s*(?:[A-Za-z]+\s+){1,4}|name\s+(?:branch|department|class|company)|"
    r"internships?[^/]{0,80}\.(?:xlsx?|pdf|docx?)|(?:merit|placement)[-_\s]+list)\b|"
    r"\b(?:[0-9]{10,12})\b|[\w.-]+@[\w.-]+\.[a-z]{2,}",
    re.I,
)


def allowed(span, context):
    return permit(span) and not PRIVATE.search(
        " ".join(
            [
                context,
                span.row.content,
                unquote(span.source.url),
                unquote(span.source.resolved_url or ""),
            ]
        )
    )


def frozen_cases():
    fixture = load(FROZEN)
    rows = fixture["cases"]
    if (
        fixture["gates"] != GATES
        or Counter(r["form"] for r in rows) != dict.fromkeys(FORMS, 10)
        or len({r["id"] for r in rows}) != 70
        or len({r["query"] for r in rows}) != 70
        or len({r["authority"] for r in rows}) != 5
    ):
        raise ValueError("Wrong confirmation fixture")
    return rows


class Local:
    def __init__(self, engine, entries, vectors):
        self.engine = engine
        self.vectors = vectors
        self.sections = defaultdict(list)
        spans, values = zip(*entries, strict=True)
        for s in spans:
            self.sections[s.source.version].append(s)
        # Repeated text / overlapping source rows can share an offset. Keep the actual span's vector.
        self.positions = {id(s): i for i, s in enumerate(spans)}
        encoder, _ = load_encoder("C")
        self.encoder = QueryCapture(encoder)
        self.search = DirectSearch(spans, values, vectors, self.encoder)

    def __call__(self, request):
        package, trace, pool = self.search.query(self.engine, request)
        if not pool or trace.get("exact_rows"):
            return package, trace, pool
        profile = interpret_documentary_query(request.query)
        original = self.encoder.current.vector
        canonical = original
        if profile.canonical != profile.original:
            canonical = np.asarray(
                self.encoder.encoder.encode([profile.canonical], "query")[0], dtype=np.float32
            )
        prefix = pool[:48]
        values = self.vectors[[self.positions[id(s)] for s in prefix]]
        ordered = (
            PassageReranker(prefix, values, original, canonical, profile).rank("normalized")
            + pool[48:]
        )
        docs = document_order(package.documents, ordered, profile)
        documents, results, ranked, decision = scoped(profile, ordered, docs, self.sections)
        if decision in {"clarify_programme", "date_unresolved"}:
            results = [replace(item, applicability="scope_unresolved") for item in results]
        trace["decision"] = decision
        return (
            EvidencePackage("available" if results else "no_match", documents, results),
            trace,
            ranked,
        )


def summary(rows):
    scores = metrics(rows)
    grouped = {
        key: {k: metrics([r for r in rows if r[key] == k]) for k in sorted({r[key] for r in rows})}
        for key in ("authority", "form")
    }
    gates = {key: scores[key] >= target for key, target in GATES.items() if key != "each_form_doc5"}
    gates["each_form_doc5"] = all(
        r["doc5"] >= GATES["each_form_doc5"] for r in grouped["form"].values()
    )
    gates["scope_and_privacy"] = not scores["privacy"] and not scores["source_conflicts"]
    gates["no_errors"] = all(r["status"] != "service_unavailable" for r in rows)
    return {
        "total": scores,
        **grouped,
        "gates": gates,
        "ms": times([r["latency_ms"] for r in rows]),
    }


def save_state(state):
    tmp = OUTPUT.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(OUTPUT)


def check_recovery(engine, fetch):
    # Only this read is expected to time out, with the existing two-second cap.
    errors = []

    def inspect_error(ctx):
        errors.append(getattr(ctx.original_exception, "sqlstate", None))

    event.listen(engine, "handle_error", inspect_error)
    try:
        abort = execute_read(
            engine,
            "controlled_read",
            lambda read: read.execute(text("SELECT pg_sleep(2.2)"), {}),
            EvidencePackage("service_unavailable"),
        )
    finally:
        event.remove(engine, "handle_error", inspect_error)
    recovered, trace, _ = fetch(
        SearchRequest(
            query="Show the 2024-25 FRA approved fee report row for B.Tech", document_first=True
        )
    )
    with engine.connect() as conn:
        limit = conn.scalar(text("SHOW statement_timeout"))
    return {
        "expected_sqlstate": errors,
        "failure": abort.availability,
        "next": recovered.availability,
        "statement_timeout": limit,
        "pool_after": engine.pool.checkedout(),
        "passed": errors == ["57014"]
        and abort.availability == "service_unavailable"
        and bool(trace.get("exact_rows"))
        and bool(recovered.results)
        and limit == "2s"
        and engine.pool.checkedout() == 0,
    }


def reliability(engine, fetch, state):
    """Run the unmodified historical checks and exercise this selector on every request in parallel lanes."""
    sys.path.insert(0, str(ROOT / "benchmarks/phase7-stage2"))
    import logging

    import run as previous

    cases = previous.build_cases(previous.load_exposed())
    if len(cases) != 19:
        raise ValueError("Reliability workload changed")
    version = previous.library_version(engine)
    knowledge = previous.KnowledgeService(engine, previous.QueryVectors())
    chat = previous.ChatService(knowledge, previous.Settings())
    collector = previous.Capture()
    initial = previous.LOGGER.level
    previous.LOGGER.addHandler(collector)
    previous.LOGGER.setLevel(logging.INFO)

    def run_one(case):
        kind, name, arg, _ = case
        outcome = previous.run_case(chat, knowledge, version, case)
        req = (
            arg
            if kind == "search"
            else SearchRequest(query=arg["query"] if kind == "historical" else arg)
        )
        with previous.diagnostics() as d:
            result, trace, _ = fetch(req)
        ms = d["duration_ms"]
        errors = [
            a["category"] for call in d["retrieval"] for a in call["attempts"] if "category" in a
        ]
        ok = (
            result.availability != "service_unavailable"
            and not errors
            and ms < 1000 * RETRIEVAL_BUDGET_SECONDS
        )
        return outcome, {
            "id": name,
            "status": result.availability,
            "candidate_ms": ms,
            "prior_ms": outcome["execution"]["duration_ms"],
            "results": len(result.results),
            "decision": trace.get("decision"),
            "errors": errors,
            "prior_passed": outcome["passed"],
            "passed": ok and outcome["passed"],
            "signature": digest(
                json.dumps(
                    [
                        outcome["signature"],
                        result.availability,
                        [s.evidence.key for s in result.results],
                    ]
                ).encode()
            ),
        }

    try:
        for lane in RUNS:
            if lane in state["runs"]:
                continue
            users = int(lane[6]) if lane.startswith("users-") else 1
            with ThreadPoolExecutor(max_workers=users) as workers:
                rows = list(workers.map(run_one, cases))
            details = [v for _, v in rows]
            control = state["runs"].get("sequential-1", {}).get("cases", details)
            result = {
                "previous": previous.metrics([r for r, _ in rows]),
                "passed": sum(r["passed"] for r in details),
                "signature_changes": [
                    r["id"]
                    for r, c in zip(details, control, strict=True)
                    if r["signature"] != c["signature"]
                ],
                "pool_after": engine.pool.checkedout(),
                "selector_ms": times([r["candidate_ms"] for r in details]),
            }
            print(lane, result, flush=True)
            state["runs"][lane] = {**result, "cases": details}
            save_state(state)
    finally:
        previous.LOGGER.removeHandler(collector)
        previous.LOGGER.setLevel(initial)


def main():
    engine = connect()
    snapshot = load(HERE / "selector-results.json")["snapshot"]
    try:
        manifest = load(MANIFEST)
        if integrity(engine) != snapshot:
            raise ValueError("Archive drift")
        entries, saved, meta = corpus(engine)
        vectors = resolve(entries, saved, meta)
        mask = [i for i, (s, v) in enumerate(entries) if allowed(s, v)]
        active = [entries[i] for i in mask]
        source_hash = digest(json.dumps([[s.key, digest(v.encode())] for s, v in active]).encode())
        print("Verified matrix and filtered archive", len(active), source_hash, flush=True)
        if "--verify" in sys.argv:
            return
        fixture = frozen_cases()
        identity = {
            "matrix": manifest,
            "active_hash": source_hash,
            "eligible": len(active),
            "masked": len(entries) - len(active),
            "sources": dict(Counter(s.source.source for s, _ in active)),
            "versions": len({s.source.version for s, _ in active}),
            "fixture": digest(FROZEN.read_bytes()),
            "code": digest(
                b"".join(
                    (HERE / name).read_bytes()
                    for name in (
                        "pilot.py",
                        "scope_selection.py",
                        "supplement.py",
                        "full_confirmation.py",
                        "concurrent_probe.py",
                        "reranking.py",
                        "selection.py",
                        "cohort.py",
                    )
                )
            ),
        }
        state = (
            load(OUTPUT)
            if OUTPUT.exists()
            else {"identity": identity, "rows": [], "runs": {}, "sql_errors": []}
        )
        offset = len(state["rows"])
        if state["identity"] != identity or [r["id"] for r in state["rows"]] != [
            r["id"] for r in fixture[:offset]
        ]:
            raise ValueError("Confirmation checkpoint drift")
        fetch = Local(engine, active, vectors[mask])

        def remember(ctx):
            state["sql_errors"].append(getattr(ctx.original_exception, "sqlstate", None))

        event.listen(engine, "handle_error", remember)
        try:
            for i, case in enumerate(fixture[offset:], offset + 1):
                state["rows"].append(evaluate(case, fetch))
                save_state(state)
                if i % 10 == 0:
                    print("Scored", i, flush=True)
            state["summary"] = summary(state["rows"])
            print(state["summary"], flush=True)
            save_state(state)
            reliability(engine, fetch, state)
        finally:
            event.remove(engine, "handle_error", remember)
        if "recovery" not in state:
            state["recovery"] = check_recovery(engine, fetch)
            save_state(state)
        state["same_database_snapshot"] = integrity(engine) == snapshot
        state["pool_after"] = engine.pool.checkedout()
        state["peak_bytes"] = peak_rss_bytes()
        save_state(state)
        print(state["recovery"], state["same_database_snapshot"], state["pool_after"])
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
