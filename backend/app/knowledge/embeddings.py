"""Run pinned multilingual E5 inference locally with no document or query uploads."""

import math
from hashlib import file_digest
from pathlib import Path

MODEL_REVISION = "614241f622f53c4eeff9890bdc4f31cfecc418b3"
MODEL_ID = f"intfloat/multilingual-e5-small@{MODEL_REVISION}:onnx-int8:mean-l2:v1"
MODEL_FILES = {
    "model_qint8_avx512_vnni.onnx": "dd476dd0c2514e9b9be83aeb3853fac0763e0bdf4a71645407587d77c48a2d88",
    "tokenizer.json": "0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39",
}
MODEL_CACHE = Path(__file__).resolve().parents[3] / "data" / "processed" / "model-cache"
DIMENSIONS = 384
MAX_TOKENS = 512


class LocalEncoder:
    def __init__(self, cache: Path = MODEL_CACHE, threads: int = 2):
        import numpy
        import onnxruntime
        from tokenizers import Tokenizer

        for filename, sha256 in MODEL_FILES.items():
            path = cache / filename
            if not path.is_file() or model_hash(path) != sha256:
                raise ValueError(f"Missing or invalid pinned local model file: {filename}")
        self.numpy = numpy
        self.tokenizer = Tokenizer.from_file(str(cache / "tokenizer.json"))
        self.tokenizer.no_truncation()
        self.tokenizer.no_padding()
        options = onnxruntime.SessionOptions()
        options.intra_op_num_threads = threads
        options.inter_op_num_threads = 1
        self.session = onnxruntime.InferenceSession(
            str(cache / "model_qint8_avx512_vnni.onnx"),
            sess_options=options,
            providers=["CPUExecutionProvider"],
        )

    def token_count(self, value: str, prefix: str = "passage") -> int:
        return len(self.tokenizer.encode(f"{prefix}: {value}").ids)

    def encode(self, values: list[str], prefix: str = "passage") -> list[list[float]]:
        if not values:
            return []
        if prefix not in {"passage", "query"}:
            raise ValueError("unknown E5 prefix")
        encoded = self.tokenizer.encode_batch([f"{prefix}: {value}" for value in values])
        width = max(len(item.ids) for item in encoded)
        if width > MAX_TOKENS:
            raise ValueError("embedding input exceeds the model token limit")
        np = self.numpy
        pad = self.tokenizer.token_to_id("<pad>")
        ids = np.full((len(values), width), pad, dtype=np.int64)
        mask = np.zeros_like(ids)
        for row, item in enumerate(encoded):
            ids[row, : len(item.ids)] = item.ids
            mask[row, : len(item.ids)] = 1
        inputs = {"input_ids": ids, "attention_mask": mask, "token_type_ids": np.zeros_like(ids)}
        hidden = self.session.run(
            ["last_hidden_state"], {i.name: inputs[i.name] for i in self.session.get_inputs()}
        )[0]
        pooled = (hidden * mask[..., None]).sum(axis=1) / mask.sum(axis=1, keepdims=True)
        norms = np.linalg.norm(pooled, axis=1, keepdims=True)
        if (
            pooled.shape != (len(values), DIMENSIONS)
            or not np.isfinite(pooled).all()
            or (norms == 0).any()
        ):
            raise ValueError("invalid embedding from the local model")
        return (pooled / norms).astype(np.float32).tolist()


def model_hash(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def vector_literal(values: list[float]) -> str:
    if len(values) != DIMENSIONS or not all(math.isfinite(value) for value in values):
        raise ValueError("incompatible vector dimensions or nonfinite entry")
    if not any(values):
        raise ValueError("cosine search requires a nonzero vector")
    return "[" + ",".join(str(float(value)) for value in values) + "]"
