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
    r"\b(?:except|unless|subject to|only if|however|provided that|must|shall)\b", re.I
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
    wanted = terms(query)
    candidates = []
    for index, row in enumerate(rows):
        for passage in split_passages(row):
            source = passage.source
            quote = passage.quote.strip()
            if (
                len(quote) < 8
                or len(quote) > 720
                or not source.active
                or restricted_passage(quote, source.url)
                or INSTRUCTION.search(quote)
                or "://" in quote
            ):
                continue
            labels = f"{source.title} {source.section or ''} {unquote(urlsplit(source.url).path)}"
            label_hits = len(wanted & terms(labels))
            matches = len(wanted & terms(quote))
            if requirement and requirement.claim:
                verified = requirement.supported([quote])
                if verified is None or verified.support != Support.DIRECT:
                    continue
                # Do not infer an affirmative fact from a bare denial or condition.
                # Retaining the entire original predicate is mandatory.
                context = passage.context()
                conditions = (
                    context
                    if context != quote
                    and CONDITIONS.search(context)
                    and not restricted_passage(context, source.url)
                    and not INSTRUCTION.search(context)
                    and "://" not in context
                    else None
                )
                strength = (2, label_hits, matches, -index)
                claim = ClaimEvidence(
                    source.title,
                    "requested source predicate",
                    Sufficiency.DIRECT,
                    passage,
                    quote,
                    conditions,
                )
            elif locator and label_hits >= 2:
                strength = (1, label_hits, matches, -index)
                claim = ClaimEvidence(
                    source.title, "official document location", Sufficiency.LOCATOR, passage, quote
                )
            else:
                continue
            if row.verification == "CONFLICTING":
                claim = ClaimEvidence(
                    claim.subject, claim.relationship, Sufficiency.CONFLICTING, passage, quote
                )
            candidates.append((strength, claim))
    if not candidates:
        return None
    return max(candidates, key=lambda item: item[0])[1]
