"""Two paired passes through the same exposed questions with five independent sessions."""

import json
import logging
import sys
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from statistics import quantiles
from threading import Barrier
from time import perf_counter
from unittest.mock import patch

from app.chat import service
from app.knowledge.execution import LOGGER, request_window
from bound_nav import BoundNavigator
from candidate import refined_form
from cited4 import Cited, Section
from context_nav import LineageNavigator
from course_guide import GuideNavigator
from directory_nav import DirectoryNavigator
from edition import EditionNavigator
from links4 import Links
from locator import ArchiveReview, Locator, Resolution, SectionReview
from navigator import Navigator, ScopedNavigator
from portal_nav import PortalNavigator
from precise import ClauseNavigator
from public_index import IndexNavigator
from publication import PublicationNavigator
from reader import Reader
from replay import HERE, Capture, rc
from runtime import ReadyNavigator
from scope4 import Scope
from sqlalchemy import text


class ReadProfile(logging.Handler):
    def __init__(self):
        super().__init__()
        self.calls = {}
        self.failures = []

    def emit(self, record):
        event = json.loads(record.getMessage())
        if event.get("event") != "retrieval_execution":
            return
        self.calls.setdefault(event["method"], []).append(event["duration_ms"])
        for a in event["attempts"]:
            if a.get("category"):
                self.failures.append(a["category"])


def p95(values):
    return round(
        quantiles(values, n=20, method="inclusive")[-1]
        if len(values) > 1
        else values[0],
        2,
    )


def repeat(engine, questions, reference, selector=Locator):
    barrier = Barrier(5, timeout=90)

    def worker(batch):
        trace = Capture(engine)
        app = selector(trace, rc.Settings())
        barrier.wait()
        out = []
        for row in batch:
            trace.items = []
            trace.calls.clear()
            trace.elapsed = 0
            if row["component"] == "intent":
                r = rc.evaluate_row(row, app, engine)
            else:
                base = {
                    **row,
                    "expect": {
                        k: v for k, v in row["expect"].items() if k != "retrieval_topic"
                    },
                }
                with request_window():
                    r = rc.evaluate_case(base, app, engine)
                r.update(answer=app.last_answer, effective_context=app.last_context)
                r.update(rc.score(row, r, engine))
            bad = [k for k, v in r["checks"].items() if v is False]
            original = reference[row["id"]]
            out.append(
                {
                    "id": row["id"],
                    "ms": r.get("latency_ms"),
                    "search_ms": round(trace.elapsed * 1000, 2),
                    "error": r.get("status") == "service_unavailable",
                    "drift": bad != original["failed"]
                    or r.get("status") != original["status"]
                    or [block_hash(x) for x in r.get("answer", {}).get("blocks", [])]
                    != [v[0] for v in original["claims"]],
                }
            )
        return out

    profile = ReadProfile()
    level = LOGGER.level
    LOGGER.setLevel(logging.INFO)
    LOGGER.addHandler(profile)
    try:
        with ThreadPoolExecutor(max_workers=5) as pool:
            rows = [
                r
                for group in pool.map(worker, [questions[n::5] for n in range(5)])
                for r in group
            ]
    finally:
        LOGGER.removeHandler(profile)
        LOGGER.setLevel(level)
    result = {
        "errors": sum(r["error"] for r in rows),
        "drift": [r["id"] for r in rows if r["drift"]],
        "checked_out": engine.pool.checkedout(),
        "failures": profile.failures,
        "methods": {k: [len(v), p95(v)] for k, v in profile.calls.items()},
    }
    for group in ("all", "grounding"):
        part = [
            r
            for r in rows
            if r["ms"] is not None and (group == "all" or r["id"].startswith(group))
        ]
        result[group] = {k: p95([r[k] for r in part]) for k in ("ms", "search_ms")}
    print(result, flush=True)
    return {**result, "rows": rows}


def block_hash(x):
    return sha256((x.get("original_text") or x["text"]).encode()).hexdigest()[:16]


def run(label, *, isolated=False):
    prefix = label + "-isolated" if isolated else label
    src = HERE.parents[1] / "data/reports"
    raw = (src / "phase7h-component-scenarios.json").read_bytes()
    assert (
        sha256(raw).hexdigest()
        == json.loads((src / "phase7root-components350.json").read_bytes())[
            "dataset_sha256"
        ]
    )
    ref = {
        r["id"]: r
        for r in map(json.loads, (HERE / f"{label}.jsonl").read_bytes().splitlines())
    }
    questions = [r for r in json.loads(raw) if r["id"] in ref]
    assert (
        len(questions) == len(ref) == 280
        and rc.Settings().intelligence_route == "baseline"
    )
    engine = rc.connect()
    with engine.connect() as c:
        assert c.scalar(text("show statement_timeout")) == "2s"
    with patch.object(service, "detect", refined_form):
        for i in range(2):
            path = HERE / f"{prefix}-five-{i + 1}.json"
            if path.exists():
                raise FileExistsError(path)
            start = perf_counter()
            if label in (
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
                ReadyNavigator.prepare()
            startup_ms = (perf_counter() - start) * 1000
            result = repeat(
                engine,
                questions,
                ref,
                Section
                if label == "section4"
                else Cited
                if label == "cited4"
                else Scope
                if label == "scope4"
                else Links
                if label == "links4"
                else Reader
                if label == "reader"
                else GuideNavigator
                if label == "guide"
                else IndexNavigator
                if label == "indexes"
                else LineageNavigator
                if label == "lineage"
                else ClauseNavigator
                if label == "precise"
                else PublicationNavigator
                if label == "publication"
                else BoundNavigator
                if label == "evidence"
                else PortalNavigator
                if label == "portal"
                else DirectoryNavigator
                if label == "directory"
                else ReadyNavigator
                if label == "title_scope"
                else EditionNavigator
                if label == "edition_final"
                else ScopedNavigator
                if label == "scoped_nav"
                else Navigator
                if label == "navigator"
                else SectionReview
                if label == "verified"
                else ArchiveReview
                if label == "review"
                else Resolution
                if label == "clauses"
                else Locator,
            )
            if label in (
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
                result["model_startup_ms"] = round(startup_ms, 2)
            with path.open("x") as f:
                json.dump(result, f, indent=2)
    engine.dispose()


if __name__ == "__main__":
    run(sys.argv[1])
