"""Version-preserving passage representation and bounded documentary retrieval."""

import re
from collections import defaultdict
from dataclasses import dataclass

from .common import stable_id
from .retrieval import EvidenceResult

TOKENS = re.compile(r"\S+")


@dataclass(frozen=True)
class Passage:
    row: EvidenceResult
    start: int
    end: int

    @property
    def source(self):
        return self.row.citations[0]

    @property
    def key(self):
        source = self.source
        return stable_id(
            source.version,
            source.page,
            source.section,
            source.table_no,
            source.row_no,
            self.row.id,
            self.start,
            self.end,
        )

    @property
    def quote(self):
        return (self.row.content or "")[self.start : self.end]

    @property
    def search_text(self):
        return " ".join(x for x in (self.source.title, self.source.section, self.quote) if x)

    def context(self, radius=1, words=90):
        """Expand only inside the parent archive chunk with known text order."""
        body = self.row.content or ""
        spans = split_passages(self.row, words)
        nearby = [i for i, p in enumerate(spans) if p.start < self.end and p.end > self.start]
        if not nearby or self.source.table_no is not None:
            return self.quote
        start = spans[max(nearby[0] - radius, 0)].start
        end = spans[min(nearby[-1] + radius, len(spans) - 1)].end
        return body[start:end] if end - start <= 1100 else self.quote


def split_passages(row: EvidenceResult, words=90):
    """Keep list items and table rows intact and avoid splitting UTF-8 text by byte offset."""
    body = row.content or ""
    if not body.strip() or not row.citations:
        return []
    if row.citations[0].table_no is not None:
        return [Passage(row, 0, len(body))]
    result = []
    # Archived physical lines preserve lists and PDF layout; sentence boundaries
    # within a long line are preferable to an arbitrary token cut.
    lines = re.finditer(r"[^\n]+", body)
    for line in lines:
        if not line[0].strip():
            continue
        tokens = list(TOKENS.finditer(line[0]))
        if len(tokens) <= words:
            result.append(
                Passage(row, line.start() + tokens[0].start(), line.start() + tokens[-1].end())
            )
            continue
        for offset in range(0, len(tokens), words):
            partition = tokens[offset : offset + words]
            result.append(
                Passage(
                    row, line.start() + partition[0].start(), line.start() + partition[-1].end()
                )
            )
    return result


def versioned_union(lanes, limit=30, constant=35):
    """Fuse passage ranks without conflating shared content in different official versions."""
    scores = defaultdict(float)
    rows = {}
    for lane in lanes:
        seen = set()
        for rank, item in enumerate(lane, 1):
            for source in item.citations:
                key = (
                    source.version,
                    item.id,
                    source.page,
                    source.section,
                    source.table_no,
                    source.row_no,
                )
                if key in seen:
                    continue
                seen.add(key)
                rows[key] = item.model_copy(update={"citations": [source]})
                scores[key] += 1 / (constant + rank)
    ordered = sorted(
        rows, key=lambda key: (-scores[key], rows[key].citations[0].version, rows[key].id)
    )
    return [rows[key] for key in ordered[:limit]]
