"""CPU-only cross-encoder over bounded public evidence. No question or source keys."""

import json
from hashlib import file_digest
from pathlib import Path

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

DATA = Path(__file__).resolve().parents[2] / "data" / "processed"


class PairModel:
    def __init__(self, name, threads=2, tokens=128):
        root = DATA / ("stage3-" + name)
        manifest = json.loads((root / "manifest.json").read_bytes())
        self.manifest = manifest
        for filename, h in manifest["files"].items():
            with (root / filename).open("rb") as stream:
                if file_digest(stream, "sha256").hexdigest() != h:
                    raise ValueError("Cross-encoder file changed")
        self.tokenizer = Tokenizer.from_file(str(root / "tokenizer.json"))
        self.tokenizer.enable_truncation(max_length=tokens)
        pad = "<pad>" if name == "bge" else "[PAD]"
        self.tokenizer.enable_padding(pad_id=self.tokenizer.token_to_id(pad), pad_token=pad)
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = threads
        opts.inter_op_num_threads = 1
        opts.add_session_config_entry("session.intra_op.allow_spinning", "0")
        graph = next(root.glob("*.onnx"))
        self.model = ort.InferenceSession(
            str(graph), sess_options=opts, providers=["CPUExecutionProvider"]
        )
        self.fields = {i.name for i in self.model.get_inputs()}

    def __call__(self, q, texts):
        if not texts:
            return np.empty(0)
        batch = self.tokenizer.encode_batch([(q, text) for text in texts])
        attrs = {
            "input_ids": "ids",
            "attention_mask": "attention_mask",
            "token_type_ids": "type_ids",
        }
        inputs = {
            k: np.array([getattr(x, attrs[k]) for x in batch], dtype=np.int64) for k in self.fields
        }
        logits = self.model.run(None, inputs)[0].reshape(-1)
        if len(logits) != len(texts) or not np.isfinite(logits).all():
            raise ValueError("Invalid relevance output")
        return logits
