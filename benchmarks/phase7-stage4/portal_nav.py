"""Private navigation. Only disclose screened, cited excerpts."""

import re
from urllib.parse import urlsplit

from directory_nav import DirectoryNavigator, directory_choices
from edition import out_of_domain, wrong_edition
from locator import book, official_url


def portal_choices(options, year):
    if year or not 2 <= len(options) <= 12 or len({book(e) for e, _ in options}) != 1:
        return []
    pages = {}
    for e, specific in options:
        parts = urlsplit(e.url)
        host = re.fullmatch(r"(fe|me)(20\d\d)\.mahacet\.org", parts.netloc)
        if (
            specific
            or e.source != "MAHA_CET"
            or not host
            or parts.scheme != "https"
            or not official_url(e.url, e.source)
            or e.final_url != e.url
            or parts.fragment
            or wrong_edition(e)
            or out_of_domain(e)
        ):
            return []
        if parts.query:
            continue
        kind = {
            "/StaticPages/HomePage": "Portal",
            "/StaticPages/frmImportantDates": "Important dates",
        }.get(parts.path)
        if not kind:
            continue
        start = int(host[2])
        if e.academic_year != f"{start}-{(start + 1) % 100:02d}":
            return []
        label = f"{host[1].upper()} {e.academic_year} / {kind}"
        if label in pages:
            return []
        pages[label] = (e, specific)
    return sorted(pages.items(), reverse=True) if len(pages) >= 2 else []


class PortalNavigator(DirectoryNavigator):
    @staticmethod
    def choices(options, year):
        return directory_choices(options, year) or portal_choices(options, year)

    def options(self, e, options, year=None):
        before = len(e.limits)
        done = super().options(e, options, year)
        if done and len(e.limits) > before and portal_choices(options, year):
            e.limits[-1] = (
                "Choose the programme and year. These archive links do not confirm current dates or admission conditions."
            )
        return done
