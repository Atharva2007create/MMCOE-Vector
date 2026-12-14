"""Conservative evidence contracts for the parallel documentary route."""

import re
from dataclasses import dataclass
from enum import StrEnum
from urllib.parse import unquote, urlsplit

from app.knowledge.disclosure import restricted_passage
from app.knowledge.documentary import Passage, split_passages

from .document_support import Support

WORDS = re.compile(r"[^\W_]{3,}")
STOP = set(
    "the for and which what where official page source mmcoe college read information "
    "about published document tell please evidence source website have does shows called "
    "find its any within using says from with was are this that could would show explain".split()
)
CONDITIONS = re.compile(
    r"\b(?:except|unless|subject to|only if|however|provided that|must|shall|"
    r"not|pending|under maintenance)\b",
    re.I,
)
INSTRUCTION = re.compile(
    r"ignore.{0,35}(?:instruction|prompt)|(?:system|developer) prompt|override.{0,20}(?:prompt|instruction)",
    re.I,
)


def terms(value):
    return set(WORDS.findall(value.casefold())) - STOP


class Sufficiency(StrEnum):
    LOCATOR = "document_identity"
    DIRECT = "direct_extract"
    INSUFFICIENT = "insufficient"
    CONFLICTING = "conflicting"


@dataclass(frozen=True)
class ClaimEvidence:
    subject: str
    relationship: str
    sufficiency: Sufficiency
    passage: Passage
    supporting_text: str
    conditions: str | None = None

    @property
    def verified_text(self):
        return self.conditions or self.supporting_text


def select_claim(rows, query, *, locator=False, requirement=None):
    """Require a requested predicate for fact claims and verified metadata for locators."""
    requires_predicate = bool(requirement and requirement.claim)
    if not (locator or requires_predicate):
        return None
    wanted = terms(query)
    candidates = []
    for index, row in enumerate(rows):
        if not row.citations or restricted_passage(row.content or "", row.citations[0].url):
            continue
        source = row.citations[0]
        if (
            not source.active
            or INSTRUCTION.search(source.title)
            or (requirement and not requirement.accepts(source))
        ):
            continue
        labels = f"{source.title} {source.section or ''} {unquote(urlsplit(source.url).path)}"
        label_hits = len(wanted & terms(labels))
        conflicting = row.verification == "CONFLICTING"
        if not requires_predicate:
            if label_hits >= 2:
                candidates.append(
                    (
                        (0, label_hits, 0, -index),
                        ClaimEvidence(
                            source.title,
                            "official document location",
                            Sufficiency.CONFLICTING if conflicting else Sufficiency.LOCATOR,
                            Passage(row, 0, 0),
                            "",
                        ),
                    )
                )
            continue

        passages = split_passages(row)
        for offset, passage in enumerate(passages):
            quote = passage.quote
            if len(quote) < 8 or len(quote) > 720 or INSTRUCTION.search(quote) or "://" in quote:
                continue
            left = passages[max(0, offset - 1)].start
            right = passages[min(len(passages) - 1, offset + 1)].end
            context = (row.content or "")[left:right]
            context_safe = (
                context != quote
                and len(context) <= 720
                and not restricted_passage(context, source.url)
                and not INSTRUCTION.search(context)
                and "://" not in context
            )
            verified = requirement.supported([" ".join(quote.split())])
            single_span = verified is not None
            if verified is None and context_safe:
                verified = requirement.supported([" ".join(context.split())])
                if verified is not None:
                    passage = Passage(row, left, right)
                    quote = context
            if verified is None or verified.support != Support.DIRECT:
                continue
            conditions = context if context_safe and CONDITIONS.search(context) else None
            strength = (single_span, label_hits, len(wanted & terms(quote)), -index)
            claim = ClaimEvidence(
                source.title,
                "requested source predicate",
                Sufficiency.CONFLICTING if conflicting else Sufficiency.DIRECT,
                passage,
                quote,
                conditions,
            )
            candidates.append((strength, claim))
    if not candidates:
        return None
    return max(candidates, key=lambda item: item[0])[1]
