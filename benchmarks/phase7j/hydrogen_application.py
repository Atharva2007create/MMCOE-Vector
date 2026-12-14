"""Evaluate the unchanged baseline chat service in a private, reviewed-evidence process."""

import argparse
import json
from hashlib import sha256
from pathlib import Path
from time import perf_counter, sleep
from uuid import uuid4

from app.chat.contracts import Context
from app.chat.gemini import (
    HydrogenProvider,
    HydrogenSettings,
    HydrogenTransport,
    HydrogenUnavailable,
)
from app.chat.generation import ExtractiveProvider, ProviderUnavailable
from app.chat.live_evaluate import CASES, verify_citations
from app.chat.service import ChatService
from app.core.settings import Settings
from app.ingestion.__main__ import DATA, save
from app.knowledge.__main__ import connect
from app.knowledge.retrieval import KnowledgeService

# The fixed Phase 3 reading-hall and canteen questions have public institutional scopes.
# The fee case checks that the exact numerical path has no model egress.
CASES_TO_EVALUATE = {"library": CASES[0], "canteen": CASES[1], "exact_fee": CASES[14]}


class ReviewedProvider(ExtractiveProvider):
    def __init__(self, transport, reviewed_sha256):
        self.transport = transport
        self.reviewed_sha256 = reviewed_sha256
        self.context = None
        self.usage = None
        self.error = None

    def generate(self, context):
        self.context = context
        if self.transport is None:
            raise ProviderUnavailable
        if sha256(context.encode()).hexdigest() != self.reviewed_sha256:
            self.error = "unreviewed_payload"
            raise ProviderUnavailable
        try:
            self.usage = HydrogenProvider(self.transport).generate(context)
        except HydrogenUnavailable as exc:
            self.error = str(exc)
            raise
        return self.usage


def run(output, *, approvals, confirmed):
    output = output.resolve()
    if output.parent != (DATA / "reports").resolve() or output.suffix != ".json":
        raise ValueError("Use an ignored data/reports JSON output")
    transport = None
    if approvals:
        if not confirmed:
            raise ValueError("Confirm the unbilled adult evaluation project")
        settings = HydrogenSettings(
            _env_file=DATA.parent / ".env", gemini_max_requests=2
        )
        if not settings.mmcoe_hydrogen_free_tier_api_key:
            raise ValueError("The private Hydrogen key is missing")
        transport = HydrogenTransport(settings, confirmed_unbilled_adult_project=True)
    with output.open("x", encoding="utf-8") as stream:
        stream.write("[]\n")
    engine = connect()
    results = []
    try:
        for name, (question, marker, source, _) in CASES_TO_EVALUATE.items():
            if transport and approvals.get(name) and transport.requests:
                sleep(16)
            provider = ReviewedProvider(transport, approvals.get(name))
            service = ChatService(
                KnowledgeService(engine),
                Settings(llm_max_calls_per_request=1),
                provider,
            )
            started = perf_counter()
            answer, _ = service.answer(question, Context(), uuid4())
            elapsed = round((perf_counter() - started) * 1000, 2)
            package = provider.context
            verified = (
                verify_citations(engine, answer, answer.blocks)
                if answer.citations
                else {}
            )
            rows = {
                "case": name,
                "question": question,
                "expected_source": source,
                "expected_marker": marker,
                "status": answer.status,
                "provider_status": answer.provider_status,
                "duration_ms": elapsed,
                "citations_verified": verified,
                "answer": answer.model_dump(
                    mode="json", exclude={"conversation_id", "message_id", "timestamp"}
                ),
                "package": json.loads(package) if package else None,
                "package_sha256": sha256(package.encode()).hexdigest()
                if package
                else None,
                "error": provider.error,
                "requests_attempted": transport.requests if transport else 0,
            }
            if provider.usage:
                rows["provider_usage"] = {
                    "model": provider.usage.model_version,
                    "input_tokens": provider.usage.input_tokens,
                    "output_tokens": provider.usage.output_tokens,
                    "thinking_tokens": provider.usage.thinking_tokens,
                    "total_tokens": provider.usage.tokens,
                }
            results.append(rows)
            save(output, results)
            if provider.error in {
                "quota_or_rate_limit",
                "access_denied",
                "credentials_invalid",
            }:
                break
    finally:
        engine.dispose()
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "--reviewed", type=Path, help="Mapping of case names to reviewed payload hashes"
    )
    parser.add_argument("--confirm-unbilled-adult-project", action="store_true")
    args = parser.parse_args()
    approvals = json.loads(args.reviewed.read_bytes()) if args.reviewed else {}
    run(args.output, approvals=approvals, confirmed=args.confirm_unbilled_adult_project)
