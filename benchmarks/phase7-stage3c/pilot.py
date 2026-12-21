"""Run one controlled Stage 3C ablation without publishing a retrieval route."""

import argparse
import json
import sys
from collections import Counter, defaultdict
from hashlib import sha256
from math import log1p
from pathlib import Path
from time import monotonic, process_time
from unittest.mock import patch

import numpy as np
from app.chat.phase7_evaluate import fold
from app.ingestion.__main__ import save
from app.knowledge import document_evidence_stage3b as baseline
from app.knowledge.__main__ import connect
from app.knowledge.disclosure import restricted_passage
from app.knowledge.document_evidence import CandidatePassage, EvidencePackage
from app.knowledge.documentary_query import interpret_documentary_query
from app.knowledge.execution import execute_read
from app.knowledge.regulatory_evidence import regulatory_scope, verified_fee_rows
from app.knowledge.retrieval import (
    DOCUMENT_AUTHORITIES,
    SearchFilters,
    SearchRequest,
    query_conditions,
    requires_confirmation,
)
from app.knowledge.retrieval_catalogue import RankedVersion, words
from cohort import archive
from models import ROOT, load_encoder, matrix, peak_rss_bytes
from sqlalchemy import text

HERE = Path(__file__).resolve().parent
CHECKPOINTS = HERE / "checkpoints"
THRESHOLDS = {"document_30": 40, "document_5": 38, "passage_24": 40, "passage_5": 36}
STAGE3B = ROOT / "benchmarks/phase7-stage3b"
sys.path[:0] = [str(STAGE3B), str(ROOT / "benchmarks/phase7-stage3")]
from audit import integrity  # noqa: E402
from evaluate import summary  # noqa: E402


def request_for(case):
    filters = case.get("filters", case["expect"].get("filters", {}))
    return SearchRequest(query=case["query"], filters=SearchFilters(**filters))


def supports(passage, case):
    return any(
        passage.source.version == source["version_id"]
        and (not source.get("evidence_id") or passage.row.id == source["evidence_id"])
        and fold(source["passage"]) in fold(passage.quote)
        for source in case["expect"]["evidence"]
    )


def freeze(cohort, enriched, fees):
    """Choose balanced eligible cases from exposed Stage 3B, without a retrieval run."""
    raw = (STAGE3B / "confirmation.json").read_bytes()
    cases = json.loads(raw)["cases"]
    spans = defaultdict(list)
    for passage in [*(p for p, _ in enriched), *(c.evidence for c in fees.results)]:
        spans[passage.source.version].append(passage)
    covered, excluded = defaultdict(list), []
    for case in cases:
        versions = {e["version_id"] for e in case["expect"]["evidence"]}
        if not any(supports(p, case) for version in versions for p in spans[version]):
            excluded.append(case["id"])
            continue
        covered[case["form"]].append(case)
    selected, families, authorities = [], Counter(), Counter()
    forms = sorted({c["form"] for c in cases})
    for _ in range(6):
        for form in forms:
            if not covered[form]:
                raise ValueError(f"Fewer than six covered cases for {form}: {excluded}")
            case = min(
                covered[form],
                key=lambda c: (
                    families[c["family"]],
                    authorities[c["authority"]],
                    sha256(c["id"].encode()).hexdigest(),
                ),
            )
            covered[form].remove(case)
            selected.append(case)
            families[case["family"]] += 1
            authorities[case["authority"]] += 1
    if len(authorities) != 5:
        raise ValueError("All five official authorities must be represented")
    return {
        "status": "exposed_development",
        "parent_fixture_sha256": sha256(raw).hexdigest(),
        "cohort_sha256": cohort["sha256"],
        "thresholds": THRESHOLDS,
        "excluded_out_of_cohort": excluded,
        "family_count": len(families),
        "by_authority": dict(authorities),
        "cases": selected,
    }


class LexicalIndex:
    def __init__(self, representations):
        self.postings = defaultdict(list)
        self.lengths = []
        for i, value in enumerate(representations):
            tokens = words(value)
            self.lengths.append(len(tokens))
            for term, count in Counter(tokens).items():
                self.postings[term].append((i, count))
        average = np.mean(self.lengths) or 1
        self.penalty = 1.2 * (0.45 + 0.55 * np.asarray(self.lengths) / average)
        self.postings = {
            term: (
                np.array(entries, dtype=np.int32).T,
                log1p((len(self.lengths) - len(entries) + 0.5) / (len(entries) + 0.5)),
            )
            for term, entries in self.postings.items()
        }

    def score(self, terms):
        scores = np.zeros(len(self.lengths))
        scale = 0.0
        for term in sorted(terms):
            if term in self.postings:
                (rows, frequency), idf = self.postings[term]
                scores[rows] += idf * 2.2 * frequency / (frequency + self.penalty[rows])
                scale += idf
        return scores / (scale or 1)


class DirectSearch:
    def __init__(self, passages, representations, vectors, encoder, *, diverse=False):
        self.passages = passages
        self.encoder = encoder
        self.vectors = vectors
        self.lexical = LexicalIndex(representations)
        self.diverse = diverse

    def query(self, engine, request):
        if requires_confirmation(request.query):
            return EvidencePackage("confirmation_required"), {}, []
        if request.mode == "structured" or request.filters.fact_kind:
            return EvidencePackage("structured_lookup_required"), {}, []
        meaning = interpret_documentary_query(request.query)
        scope = regulatory_scope(request, meaning)
        if scope is not None:
            result = execute_read(
                engine,
                "stage3c_fee_rows",
                lambda c: verified_fee_rows(c, scope, request),
                EvidencePackage("service_unavailable"),
            )
            return result, {"exact_rows": True}, [item.evidence for item in result.results]
        f = request.filters
        if f.model_dump(exclude_defaults=True).keys() - {
            "source",
            "topic",
            "academic_year",
            "examination_year",
        }:
            raise ValueError("Pilot has no adapter for this explicit filter")
        sources = (f.source,) if f.source else DOCUMENT_AUTHORITIES.get(f.topic, ())
        ranked_lexical = self.lexical.score(meaning.terms)
        start = monotonic()
        dense = np.asarray(self.encoder.encode([meaning.original], "query")[0], dtype=np.float32)
        encoder_ms = (monotonic() - start) * 1000
        similarity = np.einsum("ij,j->i", self.vectors, dense)
        eligible = [
            i
            for i, p in enumerate(self.passages)
            if (not sources or p.source.source in sources)
            and (not f.academic_year or p.source.academic_year == f.academic_year)
            and (not f.examination_year or p.source.examination_year == f.examination_year)
            and (
                not meaning.years
                or not p.source.academic_year
                or p.source.academic_year in meaning.years
            )
        ]
        if not eligible:
            return EvidencePackage("year_unavailable" if f.academic_year else "no_match"), {}, []
        k = min(100, len(eligible))
        dense_order = sorted(eligible, key=lambda i: (-similarity[i], i))[:k]
        lex_order = sorted(eligible, key=lambda i: (-ranked_lexical[i], i))[:k]
        lane_ranks = {i: (n, 0) for n, i in enumerate(dense_order, 1)}
        for n, i in enumerate(lex_order, 1):
            if ranked_lexical[i] > 0:
                lane_ranks[i] = (lane_ranks.get(i, (0, 0))[0], n)
        weight, constant = 0.65, 22
        scores = {
            i: (weight / (constant + dr) if dr else 0)
            + ((1 - weight) / (constant + lr) if lr else 0)
            for i, (dr, lr) in lane_ranks.items()
        }
        ranked = sorted(scores, key=lambda i: (-scores[i], -similarity[i], i))
        docs, package, parents = {}, [], set()
        if self.diverse:
            # Admit the strongest non-overlapping spans before additional near-duplicate evidence.
            seen, diverse, later = set(), [], []
            for i in ranked:
                passage = self.passages[i]
                key = (passage.source.version, fold(passage.quote)[:130])
                (later if key in seen else diverse).append(i)
                seen.add(key)
            ranked = diverse + later
        for i in ranked:
            p = self.passages[i]
            s = p.source
            if restricted_passage(p.row.content, s.url) or restricted_passage(p.quote, s.url):
                raise ValueError("Restricted source resolved from experimental index")
            docs.setdefault(s.version, RankedVersion(s.version, s.url, scores[i], 0, 1))
            parent_key = (s.version, p.row.id)
            if self.diverse:
                parent_key = (*parent_key, p.start, p.end)
            if len(package) >= 24 or parent_key in parents:
                continue
            parents.add(parent_key)
            status = "conflicting" if p.row.verification == "CONFLICTING" else "candidate"
            scope = (
                "scope_unresolved"
                if (meaning.years and not s.academic_year) or meaning.explicit.get("programme")
                else "eligible"
            )
            package.append(CandidatePassage(p, scores[i], scope, status))
        return (
            EvidencePackage("available", list(docs.values())[:30], package),
            {
                "encoder_ms": round(encoder_ms, 2),
                "pool": len(ranked),
            },
            [self.passages[i] for i in ranked],
        )


def evaluate(case, fetch):
    request = request_for(case)
    tick, cpu = monotonic(), process_time()
    package, trace, pool = fetch(request)
    latency = round((monotonic() - tick) * 1000, 2)
    client_cpu = round((process_time() - cpu) * 1000, 2)
    expected = {e["version_id"] for e in case["expect"]["evidence"]}
    return {
        "id": case["id"],
        "authority": case["authority"],
        "form": case["form"],
        "document_rank": next(
            (i for i, doc in enumerate(package.documents, 1) if doc.id in expected), 0
        ),
        "passage_rank": next(
            (i for i, p in enumerate(package.results, 1) if supports(p.evidence, case)), 0
        ),
        "pool_rank": next((i for i, p in enumerate(pool, 1) if supports(p, case)), 0),
        "expected_status": "available",
        "status": package.availability,
        "privacy_failure": any(
            restricted_passage(p.evidence.quote, p.evidence.source.url) for p in package.results
        ),
        "source_conflict": any(
            request.filters.source and p.evidence.source.source != request.filters.source
            for p in package.results
        ),
        "latency_ms": latency,
        "client_cpu_ms": client_cpu,
        "trace": trace,
    }


def run(variant, engine):
    if variant == "integrity":
        with engine.connect() as conn:
            runtime = dict(
                conn.execute(
                    text("""SELECT current_setting('server_version') AS postgresql,
                (SELECT extversion FROM pg_extension WHERE extname='vector') AS pgvector,
                (SELECT version_num FROM alembic_version) AS alembic,
                pg_postmaster_start_time()::text AS started, current_setting('statement_timeout') AS statement_timeout""")
                )
                .mappings()
                .one()
            )
        snapshot = integrity(engine)
        prior = json.loads((STAGE3B / "results.json").read_bytes())["stages"]["closing-integrity"]
        evidence = {
            "snapshot": snapshot,
            "matches_stage3b": all(snapshot[key] == prior[key] for key in snapshot),
            "runtime": runtime,
        }
        opening = CHECKPOINTS / "opening-integrity.json"
        if opening.exists():
            evidence["matches_opening"] = snapshot == json.loads(opening.read_bytes())["snapshot"]
        save(opening if not opening.exists() else CHECKPOINTS / "closing-integrity.json", evidence)
        print(json.dumps(evidence), flush=True)
        return

    cohort, ids, catalogue, originals, stored, enriched, fees = archive(engine)
    print(json.dumps(cohort), flush=True)
    if variant == "prepare":
        fixture = freeze(cohort, enriched, fees)
        save(HERE / "pilot-fixture.json", fixture)
        save(HERE / "cohort-manifest.json", cohort)
        print(json.dumps({k: v for k, v in fixture.items() if k != "cases"}), flush=True)
        return

    raw = (HERE / "pilot-fixture.json").read_bytes()
    fixture = json.loads(raw)
    if fixture["cohort_sha256"] != cohort["sha256"]:
        raise ValueError("Archive has changed since the pilot was frozen")
    output = CHECKPOINTS / f"{variant}-result.json"
    identity = {
        "variant": variant,
        "fixture_sha256": sha256(raw).hexdigest(),
        "cohort_sha256": cohort["sha256"],
        "code_sha256": sha256(
            b"".join(
                p.read_bytes() for p in (HERE / n for n in ("cohort.py", "models.py", "pilot.py"))
            )
        ).hexdigest(),
    }
    state = {"identity": identity, "rows": []}
    if output.exists():
        state = json.loads(output.read_bytes())
        if state["identity"] != identity:
            raise ValueError("Incompatible case checkpoint")

    if variant == "A":

        def scoped(filters):
            where, params = query_conditions(filters)
            return f"({where}) AND e.id=ANY(:pilot_evidence)", {**params, "pilot_evidence": ids}

        def fetch(request):
            with patch.object(baseline, "query_conditions", scoped):
                result = baseline.retrieve_stage3b(
                    engine, request, profile="catalogue_fallback", catalogue=catalogue
                )
            return result, {}, []
    else:
        model_variant = "D" if variant == "D2" else "C" if variant == "C2" else variant
        encoder, model = load_encoder(model_variant)
        if variant == "B":
            passages, search_text, vectors = originals, [p.quote for p in originals], stored
        else:
            vectors, state["matrix"] = matrix(
                model_variant, encoder, model, enriched, cohort, CHECKPOINTS
            )
            passages, search_text = zip(*enriched, strict=True)
        state["model"] = model
        search = DirectSearch(
            passages, search_text, vectors, encoder, diverse=variant in {"C2", "D2"}
        )

        def fetch(request):
            return search.query(engine, request)

    completed = {result["id"] for result in state["rows"]}
    for case in fixture["cases"]:
        if case["id"] not in completed:
            state["rows"].append(evaluate(case, fetch))
            save(output, state)
    state["summary"] = summary(state["rows"])
    state["by_form"] = {
        key: summary([row for row in state["rows"] if row["form"] == key])
        for key in sorted({r["form"] for r in state["rows"]})
    }
    state["by_authority"] = {
        key: summary([row for row in state["rows"] if row["authority"] == key])
        for key in sorted({r["authority"] for r in state["rows"]})
    }
    state["peak_rss_bytes"] = peak_rss_bytes()
    save(output, state)
    print(json.dumps(state["summary"]), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("variant", choices=("integrity", "prepare", "A", "B", "C", "D", "C2", "D2"))
    args = parser.parse_args()
    CHECKPOINTS.mkdir(exist_ok=True)
    connection_engine = connect()
    try:
        run(args.variant, connection_engine)
    finally:
        connection_engine.dispose()
