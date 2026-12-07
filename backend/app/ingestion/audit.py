"""Sample source evidence for the Phase 1 verification report."""

import re

from .__main__ import DATA, asset_path, configs, inventory, read_json, save

TARGETS = [
    ("MAHA_CET", "InstituteCode=06156", r"\b06156\b|0615624510|0615624511T", 1),
    ("MAHA_CET", "MH_CutOff", r"\b06156\b|0615624510", 2),
    ("MAHA_CET", "AI_CutOff", r"\b06156\b|0615624510", 2),
    ("MAHA_CET", "/2023/2023SeatMatrix.pdf", r"\b06156\b|0615624510|615624510", 1),
    ("MAHA_CET", "/DSE_CAP1_CutOff_2025_26.pdf", r"\b615624510\b", 1),
    ("MAHA_CET", "/ME2026_SeatMatrix.pdf", r"\b0615624510S\b", 1),
    ("MAHA_CET", "/ViewPublicDocument.aspx?MenuId=2441", r"\b06156\b|0615624510", 2),
    ("MAHA_CET", "Information_Brochure_UG_PG", r"candidature|tuition fee waiver", 1),
    ("MAHA_FRA", "sub_type=ENGG&type=HT", r"\bEN6156\b", 4),
    ("MAHA_FRA", "sub_type=ME&type=HT", r"\bEN6156\b", 4),
    ("MAHA_FRA", "sub_type=MBA&type=HT", r"\bEN6156\b", 4),
    ("NTA_JEE", "202610241890224107.pdf", r"Information Bulletin|20,21,22,23,24 and 28", 1),
    (
        "MAHADBT",
        "E9DDFA703C38E51A7F4D327BDEB7125DE0BA4AE1C51180C272281017EBEF6F7C",
        r"8,00,000|8.00 lakh|50\s*%|100\s*%",
        1,
    ),
    ("MAHADBT", "E9DDFA703C38E51A3", r"60,000|maintenance allowance", 1),
    ("MAHADBT", "/college-student", r"(?:राजर्षी|पंजाबराव).+तांत्रिक शिक्षण", 1),
]


def local_rows(document):
    surfaces = document["pages"] or [
        {"page": None, "tables": document["tables"], "text": document["text"]}
    ]
    for page in surfaces:
        for table in page["tables"]:
            for row in table["rows"]:
                cells = [str(c.get("value") if isinstance(c, dict) else c) for c in row["cells"]]
                yield page["page"], table["table"], row["row"], " | ".join(cells)
        for idx, line in enumerate(page["text"].splitlines(), 1):
            yield page["page"], None, idx, line


def main():
    records = {s: inventory(s).values() for s in configs()}
    results = []
    for source, hint, pattern, limit in TARGETS:
        kept = 0
        for row in records[source]:
            if hint not in row["source_url"] or row["status"] != "collected":
                continue
            version = row["versions"][-1]
            item = read_json(asset_path(version["extracted_path"], "extracted"))
            for page, table, line, value in local_rows(item):
                if re.search(pattern, value, re.I):
                    results.append(
                        {
                            "source_id": source,
                            "source_url": version["source_url"],
                            "artifact_id": version["artifact_id"],
                            "extracted_path": version["extracted_path"],
                            "page": page,
                            "table": table,
                            "row_or_line": line,
                            "sample": value[:280],
                            "method": "inspect raw extracted evidence",
                        }
                    )
                    kept += 1
                    break
            if kept >= limit:
                break
    save(DATA / "reports" / "evidence-samples.json", {"schema_version": 1, "samples": results})
    for result in results:
        print(
            result["source_id"],
            result["source_url"],
            "page",
            result["page"],
            "table",
            result["table"],
            "row/line",
            result["row_or_line"],
            result["sample"],
        )
    print("Sampled evidence locations:", len(results))


if __name__ == "__main__":
    main()
