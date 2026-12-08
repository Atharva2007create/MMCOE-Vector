import json
import unicodedata
from hashlib import sha256

PROCESSING_VERSION = "phase2-v1"


def stable_id(*parts) -> str:
    return sha256(json.dumps(parts, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def search_form(value: str) -> str:
    """Keep Indic marks and fold Unicode widths and digits for exact keywords."""
    folded = unicodedata.normalize("NFKC", value).casefold()
    return "".join(str(unicodedata.decimal(c)) if c.isdecimal() else c for c in folded)
