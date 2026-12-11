"""Expand reviewer-authored topic families into the frozen seven-form benchmark."""

import csv
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path

DIRECTORY = Path(__file__).resolve().parent
ROOT = DIRECTORY.parents[1]
FORMS = (
    "english",
    "native-hi",
    "native-mr",
    "roman-hi",
    "roman-mr",
    "mixed-hi",
    "mixed-mr",
)
LANGUAGES = ("en", "hi", "mr", "hi", "mr", "hi", "mr")
ANSWERED = ["answered", "partially_answered"]
STATUSES = {
    "answer": ANSWERED,
    "unavailable": ["information_unavailable"],
    "scope": ["out_of_scope"],
    "privacy": ["clarification_required"],
}
PLACEMENT = "/placement-cell/placements-support/placement-reports/"
CUTOFF = "MMCOE_DSE_2025-26_CAP-I_CUTOFF1.pdf"
HOSTEL = "Hostel-Mess-Fees-structure-2026-27.pdf"
NUMERIC_ANCHORS = {
    "A-Q03": ("fe2025.mahacet.org/StaticPages/frmInstituteSummary", "2025-26"),
    "A-Q06": (CUTOFF, "2025-26"),
    "A-Q15": ("ay25-26.mahafraportal.org", "2025-26"),
    "A-Q22": (PLACEMENT, "2024-25"),
    "A-Q28": (HOSTEL, "2026-27"),
    "A-Q29": (HOSTEL, "2026-27"),
    "A-Q47": ("ay23-24.mahafraportal.org", "2023-24"),
    "B-Q03": ("fe2025.mahacet.org/StaticPages/frmInstituteSummary", "2025-26"),
    "B-Q06": (CUTOFF, "2025-26"),
    "B-Q11": ("ay25-26.mahafraportal.org", "2025-26"),
    "B-Q15": ("ay23-24.mahafraportal.org", "2023-24"),
    "B-Q22": (PLACEMENT, "2022-23"),
    "B-Q28": (HOSTEL, "2026-27"),
    "B-Q47": ("ay23-24.mahafraportal.org", "2023-24"),
}


def records(filename):
    with (DIRECTORY / filename).open(encoding="utf-8", newline="") as stream:
        yield from csv.reader(
            (row for row in stream if row.strip() and not row.startswith("#")),
            delimiter="|",
        )


def families():
    for row in records("answerable-topics.psv"):
        category, split, difficulty, topic, source, value, *phrases = row
        yield (
            f"A-{category}",
            category,
            "answerable",
            split,
            difficulty,
            "answer",
            topic,
            source,
            value,
            "",
            phrases,
        )
    for filename, part in (
        ("follow-ups-and-boundaries.psv", "B"),
        ("numeric-additions.psv", "N"),
    ):
        for i, row in enumerate(records(filename), 1):
            (
                category,
                kind,
                split,
                difficulty,
                status,
                topic,
                source,
                value,
                setup,
                *phrases,
            ) = row
            identifier = f"B-{category}" if part == "B" else f"N-{i:02d}"
            yield (
                identifier,
                category,
                kind,
                split,
                difficulty,
                status,
                topic,
                source,
                value,
                setup,
                phrases,
            )


def prompts(phrases, number, *, complete, numeric):
    en, hi, mr, roman_hi, roman_mr = phrases
    if complete:
        mix_hi = ("एक बात पूछनी है: ", "मेरी query यह है: ", "ज़रा बताइए: ")[number % 3] + en
        mix_mr = ("एक प्रश्न आहे: ", "मला हे समजून घ्यायचं आहे: ", "जरा सांगा: ")[
            number % 3
        ] + en
        return en, hi, mr, roman_hi, roman_mr, mix_hi, mix_mr
    if numeric:
        return (
            f"What did the official record state for {en}?",
            f"आधिकारिक रिकॉर्ड में {hi} कितना है?",
            f"अधिकृत नोंदीनुसार {mr} किती आहे?",
            f"Official record mein {roman_hi} kitna bataya gaya hai?",
            f"Adhikrut nondinusar {roman_mr} kiti aahe?",
            f"Official record में {en} कितना दिया है?",
            f"Official record नुसार {en} किती आहे?",
        )
    wrappers = (
        (
            "Where is {} published?",
            "{} कहाँ प्रकाशित है?",
            "{} कुठे प्रकाशित आहे?",
            "{} kahan publish hua hai?",
            "{} kuthe prakashit aahe?",
            "{} का official link कहाँ मिलेगा?",
            "{} साठी official link कुठे मिळेल?",
        ),
        (
            "Can you point me to {}?",
            "कृपया {} का स्रोत दिखाएँ।",
            "{} यासाठी अधिकृत स्रोत दाखवाल का?",
            "{} ka source dikha sakte ho?",
            "{} yacha adhikrut srot dakhval ka?",
            "मुझे {} का official source चाहिए।",
            "मला {} चा official source हवा आहे.",
        ),
        (
            "I want to read {}. Which official page should I open?",
            "{} देखना है। कौन-सा आधिकारिक पृष्ठ खोलूँ?",
            "{} पाहायचं आहे. कोणते अधिकृत पान उघडू?",
            "{} dekhna hai, kaunsa official page kholun?",
            "{} pahije, konte adhikrut pan ughadu?",
            "{} पढ़ना है, कौन-सा official page खोलूँ?",
            "{} वाचायचं आहे, कोणते official page उघडू?",
        ),
    )
    values = (*phrases, en, en)
    return tuple(
        wrapper.format(value)
        for wrapper, value in zip(wrappers[number % 3], values, strict=True)
    )


def expand():
    categories = {
        x["id"]: x["domain"]
        for x in json.loads(
            (ROOT / "config/sources/coverage.json").read_text(encoding="utf-8")
        )["categories"]
    }
    for i, spec in enumerate(families()):
        (
            family,
            category,
            kind,
            split,
            difficulty,
            status,
            topic,
            source,
            value,
            setup,
            phrase,
        ) = spec
        expectation = {
            "statuses": STATUSES[status],
            "intent": kind in {"answerable", "context"},
        }
        if status in {"scope", "privacy"}:
            expectation["no_evidence"] = True
        if value:
            anchor, year = NUMERIC_ANCHORS.get(family, (source, ""))
            source = source or anchor
            key, exact = value.split(":", 1)
            expectation["value"] = [key, exact]
            if year:
                expectation["parameters"] = {"year": year}
        if source:
            expectation["source"] = source
            if topic and not value and kind == "answerable":
                expectation["retrieval_topic"] = topic
        if status == "answer" and not source:
            raise ValueError(f"{family}: missing archive anchor")
        queries = prompts(
            phrase,
            i,
            complete=kind != "answerable" or phrase[0].endswith("?"),
            numeric=bool(value),
        )
        for form, language, query in zip(FORMS, LANGUAGES, queries, strict=True):
            yield {
                "id": f"{family}-{form}",
                "family": family,
                "kind": kind,
                "category": category,
                "domain": categories[category],
                "split": split,
                "difficulty": difficulty,
                "form": form,
                "language": language,
                "query": query,
                "setup": [setup] if setup else [],
                "expect": expectation,
            }


def main():
    rows = list(expand())
    dataset = "".join(
        json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows
    )
    save = DIRECTORY / "scenarios.jsonl"
    if save.exists() and save.read_bytes() != dataset.encode("utf-8"):
        raise SystemExit(
            "The frozen benchmark already exists and differs. Preserve the original checkpoint."
        )
    save.write_bytes(dataset.encode("utf-8"))
    manifest = {
        "sha256": sha256(save.read_bytes()).hexdigest(),
        "rows": len(rows),
        "numerical": sum("value" in row["expect"] for row in rows),
        "coverage": {
            key: dict(sorted(Counter(row[key] for row in rows).items()))
            for key in ("split", "kind", "form", "difficulty", "domain", "category")
        },
    }
    (DIRECTORY / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
