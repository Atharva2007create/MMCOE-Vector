"""Private edition checks for archive navigation only."""

import re
from urllib.parse import unquote, urlsplit

from locator import match, title_key
from navigator import ScopedNavigator, supported

CYCLE = re.compile(r"(?<!\d)(20\d\d)\s*[-–—]\s*(?:20)?(\d\d)(?!\d)")
SINGLE = re.compile(r"(?<!\d)20\d\d(?!\d)")
SPECIALIST = re.compile(
    r"\b(?:nursing|agriculture|agricultural|pharmacy)\b", re.IGNORECASE
)


def cycles(label):
    return {
        a + "-" + b for a, b in CYCLE.findall(label) if (int(a) + 1) % 100 == int(b)
    }


def filename(url):
    return unquote(urlsplit(url).path).rstrip("/").rsplit("/", 1)[-1]


def corroborated(entry, year):
    return (
        entry.academic_year in (None, year)
        and cycles(entry.title) == {year}
        and cycles(filename(entry.url)) == {year}
    )


def wrong_edition(entry):
    title = set(SINGLE.findall(entry.title))
    file = set(SINGLE.findall(filename(entry.url)))
    # Ignore upload folders and curriculum scheme years which are not file editions.
    return bool(title and file and title.isdisjoint(file))


def out_of_domain(entry, opening=""):
    # An index of courses in a multi-programme handbook is not its subject.
    name = title_key(filename(entry.url) + " " + entry.title)
    if re.search(
        r"\b(?:brochure|prospectus|entrance examination)\b", name
    ) and SPECIALIST.search(name):
        return True
    cover = title_key(opening[:200])
    return bool(
        re.search(
            r"\b(?:information brochure|entrance examination|prospectus)(?: for| on)? (?:mh |mah )?(?:nursing|agriculture|agricultural|pharmacy)\b",
            cover,
        )
    )


def resolve(index, q, p, log, options):
    selected = match(index, q, p, log, options, corroborate=corroborated)
    if selected or not options:
        return selected
    # Keep one actual destination. An alias must not identify a different department.
    direct = {e.url for e, _ in options if e.final_url in (None, "", e.url)}
    filtered = [
        (e, s)
        for e, s in options
        if not e.final_url or e.final_url == e.url or e.final_url not in direct
    ]
    log["aliases_removed"] = len(options) - len(filtered)
    options[:] = filtered
    if len(options) == 1:
        log["reason"] = "canonical"
        return options.pop()
    return None


def form_header(rows):
    # Only release a contiguous printed form heading, never respondent fields.
    for row in rows:
        lines = row.content.splitlines()
        for i, line in enumerate(lines):
            if not re.search(r"\bfeedback\s+form\s*$", line, re.IGNORECASE):
                continue
            first = i
            if i and re.match(
                r"^College of Engineering\b", lines[i - 1], re.IGNORECASE
            ):
                first -= 1
            body = " ".join(lines[first : i + 1]).strip()
            if len(body) <= 175 and supported(row, body):
                return body, row
    return None


class EditionNavigator(ScopedNavigator):
    resolve_match = staticmethod(resolve)

    def read_section(self, conn, entry, specific):
        if wrong_edition(entry) or out_of_domain(entry):
            self.audit["edition_guard"] = (
                "title conflict" if wrong_edition(entry) else "other course"
            )
            return []
        if entry.final_url and entry.final_url != entry.url:
            self.audit["edition_guard"] = "unresolved redirect"
            return []
        rows = super().read_section(conn, entry, specific)
        rows = [r for r in rows if r.citations[0].resolved_url in ("", None, entry.url)]
        if not rows:
            return []
        if out_of_domain(entry, rows[0].content):
            self.audit["edition_guard"] = "other course"
            return []
        year = self.parameters.year
        if year and not entry.academic_year and corroborated(entry, year):
            if not any(
                year in cycles(r.content)
                for r in rows
                if r.citations[0].page in (None, 1)
            ):
                self.audit["edition_guard"] = "unconfirmed cycle"
                return []
            self.audit["confirmed_cycle"] = year
        return rows

    def orchestrate(self, e, p, intents, query, *, plan=None):
        result = super().orchestrate(e, p, intents, query, plan=plan)
        if not result and not e.blocks and not e.outages:
            reason = self.audit.get("edition_guard")
            if reason in ("title conflict", "unconfirmed cycle"):
                return [
                    "The document year cannot be confirmed. Which academic year do you need?"
                ]
            if reason == "other course":
                return [
                    "This brochure covers a different course. Which MMCOE programme do you mean?"
                ]
        return result

    def select(self, rows, query):
        if cycle := self.audit.get("confirmed_cycle"):
            for row in rows:
                if row.citations[0].page not in (1, None):
                    continue
                for line in row.content.splitlines():
                    if (
                        cycles(line) == {cycle}
                        and len(line) <= 300
                        and supported(row, line.strip())
                    ):
                        yield line.strip(), row
                        return
            return

        if re.search(r"\bfeedback\b", title_key(rows[0].citations[0].title)):
            header = form_header(rows)
            if header:
                yield header
            return
        yield from super().select(rows, query)
