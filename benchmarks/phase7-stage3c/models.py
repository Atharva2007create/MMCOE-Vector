"""Local experimental E5 encoders and resumable supplementary matrix construction."""

import ctypes
import json
import os
from hashlib import file_digest
from pathlib import Path
from time import monotonic, process_time

import numpy as np
from app.ingestion.__main__ import save
from app.knowledge.embeddings import DIMENSIONS, MODEL_CACHE, MODEL_FILES, MODEL_ID, LocalEncoder

ROOT = Path(__file__).resolve().parents[2]
BASE_CACHE = ROOT / "data/processed/phase7-stage3c-e5-base"
BASE_REVISION = "d128750597153bb5987e10b1c3493a34e5a4502a"
BASE_FILES = {
    "model_qint8_avx512_vnni.onnx": "2523551878658b305550d8759443822dbfda9ed9c8012ef2c354ba2c5b9de503",
    "tokenizer.json": "62c24cdc13d4c9952d63718d6c9fa4c287974249e16b7ade6d5a85e7bbb75626",
}
BASE_ID = f"intfloat/multilingual-e5-base@{BASE_REVISION}:onnx-int8:mean-l2:v1"
THREADS = 2


class BaseEncoder:
    def __init__(self):
        import onnxruntime as ort
        from tokenizers import Tokenizer

        for filename, digest in BASE_FILES.items():
            with (BASE_CACHE / filename).open("rb") as stream:
                if file_digest(stream, "sha256").hexdigest() != digest:
                    raise ValueError(f"Model file digest mismatch: {filename}")
        self.tokenizer = Tokenizer.from_file(str(BASE_CACHE / "tokenizer.json"))
        self.tokenizer.enable_truncation(max_length=512)
        self.tokenizer.enable_padding(pad_id=self.tokenizer.token_to_id("<pad>"), pad_token="<pad>")
        options = ort.SessionOptions()
        options.intra_op_num_threads = THREADS
        options.inter_op_num_threads = 1
        self.session = ort.InferenceSession(
            str(BASE_CACHE / "model_qint8_avx512_vnni.onnx"),
            sess_options=options,
            providers=["CPUExecutionProvider"],
        )

    def encode(self, values, prefix="passage"):
        encoded = self.tokenizer.encode_batch([f"{prefix}: {value}" for value in values])
        ids = np.asarray([item.ids for item in encoded], dtype=np.int64)
        mask = np.asarray([item.attention_mask for item in encoded], dtype=np.int64)
        inputs = {"input_ids": ids, "attention_mask": mask, "token_type_ids": np.zeros_like(ids)}
        hidden = self.session.run(
            ["last_hidden_state"], {i.name: inputs[i.name] for i in self.session.get_inputs()}
        )[0]
        pooled = (hidden * mask[..., None]).sum(axis=1) / mask.sum(axis=1, keepdims=True)
        norms = np.linalg.norm(pooled, axis=1, keepdims=True)
        if (
            pooled.shape != (len(values), 768)
            or not np.isfinite(pooled).all()
            or (norms == 0).any()
        ):
            raise ValueError("Invalid E5-base embedding")
        return (pooled / norms).astype(np.float32)


def peak_rss_bytes():
    if os.name != "nt":
        import resource
        import sys

        unit = 1 if sys.platform == "darwin" else 1024
        return unit * resource.getrusage(resource.RUSAGE_SELF).ru_maxrss

    class Memory(ctypes.Structure):
        _fields_ = [("cb", ctypes.c_ulong), ("faults", ctypes.c_ulong)] + [
            (field, ctypes.c_size_t)
            for field in (
                "peak_working_set",
                "working_set",
                "peak_paged_pool",
                "paged_pool",
                "peak_nonpaged_pool",
                "nonpaged_pool",
                "pagefile",
                "peak_pagefile",
            )
        ]

    info = Memory()
    info.cb = ctypes.sizeof(info)
    kernel, psapi = ctypes.windll.kernel32, ctypes.windll.psapi
    kernel.GetCurrentProcess.restype = ctypes.c_void_p
    psapi.GetProcessMemoryInfo.argtypes = (ctypes.c_void_p, ctypes.POINTER(Memory), ctypes.c_ulong)
    if not psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(info), info.cb):
        raise ctypes.WinError()
    return info.peak_working_set


def load_encoder(variant):
    started, cpu, before = monotonic(), process_time(), peak_rss_bytes()
    base = variant == "D"
    encoder = BaseEncoder() if base else LocalEncoder(threads=THREADS)
    return encoder, {
        "id": BASE_ID if base else MODEL_ID,
        "dimensions": 768 if base else DIMENSIONS,
        "files_sha256": BASE_FILES if base else MODEL_FILES,
        "threads": THREADS,
        "initialization_seconds": round(monotonic() - started, 3),
        "initialization_cpu_seconds": round(process_time() - cpu, 3),
        "opening_peak_rss_bytes": before,
        "loaded_peak_rss_bytes": peak_rss_bytes(),
    }


def bounded_input(tokenizer, value):
    # Apply the E5-small token ceiling to both pilot models for identical representation input.
    tokens = tokenizer.encode(f"passage: {value}").offsets
    if len(tokens) <= 510:
        return value
    return value[: tokens[507][1] - len("passage: ")]


def matrix(variant, encoder, model, enriched, cohort, output):
    from tokenizers import Tokenizer

    checkpoint = output / f"{variant}-matrix.json"
    path = output / f"{variant}-matrix.npy"
    identity = {
        "model": model["id"],
        "cohort": cohort["sha256"],
        "shape": [len(enriched), model["dimensions"]],
        "input_tokenizer": MODEL_FILES["tokenizer.json"],
    }
    if checkpoint.exists():
        state = json.loads(checkpoint.read_bytes())
        if state["identity"] != identity:
            raise ValueError("Incompatible matrix checkpoint")
        mode = "r" if state["completed"] == len(enriched) else "r+"
        store = np.lib.format.open_memmap(path, mode=mode)
        if list(store.shape) != identity["shape"] or store.dtype != np.float32:
            raise ValueError("Incompatible matrix file")
    else:
        state = {
            "identity": identity,
            "completed": 0,
            "seconds": 0.0,
            "cpu_seconds": 0.0,
            "truncated": 0,
        }
        store = np.lib.format.open_memmap(
            path, mode="w+", dtype=np.float32, shape=tuple(identity["shape"])
        )
    tokenizer = Tokenizer.from_file(str(MODEL_CACHE / "tokenizer.json"))
    tokenizer.no_padding()
    tokenizer.no_truncation()
    started, cpu = monotonic(), process_time()
    earlier, earlier_cpu = state["seconds"], state["cpu_seconds"]
    for offset in range(state["completed"], len(enriched), 8):
        values = [value for _, value in enriched[offset : offset + 8]]
        bounded = [bounded_input(tokenizer, value) for value in values]
        stop = offset + len(values)
        store[offset:stop] = encoder.encode(bounded)
        state["truncated"] += sum(a != b for a, b in zip(values, bounded, strict=True))
        if stop % 96 == 0 or stop == len(enriched):
            store.flush()
            state.update(
                completed=stop,
                seconds=round(earlier + monotonic() - started, 3),
                cpu_seconds=round(earlier_cpu + process_time() - cpu, 3),
                file_bytes=path.stat().st_size,
                peak_rss_bytes=peak_rss_bytes(),
            )
            save(checkpoint, state)
            if stop % 480 == 0 or stop == len(enriched):
                print(variant, stop, "/", len(enriched), "vectors", flush=True)
    return store, state
