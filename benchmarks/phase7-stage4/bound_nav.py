"""Private, request-local evidence bindings. No access to evaluation data."""

from dataclasses import dataclass, field

from edition import out_of_domain, wrong_edition
from locator import applicable, book, heading, official_url
from navigator import supported
from portal_nav import PortalNavigator


@dataclass(frozen=True)
class Binding:
    source: str
    url: str
    version: str
    year: str | None
    section: str | None
    page: int | None
    table: int | None
    ordinal: int | None
    chunk: str
    status: str
    title: str
    content: str = field(repr=False)

    @classmethod
    def bind(cls, row, entry, specific):
        if len(row.citations) != 1:
            return None
        c = row.citations[0]
        if (
            entry.status not in {"VERIFIED", "PARTIALLY_VERIFIED", "UNVERIFIED"}
            or not c.active
            or not official_url(c.url, c.source)
            or c.resolved_url not in (None, "", c.url)
            or entry.final_url not in (None, "", entry.url)
            or (c.source, c.url, c.version, c.title, c.academic_year, row.verification)
            != (
                entry.source,
                entry.url,
                entry.version,
                entry.title,
                entry.academic_year,
                entry.status,
            )
            or (
                specific
                and c.section != entry.section
                and not (
                    heading(entry)
                    and heading(entry) == book(entry)
                    and not c.section
                    and c.table_no is not None
                )
            )
        ):
            return None
        return cls(
            c.source,
            c.url,
            c.version,
            c.academic_year,
            c.section,
            c.page,
            c.table_no,
            c.row_no,
            row.id,
            row.verification,
            c.title,
            row.content,
        )

    def supports(self, row, body):
        c = row.citations[0]
        actual = Binding(
            c.source,
            c.url,
            c.version,
            c.academic_year,
            c.section,
            c.page,
            c.table_no,
            c.row_no,
            row.id,
            row.verification,
            c.title,
            row.content,
        )
        return (
            self == actual
            and c.resolved_url in (None, "", c.url)
            and supported(row, body)
        )


class BoundNavigator(PortalNavigator):
    def orchestrate(self, e, p, intents, query, *, plan=None):
        self.bindings = {}

        try:
            result = super().orchestrate(e, p, intents, query, plan=plan)
            if (
                self.audit.get("reason") == "no disclosable row"
                and not result
                and not e.blocks
                and not e.outages
                and not self.audit.get("edition_guard")
            ):
                e.limits.append(
                    "I could not confirm a public excerpt for this request. Ask the department for a public summary."
                )
            return result
        finally:
            self.bindings.clear()

    def read_section(self, conn, entry, specific):
        if (
            wrong_edition(entry)
            or out_of_domain(entry)
            or applicable(entry, self.parameters, self.request)
        ):
            # Keep the established clarification for conflicting titles and specialist courses.
            if wrong_edition(entry):
                self.audit["edition_guard"] = "title conflict"
            elif out_of_domain(entry):
                self.audit["edition_guard"] = "other course"
            return []
        rows = super().read_section(conn, entry, specific)
        if not rows:
            return []

        def admit(row):
            binding = Binding.bind(row, entry, specific)
            if binding is None:
                return False
            self.bindings[id(row)] = binding
            return True

        rows = [r for r in rows if admit(r)]
        self.extra = [(score, r) for score, r in self.extra if admit(r)]
        return rows

    def cite(self, e, label, body, row):
        # One chunk can have multiple active locators in the same section.
        bound = self.bindings.get(id(row))
        if not bound or not bound.supports(row, body):
            self.audit["binding_rejected"] = True
            return
        follow = self.additional.get(row.id) if label else None
        if follow is not None:
            link = self.bindings.get(id(follow))
            if not link or not link.supports(follow, follow.content):
                self.additional.pop(row.id, None)
        super().cite(e, label, body, row)
