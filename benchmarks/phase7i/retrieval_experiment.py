"""Compare dense representations over the same bounded, versioned documentary sample."""

import argparse
import json
import re
from collections import Counter, defaultdict
from hashlib import file_digest, sha256
from pathlib import Path
from statistics import median
from time import perf_counter

import numpy as np
from app.chat.language import canonical_query
from app.chat.phase7_evaluate import fold
from app.ingestion.__main__ import save
from app.knowledge.__main__ import connect
from app.knowledge.disclosure import restricted_passage
from app.knowledge.documentary import split_passages
from app.knowledge.embeddings import MODEL_ID, LocalEncoder
from app.knowledge.retrieval import (
    CITATION_SELECT,
    EVIDENCE_JOIN,
    Citation,
    EvidenceResult,
)
from sqlalchemy import text

ALT = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2@e8f8c211226b894fcb81acc59f3b34ba3efd5f42"
HASHES = {
    "model.onnx": "98a01d88b7de996cdea58c32ca71208c09968d143798814b2ea09d3439dc334f",
    "tokenizer.json": "2c3387be76557bd40970cec13153b3bbf80407865484b209e655e5e4729076b8",
}
ROOT = Path(__file__).resolve().parents[2]
REPORTS = ROOT / "data/reports"

# Evaluator-owned requests. Each row has one stable, intended official source.
MATCHED = (
    (
        "/facilities/hostel/",
        (
            "Where is the official hostel amenities page?",
            "छात्रावास की सुविधाओं का आधिकारिक पृष्ठ कहाँ है?",
            "वसतिगृहातील सुविधांचे अधिकृत पान कुठे आहे?",
            "Hostel ki suvidhaon ka adhikarik panna kahan hai?",
            "Vasatigruhachya suvidhanche adhikrut paan kuthe aahe?",
            "Where is the hostel amenities page? कृपया लिंक बताइए।",
            "Hostel amenities चे अधिकृत पान कुठे आहे ते सांगा.",
        ),
    ),
    (
        "/international-relations-cell/",
        (
            "Which official page describes the International Relations Cell?",
            "अंतरराष्ट्रीय संबंध प्रकोष्ठ के बारे में आधिकारिक पृष्ठ बताइए।",
            "आंतरराष्ट्रीय संबंध कक्षाचे अधिकृत पान कोणते?",
            "Antarrashtriya sambandh cell ki official website kahan hai?",
            "Aantarashtriya sambandh kakshache adhikrut paan konte?",
            "International Relations Cell का आधिकारिक पृष्ठ बताइए।",
            "International Relations Cell चे अधिकृत पान कोणते ते सांगा.",
        ),
    ),
    (
        "/departments/mechanical/learning-infrastructure/departmental-library/",
        (
            "Find the mechanical engineering departmental library page.",
            "यांत्रिक इंजीनियरिंग विभाग की अपनी लाइब्रेरी का आधिकारिक पृष्ठ दिखाइए।",
            "यांत्रिक अभियांत्रिकी विभागाच्या ग्रंथालयाचे अधिकृत पान सांगा.",
            "Mechanical department ki library ka official page dikhaiye.",
            "Yantrik abhiyantriki vibhagachya granthalayache adhikrut paan dakhva.",
            "Mechanical Engineering की departmental library का लिंक बताइए।",
            "Mechanical Engineering विभागाच्या library चे अधिकृत पान दाखवा.",
        ),
    ),
)
FORMS = ("en", "native-hi", "native-mr", "roman-hi", "roman-mr", "mixed-hi", "mixed-mr")


class MiniLM:
    def __init__(self, directory):
        import onnxruntime as ort
        from tokenizers import Tokenizer

        for filename, expected in HASHES.items():
            with (directory / filename).open("rb") as stream:
                if file_digest(stream, "sha256").hexdigest() != expected:
                    raise ValueError(f"Bad pinned MiniLM file: {filename}")
        self.tokens = Tokenizer.from_file(str(directory / "tokenizer.json"))
        self.tokens.enable_truncation(max_length=128)
        self.tokens.enable_padding(pad_id=self.tokens.token_to_id("<pad>"), pad_token="<pad>")
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        options.inter_op_num_threads = 1
        self.model = ort.InferenceSession(
            str(directory / "model.onnx"), options, providers=["CPUExecutionProvider"]
        )

    def encode(self, values, prefix="passage"):
        encoded = self.tokens.encode_batch(values)
        ids = np.asarray([item.ids for item in encoded], dtype=np.int64)
        mask = np.asarray([item.attention_mask for item in encoded], dtype=np.int64)
        fields = {
            "input_ids": ids,
            "attention_mask": mask,
            "token_type_ids": np.zeros_like(ids),
        }
        hidden = self.model.run(None, {i.name: fields[i.name] for i in self.model.get_inputs()})[0]
        pooled = (hidden * mask[..., None]).sum(axis=1) / mask.sum(axis=1, keepdims=True)
        return (pooled / np.linalg.norm(pooled, axis=1, keepdims=True)).astype("float32")


def parse_vector(value):
    return np.fromstring(value[1:-1], sep=",", dtype=np.float32)


def build(rows, config):
    result = []
    for raw in rows:
        row = EvidenceResult(
            id=raw["id"],
            type="chunk",
            verification=raw["review_status"],
            citations=[Citation.model_validate(raw)],
            content=raw["body"],
        )
        source = row.citations[0]
        if config == "original":
            result.append((source.version, row.id, row.content, row.content, raw["embedding"]))
        elif config == "section":
            result.append(
                (
                    source.version,
                    row.id,
                    row.content,
                    " ".join(filter(None, (source.section, row.content))),
                    None,
                )
            )
        else:
            # Two early, ordered children per sampled parent keeps all variants
            # within the same source coverage and bounds the local experiment.
            for passage in split_passages(row, words=90)[:2]:
                representation = passage.search_text if config == "enriched" else passage.quote
                result.append((source.version, row.id, passage.quote, representation, None))
    return result


def fit_e5(text, encoder):
    words = text.split()
    while words and encoder.token_count(" ".join(words)) > 510:
        words = words[: max(1, int(len(words) * 0.80))]
    return " ".join(words)


def embeddings(representation, encoder, config, model, directory):
    key = sha256()
    for version, chunk, _, decr, _ in representation:
        key.update(json.dumps([version, chunk, decr], ensure_ascii=False).encode())
    filename = directory / f"{model}-{config}-{key.hexdigest()[:16]}.npy"
    if filename.exists():
        data = np.load(filename, allow_pickle=False)
        if data.shape == (len(representation), 384) and np.isfinite(data).all():
            return data
        raise ValueError(f"Invalid experimental vectors: {filename}")
    if model == "e5" and config == "original":
        data = np.stack([parse_vector(row[-1]) for row in representation])
    else:
        prepared = [row[3] for row in representation]
        if model == "e5":
            prepared = [fit_e5(value, encoder) for value in prepared]
        data = np.concatenate(
            [
                np.asarray(encoder.encode(prepared[i : i + 12]), dtype="float32")
                for i in range(0, len(prepared), 12)
            ]
        )
    temporary = filename.with_suffix(".tmp")
    with temporary.open("wb") as stream:
        np.save(stream, data, allow_pickle=False)
    temporary.replace(filename)
    return data


def lexical_index(representation):
    index = defaultdict(list)
    for i, row in enumerate(representation):
        for term, count in Counter(re.findall(r"[^\W_]{3,}", row[3].casefold())).items():
            index[term].append((i, min(count, 4)))
    return index


def evaluate(representation, vectors, encoder, cases, *, document_pools=None):
    index = lexical_index(representation)
    results = []
    for case in cases:
        start = perf_counter()
        query = case["query"]
        canonical = canonical_query(query)
        dense = (
            np.asarray(encoder.encode([query, canonical], "query"), dtype=np.float32) @ vectors.T
        )
        lexical = defaultdict(float)
        for word in set(re.findall(r"[^\W_]{3,}", canonical.casefold())):
            items = index.get(word, ())
            for i, count in items:
                lexical[i] += count / np.log2(len(items) + 2)
        ranked = [np.argsort(-score, kind="stable")[:70] for score in dense]
        ranked.append(sorted(lexical, key=lambda i: (-lexical[i], i))[:70])
        union = defaultdict(float)
        for lane in ranked:
            for rank, offset in enumerate(lane, 1):
                union[int(offset)] += 1 / (35 + rank)
        fused = sorted(union, key=lambda i: (-union[i], i))
        if document_pools is not None:
            document_pools[case["id"]] = list(dict.fromkeys(representation[i][0] for i in fused))[
                :5
            ]
        ranks = {}
        for name, order in zip(
            ("original", "canonical", "lexical", "fusion"),
            [*ranked, fused],
            strict=True,
        ):
            seen = {}
            passage_rank = 0
            for i, offset in enumerate(order, 1):
                version, _, body, _, _ = representation[offset]
                seen.setdefault(version, len(seen) + 1)
                if (
                    not passage_rank
                    and version == case["version"]
                    and case["claim"]
                    and fold(case["claim"]) in fold(body)
                ):
                    passage_rank = i
            ranks[name] = {
                "document": seen.get(case["version"], 0),
                "passage": passage_rank,
            }
        results.append(
            {
                "id": case["id"],
                "group": case["group"],
                "form": case["form"],
                "claim_eligible": bool(case["claim"]),
                "ranks": ranks,
                "ms": round((perf_counter() - start) * 1000, 2),
            }
        )
    return results


def sample(*, excluded_chunks=()):
    audit = json.loads((REPORTS / "phase7i-grounding-audit.json").read_bytes())
    old = {
        row["id"]: row
        for row in json.loads((REPORTS / "phase7h-component-scenarios.json").read_bytes())
    }
    selected = [
        a
        for a in audit
        if a["cause"] not in {"restricted personal record", "outside supported programme"}
        and a["metadata_present"]
    ]
    cases = [
        {
            "id": a["id"],
            "group": "exposed",
            "form": old[a["id"]]["form"],
            "version": a["expected_version"],
            "query": old[a["id"]]["query"],
            "claim": old[a["id"]]["expect"]["claim"] if a["safe_literal_chunks"] else None,
        }
        for a in selected
    ]
    engine = connect()
    try:
        with engine.connect() as db:
            db.execute(text("SET LOCAL statement_timeout=60000"))
            for suffix, questions in MATCHED:
                v = db.scalar(
                    text("""select v.id from kb_version v join kb_resource r on r.id=v.resource_id
                    where v.active and r.source_id='MMCOE' and r.url=:url"""),
                    {"url": "https://mmcoe.edu.in" + suffix},
                )
                if v:
                    cases.extend(
                        {
                            "id": f"matched-{suffix.strip('/')}-{form}",
                            "group": "matched",
                            "form": form,
                            "version": v,
                            "query": q,
                            "claim": None,
                        }
                        for form, q in zip(FORMS, questions, strict=True)
                    )
            required = sorted({c["version"] for c in cases})
            records = list(
                db.execute(
                    text(f"""
                SELECT * FROM (
                    SELECT {CITATION_SELECT},c.id,c.body,b.embedding::text embedding,
                        row_number() OVER(PARTITION BY v.id ORDER BY md5(c.id),e.id) AS sample
                    FROM kb_evidence e JOIN kb_chunk c ON c.id=e.chunk_id {EVIDENCE_JOIN}
                    JOIN kb_embedding b ON b.chunk_id=c.id AND b.model_id=:model
                    WHERE e.active AND c.active AND v.active AND v.review_status <> 'WITHHELD'
                      AND NOT (c.id=ANY(:excluded))
                ) sub WHERE sample=1 OR (version=ANY(:relevant) AND sample<=10)
                ORDER BY version, sample
            """),
                    {"model": MODEL_ID, "relevant": required, "excluded": list(excluded_chunks)},
                ).mappings()
            )
    finally:
        engine.dispose()
    records = [dict(r) for r in records if not restricted_passage(r["body"], r["url"])]
    identity = sha256(
        json.dumps(
            [(r["version"], r["id"], r["sample"]) for r in records], ensure_ascii=False
        ).encode()
    ).hexdigest()
    return cases, records, identity


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--index", required=True, type=Path)
    parser.add_argument("--alternate", type=Path)
    args = parser.parse_args()
    args.index.mkdir(parents=True, exist_ok=True)
    cases, records, identity = sample()
    output = (
        json.loads(args.output.read_bytes())
        if args.output.exists()
        else {
            "snapshot_id": identity,
            "versions": len({r["version"] for r in records}),
            "parent_chunks": len(records),
            "cases": len(cases),
            "configurations": {},
        }
    )
    if output["snapshot_id"] != identity:
        raise ValueError("Different experimental corpus snapshot")
    configurations = {"e5": ("original", "section", "child", "enriched")}
    if args.alternate:
        configurations["minilm"] = ("original", "enriched")
    for name, configs in configurations.items():
        encoder = LocalEncoder() if name == "e5" else MiniLM(args.alternate)
        for config in configs:
            key = f"{name}-{config}"
            if key in output["configurations"]:
                continue
            start = perf_counter()
            reprs = build(records, config)
            data = embeddings(reprs, encoder, config, name, args.index)
            encoding_ms = round((perf_counter() - start) * 1000, 2)
            rows = evaluate(reprs, data, encoder, cases)
            output["configurations"][key] = {
                "encoder": MODEL_ID if name == "e5" else ALT,
                "passages": len(reprs),
                "index_ms": encoding_ms,
                "median_query_ms": median(x["ms"] for x in rows),
                "rows": rows,
            }
            save(args.output, output)
            print(
                key,
                len(reprs),
                sum(0 < x["ranks"]["fusion"]["document"] <= 5 for x in rows),
                len(rows),
                flush=True,
            )
        del encoder


if __name__ == "__main__":
    main()
