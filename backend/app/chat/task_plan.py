"""Typed task and provenance over the established admission parameter contract."""

import re
from dataclasses import dataclass, replace
from enum import StrEnum
from threading import Lock

from app.knowledge.embeddings import LocalEncoder

from .document_support import institutional_requirement
from .query import QueryPlan, taxonomy


class Task(StrEnum):
    STRUCTURED = "structured"
    LOCATOR = "locator"
    DOCUMENTARY_FACT = "documentary_fact"
    EXPLANATION = "explanation"
    CLARIFICATION = "clarification"
    UNAVAILABLE = "unavailable"
    RESTRICTED = "restricted"


class Origin(StrEnum):
    EXPLICIT = "explicit"
    INHERITED = "inherited"
    INFERRED = "inferred"
    UNCERTAIN = "uncertain"
    UNKNOWN = "unknown"
    CLEARED = "cleared"


@dataclass(frozen=True)
class SemanticHint:
    intent: str
    similarity: float
    margin: float


@dataclass(frozen=True)
class TaskPlan:
    route: Task
    query: QueryPlan
    provenance: dict[str, Origin]
    soft_intent: SemanticHint | None


class SemanticInterpreter:
    """Score the existing published taxonomy with the local multilingual encoder."""

    def __init__(self, encoder=None):
        self.encoder = encoder
        self.prototype = None
        self.lock = Lock()

    def rank(self, original, canonical):
        categories = taxonomy()
        if self.prototype is None:
            with self.lock:
                if self.prototype is None:
                    if self.encoder is None:
                        self.encoder = LocalEncoder()
                    labels = [
                        f"MMCOE student enquiry: {row['name']}" for row in categories.values()
                    ]
                    self.prototype = self.encoder.encode(labels, "passage")
        queries = self.encoder.encode(list(dict.fromkeys((original, canonical))), "query")
        ranked = sorted(
            (
                (
                    max(sum(a * b for a, b in zip(query, proto, strict=True)) for query in queries),
                    intent,
                )
                for intent, proto in zip(categories, self.prototype, strict=True)
            ),
            reverse=True,
        )
        first, second = ranked[:2]
        return SemanticHint(first[1], first[0], first[0] - second[0])


DEPENDENT_ON_PROGRAMME = frozenset(
    {"branches", "choice", "route", "round", "seat", "quota", "category"}
)
DEPENDENT_ON_YEAR = frozenset({"choice", "route", "round", "seat", "quota"})
INSTITUTIONAL_HINTS = frozenset({"Q01", "Q02", "Q23", "Q25", "Q27", "Q35", "Q45"})
LOCATOR_ACTION = re.compile(
    r"^\s*(?:please\s+)?(?:find|open|show|link|download|locate|point me to|give me)\b"
    r".{0,110}\b(?:page|document|notice|circular|report|link|resource|manual|brochure)\b",
    re.I,
)


def build_task_plan(plan, prior, *, semantic=None, restricted=False):
    """Use semantics only as a soft institutional hint; protect explicit lookup keys."""
    origins = {name: Origin.EXPLICIT for name in plan.explicit}
    origins.update({name: Origin.INHERITED for name in plan.inherited})
    origins.update({name: Origin.INFERRED for name in plan.inferred})
    origins.update({name: Origin.UNKNOWN for name in plan.missing})
    if restricted:
        return TaskPlan(Task.RESTRICTED, plan, origins, None)

    clear = set()
    if "programme" in plan.overridden:
        clear.update(DEPENDENT_ON_PROGRAMME)
    if "year" in plan.overridden:
        clear.update(DEPENDENT_ON_YEAR)
    clear -= set(plan.explicit)
    before = prior.parameters.model_dump(exclude_none=True, exclude_defaults=True)
    clear &= before.keys()
    if clear:
        params = plan.context.parameters
        defaults = type(params)()
        params = params.model_copy(update={field: getattr(defaults, field) for field in clear})
        missing = set(plan.missing)
        if plan.fact_kind in {"cutoff", "seat_matrix", "vacancy"}:
            missing.update(
                clear & {"route", "round", "seat" if plan.fact_kind == "cutoff" else "route"}
            )
        context = plan.context.model_copy(
            update={"parameters": params, "pending_parameters": tuple(sorted(missing))}
        )
        plan = replace(
            plan,
            context=context,
            missing=tuple(sorted(missing)),
            inherited=tuple(k for k in plan.inherited if k not in clear),
        )
        origins.update({name: Origin.CLEARED for name in clear})

    hint = None
    if (
        semantic
        and plan.route == "general"
        and not plan.context.intents
        and not any(before.values())
    ):
        hint = semantic.rank(plan.question, plan.normalized)
        if hint.intent in INSTITUTIONAL_HINTS and hint.similarity >= 0.86 and hint.margin >= 0.025:
            # Keep the semantic label as a preference for bounded institutional discovery.
            origins["intent"] = Origin.UNCERTAIN

    requirement = institutional_requirement(plan.normalized)
    if plan.route == "live_information":
        task = Task.UNAVAILABLE
    elif plan.route == "structured":
        task = Task.CLARIFICATION if plan.missing else Task.STRUCTURED
    elif (plan.route == "archive" or LOCATOR_ACTION.search(plan.normalized)) and not (
        requirement and requirement.claim
    ):
        task = Task.LOCATOR
    elif requirement and requirement.claim:
        task = Task.DOCUMENTARY_FACT
    elif len(plan.context.intents) > 1:
        task = Task.EXPLANATION
    else:
        task = Task.DOCUMENTARY_FACT
    return TaskPlan(task, plan, origins, hint)
