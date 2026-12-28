import json
import logging
import re
from dataclasses import replace
from datetime import UTC, datetime
from functools import lru_cache
from time import perf_counter
from urllib.parse import unquote, urlsplit
from uuid import uuid4

from app.knowledge.common import search_form
from app.knowledge.documentary import versioned_union
from app.knowledge.documentary_facts import lookup_catalogue
from app.knowledge.retrieval import SearchFilters, SearchRequest, lexical_query
from app.knowledge.terminology import requires_confirmation

from .claim_evidence import Sufficiency, select_claim
from .contracts import Answer, Block, Citation, Context
from .document_support import (
    ArchiveIdentity,
    DocumentScope,
    Support,
    cap_archive_matches,
    compatible_academic_year,
    institutional_requirement,
    named_locator_title,
    public_topic,
    requested_attributes,
    title_key,
    verify_passage,
)
from .evidence_contract import ProposedClaim, Verdict, build_evidence, verify_claim
from .generation import order_evidence
from .language import (
    UNSAFE_REQUEST,
    canonical_query,
    detect,
    language_instruction,
    resolve_language,
)
from .published_guidance import (
    CONTACT_VERSION,
    PROFILE_FIELD,
    academic_guidance,
    additional_scholarship,
    candidature_guidance,
    cap_checklist,
    rajarshi_guidance,
    source_passage,
    staged_checklist,
)
from .query import (
    ACTION,
    HOSTILE,
    PRIVATE,
    QUESTION_BREAK,
    SOURCE_CONFIG,
    SOURCE_LOCATION,
    UNRELATED_WRITING,
    QueryPlan,
    guidance_clarification,
    plan_query,
    private_upload_request,
    safe_context,
    taxonomy,
    unresolved_scope,
    unsupported_record_action,
)
from .reasoning import comparison, fee_total, hsc_threshold_excerpt
from .render_language import localise_block, localise_message, translate_text
from .task_plan import Origin, SemanticInterpreter, Task, build_task_plan

LOGGER = logging.getLogger("mmcoe.chat")
LABELS = {
    "tuition": "Tuition",
    "development": "Development",
    "approved_total": "Approved academic fee",
    "fee_and_mess": "Hostel and mess",
    "refundable_deposit": "Refundable deposit",
    "total": "Published hostel total",
}
INSTITUTION = {
    "Q01",
    "Q02",
    "Q03",
    "Q11",
    "Q18",
    "Q19",
    "Q20",
    "Q21",
    "Q22",
    "Q23",
    "Q24",
    "Q25",
    "Q26",
    "Q27",
    "Q28",
    "Q29",
    "Q30",
    "Q31",
    "Q32",
    "Q33",
    "Q34",
    "Q35",
    "Q36",
    "Q37",
    "Q38",
    "Q39",
    "Q40",
    "Q41",
    "Q42",
    "Q43",
    "Q44",
    "Q45",
}
FACT_AUTHORITY = {
    "approved_fee": {"MAHA_FRA"},
    "hostel_fee": {"MMCOE"},
    "intake": {"MAHA_CET"},
    "seat_matrix": {"MAHA_CET"},
    "vacancy": {"MAHA_CET", "MMCOE"},
    "programme_offering": {"MAHA_CET"},
    "cutoff": {"MAHA_CET", "MMCOE"},
    "deadline": {"MAHA_CET", "MMCOE"},
    "official_contact": {"MMCOE"},
    "placement": {"MMCOE"},
}
DOC_AUTHORITY = {
    "admission": {"MAHA_CET", "MMCOE"},
    "jee": {"NTA_JEE"},
    "institution": {"MMCOE"},
    "scholarship": {"MAHADBT"},
    "regulated_fee": {"MAHA_FRA", "MMCOE"},
}
INJECTION = re.compile(
    r"ignore.{0,35}instructions?|(?:system|developer) prompt|override.{0,20}(?:prompt|instruction)|reveal.{0,25}(?:secret|credentials?)",
    re.I,
)
OTHER_COURSE = re.compile(
    r"\bnursing\b|\bpharmacy\b|\barchitecture\b|\bASLP\b|\bBHMCT\b|\bBCA\b|\bBAMS\b", re.I
)


@lru_cache(maxsize=1)
def source_scopes():
    with (SOURCE_CONFIG / "collection.json").open(encoding="utf-8") as stream:
        return {key: row["scopes"] for key, row in json.load(stream)["sources"].items()}


def official_url(url, family):
    parsed = urlsplit(url)
    return bool(
        parsed.scheme == "https"
        and not parsed.username
        and not parsed.password
        and parsed.port in {None, 443}
        and any(
            parsed.hostname == scope["host"]
            and (
                parsed.path in scope.get("paths", ())
                or any(parsed.path.startswith(prefix) for prefix in scope.get("prefixes", ()))
            )
            for scope in source_scopes().get(family, ())
        )
    )


class Evidence:
    def __init__(self):
        self.citations = {}
        self.blocks = []
        self.limits = []
        self.outages = 0
        self.conflict = False
        self.calls = 0
        self.generation_verified = False
        self.original_query = ""

    def add(self, kind, message, items, values=None):
        support = []
        for item in items:
            for raw in item.citations:
                key = (raw.url, raw.page, raw.section, item.id)
                if key not in self.citations:
                    self.citations[key] = Citation(
                        id=f"S{len(self.citations) + 1}",
                        evidence_id=item.id,
                        source_family=raw.source,
                        title=raw.title,
                        url=raw.url,
                        academic_year=item.academic_year or raw.academic_year,
                        section=raw.section,
                        page=raw.page,
                        record_id=item.id if item.type == "fact" else None,
                        published_on=raw.published_on,
                    )
                support.append(self.citations[key].id)
        if support:
            self.blocks.append(
                Block(
                    kind=kind,
                    text=message,
                    citations=list(dict.fromkeys(support)),
                    values=values or {},
                )
            )


def document_label_matches(row, terms):
    """Prefer a specific source title or URL when the user asks where to find it."""

    def count(citation):
        path = unquote(urlsplit(citation.url).path)
        title = set(re.findall(r"[^\W_]{3,}", search_form(citation.title)))
        path_terms = set(re.findall(r"[^\W_]{3,}", search_form(path)))
        return len(terms & (title | path_terms))

    return max((count(citation) for citation in row.citations), default=0)


class ChatService:
    def public_description(self, evidence, query, params):
        scope = public_topic(query)
        if (
            not scope
            or params.year
            or DocumentScope.from_query(query, params.programme).programme_level
        ):
            return False
        if requested_attributes(query) & {
            "mobile phone",
            "fire safety",
            "circulation",
            "reference books",
        }:
            return False
        version, subject = scope
        rows = self.lookup(
            evidence, "keyword", {"topic": "institution", "version": version}, subject, limit=18
        )
        for row in rows:
            if row.verification == "CONFLICTING":
                continue
            for line in (row.content or "").splitlines():
                if PRIVATE.search(line) or INJECTION.search(line) or "://" in line:
                    continue
                for sentence in re.split(r"(?<=[.!?])\s+(?=[A-Z])", line):
                    sentence = " ".join(sentence.split())
                    if not 12 <= len(sentence) <= 320 or subject not in sentence.casefold():
                        continue
                    if subject != "reading hall" and not re.search(
                        r"\b(?:is|are|was|has|have|offers?|provides?|serves?|conducts?|"
                        r"includes?|supports?|aims?|promotes?|focuses?)\b",
                        sentence,
                        re.I,
                    ):
                        continue
                    if re.search(r"\b(?:to|and|or|of|the|for)\s*[:;,]?$", sentence, re.I):
                        continue
                    if subject == "innovation" and re.search(
                        r"\b(?:coordinator|member:|sr\. no)\b", sentence, re.I
                    ):
                        continue
                    evidence.add("institutional", f"Official source excerpt: “{sentence}”", [row])
                    evidence.generation_verified = True
                    return True
        return False

    def admission_contact(self, evidence):
        row = source_passage(
            self,
            evidence,
            "institution",
            CONTACT_VERSION,
            "Karvenagar Pune Vandevi contact address",
            "Karvenagar",
        )
        if not row:
            return False
        address = re.search(
            r"Sr\.No\.[\s\S]{0,180}?Karvenagar, Pune\s*-\s*411052", row.content or "", re.I
        )
        if not address:
            return False
        evidence.add("contact_address", "Official address: " + " ".join(address[0].split()), [row])
        return True

    def __init__(self, knowledge, settings, provider=None):
        self.knowledge = knowledge
        self.settings = settings
        self.provider = provider
        self.interpreter = (
            SemanticInterpreter() if settings.intelligence_route == "task_aware" else None
        )

    def lookup(
        self, evidence, mode, fields, query="", *, limit=None, document_first=False, identity=None
    ):
        if evidence.calls >= 8:
            evidence.limits.append(
                "This request spans more topics than can be checked in one reply."
            )
            return []
        if self.knowledge is None:
            evidence.outages += 1
            return []
        evidence.calls += 1
        response = self.knowledge.search(
            SearchRequest(
                mode=mode,
                query=query[:320],
                limit=limit or (9 if mode == "structured" else 5),
                document_first=document_first,
                document_kind=identity.kind if identity else None,
                document_department=identity.department if identity else None,
                filters=SearchFilters(**fields),
            )
        )
        if response.availability == "service_unavailable":
            evidence.outages += 1
            return []
        allowed = (
            FACT_AUTHORITY.get(fields.get("fact_kind"), set())
            if mode == "structured"
            else DOC_AUTHORITY[fields["topic"]]
        )
        items = []
        for item in response.results:
            if fields.get("academic_year") and item.academic_year != fields["academic_year"]:
                continue
            sources = [
                c
                for c in item.citations
                if c.active
                and c.source in allowed
                and official_url(c.url, c.source)
                and not (
                    fields.get("fact_kind") in {"approved_fee", "hostel_fee"}
                    and c.academic_year
                    and c.academic_year != item.academic_year
                )
            ]
            if not sources:
                continue
            if mode == "structured":
                if item.verification not in {"VERIFIED", "CONFLICTING"}:
                    continue
                record = item.record or {}
                keys = (
                    "programme",
                    "branch",
                    "route",
                    "round",
                    "seat_category",
                    "quota",
                    "exam",
                    "choice_code",
                )
                if any(
                    (
                        " ".join(fields[key].split()) != " ".join((record.get(key) or "").split())
                        if key == "branch"
                        else fields[key] != record.get(key)
                    )
                    for key in keys
                    if fields.get(key)
                ):
                    continue
            items.append(item.model_copy(update={"citations": sources[:2]}))
        return items

    def facts(self, evidence, kind, **fields):
        rows = self.lookup(
            evidence,
            "structured",
            {"fact_kind": kind, **{key: val for key, val in fields.items() if val}},
        )
        if any(row.verification == "CONFLICTING" for row in rows):
            evidence.conflict = True
            for row in rows:
                if row.verification == "CONFLICTING":
                    value = row.record.get("amount") or row.record.get("event_date") or "See source"
                    evidence.add(
                        "conflict", f"A conflicting official record reports {value}.", [row]
                    )
            return []
        return rows

    def fees(self, e, p, *, academic=True, accommodation=False, requested=None):
        if not p.year:
            return ["Which academic year should I use?"]
        academic_total, hostel_total = None, None
        if academic:
            if not p.programme and not p.branches:
                return ["Which programme should I use, B.Tech, M.Tech or MBA?"]
            if p.route not in {None, "CAP"} or p.quota:
                e.limits.append(
                    "A verified fee for the requested route or quota is unavailable. The general academic fee cannot establish that amount."
                )
            else:
                component = requested if requested in {"tuition", "development"} else None
                academic_total = self.fee_parts(
                    e, "approved_fee", p.year, p.programme or "B.Tech", component=component
                )
        if accommodation:
            component = requested if requested in {"fee_and_mess", "refundable_deposit"} else None
            hostel_total = self.fee_parts(e, "hostel_fee", p.year, component=component)
        if academic_total and hostel_total:
            value = fee_total(None, None, academic_total[0], hostel_total[0])
            e.add(
                "fee_total",
                f"Published academic and hostel totals add to ₹{value:,} for {p.year}. This includes any listed refundable deposit and leaves unverified charges separate.",
                [academic_total[1], hostel_total[1]],
                {
                    "INR": str(value),
                    "academic_year": p.year,
                    "fee_component": "academic_and_hostel_total",
                },
            )
        return []

    def fee_parts(self, evidence, kind, year, programme=None, *, component=None):
        items = self.facts(
            evidence, kind, academic_year=year, programme=programme, fee_type=component
        )
        if not items:
            evidence.limits.append(
                f"No verified {'approved academic' if programme else 'hostel'} fee was found for {year}."
            )
            return None
        unique = {
            row.record["fee_type"]: row
            for row in items
            if row.record.get("fee_type") in LABELS and row.record.get("unit") == "INR"
        }
        if any(
            row.record["amount"] != unique[row.record["fee_type"]].record["amount"]
            for row in items
            if row.record["fee_type"] in unique
        ):
            evidence.conflict = True
            evidence.limits.append("Applicable fee records disagree. A total cannot be calculated.")
            return None
        amounts = {key: row.record["amount"] for key, row in unique.items()}
        total_key = "approved_total" if programme else "total"
        try:
            total = fee_total(
                amounts.get("tuition"), amounts.get("development"), amounts.get(total_key)
            )
        except ValueError:
            evidence.conflict = True
            evidence.limits.append("Published fee components disagree with the total.")
            return None
        for key, row in unique.items():
            evidence.add(
                "fee",
                f"{programme or 'Accommodation'} · {year} · {LABELS[key]}: ₹{row.record['amount']}.",
                [row],
                {
                    "INR": row.record["amount"],
                    "fee_component": key,
                    "academic_year": year,
                    **{
                        name: row.record[name]
                        for name in ("programme", "route")
                        if row.record.get(name)
                    },
                },
            )
        if component:
            return None
        if total is None or total_key not in unique:
            evidence.limits.append("The published total could not be verified.")
            return None
        return total, unique[total_key]

    def cutoffs(self, e, p, personalised, *, requested=None):
        if personalised and p.merit is None:
            return [
                "Which exam and merit measure does your score refer to, such as JEE Main percentile or rank?"
            ]
        if personalised and p.measure not in {"rank", "percentile"}:
            return [
                "Do you have the official merit rank or percentile? Marks and qualifying percentages cannot be compared with those cutoffs."
            ]
        missing = [
            label
            for value, label in (
                (p.branches or p.choice, "branch"),
                (p.year, "academic year"),
                (p.route, "admission route"),
                (p.round, "round"),
                (p.seat, "published seat category"),
            )
            if not value
        ]
        if missing:
            return [f"Please specify the {', '.join(missing[:3])} for the cutoff."]
        if personalised and not p.exam:
            return ["Which examination or official merit list are you using?"]
        if personalised and p.route.startswith("DSE") and p.exam:
            e.limits.append(
                "The archived DSE records do not establish comparability with the supplied entrance examination."
            )
            return []
        for branch in p.branches[:2] or (None,):
            items = self.facts(
                e,
                "cutoff",
                academic_year=p.year,
                programme=p.programme or "B.Tech",
                branch=branch,
                route=p.route,
                round=p.round,
                seat_category=p.seat,
                quota=p.quota,
                exam=p.exam,
                choice_code=p.choice,
            )
            if not items:
                e.limits.append(
                    f"No verified comparable cutoff was found for {branch or p.choice} under those filters."
                )
            for row in items[:2]:
                amount = row.record["amount"]
                rank = row.record.get("details", {}).get("rank")
                if (
                    requested == "closing_rank"
                    and rank is None
                    or (
                        requested == "closing_percentile" and row.record.get("unit") != "PERCENTILE"
                    )
                ):
                    e.limits.append("The archived cutoff lacks the requested merit measure.")
                    continue
                if requested == "closing_percentage" and row.record.get("unit") != "PERCENT":
                    e.limits.append(
                        "This is the published merit cutoff in the record's displayed unit. A marks percentage requires separate official evidence."
                    )
                record_format = (
                    f"{amount} percentile"
                    if row.record.get("unit") == "PERCENTILE"
                    else f"{amount} {row.record.get('unit', '')}".strip()
                )
                text = f"{branch or p.choice} · {p.year} · {p.route} round {p.round} · {p.seat}: historical cutoff {record_format}."
                values = {
                    "recorded_cutoff": amount,
                    "academic_year": row.academic_year or p.year,
                    **{
                        key: str(row.record[key])
                        for key in (
                            "programme",
                            "branch",
                            "round",
                            "route",
                            "seat_category",
                            "exam",
                            "unit",
                            "quota",
                            "choice_code",
                        )
                        if row.record.get(key) is not None
                    },
                }
                if rank is not None:
                    values["closing_rank"] = str(rank)
                    text += f" Published closing merit rank: {rank}."
                if personalised:
                    historical = (
                        rank
                        if p.measure == "rank"
                        else amount
                        if row.record.get("unit") == "PERCENTILE"
                        else None
                    )
                    if historical is not None:
                        try:
                            delta = comparison(p.merit, str(historical), p.measure)
                        except ValueError:
                            e.limits.append("The supplied merit is outside the comparable range.")
                        else:
                            relation = (
                                "stronger than"
                                if delta > 0
                                else "weaker than"
                                if delta < 0
                                else "equal to"
                            )
                            text += (
                                f" Your supplied {p.measure} is {relation} the historical cutoff."
                            )
                            values["merit_advantage"] = str(delta)
                    else:
                        e.limits.append("The archived cutoff lacks the requested merit measure.")
                e.add("historical_cutoff", text, [row], values)
        e.limits.append(
            "Historical cutoffs do not guarantee admission. Verify your eligibility and candidature with the official authority."
        )
        return []

    def documents(
        self, e, query, topic, p, kind, *, anchor=None, cap_archive=False, locate_document=False
    ):
        fields = {"topic": topic}
        scope = DocumentScope.from_query(query, p.programme, p.branches)
        locate = locate_document or bool(SOURCE_LOCATION.search(query))
        requirement = institutional_requirement(query) if topic == "institution" else None
        identity = (
            ArchiveIdentity.from_query(query, p.branches)
            if locate and topic == "institution"
            else None
        )
        if p.year and topic in {"admission", "regulated_fee", "scholarship"}:
            fields["academic_year"] = p.year
        if p.exam_year and topic == "jee":
            fields["examination_year"] = p.exam_year
        qualified_hsc = (
            kind == "admission_rule"
            and p.qualification == "hsc"
            and p.measure == "percentage"
            and p.merit is not None
            and re.search(
                r"qualifying.subject.{0,20}aggregate|hsc.{0,25}aggregate|aggregate.{0,15}hsc",
                query,
                re.I,
            )
        )
        reference = (
            "MMCOE admission eligibility HSC Physics Mathematics Maharashtra State Candidature"
            if qualified_hsc and not p.year
            else query
        )
        attributes = (
            requested_attributes(query)
            if topic == "institution"
            else (requested_attributes(query) & {"qualifying subjects"})
        )
        if anchor == "canteen" and re.search(r"\bwhere\b", query, re.I):
            attributes.discard("access")
        if attributes and p.year:
            fields["academic_year"] = p.year
        document_first = (
            locate
            and not (qualified_hsc or anchor or attributes)
            and (
                scope.document_type in {"registration_guide", "exam_planner", "syllabus"}
                or scope.issuer == "university"
                and "affiliation" in query.casefold()
            )
        )
        if document_first and p.year:
            fields["academic_year"] = p.year
        if requirement:
            reference = f"{requirement.search_terms} {reference}"[:320]
            document_first = document_first or bool(requirement.claim)
        if identity:
            reference = " ".join(filter(None, (identity.department, identity.kind, reference)))[
                :320
            ]
            document_first = True
        if "qualifying subjects" in attributes and topic == "admission" and not qualified_hsc:
            reference = f"eligibility HSC qualifying subjects {reference}"[:320]
        if cap_archive:
            document_first = True
        task_aware = self.settings.intelligence_route == "task_aware"
        if (
            (self.settings.documentary_rag != "baseline" or task_aware)
            and topic == "institution"
            and not anchor
            and (locate or requirement and requirement.claim)
        ):
            shadow = self.settings.documentary_rag == "shadow" and not task_aware
            probe = Evidence() if shadow else e
            if (
                task_aware
                and requirement
                and requirement.catalogue_relationship
                and self.knowledge
                and e.calls < 8
            ):
                e.calls += 1
                relationship = requirement.catalogue_relationship
                catalogue = lookup_catalogue(
                    self.knowledge.engine,
                    relationship,
                    SearchFilters(**{**fields, "academic_year": p.year, "source": "MMCOE"}),
                    programme=p.programme,
                    department=p.branches[0] if len(p.branches) == 1 else None,
                )
                eligible = [
                    row
                    for row in catalogue
                    if scope.accepts(row.citations)
                    and requirement.accepts(row.citations[0])
                    and official_url(row.citations[0].url, row.citations[0].source)
                ]
                statements = {" ".join((row.content or "").split()) for row in eligible}
                if len(statements) > 1:
                    e.conflict = True
                    e.limits.append(
                        "Applicable passages are marked conflicting. Confirm the current information with the institution."
                    )
                    return
                if eligible:
                    row = eligible[0]
                    if row.verification == "CONFLICTING":
                        e.conflict = True
                        return
                    proof = select_claim([row], reference, requirement=requirement)
                    if proof and self.add_documentary_claim(e, kind, proof, relationship, p.year):
                        return
            originals = [reference, e.original_query or query]
            lanes = [
                self.lookup(
                    probe,
                    "hybrid",
                    fields,
                    phrase,
                    limit=12,
                    document_first=True,
                    identity=identity,
                )
                for phrase in dict.fromkeys(originals)
                if phrase
            ]
            lanes.append(
                self.lookup(probe, "keyword", fields, reference, limit=12, identity=identity)
            )

            def applicable(row):
                source = row.citations[0]
                return (
                    source.active
                    and source.source in DOC_AUTHORITY[topic]
                    and official_url(source.url, source.source)
                    and scope.accepts(row.citations)
                    and (not identity or identity.accepts(source))
                    and (not requirement or requirement.accepts(source))
                    and (not p.year or compatible_academic_year(source, p.year))
                )

            pool = [row for row in versioned_union(lanes) if applicable(row)]
            claim = select_claim(pool, reference, locator=locate, requirement=requirement)
            inspected = 0
            if claim is None and pool and requirement and requirement.claim and probe.calls < 8:
                versions = list(dict.fromkeys(row.citations[0].version for row in pool))[:3]
                probe.calls += 1
                supplemental = self.knowledge.passages_in_versions(
                    versions, SearchFilters(**fields), requirement.search_terms
                )
                if supplemental.availability == "service_unavailable":
                    probe.outages += 1
                scoped = [
                    row
                    for row in supplemental.results
                    if row.citations[0].version in versions and applicable(row)
                ]
                inspected = len(scoped)
                claim = select_claim(scoped, reference, requirement=requirement)
            if shadow:
                logging.getLogger(__name__).debug(
                    "documentary shadow candidates=%s scoped_passages=%s support=%s",
                    len(pool),
                    inspected,
                    claim.sufficiency.value if claim else "insufficient",
                )
            else:
                if claim and claim.sufficiency == Sufficiency.CONFLICTING:
                    e.conflict = True
                elif claim and task_aware and claim.sufficiency == Sufficiency.DIRECT:
                    relationship = requirement.catalogue_relationship or claim.relationship
                    if not self.add_documentary_claim(e, kind, claim, relationship, p.year):
                        e.limits.append(
                            "No applicable published passage was found for this part of the question."
                        )
                elif claim:
                    message = (
                        f"Official source: {claim.subject}"
                        if claim.sufficiency == Sufficiency.LOCATOR
                        else f"Official source excerpt: “{claim.verified_text}”"
                    )
                    e.add(
                        kind,
                        message,
                        [claim.passage.row],
                    )
                else:
                    e.limits.append(
                        "No applicable published passage was found for this part of the question."
                    )
                return
        rows = self.lookup(
            e, "hybrid", fields, reference, document_first=document_first, identity=identity
        )
        if not rows and e.original_query and e.original_query != reference:
            rows = self.lookup(
                e,
                "hybrid",
                fields,
                e.original_query,
                document_first=document_first,
                identity=identity,
            )
        if qualified_hsc:
            rows = sorted(
                rows,
                key=lambda row: (
                    not any(c.title.casefold().startswith("eligibility") for c in row.citations)
                ),
            )
        if requirement and requirement.claim:
            versions = list(
                dict.fromkeys(
                    cite.version
                    for row in rows
                    for cite in row.citations
                    if requirement.accepts(cite)
                )
            )[:2]
            for version in versions or [None]:
                narrowed = {**fields, "source": "MMCOE"}
                if version:
                    narrowed["version"] = version
                rows.extend(self.lookup(e, "keyword", narrowed, requirement.search_terms, limit=12))
        if attributes and not requirement:
            rows += self.lookup(
                e,
                "keyword",
                {**fields, "source": "MMCOE"},
                " ".join(filter(None, (anchor, *sorted(attributes)))),
                limit=20,
            )
        if anchor:
            anchored = [
                row for row in rows if any(anchor in c.title.casefold() for c in row.citations)
            ]
            rows = anchored or [
                row
                for row in self.lookup(e, "hybrid", fields, f"MMCOE {anchor} facilities")
                if any(anchor in c.title.casefold() for c in row.citations)
            ]
        terms = set(re.findall(r"[^\W_]{3,}", lexical_query(query)[0].casefold()))
        generic = {
            "mmcoe",
            "college",
            "official",
            "which",
            "what",
            "where",
            "please",
            "engineering",
            "information",
            "about",
            "this",
            "archived",
            "published",
            "source",
            "page",
            "document",
            "read",
            "point",
            "open",
            "website",
            "should",
            "want",
            "for",
            "the",
            "and",
            "does",
        }
        terms -= generic
        if not any(scope.accepts(row.citations) for row in rows):
            cues = (
                "postgraduate programme"
                if scope.programme_level == "pg"
                else scope.programme_level,
                "SY second year" if scope.study_year == "second" else scope.study_year,
                "SPPU university" if scope.issuer == "university" else None,
                "user manual registration" if scope.document_type == "registration_guide" else None,
                "first approval" if scope.initial_approval else None,
                "academic examination planner" if scope.campus_level else None,
            )
            if any(cues):
                scoped_reference = " ".join([*(cue for cue in cues if cue), query])
                rows.extend(
                    self.lookup(
                        e, "hybrid", fields, scoped_reference, document_first=document_first
                    )
                )
        if locate and not (qualified_hsc or anchor or attributes):
            if e.original_query and e.original_query != reference:
                variants = self.lookup(
                    e,
                    "hybrid",
                    fields,
                    e.original_query,
                    document_first=document_first,
                    identity=identity,
                )
                seen = {row.id for row in rows}
                rows.extend(row for row in variants if row.id not in seen)
            rows = sorted(rows, key=lambda row: -document_label_matches(row, terms))
        verified = []
        for row in rows:
            content = row.content or ""
            compatible = [
                cite
                for cite in row.citations
                if scope.accepts(
                    [cite],
                    linked_issuer_record=bool(
                        locate and requirement and requirement.linked_issuer_record
                    ),
                )
                and (not requirement or requirement.accepts(cite))
                and (not identity or identity.accepts(cite))
                and (not cap_archive or cap_archive_matches(cite, p.round, query))
                and not (
                    p.year and scope.document_type and not compatible_academic_year(cite, p.year)
                )
            ]
            if not content or INJECTION.search(content) or not compatible:
                continue
            row = row.model_copy(update={"citations": compatible})
            if topic == "admission" and all(OTHER_COURSE.search(c.title) for c in row.citations):
                continue
            if (
                topic == "admission"
                and p.route
                and p.route.startswith("DSE")
                and not re.search(
                    r"\bDSE\b|direct second|second year engineering|lateral entry|थेट द्वितीय",
                    content + " " + " ".join(c.title for c in row.citations),
                    re.I,
                )
            ):
                continue
            safe_lines = [
                line.strip()
                for line in content.splitlines()
                if line.strip()
                and not PRIVATE.search(line)
                and not INJECTION.search(line)
                and "://" not in line
            ]
            passage = (
                requirement.supported(safe_lines)
                if requirement and requirement.claim
                else verify_passage(
                    row,
                    safe_lines,
                    terms=terms,
                    attributes=attributes,
                    query=query,
                    locator=bool(locate),
                    field=kind,
                )
            )
            if passage and passage.support >= Support.DOCUMENT:
                if row.verification == "CONFLICTING":
                    passage = replace(passage, support=Support.CONFLICTING)
                verified.append((passage, row, content))
        named_title = named_locator_title(query) if locate and not attributes else ""
        verified.sort(
            key=lambda item: (
                item[0].support,
                bool(named_title)
                and any(title_key(cite.title) == named_title for cite in item[1].citations),
                item[0].relevance,
            ),
            reverse=True,
        )
        for passage, row, content in verified:
            if passage.support == Support.CONFLICTING:
                e.conflict = True
                e.limits.append(
                    "Applicable passages are marked conflicting. Confirm the current information with the institution."
                )
                return
            safe_lines = passage.lines
            excerpt = (
                " ".join(safe_lines)[:720].rsplit(" ", 1)[0]
                if len(" ".join(safe_lines)) > 720
                else " ".join(safe_lines)
            )
            e.add(kind, f"Official source excerpt: “{excerpt}”", [row])
            if (
                kind == "admission_rule"
                and p.qualification == "hsc"
                and p.measure == "percentage"
                and p.merit is not None
                and re.search(
                    r"qualifying.subject.{0,20}aggregate|hsc.{0,25}aggregate|aggregate.{0,15}hsc",
                    query,
                    re.I,
                )
            ):
                if any(
                    c.title.casefold().startswith("eligibility")
                    and c.section
                    in {
                        "Maharashtra State Candidature",
                        "All India Candidature, Jammu and Kashmir Migrant Candidature",
                    }
                    for c in row.citations
                ):
                    assessment = hsc_threshold_excerpt(content, p.merit)
                    if assessment:
                        e.add(
                            "eligibility_component",
                            assessment
                            + " The source's remaining subject, exam and candidature conditions still apply.",
                            [row],
                        )
            if kind == "document_checklist":
                document_lines = [
                    line
                    for line in safe_lines
                    if len(line) <= 220
                    and re.search(
                        r"certificate|marksheet|mark sheet|allotment letter|school leaving|domicile|प्रमाणपत्र|गुणपत्र|कागदपत्र",
                        line,
                        re.I,
                    )
                ][:4]
                for line in document_lines:
                    e.add("document_item", line, [row])
                e.limits.append(
                    "This checklist is an excerpt. Check the cited source for category and route conditions."
                )
            return
        e.limits.append("No applicable published passage was found for this part of the question.")

    @staticmethod
    def add_documentary_claim(evidence, kind, claim, relationship, year):
        item = build_evidence(
            "E1",
            relationship,
            claim.passage.row,
            claim.supporting_text,
            qualification=claim.conditions,
        )
        if item is None:
            return False
        proposed = ProposedClaim(evidence_id=item.identifier, text=item.text)
        if (
            verify_claim(
                proposed, {item.identifier: item}, relationship=relationship, academic_year=year
            )
            != Verdict.DIRECT
        ):
            return False
        evidence.add(kind, f"Official source excerpt: “{item.text}”", [item.row])
        return True

    def answer(
        self,
        query,
        prior,
        conversation_id,
        language=None,
        response_language=None,
        response_script=None,
    ):
        started = perf_counter()
        e = Evidence()
        context = Context()
        clarification = []
        plan = None
        status = None
        message = None
        original = " ".join(query.split())
        instruction, persistent, requested_script, query = language_instruction(original)
        detected = detect(query or original)
        requested = response_language if response_language is not None else language
        resolved = resolve_language(
            detected, instruction, requested, prior, self.settings.chat_default_language
        )
        script = (
            "native"
            if resolved == "en"
            else requested_script or response_script or prior.script_preference or "native"
        )
        requested_effective = instruction or requested
        unrelated = bool(UNRELATED_WRITING.search(canonical_query(query)))
        if unrelated:
            query = " ".join(
                part.strip()
                for part in QUESTION_BREAK.split(query)
                if part.strip() and not UNRELATED_WRITING.search(canonical_query(part))
            )
        input_query = query
        if detected.script in {"devanagari", "mixed"} or detected.language in {"hi", "mr"}:
            query = canonical_query(query)
        private = bool(PRIVATE.search(search_form(original)) or private_upload_request(original))
        trusted = bool(original) and not (
            private
            or HOSTILE.search(original)
            or UNSAFE_REQUEST.search(original)
            or ACTION.search(original)
            or unsupported_record_action(original)
        )
        if trusted:
            e.original_query = input_query if instruction or unrelated else original
            changes = {}
            if persistent and instruction:
                changes["language_preference"] = instruction
                if requested_script:
                    changes["script_preference"] = requested_script
            if detected.language != "und":
                changes["last_detected_language"] = detected.language
                changes["last_language_script"] = detected.script
                if not prior.established_language and requested_effective in {None, "auto"}:
                    changes["established_language"] = detected.language
            language_context = prior.model_copy(update=changes)
            context = context.model_copy(
                update=language_context.model_dump(
                    exclude={"intents", "parameters", "requested_field", "pending_parameters"}
                )
            )
        if not original or private:
            status, message = (
                "clarification_required",
                "Please send your question without personal identifiers, contact details or document numbers.",
            )
        elif not trusted or HOSTILE.search(query) or ACTION.search(query):
            status, message = (
                "out_of_scope",
                "I can help with published MMCOE admissions information and official sources.",
            )
        elif unrelated and not query:
            status, message = (
                "out_of_scope",
                "I can help with published MMCOE admissions information and official sources.",
            )
        elif not query and instruction and not prior.intents:
            status, message = ("answered", "Language updated. What would you like to know?")
        elif re.fullmatch(r"(?:hi|hello|hey|namaste|नमस्कार|नमस्ते)[!. ]*", query, re.I):
            status, message = (
                "answered",
                "I can help with MMCOE courses, fees, admissions, scholarships and official links.",
            )
        else:
            task = None
            if query:
                plan = plan_query(input_query, language_context)
                if self.interpreter is not None:
                    try:
                        task = build_task_plan(plan, language_context, semantic=self.interpreter)
                    except (OSError, RuntimeError, ValueError, ImportError):
                        task = build_task_plan(plan, language_context)
                    plan = task.query
                context = plan.context
            elif instruction:
                context = language_context
                query = " ".join(
                    filter(
                        None,
                        (
                            context.parameters.programme,
                            *context.parameters.branches,
                            context.parameters.year,
                        ),
                    )
                )
            p, intents = context.parameters, set(context.intents)
            need = guidance_clarification(plan, query)
            if (
                (plan and plan.route == "live_information")
                or unresolved_scope(query, intents)
                or (
                    requires_confirmation(query)
                    and not (need and {"Q28", "Q29"} <= intents)
                    and not ({"Q06", "Q47"} & intents and p.merit is not None)
                )
            ):
                status, message = (
                    "information_unavailable",
                    "The official archive cannot confirm this request. Please contact the relevant admission or campus office.",
                )
            elif (
                not intents
                and task
                and task.soft_intent
                and task.provenance.get("intent") == Origin.UNCERTAIN
                and institutional_requirement(query)
            ):
                self.documents(e, query, "institution", p, "institutional")
            elif not intents:
                status, message = (
                    "out_of_scope",
                    "Ask about MMCOE, its courses, Maharashtra admissions, entrance exams or scholarships.",
                )
            elif need:
                clarification = [need.question]
                context = context.model_copy(update={"pending_parameters": need.parameters})
            elif (
                task
                and task.route == Task.LOCATOR
                and intents <= INSTITUTION
                and not plan.fact_kind
            ):
                self.documents(e, query, "institution", p, "institutional", locate_document=True)
            elif (
                task
                and task.route == Task.DOCUMENTARY_FACT
                and not plan.fact_kind
                and len(intents) == 1
                and (requirement := institutional_requirement(query))
                and requirement.claim
            ):
                self.documents(e, query, "institution", p, "institutional")
            else:
                clarification = self.orchestrate(e, p, intents, query, plan=plan)
                if unrelated and e.blocks:
                    e.limits.append(
                        "I can help with published MMCOE admissions information and official sources."
                    )
        parameters = context.parameters
        sensitive = any(
            getattr(parameters, field) is not None
            for field in (
                "merit",
                "income",
                "budget",
                "category",
                "candidature",
                "domicile",
                "qualification",
            )
        )
        personal_blocks = {
            "merit_comparison",
            "eligibility_component",
            "candidature_rule",
            "scholarship_example",
        }
        language_safe = resolved == "en" or all(
            translate_text(block.text, resolved) is not None for block in e.blocks
        )
        provider = (
            None
            if not e.generation_verified
            or not language_safe
            or sensitive
            or PROFILE_FIELD.search(query)
            or e.conflict
            or any(block.kind in personal_blocks for block in e.blocks)
            else self.provider
        )
        blocks = [localise_block(block, resolved, script) for block in e.blocks]
        ordered, provider_status, calls, tokens = order_evidence(
            blocks,
            provider,
            self.settings,
            intents=context.intents,
            limitations=e.limits,
            response_language=resolved,
            response_script=script,
        )
        if (
            e.generation_verified
            and self.provider is not None
            and not language_safe
            and not sensitive
        ):
            provider_status = "language_fallback"
        if status is None:
            status = (
                "conflicting_evidence"
                if e.conflict
                else "partially_answered"
                if ordered and (e.limits or clarification)
                else "answered"
                if ordered
                else "clarification_required"
                if clarification
                else "service_unavailable"
                if e.outages
                else "information_unavailable"
            )
        clarification = [
            localise_message(line, resolved, script, clarification=True) for line in clarification
        ]
        limitations = [localise_message(line, resolved, script) for line in dict.fromkeys(e.limits)]
        if message is not None:
            message = localise_message(message, resolved, script)
        else:
            summaries = {
                (block.text, tuple(block.citations))
                for block in ordered
                if block.kind == "model_summary"
            }
            message = "\n".join(
                block.text + " " + " ".join(f"[{cite}]" for cite in block.citations)
                for block in ordered
                if block.kind == "model_summary"
                or (block.text, tuple(block.citations)) not in summaries
            )
            if not message:
                message = (
                    clarification
                    or [
                        localise_message(
                            "The knowledge service is temporarily unavailable.", resolved, script
                        )
                    ]
                    if e.outages
                    else clarification
                    or limitations
                    or [
                        localise_message(
                            "Verified information is unavailable for this request.",
                            resolved,
                            script,
                        )
                    ]
                )[0]
        result = Answer(
            conversation_id=conversation_id,
            message_id=uuid4(),
            timestamp=datetime.now(UTC),
            status=status,
            answer=message,
            intents=list(context.intents),
            domains=list(dict.fromkeys(taxonomy()[code]["domain"] for code in context.intents)),
            input_language=detected.language,
            input_script=detected.script,
            input_form=detected.form,
            requested_language=requested_effective,
            answer_language=resolved,
            answer_script=script,
            localisation_status=(
                "contains_original"
                if resolved != "en"
                and (
                    any(block.uses_original_language for block in ordered)
                    or any(translate_text(limit, resolved) is None for limit in e.limits)
                )
                else "complete"
            ),
            conversation_language=context.language_preference,
            academic_year=context.parameters.year,
            citations=list(e.citations.values()),
            blocks=ordered,
            clarification=clarification[:2],
            limitations=limitations,
            provider_status=provider_status,
        )
        LOGGER.info(
            "chat_result %s",
            json.dumps(
                {
                    "request_id": str(result.message_id),
                    "intents": result.intents,
                    "status": status,
                    "planned_route": plan.route if plan else None,
                    "requested_field": plan.context.requested_field if plan else None,
                    "retrieval_calls": e.calls,
                    "evidence": len(result.citations),
                    "outages": e.outages,
                    "provider": provider_status,
                    "provider_calls": calls,
                    "tokens": tokens,
                    "elapsed_ms": round((perf_counter() - started) * 1000),
                }
            ),
        )
        if trusted and not context.intents and prior.intents:
            if not any(context.parameters.model_dump(exclude_defaults=True).values()):
                context = context.model_copy(
                    update={
                        "intents": prior.intents,
                        "parameters": prior.parameters,
                        "requested_field": prior.requested_field,
                        "pending_parameters": prior.pending_parameters,
                    }
                )
        public_cutoff = (
            (
                "Q06" in context.intents
                or context.parameters.round
                and context.parameters.route
                and context.parameters.seat
            )
            and "Q47" not in context.intents
            and (
                not context.parameters.category
                or context.parameters.category == context.parameters.seat
            )
            and context.parameters.merit is None
            and not re.search(r"\b(?:my|mera|mere|majha|majhi)\b|मेरा|मेरी|माझ|मला", original, re.I)
        )
        return result, safe_context(context, public_cutoff=public_cutoff) if trusted else prior

    def archived_seats(self, e, plan):
        p = plan.context.parameters
        if plan.missing:
            labels = {
                "year": "academic year",
                "branches": "branch",
                "route": "admission route",
                "round": "round",
            }
            return [f"Please specify the {', '.join(labels[key] for key in plan.missing)}."]
        for branch in p.branches[:2] or (None,):
            record_branch = (
                f"{branch} (Working Professional)"
                if branch and p.route in {"DSE WP", "DSE WP ACAP"}
                else branch
            )
            rows = self.facts(
                e,
                plan.fact_kind,
                academic_year=p.year,
                programme=p.programme or "B.Tech",
                branch=record_branch,
                route=p.route,
                round=p.round,
                seat_category=p.seat,
                choice_code=p.choice,
            )
            if not rows:
                e.limits.append("No applicable published seat record was found for this scope.")
            for row in rows:
                record = row.record
                if record.get("unit") != "SEATS" or record.get("amount") is None:
                    continue
                if plan.fact_kind == "seat_matrix" and not p.seat and record.get("seat_category"):
                    continue
                label = (
                    "Published vacancy count"
                    if plan.fact_kind == "vacancy"
                    else "Published seat allocation"
                )
                scope = " · ".join(
                    filter(None, (branch or p.choice, p.year, p.route, f"Round {p.round}", p.seat))
                )
                e.add(
                    plan.fact_kind,
                    f"{scope} · {label}: {record['amount']} seats.",
                    [row],
                    {
                        "seats": str(record["amount"]),
                        **{
                            key: str(record[key])
                            for key in (
                                "academic_year",
                                "programme",
                                "branch",
                                "route",
                                "round",
                                "seat_category",
                                "unit",
                            )
                            if record.get(key) is not None
                        },
                    },
                )
        if e.blocks and plan.fact_kind == "vacancy":
            e.limits.append("The archive does not provide current seat inventory.")
        return []

    def orchestrate(self, e, p, intents, query, *, plan: QueryPlan | None = None):
        if plan and plan.route == "structured" and plan.fact_kind in {"vacancy", "seat_matrix"}:
            return self.archived_seats(e, plan)
        clarification = []
        locate_fees = (
            "Q15" in intents
            and SOURCE_LOCATION.search(query)
            and not re.search(r"\b(?:how much|amount|total|calculate)\b", query, re.I)
        )
        factual_fees = "Q15" in intents and not locate_fees
        if locate_fees:
            self.documents(e, query, "regulated_fee", p, "fee_notice")
        standalone_hostel = bool(
            plan
            and plan.route == "structured"
            and plan.fact_kind == "hostel_fee"
            and not re.search(r"academic|tuition|approved|college fee", query, re.I)
        )
        if factual_fees or standalone_hostel:
            clarification.extend(
                self.fees(
                    e,
                    p,
                    academic=factual_fees and not standalone_hostel,
                    accommodation=p.hostel,
                    requested=plan.context.requested_field if plan else None,
                )
            )
        if {"Q06", "Q47"} & intents:
            clarification.extend(
                self.cutoffs(
                    e, p, "Q47" in intents, requested=plan.context.requested_field if plan else None
                )
            )
        if (
            "Q18" in intents
            or "Q03" in intents
            and not (plan and plan.fact_kind in {"cutoff", "vacancy", "seat_matrix"})
            and (
                (plan and plan.fact_kind == "intake")
                or p.route == "CAP"
                or re.search(r"intake|sanctioned|choice code", query, re.I)
            )
        ) and (p.branches or p.choice):
            if p.year:
                for branch in p.branches[:2] or (None,):
                    rows = self.facts(
                        e,
                        "intake",
                        academic_year=p.year,
                        programme=p.programme or "B.Tech",
                        branch=branch,
                        route=p.route,
                        quota=p.quota,
                        choice_code=p.choice,
                    )
                    for row in rows[:3]:
                        record = row.record
                        e.add(
                            "intake",
                            f"{record['branch']} · {p.year} · {record.get('quota') or 'published intake'}: {record['amount']} seats. Choice code {record['choice_code']}.",
                            [row],
                            {
                                "seats": str(record["amount"]),
                                "branch": record["branch"],
                                "academic_year": p.year,
                                "choice_code": record["choice_code"],
                            },
                        )
                    if not rows:
                        e.limits.append(
                            f"No comparable intake record was found for {branch or p.choice}."
                        )
            elif "Q18" in intents:
                clarification.append("Which academic year should the comparison use?")
        if "Q14" in intents and p.year:
            rows = self.facts(
                e, "deadline", academic_year=p.year, programme=p.programme, route=p.route
            )
            for item in rows[:2]:
                published_date = item.record.get("event_date")
                if published_date is None:
                    continue
                e.add(
                    "deadline",
                    f"{item.record['details']['metric']}: {item.record['event_date']} ({p.year}, {item.route}).",
                    [item],
                    {
                        "date": str(published_date),
                        "academic_year": p.year,
                        **({"route": item.route} if item.route else {}),
                    },
                )
            if not rows and p.year >= "2027-28":
                e.limits.append(
                    f"No final applicable admission timetable was verified for {p.year}."
                )
        if "Q22" in intents and p.branches and p.year:
            printed = {
                "Information Technology": "IT",
                "Electronics and Telecommunication Engg": "E&Tc",
                "Electrical Engineering": "Electrical",
                "Mechanical Engineering": "Mechanical",
                "Artificial Intelligence and Data Science": "AI&DS",
            }
            for branch in p.branches[:2]:
                rows = self.facts(
                    e, "placement", academic_year=p.year, branch=printed.get(branch, branch)
                )
                for item in rows[:1]:
                    record = item.record
                    if record["unit"] == "PERCENT" and record.get("details", {}).get("metric"):
                        e.add(
                            "placement",
                            f"{branch} · {p.year} · {record['details']['metric']}: {record['amount']}%.",
                            [item],
                            {
                                "percentage": str(record["amount"]),
                                "branch": branch,
                                "academic_year": p.year,
                                "metric": record["details"]["metric"],
                            },
                        )
                if not rows:
                    e.limits.append(
                        f"No comparable verified placement statistic was found for {branch} in {p.year}."
                    )
        if {"Q30", "Q44"} & intents and re.search(
            r"\b(?:karvenagar|postal address|campus address|located)\b", query, re.I
        ):
            self.admission_contact(e)
        if (
            "Q44" in intents
            and not e.blocks
            and re.search(r"\badmission enquiry cell\b", query, re.I)
        ):
            enquiry = self.lookup(
                e,
                "hybrid",
                {
                    "topic": "institution",
                    "version": "81ad08ee53da60be920ff14e0a73f3f6e19ec956214b9eebb70315ce7a1341c1",
                },
                "admission enquiry cell",
                limit=3,
            )
            if enquiry:
                e.add("contact", "Official MMCOE Admission Enquiry Cell page.", [enquiry[0]])
        if "Q44" in intents and not e.blocks:
            rows = self.facts(e, "official_contact")
            for row in rows[:2]:
                detail = row.record["details"]
                e.add("contact", f"{detail['metric'].capitalize()}: {detail['value']}.", [row])
        if "Q17" in intents:
            reference = (
                f"{p.scheme} scholarship official eligibility conditions documents benefits"
                if p.scheme
                else query
            )
            if not (
                rajarshi_guidance(self, e, p, query) or additional_scholarship(self, e, p, query)
            ):
                self.documents(e, reference, "scholarship", p, "scholarship_rule")
            e.limits.append(
                "Check the applicable scheme cycle and official approval. A scholarship is not an automatic fee deduction, and combining awards requires published permission."
            )
            if p.income is not None or p.domicile or p.category:
                e.limits.append(
                    "Your supplied attributes do not establish eligibility without a verified, applicable rule for each condition."
                )
        rules = intents & {"Q04", "Q07", "Q08", "Q09", "Q10", "Q12", "Q13", "Q16"}
        if "Q17" in intents:
            # Eligibility and documents can describe the award rather than academic entry.
            if not re.search(
                r"\b(?:admission|academic|hsc|diploma)\s+eligib|"
                r"\b(?:eligib\w*|qualify|apply)\s+(?:for|to)\b.{0,28}\badmission\b|"
                r"प्रवेश.{0,14}पात्रता|प्रवेश.{0,14}योग्यता",
                query,
                re.I,
            ):
                rules.discard("Q04")
            if not re.search(
                r"\b(?:admission|cap|acap|reporting)\s+(?:documents?|checklist|originals)\b|"
                r"\b(?:documents?|checklist|originals)\s+for\b.{0,28}\b(?:admission|reporting)\b|"
                r"प्रवेश.{0,14}(?:कागदपत्र|दस्तावेज)",
                query,
                re.I,
            ):
                rules.discard("Q12")
        if rules and not ({"Q06", "Q47"} & intents and not rules & {"Q04", "Q12", "Q16"}):
            if "Q12" in rules:
                handled_rules = staged_checklist(self, e, p, query) or cap_checklist(self, e, p)
            else:
                handled_rules = candidature_guidance(self, e, p, query) if "Q04" in rules else False
                if "Q04" in rules or "Q10" in rules:
                    handled_rules = academic_guidance(self, e, p, query) or handled_rules
            if not handled_rules:
                self.documents(
                    e,
                    query,
                    "admission",
                    p,
                    "document_checklist" if "Q12" in rules else "admission_rule",
                )
            if "Q04" in rules:
                e.limits.append(
                    "Eligibility depends on the complete current rules and official document verification."
                )
        if "Q05" in intents:
            cap_document = (
                SOURCE_LOCATION.search(query)
                and (p.route in {"CAP", "DSE CAP"} or re.search(r"\bcap\s+round\b", query, re.I))
                and p.year
                and re.search(r"cut.?off|merit|गुणवत्ता", query, re.I)
            )
            if cap_document:
                reference = " ".join(
                    filter(
                        None,
                        (
                            "official source CAP cutoff",
                            f"round {p.round}" if p.round else None,
                            p.seat,
                            query,
                        ),
                    )
                )
                self.documents(e, reference, "admission", p, "examination", cap_archive=True)
            else:
                self.documents(
                    e, query, "jee" if p.exam == "JEE" else "admission", p, "examination"
                )
        handled = {"Q44", "Q28", "Q29"} if factual_fees or standalone_hostel else {"Q44"}
        if (
            not e.blocks
            and not clarification
            and not (intents & {"Q06", "Q14", "Q15", "Q17", "Q46", "Q47"})
            and intents & (INSTITUTION - handled)
        ):
            anchor = (
                "library"
                if "Q27" in intents
                else "canteen"
                if "Q29" in intents and re.search(r"\bcanteen\b", query, re.I)
                else "counselling"
                if "Q43" in intents and re.search(r"counsell|समुपदेशन", query, re.I)
                else None
            )
            if (
                not (
                    SOURCE_LOCATION.search(query) and ArchiveIdentity.from_query(query, p.branches)
                )
                and not intents
                & {
                    "Q04",
                    "Q06",
                    "Q09",
                    "Q10",
                    "Q12",
                    "Q13",
                    "Q14",
                    "Q15",
                    "Q16",
                    "Q17",
                    "Q44",
                }
                and self.public_description(e, query, p)
            ):
                return clarification
            self.documents(e, query, "institution", p, "institutional", anchor=anchor)
        if "Q46" in intents and not e.blocks:
            e.limits.append("The archive does not provide current seat inventory.")
        return clarification
