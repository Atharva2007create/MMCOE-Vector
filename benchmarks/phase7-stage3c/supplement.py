"""Read-only index for full-corpus qualification. Local matrix files are never published."""

import json
import re
from collections import Counter, defaultdict
from hashlib import sha256
from time import monotonic, process_time

import numpy as np
from app.chat.phase7_evaluate import fold
from app.knowledge.embeddings import MODEL_CACHE, MODEL_FILES, MODEL_ID, LocalEncoder
from app.knowledge.retrieval import Citation, EvidenceResult
from cohort import (
    BOILERPLATE,
    CAPS,
    QUERY,
    choose_rows,
    context,
    passage_units,
    safe_parent,
    schemes,
)
from models import bounded_input, peak_rss_bytes
from pilot import CHECKPOINTS, HERE, connect
from scope_selection import safe
from scorecard import load
from selector_inputs import check_state, digest
from sqlalchemy import text
from tokenizers import Tokenizer

STORE = CHECKPOINTS / "supplement"
MATRIX = STORE / "vectors.npy"
MANIFEST = STORE / "manifest.json"
PERSONAL = re.compile(
    r"(?:name of (?:the )?(?:applicant|beneficiary|trainee|participant)|student(?:s|['’]s)?\s*(?:/ faculty )?name|"
    r"student(?:s|['’]s)? (?:coordinator|representative|convener|member list)|"
    r"list of (?:selected |shortlisted |placed |admitted )?(?:students|candidates|beneficiaries)|"
    r"\b(?:prn|roll no|seat no|candidate id|enrollment no|date of birth\s*:)|"
    r"\b(?:student|candidate|application)\s*(?:id|no\.?)\s*[:\-]\s*\w{4,})",
    re.I,
)


def authorised():
    state, _ = check_state()
    result = load(HERE / "scope-pilot.json")
    if (
        not all(result["counts_met"].values())
        or result["checkpoint"] != state["identity"]
        or digest((HERE / "scope_selection.py").read_bytes()) != result["code_sha256"]
    ):
        raise ValueError("Pilot gates or selector revision changed")
    return state["identity"]


def permit(s):
    return safe(s) and not PERSONAL.search(
        " ".join(filter(None, (s.source.title, s.source.section, s.row.content)))
    )


def corpus(engine):
    identity = authorised()
    with engine.connect() as c, c.begin():
        c.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"))
        c.execute(text("SET LOCAL statement_timeout='2s'"))
        sources = c.scalars(
            text("SELECT DISTINCT source_id FROM kb_resource ORDER BY source_id")
        ).all()
        rows = [
            r for s in sources if s in CAPS for r in c.execute(QUERY, {"sources": [s]}).mappings()
        ]
    pilot, _ = choose_rows(rows)
    labels = schemes(rows)
    repeated = defaultdict(set)
    unique = {}
    for row in rows:
        if safe_parent(row):
            repeated[row["source"], fold(row["body"])].add(row["version"])
            unique.setdefault((row["version"], row["content_hash"]), row)
    pilot_ids = {r["evidence_id"] for r in pilot}
    extra = [
        r
        for r in unique.values()
        if r["evidence_id"] not in pilot_ids
        and not (
            len(repeated[r["source"], fold(r["body"])]) >= 5
            and BOILERPLATE.search(r["body"] + " " + (r["section"] or ""))
        )
    ]
    approved = []
    saved = {}
    fingerprint, scope = sha256(), sha256()
    removed = 0
    pos = 0
    for row in pilot + extra:
        original = row["evidence_id"] in pilot_ids
        ev = EvidenceResult(
            id=row["id"],
            content=row["body"],
            type="chunk",
            verification=row["review_status"],
            academic_year=row["academic_year"],
            citations=[Citation.model_validate(row)],
            record={"document_id": row["document_id"]},
        )
        for s in passage_units(ev):
            value = context(row, labels.get(row["version"]), s)
            signature = f"{row['evidence_id']}:{s.key}:{value}\n".encode()
            if original:
                fingerprint.update(signature)
                saved.setdefault(value, pos)
                pos += 1
            if not permit(s) or PERSONAL.search(value):
                removed += 1
                continue
            scope.update(signature)
            scope.update(
                json.dumps([s.source.url, s.source.resolved_url, ev.verification]).encode()
            )
            approved.append((s, value))
    if fingerprint.hexdigest() != identity["cohort_sha256"] or pos != 7610:
        raise ValueError("Pilot changed")
    meta = {
        "archive_rows": len(rows),
        "eligible": len(approved),
        "versions": len({s.source.version for s, _ in approved}),
        "by_source": dict(Counter(s.source.source for s, _ in approved)),
        "excluded_before_expansion": len(rows) - len(pilot) - len(extra),
        "additional_excluded_windows": removed,
        "source_hash": scope.hexdigest(),
        "model": MODEL_ID,
        "files": MODEL_FILES,
        "pilot_matrix": identity["matrix_sha256"],
        "guard": digest((HERE / "scope_selection.py").read_bytes()),
    }
    return approved, saved, meta


def valid(matrix):
    return np.isfinite(matrix).all() and np.allclose(np.linalg.norm(matrix, axis=1), 1, atol=1e-4)


def arrange(entries, saved, meta):
    tokenizer = Tokenizer.from_file(str(MODEL_CACHE / "tokenizer.json"))
    tokenizer.no_padding()
    tokenizer.no_truncation()
    novel = {value: bounded_input(tokenizer, value) for _, value in entries if value not in saved}
    texts = sorted(set(novel.values()), key=lambda x: (len(tokenizer.encode(x).ids), x))
    indices = {v: i for i, v in enumerate(texts)}
    meta.update(
        new=len(texts),
        reuse=sum(value in saved for _, value in entries),
        truncated=sum(k != v for k, v in novel.items()),
        inputs=digest(json.dumps(texts, ensure_ascii=False).encode()),
    )
    locations = [~saved[v] if v in saved else indices[novel[v]] for _, v in entries]
    return texts, locations


def build(entries, saved, meta):
    texts, _ = arrange(entries, saved, meta)
    STORE.mkdir(exist_ok=True)
    shape = (len(texts), 384)
    if MANIFEST.exists():
        run = load(MANIFEST)
        if run["identity"] != meta:
            raise ValueError("Stale supplemental index")
        matrix = np.load(MATRIX, mmap_mode="r+")
        if matrix.shape != shape or matrix.dtype != np.float32 or not valid(matrix[: run["done"]]):
            raise ValueError("Corrupt supplemental index")
    else:
        if MATRIX.exists():
            raise ValueError("Investigate untracked partial matrix")
        matrix = np.lib.format.open_memmap(MATRIX, mode="w+", shape=shape, dtype=np.float32)
        run = {"identity": meta, "done": 0, "seconds": 0, "cpu": 0}
    print(meta, run["done"], flush=True)
    if run["done"] == len(texts):
        if digest(MATRIX.read_bytes()) != run["matrix_hash"]:
            raise ValueError("Matrix mismatch")
        return
    encoder = LocalEncoder(threads=4)
    start, cpu = monotonic(), process_time()
    elapsed, used = run["seconds"], run["cpu"]
    for i in range(run["done"], len(texts), 12):
        batch = texts[i : i + 12]
        matrix[i : i + len(batch)] = encoder.encode(batch)
        stop = i + len(batch)
        if stop % 96 == 0 or stop == len(texts):
            matrix.flush()
            run.update(
                done=stop,
                seconds=round(elapsed + monotonic() - start, 3),
                cpu=round(used + process_time() - cpu, 3),
                peak_bytes=peak_rss_bytes(),
            )
            if stop == len(texts):
                if not valid(matrix):
                    raise ValueError("Invalid final vectors")
                run["matrix_hash"] = digest(MATRIX.read_bytes())
            tmp = MANIFEST.with_suffix(".tmp")
            tmp.write_text(json.dumps(run, indent=2), encoding="utf-8")
            tmp.replace(MANIFEST)
            if stop % 480 == 0 or stop == len(texts):
                print(stop, len(texts), run["seconds"], flush=True)


def resolve(entries, saved, meta):
    texts, locations = arrange(entries, saved, meta)
    run = load(MANIFEST)
    if (
        run["identity"] != meta
        or run["done"] != len(texts)
        or run["matrix_hash"] != digest(MATRIX.read_bytes())
    ):
        raise ValueError("Stale, incomplete or corrupt supplemental index")
    old = np.load(CHECKPOINTS / "C-matrix.npy", mmap_mode="r")
    extra = np.load(MATRIX, mmap_mode="r")
    vectors = np.stack([old[~k] if k < 0 else extra[k] for k in locations])
    if not valid(vectors):
        raise ValueError("Invalid resolved archive")
    return vectors


if __name__ == "__main__":
    engine = connect()
    try:
        bundle = corpus(engine)
    finally:
        engine.dispose()
    build(*bundle)
