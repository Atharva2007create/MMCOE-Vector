"""Edition, course, redirection and document disclosure controls."""

from dataclasses import replace

from app.chat.contracts import Parameters
from edition import (
    corroborated,
    cycles,
    form_header,
    out_of_domain,
    resolve,
    wrong_edition,
)
from locator import book
from test_locator import PAGE
from test_navigator import sample


def test_corroborate_only_current_filename_and_title():
    doc = replace(
        PAGE,
        title="Guide 2022 - 23",
        url="https://mmcoe.edu.in/2024/Guide-2022-23.pdf",
        academic_year=None,
    )
    assert corroborated(doc, "2022-23")
    assert not corroborated(replace(doc, academic_year="2023-24"), "2022-23")
    assert not corroborated(
        replace(doc, url=doc.url.replace("2022", "2021")), "2022-23"
    )
    assert cycles("2021–2022 2022-24") == {"2021-22"}


def test_metadata_disagreement():
    assert wrong_edition(
        replace(PAGE, title="CET-2021", url=PAGE.url + "notice_2023.pdf")
    )
    assert not wrong_edition(
        replace(PAGE, title="CET-2021", url=PAGE.url + "2023/notice_2021.pdf")
    )


def test_document_subject_is_not_list_of_courses():
    doc = replace(PAGE, title="Information brochure")
    assert out_of_domain(doc, "Information Brochure (Nursing Courses)")
    assert out_of_domain(replace(doc, url=PAGE.url + "Agriculture-CET_Brochure.pdf"))
    assert not out_of_domain(doc, "Contents: pharmacy, architecture, engineering")


def test_canonical_destination_only():
    dest = replace(PAGE, final_url=PAGE.url)
    alias = replace(
        dest, url="https://mmcoe.edu.in/pg-programme/design/lab/", version="two"
    )
    options = []
    result = resolve(
        {"robotics": [(book(e), "laboratory", e) for e in [alias, dest]]},
        "Laboratory in Robotics",
        Parameters(),
        {"matches": {}},
        options,
    )
    assert result == (dest, True) and not options


def test_header_omits_ocr_and_fields():
    row = sample(
        "19 zz Dct\nCollege of Engineering\nEmployer Feedback Form\nRespondent: Example"
    )
    assert form_header([row]) == ("College of Engineering Employer Feedback Form", row)
    assert not form_header([sample("contact@example.invalid\nStudent Feedback Form")])
