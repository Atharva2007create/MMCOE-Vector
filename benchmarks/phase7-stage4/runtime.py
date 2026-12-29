"""Private application lifecycle and exact-title hybrid search."""

from time import perf_counter

from edition import EditionNavigator, out_of_domain, wrong_edition
from locator import FACT, NAV, academic_years, applicable, book, directory, fetch
from navigator import shared_encoder


class ReadyNavigator(EditionNavigator):
    prepare = staticmethod(shared_encoder)

    def __init__(self, knowledge, *args, **kwargs):
        super().__init__(knowledge, *args, **kwargs)
        if knowledge is not None and knowledge.encoder is None:
            knowledge.encoder = self.prepare()

    def named_edition(self, original):
        if self.index is None:
            self.index = fetch(self.knowledge.engine, "archive_directory", directory)
        if not self.index:
            return None
        result = self.resolve_match(
            self.index, original, self.parameters, {"matches": {}}, []
        )
        if not result:
            return None
        entry, _ = result
        if (
            applicable(entry, self.parameters, original)
            or entry.source != "MMCOE"
            or len(book(entry).split()) < 3
            or wrong_edition(entry)
            or out_of_domain(entry)
            or entry.final_url not in (None, "", entry.url)
            or entry.status not in {"VERIFIED", "PARTIALLY_VERIFIED"}
        ):
            return None
        return entry

    def lookup(
        self,
        evidence,
        mode,
        fields,
        query="",
        *,
        limit=None,
        document_first=False,
        identity=None,
    ):
        original = evidence.original_query or ""
        if (
            mode == "hybrid"
            and fields == {"topic": "institution"}
            and self.knowledge is not None
            and getattr(self, "parameters", None) is not None
            and NAV.search(original)
            and not FACT.search(original)
            and not academic_years(original)
            and not identity
            and not self.parameters.merit
            and not self.parameters.route
            and not self.parameters.year
        ):
            start = perf_counter()
            try:
                entry = self.named_edition(original)
            finally:
                elapsed = perf_counter() - start
                self.audit["directory_ms"] = (
                    self.audit.get("directory_ms", 0) + elapsed * 1000
                )
                if hasattr(self.knowledge, "elapsed"):
                    self.knowledge.elapsed += elapsed
            if entry:
                self.audit["named_hybrid"] = True
                fields = {
                    **fields,
                    "version": entry.version,
                    "source": entry.source,
                    "verification": entry.status,
                }
        return super().lookup(
            evidence,
            mode,
            fields,
            query,
            limit=limit,
            document_first=document_first,
            identity=identity,
        )
