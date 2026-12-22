"""Create only the missing embeddings of reviewed contact-free institutional excerpts."""

import json

import numpy as np
from integrated import prepare
from local_archive import DEST, snapshot
from models import load_encoder
from selector_inputs import digest

FILE = DEST / "clean.npy"
META = DEST / "clean.json"


def index(entries, mask):
    passages = [(i, s, v) for i, s, v in prepare(entries, mask) if s is not entries[i][0]]
    provenance = []
    for i, s, v in passages:
        rec = s.row.record
        orig = entries[i][0]
        left, right = rec["original_start"], rec["original_end"]
        if orig.row.content[left:right] != s.quote or orig.source.version != s.source.version:
            raise ValueError("Untraceable derived excerpt")
        provenance.append(
            dict(
                position=i,
                version=s.source.version,
                parent=orig.row.id,
                start=left,
                end=right,
                representation=digest(v.encode()),
                original=orig.key,
            )
        )
    if META.exists():
        result = json.loads(META.read_bytes())
        if result["entries"] != provenance or result["matrix"] != digest(FILE.read_bytes()):
            raise ValueError("Excerpt manifest mismatch")
    else:
        if FILE.exists() or len(passages) != 4:
            raise ValueError("Review changed excerpt set before encoding")
        encoder, settings = load_encoder("C")
        matrix = np.asarray(encoder.encode([v for _, _, v in passages]), dtype=np.float32)
        if matrix.shape != (len(provenance), 384) or not np.allclose(
            np.linalg.norm(matrix, axis=1), 1, atol=1e-4
        ):
            raise ValueError("Invalid supplemental excerpt vectors")
        np.save(FILE, matrix)
        result = {
            "entries": provenance,
            "model": settings["id"],
            "matrix": digest(FILE.read_bytes()),
        }
        META.write_text(json.dumps(result, indent=2), encoding="utf8")
    return {m["position"]: v for m, v in zip(provenance, np.load(FILE), strict=True)}


if __name__ == "__main__":
    entries, _, mask = snapshot()
    print("Verified clean excerpts", len(index(entries, mask)))
