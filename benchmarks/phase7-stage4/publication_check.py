"""Named-file controls over already reviewed structured publications. Read only."""

import json
from unittest.mock import patch
from uuid import uuid4

from app.chat import service
from app.chat.contracts import Context, Parameters
from bound_nav import BoundNavigator
from candidate import refined_form
from precise import ClauseNavigator
from publication import LOOKUP, eligible
from replay import HERE, Capture, key, rc
from sqlalchemy import text


def run():
    db = rc.connect()
    out = []
    try:
        with db.connect() as conn:
            titles = (
                conn.execute(
                    text(
                        "SELECT title FROM kb_version WHERE active AND review_status='VERIFIED' ORDER BY title"
                    )
                )
                .scalars()
                .all()
            )
            assert titles
            for title in titles:
                rows = conn.execute(LOOKUP, {"title": title}).mappings().all()
                row = next(r for r in rows if eligible(r, Parameters()))
                for field, replacement in [
                    ("status", "UNVERIFIED"),
                    ("review_status", "UNVERIFIED"),
                    ("institute_code", "1111"),
                    ("fact_year", "2000-01"),
                    ("kind", "unknown"),
                    ("resolved_url", "https://example.com/"),
                ]:
                    assert not eligible({**row, field: replacement}, Parameters())
                for p in [
                    Parameters(year="2000-01"),
                    Parameters(programme="MBA"),
                    Parameters(branches=("Unrelated",)),
                    Parameters(route="unrelated"),
                ]:
                    assert not eligible(row, p)
                for lang, q in [
                    ("en", f"Where is the official MMCOE page for {title}?"),
                    ("hi", f"{title} का आधिकारिक लिंक बताइए"),
                    ("mr", f"{title} अधिकृत लिंक द्या"),
                ]:
                    case = {"version": key(row["version"]), "form": lang}
                    for label, cls in [
                        ("evidence", BoundNavigator),
                        ("precise", ClauseNavigator),
                    ]:
                        trace = Capture(db)
                        trace.items = []
                        trace.elapsed = 0
                        app = cls(trace, rc.Settings())
                        app.answer(q, Context(), str(uuid4()))
                        a = app.last_answer
                        ids = {
                            e.id
                            for e in trace.items
                            if any(c.version == row["version"] for c in e.citations)
                        }
                        case[label] = {
                            "status": a["status"],
                            "correct": any(
                                c["title"] == title
                                and c["url"] == row["url"]
                                and c["evidence_id"] in ids
                                for c in a["citations"]
                            ),
                        }
                    out.append(case)
                    print(case)
    finally:
        db.dispose()
    with (HERE / "precise-files.json").open("x") as f:
        json.dump(out, f, indent=2)


if __name__ == "__main__":
    with patch.object(service, "detect", refined_form):
        run()
