"""Measure version-scoped passage recovery using the existing experimental index."""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from time import perf_counter

import numpy as np
from app.chat.claim_evidence import Sufficiency, select_claim, terms
from app.chat.document_support import institutional_requirement
from app.chat.language import canonical_query
from app.chat.phase7_evaluate import fold
from app.ingestion.__main__ import save
from app.knowledge.__main__ import connect
from app.knowledge.disclosure import restricted_passage
from app.knowledge.documentary import split_passages
from app.knowledge.embeddings import MODEL_ID, LocalEncoder
from app.knowledge.retrieval import CITATION_SELECT, EVIDENCE_JOIN, Citation, EvidenceResult
from retrieval_experiment import MiniLM, build, embeddings, evaluate, parse_vector, sample
from sqlalchemy import text


def load_parents(engine, versions):
    groups = defaultdict(list)
    with engine.connect() as db, db.begin():
        db.execute(text("SET TRANSACTION READ ONLY"))
        rows = db.execute(
            text(f"""SELECT {CITATION_SELECT}, c.id, c.body, b.embedding::text AS vector
                FROM kb_version allowed JOIN kb_evidence e ON e.version_id=allowed.id
                JOIN kb_chunk c ON c.id=e.chunk_id {EVIDENCE_JOIN}
                JOIN kb_embedding b ON b.chunk_id=c.id AND b.model_id=:model
                WHERE allowed.id=ANY(:versions) AND v.active AND e.active AND c.active
                AND v.review_status <> 'WITHHELD'
                ORDER BY v.id, e.page NULLS LAST, e.table_no, e.row_no, e.id"""),
            {"versions": sorted(versions), "model": MODEL_ID},
        ).mappings()
        for raw in rows:
            if restricted_passage(raw["body"], raw["url"]):
                continue
            row = EvidenceResult(
                id=raw["id"],
                type="chunk",
                verification=raw["review_status"],
                citations=[Citation.model_validate(raw)],
                content=raw["body"],
            )
            groups[raw["version"]].append((row, parse_vector(raw["vector"])))
    return groups


def local_rank(group, words, query_vecs):
    if not group:
        return []
    dense = (query_vecs @ np.stack([vector for _, vector in group]).T).max(axis=0)
    ranked = []
    for (parent, _), sim in zip(group, dense, strict=True):
        for child in split_passages(parent):
            # Metadata already contributed to selecting this version. Rank
            # within it using only the original text and its parent similarity.
            weight = len(words & terms(child.quote))
            ranked.append((-weight, -float(sim), child.start, child.key, child))
    return [record[-1] for record in sorted(ranked, key=lambda record: record[:-1])]


def evaluate_passage(case, ranked, by_version, wanted, vecs):
    by_rank = {version: local_rank(by_version[version], wanted, vecs) for version in ranked}
    results = [child for group in by_rank.values() for child in group[:8]]
    oracle = by_rank.get(case["version"])
    if oracle is None:
        oracle = local_rank(by_version[case["version"]], wanted, vecs)
    literal = fold(case["claim"])

    def match(passage, expanded=False):
        body = passage.context() if expanded else passage.quote
        return (
            passage.source.version == case["version"]
            and literal in fold(body)
            and not restricted_passage(body, passage.source.url)
        )

    requirement = institutional_requirement(canonical_query(case["query"]))
    verified = None
    if requirement and requirement.claim:
        parents = {(child.source.version, child.row.id): child.row for child in results}
        verified = select_claim(
            list(parents.values()), canonical_query(case["query"]), requirement=requirement
        )
    return {
        "id": case["id"],
        "form": case["form"],
        "versions_shortlisted": len(ranked),
        "gold_version_shortlisted": case["version"] in ranked,
        "literal_quote_top40": any(match(child) for child in results),
        "literal_context_top40": any(match(child, expanded=True) for child in results),
        "literal_context_top80": any(
            match(child, expanded=True) for group in by_rank.values() for child in group[:16]
        ),
        "literal_context_top160": any(
            match(child, expanded=True) for group in by_rank.values() for child in group[:32]
        ),
        "oracle_quote_top8": any(match(child) for child in oracle[:8]),
        "oracle_context_top8": any(match(child, expanded=True) for child in oracle[:8]),
        "oracle_quote_any": any(match(child) for child in oracle),
        "oracle_context_any": any(match(child, expanded=True) for child in oracle),
        "literal_gold_parent_available": any(
            literal in fold(row.content) for row, _ in by_version[case["version"]]
        ),
        "defined_predicate": bool(requirement and requirement.claim),
        "direct_on_expected_version": bool(
            verified
            and verified.sufficiency == Sufficiency.DIRECT
            and verified.passage.source.version == case["version"]
        ),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reports", required=True, type=Path)
    parser.add_argument("--index", required=True, type=Path)
    parser.add_argument("--alternate", required=True, type=Path)
    args = parser.parse_args()
    prior = json.loads((args.reports / "phase7i-retrieval-experiment.json").read_bytes())
    additions = json.loads((args.reports / "phase7i-additions.json").read_bytes())
    cases, records, identity = sample(excluded_chunks=additions["chunks_added"])
    if identity != prior["snapshot_id"]:
        raise ValueError("Existing comparison corpus fingerprint differs")

    started = perf_counter()
    model = MiniLM(args.alternate)
    representation = build(records, "enriched")
    index = embeddings(representation, model, "enriched", "minilm", args.index)
    cases = [case for case in cases if case["claim"]]
    pools = {}
    first = evaluate(representation, index, model, cases, document_pools=pools)
    del model

    engine = connect()
    try:
        selected = {v for pool in pools.values() for v in pool} | {c["version"] for c in cases}
        by_version = load_parents(engine, selected)
    finally:
        engine.dispose()
    encoder = LocalEncoder()
    inputs = [value for c in cases for value in (c["query"], canonical_query(c["query"]))]
    vectors = np.asarray(
        [v for i in range(0, len(inputs), 6) for v in encoder.encode(inputs[i : i + 6], "query")]
    )
    rows = []
    for i, (case, control) in enumerate(zip(cases, first, strict=True)):
        words = terms(inputs[i * 2]) | terms(inputs[i * 2 + 1])
        row = evaluate_passage(
            case, pools[case["id"]], by_version, words, vectors[i * 2 : i * 2 + 2]
        )
        row["same_snapshot_original_literal_top50"] = (
            0 < control["ranks"]["fusion"]["passage"] <= 50
        )
        rows.append(row)
    counts = Counter(k for r in rows for k, v in r.items() if v is True)
    save(
        args.reports / "phase7i-passage-recheck.json",
        {
            "snapshot_id": identity,
            "version_pool": 5,
            "passages_per_version": 8,
            "total": len(rows),
            "counts": dict(counts),
            "runtime_ms": round((perf_counter() - started) * 1000, 2),
            "rows": rows,
        },
    )
    print(len(rows), dict(counts), flush=True)


if __name__ == "__main__":
    main()
