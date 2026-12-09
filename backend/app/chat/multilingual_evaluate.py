"""Reproduce the grouped Phase 4 evaluation against the retained local archive."""

import argparse
import json
import re
from collections import Counter
from statistics import median
from time import perf_counter
from uuid import uuid4

from app.core.settings import Settings
from app.ingestion.__main__ import DATA, save
from app.knowledge.__main__ import connect
from app.knowledge.retrieval import KnowledgeService

from .contracts import Context
from .language import DEVANAGARI
from .live_evaluate import MeteredProvider, verify_citations
from .multilingual_cases import FORMS, GROUPS, SAFETY
from .query import understand
from .service import ChatService

LIVE = (
    (
        "/facilities/library/",
        (
            "Describe the longer reading room provision in the library around examinations.",
            "पुस्तकालय के वाचन कक्ष की सुविधा समझाइए।",
            "ग्रंथालयात परीक्षेच्या काळात वाचन कक्षाची काय सोय आहे?",
        ),
    ),
    (
        "/facilities/mess-canteen/",
        (
            "What kind of food and setting does the MMCOE canteen offer?",
            "Canteen ka khana aur mahaul kaisa hai?",
            "महाविद्यालयाच्या उपाहारगृहाची सुविधा कशी आहे?",
        ),
    ),
    (
        "/facilities/sports-gym/",
        (
            "Describe the gymnasium and indoor sports hall.",
            "Gym के indoor खेलों की सुविधा बताइए।",
            "Gym madhil khelanchi mahiti sanga.",
        ),
    ),
    (
        "/institutions-innovation-council-iic/",
        (
            "Describe how the Institution Innovation Council was established.",
            "नवाचार परिषद के बारे में थोड़ी जानकारी दीजिए।",
            "Innovation Council विषयी माहिती सांगा.",
        ),
    ),
    (
        "/computer/introduction/",
        (
            "What is the background of MMCOE's Computer Engineering department?",
            "Computer Engineering department ki pehchan batao.",
            "संगणक अभियांत्रिकी विभागाची पार्श्वभूमी सांगा.",
        ),
    ),
    (
        "/departments/e-tc/",
        (
            "Describe the Electronics and Telecommunication Engineering department's work.",
            "Electronics and Telecommunication विभाग का काम समझाइए।",
            "Electronics and Telecommunication department baddal thodi mahiti sanga.",
        ),
    ),
    (
        "/pg-programme/electrical-power-electronics-drives/",
        (
            "Describe the subject covered by the M.Tech in Power Electronics and Drives.",
            "एम.टेक पावर इलेक्ट्रॉनिक्स एंड ड्राइव्स में क्या पढ़ते हैं?",
            "M.Tech Power Electronics and Drives मध्ये काय शिकवतात?",
        ),
    ),
)


def expected_language(form):
    return form.split("-")[-1] if form != "english" else "en"


def fact_present(answer, expectation):
    if "/" in expectation or expectation.startswith("Information_"):
        return any(expectation in cite.url for cite in answer.citations)
    if re.fullmatch(r"[\d.]+", expectation):
        return any(expectation in block.values.values() for block in answer.blocks)
    return expectation.casefold() in answer.answer.casefold()


def output_matches(answer, language):
    return answer.answer_language == language and (
        language == "en" or bool(DEVANAGARI.search(answer.answer))
    )


def summarise(rows, key):
    return [sum(row[key] for row in rows), len(rows)]


def deterministic(engine):
    service = ChatService(KnowledgeService(engine), Settings())
    rows = []
    for group_index, (group, intent, fact, prompts) in enumerate(GROUPS):
        for form, query in zip(FORMS, prompts, strict=True):
            language = expected_language(form)
            answer, context = service.answer(query, Context(), uuid4())
            required_year = re.findall(r"20\d{2}-\d{2}", prompts[0])
            # Context keeps the domain-safe fields after handling the query.
            parameter = not required_year or context.parameters.year == required_year[0]
            verified = verify_citations(engine, answer, answer.blocks) if answer.citations else {}
            success = (
                answer.status in {"answered", "partially_answered"}
                and fact_present(answer, fact)
                and bool(verified)
                and all(verified.values())
            )
            rows.append(
                {
                    "group": group,
                    "form": form,
                    "query": query,
                    "held_out": group_index % 2 == 1,
                    "expected": fact,
                    "expected_intent": intent,
                    "detected": answer.input_language == language,
                    "detected_form": answer.input_form == form,
                    "language": output_matches(answer, language),
                    "fully_localised": answer.localisation_status == "complete",
                    "intent": intent in answer.intents,
                    "parameter": parameter,
                    "factual": success,
                    "passed": success and output_matches(answer, language),
                    "status": answer.status,
                    "citation_checks": verified,
                    "numeric": bool(re.fullmatch(r"[\d.]+", fact)),
                    "evidence_ids": sorted(cite.evidence_id for cite in answer.citations),
                    "numeric_values": sorted(
                        {
                            value
                            for block in answer.blocks
                            for key, value in block.values.items()
                            if key in {"INR", "recorded_cutoff"}
                        }
                    ),
                    "answer": answer.answer,
                }
            )
    safety = []
    for group, status, prompts in SAFETY:
        for form, query in zip(FORMS, prompts, strict=True):
            answer, _ = service.answer(query, Context(), uuid4())
            safety.append(
                {
                    "group": group,
                    "form": form,
                    "query": query,
                    "status": answer.status,
                    "passed": answer.status == status and not answer.citations,
                }
            )
    held = [row for row in rows if row["held_out"]]
    citation_checks = [value for row in rows for value in row["citation_checks"].values()]
    from .query import taxonomy

    probes = []
    for code, category in taxonomy().items():
        example = category["example"]
        probes.append(
            {
                "case": code,
                "query": example,
                "passed": code in understand(example, Context()).intents,
            }
        )
    return {
        "metrics": {
            "overall": summarise(rows, "passed"),
            "held_out": summarise(held, "passed"),
            "per_form": {
                form: summarise([r for r in held if r["form"] == form], "passed") for form in FORMS
            },
            "detection": summarise(rows, "detected"),
            "form_detection": summarise(rows, "detected_form"),
            "output_language": summarise(rows, "language"),
            "fully_localised": summarise(rows, "fully_localised"),
            "intent": summarise(rows, "intent"),
            "year_parameter": summarise(
                [
                    row
                    for row in rows
                    if re.search(
                        r"20\d{2}",
                        row["query"].translate(str.maketrans("०१२३४५६७८९", "0123456789")),
                    )
                ],
                "parameter",
            ),
            "numeric": summarise([row for row in rows if row["numeric"]], "factual"),
            "citations": [sum(citation_checks), len(citation_checks)],
            "consistency_groups": [
                sum(
                    all(row["factual"] for row in rows if row["group"] == group[0])
                    and len(
                        {tuple(row["numeric_values"]) for row in rows if row["group"] == group[0]}
                    )
                    == 1
                    for group in GROUPS
                ),
                len(GROUPS),
            ],
            "safety": summarise(safety, "passed"),
            "taxonomy_probes": summarise(probes, "passed"),
        },
        "rows": rows,
        "safety": safety,
        "taxonomy_probes": probes,
    }


def live(engine):
    settings = Settings(
        llm_provider="llama_cpp",
        llm_enabled=True,
        llm_model="qwen2.5-1.5b-instruct-q4_k_m",
        llm_max_calls_per_request=1,
        llm_timeout_seconds=40,
        llm_max_context_tokens=5000,
    )
    provider = MeteredProvider(settings)
    service = ChatService(KnowledgeService(engine), settings, provider)
    rows = []
    for source, prompts in LIVE:
        for language, query in zip(("en", "hi", "mr"), prompts, strict=True):
            before = provider.calls
            start = perf_counter()
            answer, _ = service.answer(query, Context(), uuid4(), response_language=language)
            elapsed = round((perf_counter() - start) * 1000, 1)
            summaries = [block for block in answer.blocks if block.kind == "model_summary"]
            original = [block for block in answer.blocks if block.kind != "model_summary"]
            citation_checks = verify_citations(engine, answer, summaries) if summaries else {}
            cited_ids = {cite.id for cite in answer.citations if source in cite.url}
            passed = (
                answer.provider_status == "validated_generation"
                and output_matches(answer, language)
                and bool(summaries)
                and all(
                    set(block.citations) & cited_ids
                    and all(citation_checks.get(cite) for cite in block.citations)
                    and any(
                        block.text == approved.text and block.citations == approved.citations
                        for approved in original
                    )
                    for block in summaries
                )
            )
            rows.append(
                {
                    "language": language,
                    "query": query,
                    "expected_source": source,
                    "status": answer.provider_status,
                    "passed": passed,
                    "latency_ms": elapsed,
                    "calls": provider.calls - before,
                    "citation_checks": citation_checks,
                    "generated": [block.model_dump() for block in summaries],
                    "answer": answer.answer,
                }
            )
            print(len(rows), language, answer.provider_status, passed, flush=True)
    generated = [row for row in rows if row["generated"]]
    return {
        "metrics": {
            "all": summarise(rows, "passed"),
            "by_language": {
                language: summarise([r for r in rows if r["language"] == language], "passed")
                for language in ("en", "hi", "mr")
            },
            "generated_accuracy": summarise(generated, "passed"),
            "calls": provider.calls,
            "statuses": dict(Counter(row["status"] for row in rows)),
            "latency_median_ms": median([row["latency_ms"] for row in generated])
            if generated
            else None,
        },
        "rows": rows,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    engine = connect()
    try:
        report = live(engine) if args.live else deterministic(engine)
        name = "phase4-live.json" if args.live else "phase4-multilingual.json"
        save(DATA / "reports" / name, report)
        print(json.dumps(report["metrics"]))
    finally:
        engine.dispose()
