"""Private protected checks using the same candidate and an isolated process."""

import json
import sys
from unittest.mock import patch

import check
from app.chat import evaluate, multilingual_evaluate, service
from app.knowledge.retrieval import KnowledgeService
from candidate import Candidate, SectionCandidate, classify, refined_form
from paired import HERE, rc

sys.path.insert(0, str(HERE.parent / "phase7j"))
import protected


def run(label):
    assert label in (
        "section",
        "trial",
        "scoped",
        "clauses",
        "review",
        "verified",
        "navigator",
        "scoped_nav",
        "edition_final",
        "title_scope",
        "directory",
        "portal",
        "evidence",
        "publication",
        "precise",
        "lineage",
        "indexes",
        "guide",
        "reader",
        "scope4",
        "links4",
        "cited4",
        "section4",
    )
    selected, detect = (
        (SectionCandidate, refined_form)
        if label == "section"
        else (Candidate, classify)
    )
    if label in (
        "scoped",
        "clauses",
        "review",
        "verified",
        "navigator",
        "scoped_nav",
        "edition_final",
        "title_scope",
        "directory",
        "portal",
        "evidence",
        "publication",
        "precise",
        "lineage",
        "indexes",
        "guide",
        "reader",
        "scope4",
        "links4",
        "cited4",
        "section4",
    ):
        from locator import ArchiveReview, Locator, Resolution, SectionReview

        if label == "clauses":
            Locator = Resolution
        elif label == "review":
            Locator = ArchiveReview
        elif label == "verified":
            Locator = SectionReview
        elif label == "navigator":
            from navigator import Navigator

            Locator = Navigator
        elif label == "scoped_nav":
            from navigator import ScopedNavigator

            Locator = ScopedNavigator
        elif label == "edition_final":
            from edition import EditionNavigator

            Locator = EditionNavigator
        elif label == "title_scope":
            from runtime import ReadyNavigator

            Locator = ReadyNavigator
        elif label == "directory":
            from directory_nav import DirectoryNavigator

            Locator = DirectoryNavigator
        elif label == "portal":
            from portal_nav import PortalNavigator

            Locator = PortalNavigator
        elif label == "evidence":
            from bound_nav import BoundNavigator

            Locator = BoundNavigator
        elif label == "publication":
            from publication import PublicationNavigator

            Locator = PublicationNavigator
        elif label == "precise":
            from precise import ClauseNavigator

            Locator = ClauseNavigator
        elif label == "lineage":
            from context_nav import LineageNavigator

            Locator = LineageNavigator
        elif label == "indexes":
            from public_index import IndexNavigator

            Locator = IndexNavigator
        elif label == "guide":
            from course_guide import GuideNavigator

            Locator = GuideNavigator
        elif label == "reader":
            from reader import Reader

            Locator = Reader
        elif label == "scope4":
            from scope4 import Scope as Locator
        elif label == "links4":
            from links4 import Links as Locator
        elif label == "cited4":
            from cited4 import Cited as Locator
        elif label == "section4":
            from cited4 import Section as Locator

        selected, detect = Locator, refined_form
    out = {}

    def save(_path, result):
        out.update(result)

    def record(original, phase):
        def wrapper(engine):
            data = original(engine)
            rows = data["results" if phase == 3 else "rows"]
            failures = []
            for i, r in enumerate(rows, 1):
                if phase == 3:
                    checks = r["checks"]
                else:
                    checks = {
                        k: r[k]
                        for k in (
                            "detected",
                            "detected_form",
                            "intent",
                            "language",
                            "parameter",
                            "factual",
                            "fully_localised",
                        )
                    }
                if not all(checks.values()):
                    failures.append([i, [k for k, v in checks.items() if not v]])
            out[f"p{phase}_mismatches"] = failures
            return data

        return wrapper

    with (
        patch.object(evaluate, "evaluate", record(evaluate.evaluate, 3)),
        patch.object(
            multilingual_evaluate,
            "deterministic",
            record(multilingual_evaluate.deterministic, 4),
        ),
        patch.object(service, "detect", detect),
        patch.object(KnowledgeService, "calls", [], create=True),
        patch.object(evaluate, "ChatService", selected),
        patch.object(multilingual_evaluate, "ChatService", selected),
        patch.object(check, "ChatService", selected),
        patch.object(protected, "save", save),
    ):
        assert rc.Settings().intelligence_route == "baseline"
        protected.main()
        focused = check.evaluate()
        out["focused"] = [focused["passed"], len(focused["rows"])]
        out["focused_failures"] = [x["id"] for x in focused["rows"] if x["errors"]]
        out["focused_p95"] = focused["p95"]
        out["route"] = "offline candidate on baseline"
        with (HERE / f"{label}-protected.json").open("x") as f:
            json.dump(out, f, indent=2)


if __name__ == "__main__":
    run(sys.argv[1])
