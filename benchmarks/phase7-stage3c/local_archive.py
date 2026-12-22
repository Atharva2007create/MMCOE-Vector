"""Verified, ignored archive lookup for local, offline retrieval only."""

import json

import numpy as np
from app.knowledge.documentary import Passage
from app.knowledge.retrieval import EvidenceResult
from full_confirmation import allowed
from pilot import CHECKPOINTS, HERE, connect, integrity
from scorecard import load
from selector_inputs import digest
from supplement import corpus, resolve

DEST = CHECKPOINTS / "integrated"
RECORDS = DEST / "entries.json"
MATRIX = DEST / "resolved.npy"


def prepare():
    DEST.mkdir(exist_ok=True)
    e = connect()
    try:
        if integrity(e) != load(HERE / "selector-results.json")["snapshot"]:
            raise ValueError("Source snapshot differs")
        entries, saved, meta = corpus(e)
    finally:
        e.dispose()
    vectors = resolve(entries, saved, meta)
    mask = [i for i, (s, x) in enumerate(entries) if allowed(s, x)]
    identity = digest(
        json.dumps([[entries[i][0].key, digest(entries[i][1].encode())] for i in mask]).encode()
    )
    if identity != load(HERE / "full-results.json")["identity"]["active_hash"]:
        raise ValueError("Original index mismatch")
    parents = {}
    data = []
    for s, x in entries:
        key = digest(s.row.model_dump_json().encode())
        parents.setdefault(key, s.row.model_dump(mode="json"))
        data.append([key, s.start, s.end, x])
    RECORDS.write_bytes(json.dumps([parents, data, mask], ensure_ascii=False).encode())
    np.save(MATRIX, vectors)


def snapshot():
    raw = RECORDS.read_bytes()
    if (
        digest(raw) != "fcb2942fa744658440ec9987e365dbe1a1df0f1def280f497f873a337c35800f"
        or digest(MATRIX.read_bytes())
        != "be23aceef1b91a534e44603a9ba593f2d4e75f39af7be0de4e95eb5ebb884cce"
    ):
        raise ValueError("Unverified local checkpoint")
    parents, data, mask = json.loads(raw)
    lookup = {key: EvidenceResult.model_validate(v) for key, v in parents.items()}
    return (
        [(Passage(lookup[k], a, b), x) for k, a, b, x in data],
        np.load(MATRIX, mmap_mode="r"),
        mask,
    )


if __name__ == "__main__":
    prepare()
