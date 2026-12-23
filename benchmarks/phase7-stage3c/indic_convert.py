"""Offline conversion of approved IndicTrans2 safetensors. No remote code execution."""

import json
from hashlib import file_digest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2] / "data" / "processed" / "stage3-indic"
CT = ROOT / "ct2"
REV = "d66a2122ad6d28184f3dc3797b652bd80ae3f65f"


def convert():
    import ctranslate2 as ct
    from safetensors import safe_open

    meta = json.loads((ROOT / "manifest.json").read_bytes())
    if meta["revision"] != REV or CT.exists():
        raise ValueError("Expected an approved new conversion of the pinned revision")
    for f, h in meta["files"].items():
        with (ROOT / f).open("rb") as stream:
            if file_digest(stream, "sha256").hexdigest() != h:
                raise ValueError("Source mismatch")
    kw = dict(
        num_heads=8,
        num_layers=18,
        pre_norm=True,
        activation=ct.specs.Activation.GELU,
        layernorm_embedding=True,
    )
    spec = ct.specs.TransformerSpec(
        ct.specs.TransformerEncoderSpec(**kw), ct.specs.TransformerDecoderSpec(**kw)
    )
    spec.config.decoder_start_token = "</s>"
    spec.config.add_source_eos = True
    spec.config.layer_norm_epsilon = 1e-5
    for lang, register in [
        ("SRC", spec.register_source_vocabulary),
        ("TGT", spec.register_target_vocabulary),
    ]:
        tokens = json.loads((ROOT / ("dict." + lang + ".json")).read_bytes())
        assert sorted(tokens.values()) == list(range(len(tokens)))
        register(sorted(tokens, key=tokens.get))
    # Padding is 1, first non-padding position is 2 in the released implementation.
    freq = np.exp(-np.log(10000.0) * np.arange(256) / 255)
    angle = np.outer(np.arange(2, 258), freq)
    pos = np.concatenate((np.sin(angle), np.cos(angle)), axis=1).astype(np.float32)
    with safe_open(ROOT / "model.safetensors", framework="np") as saf:
        used = set()

        def read(key):
            used.add(key)
            return saf.get_tensor(key)

        def norm(obj, key):
            obj.gamma = read(key + ".weight")
            obj.beta = read(key + ".bias")

        def linear(obj, *keys):
            for attr in ("weight", "bias"):
                arrays = [read(x + "." + attr) for x in keys]
                setattr(obj, attr, arrays[0] if len(keys) == 1 else np.concatenate(arrays))

        def attention(obj, key, cross=False):
            norm(obj.layer_norm, key + "_layer_norm")
            q, k, v = [key + "." + x + "_proj" for x in "qkv"]
            if cross:
                linear(obj.linear[0], q)
                linear(obj.linear[1], k, v)
            else:
                linear(obj.linear[0], q, k, v)
            linear(obj.linear[-1], key + ".out_proj")

        for prefix, side in [("model.encoder.", spec.encoder), ("model.decoder.", spec.decoder)]:
            emb = side.embeddings if side is spec.decoder else side.embeddings[0]
            emb.weight = read(prefix + "embed_tokens.weight")
            side.scale_embeddings = True
            side.position_encodings.encodings = pos.copy()
            norm(side.layer_norm, prefix + "layer_norm")
            norm(side.layernorm_embedding, prefix + "layernorm_embedding")
            for n, layer in enumerate(side.layer):
                label = prefix + "layers." + str(n) + "."
                attention(layer.self_attention, label + "self_attn")
                if side is spec.decoder:
                    attention(layer.attention, label + "encoder_attn", True)
                norm(layer.ffn.layer_norm, label + "final_layer_norm")
                linear(layer.ffn.linear_0, label + "fc1")
                linear(layer.ffn.linear_1, label + "fc2")
        spec.decoder.projection.weight = read("lm_head.weight")
        if used != set(saf.keys()):
            raise ValueError("Unmapped parameters")
        spec.validate()
        spec.optimize(quantization="int8")
        CT.mkdir()
        spec.save(str(CT))
    checks = {}
    for f in CT.iterdir():
        with f.open("rb") as stream:
            checks[f.name] = file_digest(stream, "sha256").hexdigest()
    (ROOT / "ct2-checks.json").write_text(json.dumps(checks))
    print(checks)


if __name__ == "__main__":
    convert()
