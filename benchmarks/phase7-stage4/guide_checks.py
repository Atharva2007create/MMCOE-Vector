"""Post-run measurement only. Compare issued citations with archived public links."""

import json
from collections import Counter
from html.parser import HTMLParser
from urllib.parse import urljoin

from location_check import ROOT, connected, load, rows
from origin_audit import inventory, valid_file
from replay import key


class Anchors(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = set()

    def handle_starttag(self, tag, attrs):
        if tag == "a" and (url := dict(attrs).get("href")):
            self.urls.add(url)


def links_to(parent, target):
    if (
        parent["kind"] != "html"
        or parent["source_id"] != target["source_id"]
        or parent["source_url"] != parent["final_url"]
        or not valid_file(parent["raw_path"], parent["stored_hash"])
    ):
        return False
    parser = Anchors()
    parser.feed(
        (ROOT.parents[1] / parent["raw_path"]).read_text(
            encoding="utf8", errors="replace"
        )
    )
    parser.close()
    return any(
        urljoin(parent["final_url"], href) == target["source_url"]
        for href in parser.urls
    )


def changes(a, b):
    out = {}
    assert a.keys() == b.keys() and len(a) == 280
    for k, x in a.items():
        y = b[k]
        assert all(
            x[field] == y[field] for field in ("expected", "question", "retained")
        )
        gains = [
            field
            for field, v in x["checks"].items()
            if v is False and y["checks"][field] is True
        ]
        losses = [
            field
            for field, v in x["checks"].items()
            if v is True and y["checks"][field] is not True
        ]
        if gains or losses or x["claims"] != y["claims"] or x["status"] != y["status"]:
            out[k] = {
                "gain": gains,
                "loss": losses,
                "before": x["status"],
                "after": y["status"],
            }
        if x["passed"]:
            assert y["passed"] and all(
                x[f] == y[f] for f in ("claims", "citations", "status")
            )
        assert not losses
    return out


def main():
    source = {key(v): m for v, m in inventory().items()}
    original, index, current = map(rows, ["lineage", "indexes", "guide"])
    deltas = {"indexes": changes(original, index), "guide": changes(index, current)}
    registry = load("guide-origin")
    review = load("guide-revised")
    cases = {}
    for k, o in registry.items():
        trace = current[k]
        verdict = review[k]
        linked = verdict["quote"] == "all quotations linked"
        assert verdict["semantic"] == "pending"
        assert bool(trace["citations"]) == linked
        if verdict["task"] in ("single destination", "among alternatives"):
            match = "exact version"
        elif linked and connected(trace, o):
            match = "equivalent archive location"
        elif trace["audit"].get("index_options"):
            target = source[o["version"]]
            hit = any(
                links_to(source[v], target) for vs, _ in trace["citations"] for v in vs
            )
            match = (
                "parent links to target URL" if hit else "alternative department only"
            )
        else:
            match = verdict["task"]
        cases[k] = {
            "navigation": match,
            "strict_failures": trace["failed"],
            "linked": linked,
        }
    totals = Counter(c["navigation"] for c in cases.values())
    print(deltas, totals)
    with (ROOT / "guide-deltas.json").open("x") as f:
        json.dump({"deltas": deltas, "counts": totals, "cases": cases}, f, indent=2)


if __name__ == "__main__":
    main()
