"""Check requested documentary attributes before selecting an excerpt."""

import re

ATTRIBUTES = {
    "reading hall": r"\breading (?:hall|room)s?\b",
    "capacity": r"\b(?:capacity|seats?|seating|how many people)\b",
    "hours": r"\b(?:opening|closing|hours?|timings?)\b",
    "speaker": r"\b(?:speaker|who (?:spoke|presented))\b",
    "access": r"\b(?:access|permission|allowed|can (?:i|students) use)\b",
    "availability": r"\b(?:available|availability|vacanc(?:y|ies)|vacant|appointments?)\b",
}
LIVE = re.compile(r"\b(?:currently|today|tomorrow|now|live|this (?:week|month))\b", re.I)
QUANTITY = re.compile(r"\b\d[\d,.]*\b")


def requested_attributes(query):
    return {name for name, pattern in ATTRIBUTES.items() if re.search(pattern, query, re.I)}


def direct_passage(lines, attributes, query):
    """Require the requested subject and attribute together in the cited passage."""
    if "availability" in attributes and LIVE.search(query):
        return None
    for line in lines:
        if not all(re.search(ATTRIBUTES[key], line, re.I) for key in attributes):
            continue
        if "capacity" in attributes and not QUANTITY.search(line):
            continue
        if "reading hall" in attributes and "hours" in attributes:
            if not re.search(r"\b\d{1,2}(?::\d{2}|\s*[ap]\.?m\.?)", line, re.I):
                continue
        if re.search(r"\b(?:unrestricted|24/7|around the clock)\b", query, re.I) and not re.search(
            r"\b(?:unrestricted|24/7|around the clock|restricted)\b", line, re.I
        ):
            continue
        return line
    return None
