"""Private navigation. Distinguish archived location identity from version authority."""

import re
from urllib.parse import urlsplit

from locator import fingerprint, official_url, title_key
from precise import ClauseNavigator
from sqlalchemy import text


# Only equivalent department paths with the same complete remaining path qualify.
def path_identity(old, new):
    a, b = map(urlsplit, (old, new))
    if (
        a.scheme != "https"
        or a.netloc != b.netloc
        or b.scheme != a.scheme
        or any((a.query, b.query, a.fragment, b.fragment))
    ):
        return False

    def path(u):
        return re.sub(r"^/departments/", "/", u.path).rstrip("/")

    if not b.path.startswith("/departments/"):
        return False
    left, right = path(a).split("/"), path(b).split("/")
    return (
        len(left) >= 3
        and len(left) == len(right)
        and left[2:] == right[2:]
        and bool(re.fullmatch("[a-z0-9]+(?:-[a-z0-9]+)*", left[1]))
        and left[1].replace("-", "") == right[1].replace("-", "")
    )


LINKS = text("""SELECT DISTINCT v.id,v.title,r.source_id,r.url,e.chunk_id
FROM kb_version d JOIN kb_version v ON v.document_id=d.document_id
JOIN kb_resource r ON r.id=v.resource_id
JOIN kb_evidence e ON e.version_id=v.id AND e.active
JOIN kb_evidence t ON t.version_id=d.id AND t.active AND t.chunk_id=e.chunk_id
AND t.section IS NOT DISTINCT FROM e.section AND t.page IS NOT DISTINCT FROM e.page
AND t.table_no IS NOT DISTINCT FROM e.table_no AND t.row_no IS NOT DISTINCT FROM e.row_no
WHERE d.active AND v.active AND d.id=:version AND v.id<>d.id AND v.final_url=:url
AND v.review_status=d.review_status AND v.academic_year IS NOT DISTINCT FROM d.academic_year
AND e.chunk_id=ANY(:ids) LIMIT 65""")


class LineageNavigator(ClauseNavigator):
    def read_section(self, conn, entry, specific):
        rows = super().read_section(conn, entry, specific)
        if (
            rows
            and self.audit.get("aliases_removed")
            and entry.source == "MMCOE"
            and entry.final_url == entry.url
        ):
            links = conn.execute(
                LINKS,
                {
                    "version": entry.version,
                    "url": entry.url,
                    "ids": [r.id for r in rows],
                },
            ).all()
            if len(links) <= 64:
                for x in links:
                    if (
                        x.source_id == entry.source
                        and official_url(x.url, x.source_id)
                        and path_identity(x.url, entry.url)
                        and title_key(x.title) == title_key(entry.title)
                    ):
                        self.redirects.setdefault(
                            (entry.version, x.chunk_id), set()
                        ).add(fingerprint(x.id))
        return rows

    def cite(self, e, label, body, row):
        super().cite(e, label, body, row)
        if self.audit.get("binding_rejected"):
            return
        direct = row.citations[0].version
        aliases = self.redirects.get((direct, row.id))
        if aliases:
            self.audit.setdefault("locations", []).append(
                [fingerprint(direct), fingerprint(row.id), sorted(aliases)]
            )

    def orchestrate(self, e, p, intents, query, *, plan=None):
        self.redirects = {}
        try:
            result = super().orchestrate(e, p, intents, query, plan=plan)
            # Do not ask the user to repeat a year already provided.
            if (
                result
                and self.audit.get("reason") == "ambiguous"
                and not e.blocks
                and not e.outages
                and p.year
                and not p.branches
                and not p.programme
            ):
                self.audit["missing_scope"] = "department or programme"
                return ["Which department or programme do you mean?"]
            return result
        finally:
            self.redirects.clear()
