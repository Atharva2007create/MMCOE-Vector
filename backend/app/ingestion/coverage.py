"""Assess archived evidence without interpreting it as admission facts."""

import json
import re
from collections import Counter

from .__main__ import CONFIG, DATA, asset_path, configs, inventory, read_json, save, stats

EXPECTED = [
    ["MMCOE"],
    ["MMCOE", "MAHA_CET"],
    ["MAHA_CET", "NTA_JEE"],
    ["MAHA_CET"],
    ["MAHA_CET", "MMCOE"],
    ["MAHA_CET", "NTA_JEE", "MMCOE"],
    ["MAHA_FRA", "MAHADBT", "MMCOE"],
    ["MMCOE"],
    ["MMCOE"],
    ["MMCOE"],
    ["MMCOE"],
    ["MMCOE"],
    ["MMCOE"],
    ["MMCOE", "MAHA_CET", "NTA_JEE", "MAHADBT", "MAHA_FRA"],
    ["MMCOE", "MAHA_CET", "MAHA_FRA", "MAHADBT"],
]
EXPLICIT = {
    "Q06": "Complete like-for-like round, route and category cutoffs across 2023–24 to 2027–28.",
    "Q10": "MMCOE direct second-year intake, vacancies and round records.",
    "Q14": "Official final 2027–28 CAP schedule and subsequent amendments.",
    "Q15": "Current FRA fee decisions for each programme and quota, plus separate hostel/mess charges.",
    "Q17": "Verify scheme-specific MahaDBT 2.0 eligibility, deadlines and amendments for the target cycle.",
    "Q22": "Comparable, current aggregate placement denominators and median definitions.",
    "Q28": "Current annual hostel charges, vacancies and allocation policy.",
    "Q29": "Current mess charges, inclusions and schedule.",
    "Q43": "Current campus visit booking and office hours.",
    "Q46": "Current timestamped official vacancy notice for the applicable round.",
    "Q47": "Same-cycle eligibility, cutoff, approved fee and verified financial-assistance inputs.",
}


def main():
    config = read_json(CONFIG / "coverage.json")
    sources = configs()
    assembled = {key: list(inventory(key).values()) for key in sources}
    items = []
    for entries in assembled.values():
        for r in entries:
            if r["status"] == "collected" and r["versions"]:
                v = r["versions"][-1]
                items.append((v, read_json(asset_path(v["extracted_path"], "extracted"))))

    mapped = []
    for cat in config["categories"]:
        expected = EXPECTED[int(cat["domain"][-2:]) - 1]
        probe = re.compile(cat["probe"], re.I)
        supports = []
        for version, document in items:
            if version["source_id"] not in expected:
                continue
            pages = document["pages"] or [
                {"text": document["text"], "page": None, "tables": document["tables"]}
            ]
            for page in pages:
                if version["source_url"] == sources[version["source_id"]]["url"]:
                    continue
                if probe.search(page["text"]) or probe.search(
                    json.dumps(page["tables"], ensure_ascii=False)
                ):
                    supports.append(
                        {
                            key: version[key]
                            for key in (
                                "artifact_id",
                                "source_id",
                                "source_url",
                                "academic_year",
                                "extracted_path",
                                "extraction_status",
                            )
                        }
                        | {"page": page["page"], "tables_on_evidence_page": len(page["tables"])}
                    )
                    break
        state = "PARTIALLY_COVERED" if supports else "MISSING"
        blocked = [
            r["source_url"]
            for k in expected
            for r in assembled[k]
            if r["status"] in {"failed", "restricted"}
            and probe.search(" ".join((r["source_url"], r["discovery_label"])))
        ]
        if not supports and blocked:
            state = "BLOCKED"
        mapped.append(
            {
                **cat,
                "status": state,
                "source_families": expected,
                "support_count": len(supports),
                "support": supports[:10],
                "blocked_relevant_urls": blocked[:12],
                "years": sorted({r["academic_year"] for r in supports if r["academic_year"]}),
                "gap": EXPLICIT.get(
                    cat["id"], f"Verify full scope and current applicability for {cat['name']}."
                ),
                "handover": "Validate evidence before use"
                if supports
                else "Additional discovery required",
                "method": "Content keyword screening; no automatic complete-coverage claim",
            }
        )

    domains = [
        {
            **domain,
            "categories": [c["id"] for c in mapped if c["domain"] == domain["id"]],
            "status_counts": dict(
                Counter(c["status"] for c in mapped if c["domain"] == domain["id"])
            ),
        }
        for domain in config["domains"]
    ]
    out = DATA / "reports"
    save(out / "coverage.json", {"schema_version": 1, "domains": domains, "categories": mapped})
    save(
        out / "missing-information.json",
        {
            "schema_version": 1,
            "gaps": [
                {
                    "category": c["id"],
                    "domain": c["domain"],
                    "status": c["status"],
                    "gap": c["gap"],
                    "source_families": c["source_families"],
                    "attempted_relevant_urls": c["blocked_relevant_urls"],
                    "permitted_resolution": "Check applicable official cycle or request institutional confirmation.",
                    "priority": "high" if c["id"] in EXPLICIT else "normal",
                }
                for c in mapped
            ],
        },
    )
    comparisons = [
        {
            "topic": "MMCOE institute code and sanctioned intake",
            "source_id": "MAHA_CET",
            "probe": r"06156",
            "prior_reference": "Master Project Context pp. 8, 10",
            "review": "Keep older college intake separate from annual CET sanctioned intake and TFWS.",
        },
        {
            "topic": "MMCOE approved fee status and components",
            "source_id": "MAHA_FRA",
            "probe": "EN6156",
            "prior_reference": "Master Project Context p. 14",
            "review": "Compare approvals by programme and academic year. Do not equate to payable cost.",
        },
        {
            "topic": "DBT eligibility and reimbursement",
            "source_id": "MAHADBT",
            "probe": "reimbursement",
            "prior_reference": "Master Project Context pp. 12–13",
            "review": "Legacy rule evidence requires successor portal and cycle verification.",
        },
        {
            "topic": "JEE Main annual examination bulletin",
            "source_id": "NTA_JEE",
            "probe": "Information Bulletin",
            "prior_reference": "Master Project Context p. 11",
            "review": "Keep exam-year NTA requirements separate from Maharashtra admission requirements.",
        },
    ]
    for comparison in comparisons:
        comparison["official_candidate_evidence"] = [
            {"url": v["source_url"], "artifact_id": v["artifact_id"], "path": v["extracted_path"]}
            for v, item in items
            if v["source_id"] == comparison["source_id"]
            and re.search(
                comparison["probe"],
                item["text"] + item["title"] + " ".join(page["text"] for page in item["pages"]),
                re.I,
            )
        ][:10]
        comparison["status"] = "requires comparison"
    save(out / "discrepancies.json", {"schema_version": 1, "comparisons": comparisons})

    totals = stats(assembled)
    lines = [
        "# Phase 1 local coverage",
        "",
        "Keyword matches flag candidate evidence for review.",
        "No category is automatically marked covered.",
        "",
        "## Source families",
        "",
    ]
    for key, count in totals["sources"].items():
        units = (
            f"{count['discovered']} discovered, {count['collected']} collected, "
            f"{count['failed']} failed, {count['restricted']} restricted, "
            f"{count['pending']} pending. Years: {', '.join(count['years']) or 'unknown'}."
        )
        lines.append(f"- **{key}** — {units}")
        save(
            out / f"{key.lower()}-coverage.json",
            {"schema_version": 1, "summary": count, "resources": assembled[key]},
        )
        (out / f"{key.lower()}-coverage.md").write_text(
            f"# {sources[key]['name']}\n\n{units}\n\n"
            f"Formats: {count['formats']}. Extracted PDF pages: {count['pdf_pages']}. "
            f"Raw tables: {count['tables']}. Rows: {count['rows']}.\n\n"
            "See the corresponding JSON for official URLs, extracted records and failed resources.\n",
            encoding="utf-8",
        )
    lines.extend(["", "## Domain assessment", ""])
    lines.extend(f"- {d['id']} {d['name']} — {d['status_counts']}" for d in domains)
    lines.extend(["", "## Query category assessment", ""])
    lines.extend(
        f"- {c['id']} {c['name']} — {c['status']} ({c['support_count']} evidence candidates)"
        for c in mapped
    )
    (out / "coverage.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(dict(Counter(c["status"] for c in mapped))))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
