import base64
import io

import httpx
import pytest
from openpyxl import Workbook

from app.ingestion import __main__ as ingestion
from app.ingestion import quarantine
from app.ingestion.access import CollectionError, Fetcher, canonical, in_scope
from app.ingestion.extract import (
    PLACEMENT_REPORT,
    document_kind,
    extract,
    public_cet_pdf,
    safe_html_snapshot,
)

URL = "https://example.test/programmes?InstituteCode=06156"
SCOPES = [{"host": "example.test", "paths": ["/programmes"]}]


def test_student_eligibility_rosters_excluded_before_collection():
    parent = ingestion.MMCOE_ELIGIBILITY_INDEX
    report = "https://mmcoe.edu.in/wp-content/uploads/B.E.-Computer_rpt.pdf"
    named_roster = "https://mmcoe.edu.in/wp-content/uploads/BE-Computer_Eligibilty-No.pdf"
    assert ingestion.candidate_resource(report, "B.E. Computer", parent)
    assert ingestion.candidate_resource(named_roster, "B.E. Computer", None)
    assert not ingestion.candidate_resource(URL, "Admission eligibility criteria", None)


def test_quarantine_removes_roster_versions_and_preserves_shared_objects(tmp_path, monkeypatch):
    raw = tmp_path / "raw.pdf"
    extracted = tmp_path / "roster.json"
    for path in (raw, extracted):
        path.write_bytes(b"fixture")
    version = {
        "artifact_id": "fixture",
        "raw_path": raw.name,
        "extracted_path": extracted.name,
    }
    roster = {
        "source_id": "MMCOE",
        "source_url": "https://mmcoe.edu.in/roster.pdf",
        "discovery_label": "",
        "referring_url": ingestion.MMCOE_ELIGIBILITY_INDEX,
        "status": "collected",
        "versions": [version],
    }
    allowed = {
        **roster,
        "source_url": "https://mmcoe.edu.in/public-aggregate.pdf",
        "referring_url": None,
        "versions": [{**version, "extracted_path": "aggregate.json"}],
    }
    monkeypatch.setattr(quarantine, "DATA", tmp_path)
    monkeypatch.setattr(quarantine, "configs", lambda: {"MMCOE": {}})
    monkeypatch.setattr(quarantine, "inventory", lambda _: {"roster": roster, "allowed": allowed})
    monkeypatch.setattr(quarantine, "asset_path", lambda path, _kind: tmp_path / path)
    written = []
    monkeypatch.setattr(quarantine, "manifest", written.append)

    quarantine.main()
    quarantine.main()

    assert written == [roster]
    assert roster["status"] == "restricted"
    assert roster["versions"] == []
    assert raw.is_file()
    assert not extracted.exists()
    assert (tmp_path / "reports" / "quarantine" / "extracted" / extracted.name).is_file()


def test_approved_cet_viewer_preserves_pdf_bytes():
    url = "https://fe2025.mahacet.org/ViewPublicDocument.aspx?MenuId=2449"
    pdf = b"%PDF-1.7\n%%EOF"
    viewer = b"LoadPublicDocument('" + base64.b64encode(pdf) + b"')"
    assert public_cet_pdf(url, viewer, len(pdf)) == pdf
    assert public_cet_pdf(URL, viewer, len(pdf)) is None
    with pytest.raises(CollectionError):
        public_cet_pdf(url, viewer, len(pdf) - 1)


def test_placement_report_retains_only_aggregate_table():
    source = b"""
        <html><body><main>
        <table><tr><th>Department</th><th>2024-25</th><th>2025-26</th></tr>
        <tr><td>Computer Engineering</td><td>51</td><td>55</td></tr></table>
        <p>Named placement card</p><a href="/placement/student">Student profile</a>
        </main></body></html>
    """
    decoded, links = extract("html", source, PLACEMENT_REPORT)
    assert decoded["extraction_only"]
    assert len(decoded["tables"]) == 1
    cells = decoded["tables"][0]["rows"][1]["cells"]
    assert [cell["value"] for cell in cells] == ["Computer Engineering", "51", "55"]
    assert "Named placement card" not in decoded["text"]
    assert not links


@pytest.mark.parametrize(
    "url",
    [
        "http://example.test/programmes",
        "https://evil@example.test/programmes",
        "https://example.test/%2e%2e/programmes",
        "https://example.test/%252e/programmes",
        "https://example.test/programmes?token=secret",
        "https://example.test:8443/programmes",
    ],
)
def test_nonpublic_url_rejected(url):
    assert canonical(url) is None


def test_scope_and_query():
    assert canonical(URL + "#header") == URL
    assert in_scope(URL, SCOPES)
    assert not in_scope("https://example.test.invalid/programmes", SCOPES)
    assert not in_scope("https://example.test/programmes2", SCOPES)


def mock_fetcher(monkeypatch, handler):
    monkeypatch.setattr("app.ingestion.access.verify_public_host", lambda _: None)
    return Fetcher(
        httpx.Client(transport=httpx.MockTransport(handler)),
        SCOPES,
        delay=0,
        timeout=2,
        max_bytes=1000,
        retries=0,
        budget=4,
    )


def test_robot_exclusion(monkeypatch):
    seen = []

    def reply(req):
        seen.append(req.url.path)
        return httpx.Response(200, text="User-agent: *\nDisallow: /programmes\n")

    with pytest.raises(CollectionError, match="robots"):
        mock_fetcher(monkeypatch, reply).fetch(URL)
    assert seen == ["/robots.txt"]


def test_redirect_cannot_cross_scope(monkeypatch):
    def reply(req):
        if req.url.path == "/robots.txt":
            return httpx.Response(404)
        return httpx.Response(307, headers={"Location": "https://outside.test/programmes"})

    with pytest.raises(CollectionError, match="outside"):
        mock_fetcher(monkeypatch, reply).fetch(URL)


def test_retry_after_deferred(monkeypatch):
    def reply(req):
        if req.url.path == "/robots.txt":
            return httpx.Response(404)
        return httpx.Response(429, headers={"Retry-After": "300"})

    with pytest.raises(CollectionError, match="defer") as error:
        mock_fetcher(monkeypatch, reply).fetch(URL)
    assert error.value.status == 429


def test_html_preserves_unicode_and_identifier():
    body = (
        '<html lang="mr"><main><h1>प्रवेश 2026–27</h1>'
        "<table><tr><th>Code</th><td>06156</td><td></td><td>0</td></tr></table>"
        "</main><nav>ignore repeated navigation</nav></html>"
    ).encode()
    item, _ = extract("html", body, URL)
    assert item["headings"] == ["प्रवेश 2026–27"]
    assert item["language"] == "mr"
    assert item["academic_year"] == "2026-27"
    assert [cell["value"] for cell in item["tables"][0]["rows"][0]["cells"]] == [
        "Code",
        "06156",
        "",
        "0",
    ]
    assert "ignore repeated" not in item["text"]


def test_candidate_content_rejected():
    with pytest.raises(CollectionError, match="candidate-level"):
        extract("csv", b"Name,Application ID: 123\nSynthetic,TEST\n", URL)


def test_public_table_inside_form_retained():
    body = b'<form><input type="hidden" value="state"><table><tr><td>06156</td></tr></table></form>'
    data, _ = extract("html", body, URL)
    assert data["tables"][0]["rows"][0]["cells"][0]["value"] == "06156"


def test_csv_and_workbook_preserve_blanks_and_zero():
    data, _ = extract("csv", b"Code,blank,count\n06156,,0\n", URL)
    assert data["tables"][0]["rows"][1]["cells"] == ["06156", "", "0"]
    book = Workbook()
    sheet = book.active
    sheet.title = "Synthetic Intake"
    sheet.append(["06156", None, 0, 42])
    sheet["D1"].number_format = "000000"
    buffer = io.BytesIO()
    book.save(buffer)
    book.close()
    data, _ = extract("xlsx", buffer.getvalue(), URL)
    table = data["tables"][0]
    assert table["sheet"] == "Synthetic Intake"
    assert [c["value"] for c in table["rows"][0]["cells"]] == ["06156", None, 0, 42]
    assert table["rows"][0]["cells"][3]["number_format"] == "000000"


def test_pdf_text_preserves_page_reference():
    stream = b"BT /F1 16 Tf 20 100 Td (Synthetic code 06156) Tj ET"
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 200 200] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream",
    ]
    payload = bytearray(b"%PDF-1.4\n")
    offsets = []
    for index, obj in enumerate(objects, 1):
        offsets.append(len(payload))
        payload.extend(b"%d 0 obj\n" % index + obj + b"\nendobj\n")
    start = len(payload)
    payload.extend(b"xref\n0 6\n0000000000 65535 f \n")
    for offset in offsets:
        payload.extend(b"%010d 00000 n \n" % offset)
    payload.extend(b"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % start)
    data, _ = extract("pdf", bytes(payload), URL)
    assert data["pages"][0]["page"] == 1
    assert "Synthetic code 06156" in data["pages"][0]["text"]


def test_response_size_bound(monkeypatch):
    def reply(request):
        return (
            httpx.Response(404)
            if request.url.path == "/robots.txt"
            else httpx.Response(200, content=b"x" * 1001)
        )

    with pytest.raises(CollectionError, match="size"):
        mock_fetcher(monkeypatch, reply).fetch(URL)


def test_registry_has_distinct_verified_scope():
    sources = ingestion.configs()
    assert set(sources) == {"MMCOE", "MAHA_CET", "NTA_JEE", "MAHADBT", "MAHA_FRA"}
    for source in sources.values():
        for seed in source["seeds"]:
            url = seed["url"] if isinstance(seed, dict) else seed
            assert canonical(url) == url
            assert in_scope(url, source["scopes"])


def test_snapshot_drops_form_state_and_scripts():
    output = safe_html_snapshot(
        b'<script>secret()</script><input type="hidden" value="secret"><p>keep</p>'
        b'<a href="/programmes?token=secret">label</a>',
        URL,
    )
    assert b"secret" not in output
    assert b"keep" in output


def test_file_signatures():
    with pytest.raises(CollectionError, match="signature"):
        document_kind("application/pdf", b"not a PDF")
    with pytest.raises(CollectionError, match="EOF"):
        extract("pdf", b"%PDF-1.7", URL)


def test_checkpoint_hash_and_resume(monkeypatch, tmp_path):
    monkeypatch.setattr(ingestion, "ROOT", tmp_path)
    monkeypatch.setattr(ingestion, "DATA", tmp_path / "data")
    queue = {}
    ingestion.enqueue(queue, "MMCOE", URL, 0, None)
    record = ingestion.inventory("MMCOE")[URL]
    record["relevance_tags"] = ["programme"]
    body = b"<main><h1>Admission</h1></main>"
    item, _ = extract("html", body, URL)
    for _ in range(2):
        ingestion.retain(record, URL, {"content-type": "text/html"}, body, item, "html", "test")
    versions = ingestion.inventory("MMCOE")[URL]["versions"]
    assert len(versions) == 1
    assert ingestion.intact(versions[0])
    path = ingestion.asset_path(versions[0]["raw_path"], "raw")
    path.write_bytes(b"corrupt")
    assert not ingestion.intact(versions[0])


def test_discover_only_relevant_links(monkeypatch, tmp_path):
    monkeypatch.setattr(ingestion, "DATA", tmp_path)
    queue = {}
    ingestion.discover_links(
        [
            ("/programmes?year=2026", "Admission programmes"),
            ("https://outside.test/programmes", "Admission programmes"),
        ],
        {"source_id": "MMCOE", "depth": 0},
        URL,
        queue,
        SCOPES,
    )
    assert list(queue) == ["https://example.test/programmes?year=2026"]
