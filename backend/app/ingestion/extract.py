import base64
import binascii
import csv
import io
import re
import zipfile
from contextlib import closing
from urllib.parse import unquote, urlsplit

import pdfplumber
import pypdfium2
from bs4 import BeautifulSoup, Comment
from defusedxml.ElementTree import fromstring
from openpyxl import load_workbook

from .access import CANDIDATES, CollectionError, canonical

YEAR = re.compile(r"\b(20\d{2})\s*[-–—/]\s*(20\d{2}|\d{2})\b")
PLACEMENT_REPORT = "https://mmcoe.edu.in/placement-cell/placements-support/placement-reports/"
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}")


def document_kind(content_type, body):
    mime = content_type.split(";", 1)[0].strip().lower()
    if body.startswith(b"%PDF-") and mime in {"application/pdf", "application/octet-stream"}:
        return "pdf"
    if mime in {"text/html", "application/xhtml+xml"}:
        return "html"
    if mime in {"text/xml", "application/xml"}:
        return "xml"
    if mime in {"text/csv", "application/csv"}:
        return "csv"
    if mime == "text/plain":
        return "txt"
    if mime in {
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "application/octet-stream",
    } and body.startswith(b"PK\x03\x04"):
        return "xlsx"
    raise CollectionError("unsupported media type or invalid file signature", 200)


def public_cet_pdf(url, body, max_bytes):
    parsed = urlsplit(url)
    if parsed.hostname not in {
        "fe2024.mahacet.org",
        "fe2025.mahacet.org",
        "me2024.mahacet.org",
        "me2025.mahacet.org",
    } or parsed.path not in {
        "/ViewPublicDocument",
        "/ViewPublicDocument.aspx",
    }:
        return None
    match = re.search(rb"LoadPublicDocument\(['\"]([A-Za-z0-9+/=]+)['\"]\)", body)
    if not match:
        return None
    if len(match[1]) > ((max_bytes + 2) // 3) * 4:
        raise CollectionError("embedded PDF exceeds size limit", 200)
    try:
        payload = base64.b64decode(match[1], validate=True)
    except (ValueError, binascii.Error):
        raise CollectionError("invalid embedded PDF payload", 200) from None
    if len(payload) > max_bytes or not payload.startswith(b"%PDF-"):
        raise CollectionError("embedded PDF violates format or size limit", 200)
    return payload


def document_link(a):
    return (
        str(a["href"]),
        (a.get_text(" ", strip=True) or str(a.get("title", "")))[:180],
    )


def safe_html_snapshot(body, url):
    from urllib.parse import urljoin

    tree = BeautifulSoup(body, "html.parser")
    for node in tree.select("script, iframe, input, textarea, select"):
        node.decompose()
    for node in tree.find_all(string=lambda value: isinstance(value, Comment)):
        node.extract()
    for element in tree.find_all(True):
        for attr in list(element.attrs):
            if attr.startswith(("on", "data-")) or attr in {
                "action",
                "formaction",
                "nonce",
                "srcdoc",
            }:
                del element[attr]
            elif attr in {"href", "src"} and not canonical(urljoin(url, str(element[attr]))):
                del element[attr]
    return tree.encode("utf-8")


def html(body, target):
    tree = BeautifulSoup(body, "html.parser")
    title = tree.title.get_text(" ", strip=True) if tree.title else ""
    language = tree.html.get("lang") if tree.html else None
    published = tree.find("meta", property="article:published_time")
    if published:
        value = str(published.get("content", ""))
        target["publication_date"] = value[:10] if DATE.match(value) else None
    links = [document_link(a) for a in tree.find_all("a", href=True)][:2500]
    if re.search(
        r"access denied|just a moment|verify you are human|attention required", title, re.I
    ):
        raise CollectionError("source access interstitial", 200)
    for node in tree.select(
        "script, style, iframe, noscript, nav, footer, header, aside, input, select, textarea, button"
    ):
        if node.parent:
            node.decompose()
    main = tree.find("main") or tree.find(attrs={"role": "main"}) or tree.body or tree
    tables = []
    for n, table in enumerate(main.find_all("table"), 1):
        if table.find_parent("table"):
            continue
        rows = []
        for i, row in enumerate(table.find_all("tr"), 1):
            if row.find_parent("table") is not table:
                continue
            cells = [
                {
                    "value": c.get_text(" ", strip=True),
                    "header": c.name == "th",
                    "rowspan": c.get("rowspan", "1"),
                    "colspan": c.get("colspan", "1"),
                }
                for c in row.find_all(["th", "td"], recursive=False)
            ]
            if cells:
                rows.append({"row": i, "cells": cells})
        if rows:
            tables.append({"table": n, "rows": rows})
    target.update(
        title=title,
        language=language,
        text=main.get_text("\n", strip=True),
        headings=[h.get_text(" ", strip=True) for h in main.find_all(re.compile(r"^h[1-6]$"))],
        tables=tables,
    )
    return links


def pdf(body, target, want_tables, url):
    if b"%%EOF" not in body[-4096:]:
        raise CollectionError("missing PDF EOF marker", 200)
    # Official aggregate tables can contain every institute in the state.
    # Preserve the original PDF and actual page numbers, extracting only matched pages.
    selected = None
    if re.search(r"cut.?off|seat.?matrix|vacan", unquote(url), re.I):
        with pypdfium2.PdfDocument(body) as scan:
            if len(scan) > 3000:
                raise CollectionError("aggregate PDF page budget exceeded", 200)
            if len(scan) > 80:
                selected = []
                target["source_page_count"] = len(scan)
                institute = re.compile(
                    r"\b0?6156\d{5}[A-Z]?\b|^\s*0?6156\s*[-:]|"
                    r"Marathwada\s+Mitra\s+Mandal['’]?s?\s+College",
                    re.I | re.M,
                )
                for i in range(len(scan)):
                    with closing(scan[i]) as page, closing(page.get_textpage()) as text_page:
                        contents = text_page.get_text_bounded()
                        if CANDIDATES.search(contents):
                            raise CollectionError("potential candidate-level content excluded", 200)
                        if institute.search(contents):
                            selected.append(i + 1)
                if not selected:
                    raise CollectionError("aggregate PDF has no verified MMCOE page match", 200)
    with pdfplumber.open(io.BytesIO(body), pages=selected) as document:
        if len(document.pages) > 450:
            raise CollectionError("PDF page budget requires manual review", 200)
        target["title"] = str(document.metadata.get("Title") or "")
        for page in document.pages:
            text = page.extract_text() or ""
            tables = []
            if want_tables and text.strip():
                for i, table in enumerate(page.find_tables(), 1):
                    tables.append(
                        {
                            "table": i,
                            "bbox": table.bbox,
                            "rows": [
                                {"row": j, "cells": row} for j, row in enumerate(table.extract(), 1)
                            ],
                        }
                    )
            target["pages"].append({"page": page.page_number, "text": text, "tables": tables})
            page.close()


def worksheet(body, target):
    with zipfile.ZipFile(io.BytesIO(body)) as archive:
        entries = archive.infolist()
        if (
            sum(entry.file_size for entry in entries) > 90_000_000
            or len(entries) > 2500
            or any("vbaproject" in entry.filename.lower() for entry in entries)
        ):
            raise CollectionError("workbook size or executable content rejected", 200)
    book = load_workbook(io.BytesIO(body), read_only=True, data_only=True, keep_links=False)
    try:
        for index, sheet in enumerate(book.worksheets, 1):
            if (sheet.max_row or 0) * (sheet.max_column or 0) > 400_000:
                raise CollectionError("worksheet cell budget exceeded", 200)
            rows = []
            for i, row in enumerate(sheet.iter_rows(), 1):
                if i > 20_000 or len(row) > 300:
                    raise CollectionError("worksheet row or column budget exceeded", 200)
                rows.append(
                    {
                        "row": i,
                        "cells": [
                            {
                                "value": cell.value,
                                "number_format": getattr(cell, "number_format", None),
                            }
                            for cell in row
                        ],
                    }
                )
            target["tables"].append({"table": index, "sheet": sheet.title, "rows": rows})
    finally:
        book.close()


def extract(kind, body, url, label="", want_tables=True):
    target = {
        "title": "",
        "language": None,
        "text": "",
        "pages": [],
        "tables": [],
        "headings": [],
        "publication_date": None,
    }
    links = []
    if kind == "html":
        links = html(body, target)
        if url.split("?", 1)[0] == PLACEMENT_REPORT:
            # This page mixes department-level outcomes with named student cards.
            def aggregate_table(table):
                header = " ".join(str(cell["value"]) for cell in table["rows"][0]["cells"])
                return "department" in header.lower() and len(YEAR.findall(header)) >= 2

            target["tables"] = [t for t in target["tables"] if aggregate_table(t)]
            if not target["tables"]:
                raise CollectionError(
                    "placement aggregate table unavailable for safe extraction", 200
                )
            target["title"] = "MMCOE department-wise placement statistics"
            target["text"] = (
                "Department-wise placement record. Placement activities for the "
                "current batch are underway, as noted by MMCOE."
                if "placement activities for the current batch are underway"
                in target["text"].lower()
                else "Department-wise placement record."
            )
            target["headings"] = ["Department-wise placement record"]
            target["extraction_only"] = True
            links = []
    elif kind == "xml":
        root = fromstring(body)
        if root.tag.split("}")[-1] not in {"urlset", "sitemapindex"}:
            raise CollectionError("XML is not a sitemap", 200)
        links = [(e.text, "") for e in root.iter() if e.tag.split("}")[-1] == "loc" and e.text]
    elif kind == "pdf":
        pdf(body, target, want_tables, url + " " + label)
    elif kind == "xlsx":
        worksheet(body, target)
    elif kind in {"csv", "txt"}:
        payload = body.decode("utf-8-sig")
        if kind == "csv":
            target["tables"].append(
                {
                    "table": 1,
                    "rows": [
                        {"row": i, "cells": row}
                        for i, row in enumerate(csv.reader(io.StringIO(payload)), 1)
                    ],
                }
            )
        else:
            target["text"] = payload

    brochure = url.startswith(
        (
            "https://cappublicdocs2026.blob.core.windows.net/documents/PublicPages/Information_Brochure_UG_PG_2026_27_",
            "https://cetcell.mahacet.org/wp-content/uploads/2023/12/MHT-CET-2026-Information-Brochure",
            "https://mmcoe.edu.in/wp-content/uploads/2025/04/Engg.-Admission-Brochure-1.pdf",
        )
    )
    if kind == "pdf" and brochure:
        omitted = [
            p["page"]
            for p in target["pages"]
            if not p["text"].strip() or CANDIDATES.search(p["text"])
        ]
        if omitted:
            target["source_page_count"] = len(target["pages"])
            target["pages"] = [p for p in target["pages"] if p["page"] not in omitted]
            target["omitted_pages"] = omitted
            target["extraction_only"] = True
        if not target["pages"]:
            raise CollectionError("brochure requires document review before retention", 200)
    evidence = " ".join([target["title"], target["text"], *[p["text"] for p in target["pages"]]])
    tabular = str(target["tables"]) if kind in {"csv", "xlsx"} else ""
    # Hold mixed/identifiable documents for offline review before retention.
    if CANDIDATES.search(evidence) or CANDIDATES.search(tabular):
        raise CollectionError("potential candidate-level content excluded", 200)
    if kind == "pdf" and any(not page["text"].strip() for page in target["pages"]):
        raise CollectionError("unreadable PDF page requires privacy and OCR review", 200)
    target["title"] = target["title"] or label or unquote(url.rsplit("/", 1)[-1])
    years = {
        f"{a}-{b[-2:]}"
        for a, b in YEAR.findall(" ".join([target["title"], label, unquote(url), evidence[:1200]]))
        if int(a[-2:]) + 1 == int(b[-2:])
    }
    target["academic_year"] = next(iter(years)) if len(years) == 1 else None
    target["academic_year_candidates"] = sorted(years)
    exam = re.search(
        r"(?:JEE.{0,45}|MHT[- ]CET.{0,30})(20\d{2})",
        " ".join((target["title"], label, evidence[:500])),
        re.I,
    )
    target["examination_year"] = int(exam[1]) if exam else None
    target["warnings"] = ["raw extraction; critical figures require source-page validation"]
    if kind == "html" and target.get("extraction_only"):
        target["warnings"].append(
            "aggregate placement table only; named records and original omitted"
        )
    if "source_page_count" in target:
        target["warnings"].append(
            "unreadable or potential applicant-field pages omitted; original not retained"
            if target.get("extraction_only")
            else "only matched MMCOE pages extracted from the aggregate PDF"
        )
    if kind == "html" and len(target["text"]) < 120:
        target["warnings"].append("sparse HTML; possible JavaScript shell or navigation-only page")
    return target, links
