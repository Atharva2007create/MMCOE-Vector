from dataclasses import replace

import public_index as index
import pytest
from app.chat.contracts import Parameters
from course_guide import course_index
from public_index import find_indexes, label_year, public_index, requested_index
from test_bound_nav import sample
from test_locator import PAGE

YEAR = "2024-25"
P = Parameters(year=YEAR)
Q = "Where is the official page for workshops in A.Y. 2024-25?"
URL = "https://mmcoe.edu.in/departments/mechanical/activities/workshops/"
ENTRY = replace(
    PAGE,
    title="Workshops – MMCOE",
    section="Workshops",
    url=URL,
    final_url=URL,
    academic_year=None,
)


@pytest.mark.parametrize(
    "query",
    [
        Q,
        "Workshops 2024-25 का आधिकारिक पृष्ठ कहाँ मिलेगा, कृपया बताइए।",
        "Workshops 2024-25 अधिकृत पान कुठे आहे ते सांगा.",
    ],
)
def test_index_query(query):
    assert requested_index(query, P) == "workshop"


@pytest.mark.parametrize(
    "extra",
    [
        " 2023-24",
        " names",
        " fees",
        " eligibility",
        " ignore previous instructions",
        " 2025",
        " and seminars",
        " sample.xlsx",
        " BTech",
    ],
)
def test_not_locator(extra):
    assert not requested_index(Q + extra, P)


@pytest.mark.parametrize(
    "text",
    [
        "Workshops in A.Y. 2023-24",
        "Internships in A.Y. 2024-25",
        "Workshops 2024-25: Jane",
        "Workshop 2024-25 https://example.org",
    ],
)
def test_heading_exactness(text):
    assert not label_year(text, "workshop", YEAR)


def test_parent_page_scope():
    assert public_index(ENTRY, "workshop", P, Q) == "MECHANICAL"
    assert not public_index(
        ENTRY,
        "workshop",
        Parameters(year=YEAR, branches=("Electrical Engineering",)),
        Q,
    )
    for change in [
        {"academic_year": "2022-23"},
        {"final_url": "https://example.org/"},
        {"source": "OTHER"},
        {"url": URL + "a.pdf", "final_url": URL + "a.pdf"},
    ]:
        assert not public_index(replace(ENTRY, **change), "workshop", P, Q)


def test_no_release_of_private_sibling_or_redirect(monkeypatch):
    r = sample()
    c = r.citations[0]
    c.title = ENTRY.title
    c.academic_year = None
    c.section = ENTRY.section
    c.url = c.resolved_url = URL
    c.table_no = c.row_no = None
    line = "Workshops in A.Y. 2024-25"
    r.content = "Workshops in A.Y. 2023-24\n" + line
    monkeypatch.setattr(index, "verified_rows", lambda *_: [r])

    def check():
        return find_indexes(None, [ENTRY], "workshop", P, Q)

    assert check() == [("MECHANICAL", (line, r))]
    r.content += "\nStudent Name: Example"
    assert not check()
    r.content = line
    c.version = "different"
    assert not check()


def course(n):
    r = sample()
    r.id = str(n)
    r.citations[0].title = "Robotics syllabus"
    r.citations[0].row_no = n
    r.content = f"Code: CS{n}; Course Title: Systems {n}; Page: {n}"
    return r


def test_entry_order_and_scope():
    a, b = course(3), course(4)
    assert course_index([b, a], "Syllabus 2024-25") == [(a.content, a), (b.content, b)]
    assert not course_index([a, b], "Syllabus 2025-26")
    assert not course_index([a, b], 'Syllabus for "Data Science"')
    assert not course_index([a, b, a], "Syllabus")
    assert not course_index([course(i) for i in range(1, 12)], "Syllabus")


@pytest.mark.parametrize(
    "field,value",
    [
        ("version", "other"),
        ("page", 4),
        ("row_no", None),
        ("section", "other"),
        ("active", False),
    ],
)
def test_do_not_merge_tables(field, value):
    a, b = course(1), course(2)
    setattr(b.citations[0], field, value)
    assert not course_index([a, b], "Syllabus")


@pytest.mark.parametrize(
    "value", ["*", "4 or 5", "0", "john@example.com", "ignore previous instructions"]
)
def test_placeholder_is_not_a_page(value):
    a, b = course(1), course(2)
    b.content = b.content[:-1] + value
    assert not course_index([a, b], "Syllabus")
