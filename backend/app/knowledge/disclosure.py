"""Read-time controls for retained source passages containing personal records."""

import re
from urllib.parse import unquote, urlsplit

from app.ingestion.access import CANDIDATES

PERSON_HEADER = re.compile(
    r"\b(?:students?'? names?|name of (?:the )?(?:student|candidate|intern)|"
    r"candidate name|enrolment number|university roll|registration number)\b",
    re.I,
)
INTERNSHIP_ROW = re.compile(
    r"^\s*\d{1,4}\s+(?:(?:BE|TE|SE|BM)\s+)?(?:\d{2,6}\s+)?"
    r"[^\W\d_][^\n]{4,180}\s+\d{1,2}[./-]\d{1,2}[./-]20\d{2}\b",
    re.I | re.M,
)
PERSON_ATTRIBUTES = re.compile(
    r"\bage\s*:\s*\d{1,3}\b[^\n]{0,140}\b(?:gender|designation)\s*:",
    re.I,
)


def restricted_passage(body: str, url: str) -> bool:
    """Withhold identifiable rows while allowing general policy and aggregate figures."""
    path = unquote(urlsplit(url).path)
    internship_report = bool(re.search(r"internship.{0,65}\.pdf$", path, re.I))
    return bool(
        CANDIDATES.search(body)
        or PERSON_HEADER.search(body)
        or PERSON_ATTRIBUTES.search(body)
        or internship_report
        and INTERNSHIP_ROW.search(body)
    )
