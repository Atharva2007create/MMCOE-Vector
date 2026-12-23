"""Native retrieval view only. No alteration of the user's message or factual constraints."""

import json
import re
from collections import Counter
from hashlib import file_digest
from unicodedata import normalize

from concepts import understand
from indic_convert import CT, ROOT

NUMERIC = re.compile(r"\d+(?:[./-]\d+)*%?")
LATIN = re.compile(r"(?<![A-Za-z])[A-Za-z][A-Za-z0-9.+&/-]*")
TRANS = str.maketrans("०१२३४५६७८९–—−", "0123456789---")


def canonical(value):
    return re.sub(r"(?<=\d)\s*([./-])\s*(?=\d)", r"\1", normalize("NFC", value).translate(TRANS))


def consistent(source, translation):
    source, translation = map(canonical, (source, translation))
    if (
        not translation.strip()
        or len(translation) > 320
        or "<unk>" in translation
        or re.search(r"[\u0900-\u097f]", translation)
    ):
        return False
    if Counter(NUMERIC.findall(source)) != Counter(NUMERIC.findall(translation)):
        return False
    if any(t.casefold().rstrip(".") not in translation.casefold() for t in LATIN.findall(source)):
        return False
    explicit = understand(source).profile.explicit
    other = understand(translation).profile.explicit
    return not any(k in other and other[k] != v for k, v in explicit.items())


def native_tag(query):
    if len(re.findall("[\u0900-\u097f]", query)) < max(6, 3 * len(re.findall("[A-Za-z]", query))):
        return None
    return "mar_Deva" if understand(query).detected.language == "mr" else "hin_Deva"


class NativeEnglish:
    def __init__(self):
        import sentencepiece as sp
        from ctranslate2 import Translator

        def verify(base, checks):
            for k, h in checks.items():
                with (base / k).open("rb") as stream:
                    if file_digest(stream, "sha256").hexdigest() != h:
                        raise ValueError("Translation model has changed")

        verify(CT, json.loads((ROOT / "ct2-checks.json").read_bytes()))
        verify(
            ROOT, {"model.SRC": "ac9257c8e76b8b607705b959cc3d075656ea33032f7a974e467b8941df6e98d4"}
        )
        self.codec = sp.SentencePieceProcessor(model_file=str(ROOT / "model.SRC"))
        self.model = Translator(
            str(CT), device="cpu", compute_type="int8", intra_threads=2, inter_threads=1
        )

    def render(self, source, tag):
        text = re.sub(r"([?!।])", r" \1 ", canonical(source)).strip()
        pieces = [tag, "eng_Latn", *self.codec.encode(text, out_type=str)]
        if len(pieces) > 250:
            return ""
        output = self.model.translate_batch(
            [pieces], beam_size=1, max_decoding_length=90, max_input_length=255, disable_unk=True
        )[0]
        return "".join(output.hypotheses[0]).replace("▁", " ").strip()

    def __call__(self, query):
        tag = native_tag(query)
        if not tag:
            return ""
        translated = self.render(query, tag)
        if not consistent(query, translated):
            return ""
        return canonical(translated)
