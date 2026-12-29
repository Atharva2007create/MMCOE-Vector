"""Private directory navigation for explicitly named MMCOE sections."""

import re
from urllib.parse import urlsplit

from edition import filename, out_of_domain, wrong_edition
from locator import book, heading, official_url, title_key
from navigator import edition_choices, released_preview, safe, supported
from runtime import ReadyNavigator


def directory_choices(options, year):
    existing = edition_choices(options, year)
    if existing:
        direct = [
            (label, (e, s))
            for label, (e, s) in existing
            if e.final_url in (None, "", e.url)
        ]
        if len(direct) < 2:
            return []
        if year or not any(label.startswith("/pg-programme/") for label, _ in direct):
            return direct
        options = [pair for _, pair in direct]
    if year or not 2 <= len(options) <= 12:
        return []
    # A central landing page can share a heading with UG and PG departments.
    # Name each path explicitly. Never turn those options into a programme guess.
    if len({(book(e), heading(e)) for e, _ in options}) != 1:
        return []
    # A file label distinguishes copies, but never establishes applicability.
    labels = file_choices(options)
    if labels:
        return labels
    labels = {}
    for entry, specific in options:
        path = urlsplit(entry.url).path
        if (
            not specific
            or not heading(entry)
            or entry.source != "MMCOE"
            or not official_url(entry.url, entry.source)
            or entry.final_url not in (None, "", entry.url)
            or wrong_edition(entry)
            or out_of_domain(entry)
        ):
            return []
        branch = re.fullmatch(
            r"/(departments|pg-programme)/([a-zA-Z0-9-]{2,65})/(?:[a-zA-Z0-9-]+/){1,3}",
            path,
        )
        if branch:
            label = ("PG " if branch[1] == "pg-programme" else "Department ") + branch[
                2
            ].replace("-", " ")
        elif re.fullmatch(r"/[a-zA-Z0-9-]{2,55}/", path):
            label = "Institutional page"
        else:
            return []
        if label in labels:
            return []
        labels[label] = (entry, specific)

    return [
        (f"{label} ({e.academic_year or 'undated'})", (e, s))
        for label, (e, s) in sorted(labels.items())
    ]


def file_choices(options):
    if not 2 <= len(options) <= 4:
        return []
    files = {}
    stems = set()
    for e, specific in options:
        if (
            e.source != "MMCOE"
            or not official_url(e.url, e.source)
            or e.final_url not in (None, "", e.url)
            or wrong_edition(e)
            or out_of_domain(e)
            or e.academic_year
            or not safe(e.title, e.url)
            or not re.search(
                r"\b(?:committee|council|minutes|meeting)\b", title_key(e.title)
            )
        ):
            return []
        match = re.fullmatch(
            r"([a-zA-Z_-]{4,65})[-_]((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[-_]20\d\d)\.pdf",
            filename(e.url),
            re.IGNORECASE,
        )
        if not match or match[2].lower() in files:
            return []
        stems.add(match[1].lower())
        files[match[2].lower()] = (e, specific)
    if len(stems) != 1:
        return []
    return [(f"File label {key}", pair) for key, pair in sorted(files.items())]


class DirectoryNavigator(ReadyNavigator):
    choices = staticmethod(directory_choices)

    def options(self, e, options, year=None):
        self.additional = {}
        self.option_limit = 2100 // max(1, len(options))
        try:
            before = len(e.limits)
            handled = super().options(e, options, year)
            if (
                handled
                and len(e.limits) > before
                and not year
                and file_choices(options)
            ):
                e.limits[-1] = (
                    "Several archived files match. Choose a file by its label. "
                    "Filename dates do not establish academic years or current admissions rules."
                )
            return handled
        finally:
            self.additional.clear()

    def read_section(self, conn, entry, specific):
        rows = super().read_section(conn, entry, specific)
        # A short section split across chunks can lose its continuation
        # because the overview and continuation are both prose.
        if (
            self.audit.get("reason") == "ambiguous"
            and specific
            and 2 <= len(rows) <= 3
            and not self.parameters.year
            and not re.search(r"\b(?:form|feedback|internships?)\b", book(entry))
            and all(r.citations[0].table_no is None for r in rows)
        ):
            self.additional[rows[0].id] = rows[1]
        return rows

    def cite(self, e, label, body, row):
        super().cite(e, label, body, row)
        if not label or not supported(row, body):
            return
        follow = self.additional.get(row.id)
        if not follow:
            return
        a, b = row.citations[0], follow.citations[0]
        if (a.version, a.url, a.section) != (b.version, b.url, b.section) or not safe(
            follow.content, b.url
        ):
            return
        budget = min(360, self.option_limit - len(body))
        if budget < 48:
            return
        part = released_preview(follow, budget)
        if part and title_key(part) not in title_key(body) and supported(follow, part):
            super().cite(e, label, part, follow)
