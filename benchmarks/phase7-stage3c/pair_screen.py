"""Local relevance resource screen. Never used to retrieve answers."""

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter, process_time

import numpy as np
from app.ingestion.__main__ import save
from concepts import understand
from models import peak_rss_bytes
from pair_models import PairModel
from pilot import CHECKPOINTS, HERE

CONTRASTS = [
    (
        "What is the 2024-25 full time MBA tuition fee?",
        "MBA full time tuition 2024-25 Rs 79000",
        "MBA full time tuition 2023-24 Rs 84000",
    ),
    (
        "Where can applicants challenge an admission grievance?",
        "CET Cell admissions grievance appeal portal",
        "CET Cell fee regulation and schedule",
    ),
    (
        "Which thesis guidelines specify binding?",
        "Thesis submission. Binding must be hard cover.",
        "Thesis submission. Citation styles are listed.",
    ),
    (
        "How many marks are required in physics?",
        "Qualifying physics marks must be at least 45.",
        "Qualifying physics marks are required.",
    ),
    (
        "Is the minority grant for diploma students only?",
        "Minority grant covers diploma and degree students.",
        "The merit grant is for diploma students only.",
    ),
    (
        "When does payment of the seat acceptance fee close?",
        "Seat acceptance fee payment ends on 30 May.",
        "Online seat acceptance document upload closes on 28 May.",
    ),
]


def screen(name):
    d = CHECKPOINTS / "integrated" / "selection"
    target = d / (name + "-screen.json")
    if target.exists():
        raise ValueError("Screen recorded")
    rows = json.loads((d / "pool.json").read_bytes())["rows"]
    qs = {
        x["id"]: x["query"]
        for x in json.loads((HERE / "engineering-confirmation.json").read_bytes())["cases"]
    }
    spans = dict(json.loads((d / "short.json").read_bytes()))
    model = PairModel(name)

    def run(query, items):
        t = perf_counter()
        scores = model(query, items)
        return scores, round(1000 * (perf_counter() - t), 1)

    result = {"manifest": model.manifest, "pairs": [], "contrasts": []}
    for q, y, n in CONTRASTS:
        z, ms = run(q, [y, n])
        result["contrasts"].append([bool(z[0] > z[1]), ms])
    print("contrast", result["contrasts"], flush=True)
    # Two per script group. Five highest ranked competitors plus the positive.
    # The contrast panel isolates discrimination, never counts as shortlist recall.
    seen = {}
    start = process_time()
    for x in rows:
        if not x["hits"]:
            continue
        k = x["id"].split("-")[-2] if not x["id"].endswith("english") else "english"
        if seen.get(k, 0) >= 2:
            continue
        seen[k] = seen.get(k, 0) + 1
        q = qs[x["id"]]
        norm = understand(q).normalized
        choice = sorted(
            [i for i in range(len(x["positions"])) if i not in x["hits"]][:5] + x["hits"][:1]
        )
        items = [spans[x["positions"][i]] for i in choice]
        a, t = run(q, items)
        b, u = run(norm, items)

        def rank(z):
            return int(list(np.argsort(-z, kind="stable")).index(choice.index(x["hits"][0])) + 1)

        both = (a + b) / 2
        result["pairs"].append(
            {
                "id": x["id"],
                "old": choice.index(x["hits"][0]) + 1,
                "original": rank(a),
                "normalized": rank(b),
                "both": rank(both),
                "prior_and_both": rank(both - 1.0 * np.log1p(choice)),
                "ms": [t, u],
            }
        )
    result["pair_cpu_s"] = round(process_time() - start, 2)
    result["peak_bytes"] = peak_rss_bytes()
    save(target, result)
    with ThreadPoolExecutor(max_workers=5) as w:
        result["concurrent_ms"] = [v[1] for v in w.map(lambda _: run(q, items), range(5))]
    result["peak_bytes"] = peak_rss_bytes()
    save(target, result)
    print(name, result["peak_bytes"], result["concurrent_ms"], result["pairs"], flush=True)


if __name__ == "__main__":
    screen(sys.argv[1])
