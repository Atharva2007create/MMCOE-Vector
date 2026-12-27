"""Development capture only. Store local positions, no source text in tracked scores."""

import json
import sys
from hashlib import sha256

from bounded_selection import Bounded, filtered_base
from cpu_profile import parallel_translator
from excerpts import FILE, META, index
from local_archive import snapshot
from models import load_encoder
from native_view import native_tag
from pair_models import PairModel
from passage_choice import PassageChoice
from pilot import HERE, connect, evaluate, integrity
from scorecard import load
from verify_bounded import RAW, signature

GROUPS = {
    "confirmation": "selection-confirmation",
    "probe": "unused-probe",
    "latest": "engineering-confirmation",
    "older": "fresh-confirmation",
    "pilot": "pilot-fixture",
}
CACHE = RAW / "clause-capture.json"


def fixture(k):
    return load(HERE / (GROUPS[k] + ".json"))["cases"]


def prepared(engine):
    assert FILE.exists() and META.exists()
    entries, mat, mask = snapshot()
    encoder, _ = load_encoder("C")
    return filtered_base(engine, entries, mat, mask, encoder, index(entries, mask))


def guard(engine):
    if integrity(engine) != load(HERE / "selector-results.json")["snapshot"]:
        raise ValueError("Archive changed")


def stamp(base):
    return sha256((signature() + "|".join(str(s.key) for s in base.spans)).encode()).hexdigest()


class Capture:
    def __init__(self, base, state):
        self.base = base
        self.mapping = {id(s): i for i, s in enumerate(base.spans)}
        self.state = state

    def __getattr__(self, key):
        return getattr(self.base, key)

    def __call__(self, request):
        key = request.model_dump_json()
        rows = self.state["lanes"]
        if key not in rows:
            pkg, info, pool = self.base(request)
            if info.get("decision") == "exact_row":
                return pkg, info, pool
            rows[key] = [None, info, [self.mapping[id(s)] for s in pool]]
            return pkg, info, pool
        # For the second evaluation keep the original response on special routes.
        from app.knowledge.document_evidence import EvidencePackage

        _, info, positions = rows[key]
        if info.get("decision") != "candidate":
            return self.base(request)
        return EvidencePackage("available"), info, [self.base.spans[i] for i in positions]


def capture():
    engine = connect()
    guard(engine)
    base = prepared(engine)
    state = (
        load(CACHE)
        if CACHE.exists()
        else {
            "stamp": stamp(base),
            "lanes": {},
            "translations": {},
            "bounded": {},
            "screened_specialist": {},
        }
    )
    assert stamp(base) == state["stamp"]
    old = load(RAW / "native.json")
    for g in ("latest", "older", "pilot"):
        for q in fixture(g):
            if q["id"] in old:
                item = old[q["id"]]
                state["translations"][q["query"]] = (
                    item["text"] if item["verified_entities"] else ""
                )
    translator = parallel_translator()

    def translate(query):
        if query not in state["translations"]:
            state["translations"][query] = translator(query)
        return state["translations"][query]

    trace = Capture(base, state)
    service = Bounded(trace, translate)

    def flush():
        tmp = CACHE.with_suffix(".tmp")
        tmp.write_text(json.dumps(state, ensure_ascii=False), encoding="utf8")
        tmp.replace(CACHE)

    print("ready", len(base.spans), flush=True)
    try:
        for group in GROUPS:
            data = state["bounded"].setdefault(group, {})
            for case in fixture(group):
                key = case["id"]
                if key in data:
                    continue
                row = evaluate(case, service)
                # Capture the second view even if rejected by the old guard.
                if native_tag(case["query"]):
                    eng = translate(case["query"])
                    if eng and row["trace"].get("decision") == "bounded":
                        from pilot import request_for

                        trace(request_for(case).model_copy(update={"query": eng}))
                data[key] = row
                if len(data) % 15 == 0:
                    flush()
            flush()
            print(
                group, len(data), sum(0 < q["passage_rank"] <= 5 for q in data.values()), flush=True
            )
        if not state["screened_specialist"]:
            first = PassageChoice(trace, PairModel("l2", tokens=96), translate, budget=18)
            for case in fixture("probe"):
                state["screened_specialist"][case["id"]] = evaluate(case, first)
            flush()
    finally:
        service.close()
        engine.dispose()


if __name__ == "__main__" and sys.argv[1:] == ["capture"]:
    capture()
