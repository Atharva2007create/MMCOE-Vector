"""Measure paired one- and five-user pilot latency on the baseline and the reranked candidate."""

from concurrent.futures import ThreadPoolExecutor
from threading import local

import numpy as np
from app.ingestion.__main__ import save
from app.knowledge.__main__ import connect
from app.knowledge.document_evidence import EvidencePackage
from app.knowledge.documentary_query import interpret_documentary_query
from cohort import archive
from continuation import aggregate
from models import load_encoder, peak_rss_bytes
from pilot import CHECKPOINTS, HERE, DirectSearch, evaluate
from reranking import PassageReranker, document_order
from scorecard import load
from selection import select_passages


class QueryCapture:
    def __init__(self, encoder):
        self.encoder = encoder
        self.current = local()

    def encode(self, values, prefix):
        encoded = self.encoder.encode(values, prefix)
        self.current.vector = np.asarray(encoded[0], dtype=np.float32)
        return encoded


def main():
    chosen = load(CHECKPOINTS / "continuation-rerank-result.json")
    variant, mode = chosen["identity"]["variant"], chosen["selected_representation"]
    fixture = load(HERE / "pilot-fixture.json")
    cases = fixture["cases"][:19]
    engine = connect()
    try:
        cohort, *_, enriched, _ = archive(engine, include_stored_vectors=False)
        if cohort["sha256"] != fixture["cohort_sha256"]:
            raise ValueError("The pilot cohort changed")
        spans, representations = zip(*enriched, strict=True)
        positions = {span.key: i for i, span in enumerate(spans)}
        encoder, _ = load_encoder(variant)
        captured = QueryCapture(encoder)
        vectors = np.load(CHECKPOINTS / f"{variant}-matrix.npy", mmap_mode="r")
        search = DirectSearch(spans, representations, vectors, captured)

        def baseline(request):
            return search.query(engine, request)

        def reranked(request):
            package, trace, pool = search.query(engine, request)
            if not pool or trace.get("exact_rows"):
                return package, trace, pool
            meaning = interpret_documentary_query(request.query)
            original = captured.current.vector
            canonical = original
            if mode != "original" and meaning.canonical != meaning.original:
                canonical = np.asarray(
                    encoder.encode([meaning.canonical], "query")[0], dtype=np.float32
                )
            depth = chosen["selected_depth"]
            subset = pool[:depth]
            values = vectors[[positions[span.key] for span in subset]]
            assigned = PassageReranker(subset, values, original, canonical, meaning).rank(mode)
            ranked = assigned + pool[depth:]
            return (
                EvidencePackage(
                    package.availability,
                    document_order(package.documents, ranked, meaning),
                    select_passages(ranked, meaning),
                ),
                trace,
                ranked,
            )

        evidence = {
            "case_ids": [case["id"] for case in cases],
            "depth": chosen["selected_depth"],
            "runs": {},
        }
        for name, runner in (("baseline", baseline), ("reranked", reranked)):
            signatures = []
            for users in (1, 5):
                with ThreadPoolExecutor(max_workers=users) as workers:
                    rows = list(workers.map(lambda case: evaluate(case, runner), cases))
                signature = [
                    (row["status"], row["document_rank"], row["passage_rank"], row["pool_rank"])
                    for row in rows
                ]
                if users == 1:
                    signatures = signature
                entry = {
                    "metrics": aggregate(rows),
                    "ranks_equal_to_one_user": signature == signatures,
                    "pool_after": engine.pool.checkedout(),
                    "rows": rows,
                }
                evidence["runs"][f"{name}-{users}"] = entry
                print(
                    name,
                    users,
                    entry["metrics"],
                    "pool_after",
                    entry["pool_after"],
                    "parity",
                    entry["ranks_equal_to_one_user"],
                    flush=True,
                )
        evidence["peak_rss_bytes"] = peak_rss_bytes()
        save(CHECKPOINTS / "continuation-load-result.json", evidence)
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
