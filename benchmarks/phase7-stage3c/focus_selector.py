"""Private, bounded reranking of screened windows, with document and field context."""

import re
from collections import Counter
from contextvars import ContextVar
from math import log1p
from urllib.parse import unquote, urlsplit

from app.knowledge.document_evidence import EvidencePackage
from app.knowledge.retrieval_catalogue import RankedVersion
from bounded_selection import blocked
from clause_selection import SCHEME_SECTIONS, Clauses, named_authority, unique_order
from native_view import canonical, native_tag
from passage_choice import allowed
from scope_selection import eligible
from selection import select_passages

_ACTIVE = ContextVar("stage3_request")
# Domain terminology maps user language to searchable words only. Never derive
# a filter, an answer, or an academic year from a translated span.
VOCAB = (
    (r"नॅक|नैक", "naac"),
    (r"पडताळणी|सत्यापन|verification", "verification"),
    (r"स्पष्टीकरण|safai|clarifi", "clarification"),
    (r"कार्यशाळ|कार्यशाला", "workshop"),
    (r"लेखन|लिखन", "writing"),
    (r"संशोधन|अनुसंधान", "research"),
    (r"विकास", "development"),
    (r"कक्षा|कक्ष|प्रकोष्ठ", "cell"),
    (r"विमान|viman|aircraft|manavrahit", "aircraft uav"),
    (r"सामाईक प्रवेश|सामान्य प्रवेश|common entrance", "cet"),
    (r"महाराष्ट्र.{0,18}(सामाईक|सामान्य) प्रवेश|maharashtra common entrance", "mht cet"),
    (r"पुस्तिक|handbook", "brochure"),
    (r"बहुपर्यायी|बहुविकल्प|multiple[ -]choice", "mcq"),
    (r"विकल्प|पर्याय", "option"),
    (r"विधी|कानून|law (?:degree|course)", "law llb"),
    (r"हॉटेल|होटल", "hotel"),
    (r"व्यवस्थापन|प्रबंधन", "management"),
    (r"स्नातक|पदवी|under ?graduate", "bachelor"),
    (r"पदव्युत्तर|स्नातकोत्तर|post ?graduate", "master"),
    (r"माध्यम", "medium"),
    (r"संकेतांक|कोड|कूट", "code"),
    (r"मंत्रालय", "ministry"),
    (r"स्थापन|स्थापना|founded", "established"),
    (r"संयुक्त प्रवेश परी|joint entrance exam", "jee"),
    (r"मुख्य संकेतस्थळ|मुख्य वेबसाइट", "home"),
    (r"राजर्षि|राजर्षी", "rajarshi"),
    (r"छत्रपति|छत्रपती", "chhatrapati"),
    (r"शाहू", "shahu"),
    (r"महाराज", "maharaj"),
    (r"अनुसूचित जात|anusuchit jati", "scheduled caste"),
    (r"विशेष (?:मागास|पिछड़)|special backward", "sbc"),
    (r"छात्रवृत्त|शिष्यवृत्त|shishyavrutti", "scholarship"),
    (r"मदत|सहायता|assistance", "assistance"),
    (r"गुणवंत|मेधावी", "meritorious"),
    (r"वरिष्ठ", "senior"),
    (r"शुल्क|shulkh?", "fee"),
    (r"परीक्षा", "examination"),
    (r"(?<!प्र)शिक्षण|(?<!प्र)शिक्षा|shikshan", "education tuition"),
    (r"सीमा|simevar|सीमे", "border"),
    (r"वर्ष|साल|varsh|saal", "year"),
    (r"\bnaya\b|नवीन|नया", "fresh"),
    (r"\bantim\b|अंतिम", "final"),
    (r"\b(?:ghosh|jahira)|घोषण", "declaration"),
    (r"\bgunanch|अंक|गुणांच", "score"),
    (r"\bniyam|नियम", "terms"),
    (r"\bshart|शर्त", "condition"),
)
VOCAB = tuple((re.compile(p), s.split()) for p, s in VOCAB)
# Information types shared across programmes, years and authorities.
TYPES = (
    (r"\bmission\b|ध्येय", r"\bmission\b|\bm\d+\s*[:.-]"),
    (r"\bvision\b|दृष्टिकोन", r"\bvision\b"),
    (r"verification|clarification", r"verification|clarification"),
    (r"workshop|seminar|training", r"workshop|seminar|training"),
    (r"writing|publication", r"writ(?:e|ing)|publication"),
    (r"aircraft|uav|drone", r"\buav\b|aircraft"),
    (r"option|multiple.choice|mcq", r"multiple.choice|\bmcqs?\b"),
    (r"option|विकल्प|पर्याय", r"\b(?:\d+|two|three|four|five|six)\s+(?:answer\s+)?options?\b"),
    (
        r"\bmedium\b|language of",
        r"\b(?:medium|language)\s+(?:of\s+)?(?:the\s+)?(?:test|exam|paper|cet)|medium\s*[:\-]",
    ),
    (
        r"definition|expand|full ?form|poora naam|विस्तार|means|meaning",
        r"\bmeans\b|stands for|defined as",
    ),
    (
        r"how (?:long|many years)|कितने साल|किती वर्ष|kiti varsh|duration",
        r"\b(?:\d+|one|two|three|four|five|six)\s*[- ]?year[s]?\s+(?:duration|full|part|degree|course|programme)",
    ),
    (r"date|तारीख|दिनांक|tarikh|दिनां|published", r"\b\d{1,2}[./-]\d{1,2}[./-]\d{4}\b"),
    (r"code|संकेतांक", r"\bcode\s*(?:no[.]?)?\s*[:\-]?\s*\d"),
    (r"border|domicile", r"border|domicile"),
    (
        r"how many|किती|कितने|kit[iyn]|number of",
        r"(?:only|maximum|up to|limited to|more than)\s+(?:\d+|one|two|three|four)\b",
    ),
    (r"caste|community|category|प्रवर्ग", r"\bcaste\b|\bcategory\b"),
    (r"grant|allowance|amount|benefit|stipend|राशि|अनुदान|भत्ता", r"₹|\b(?:inr|rs)[ .]*\d|\d\s*/-"),
    (r"established|founded|founder", r"establish|found(?:ed|er)|set up"),
    (r"ministry|मंत्रालय", r"\bministry\b"),
    (r"policy|नीति|धोरण", r"policy"),
    (r"\byear\b|वर्ष|साल", r"\byear\s*:\s*\d{4}"),
    (r"declaration|result|score", r"\bdeclaration\b|\bscores?\b|\bresults?\b"),
)
TYPES = tuple((re.compile(q), re.compile(s)) for q, s in TYPES)
BORING = set(
    "the and for what how who where this from any which college department maharashtra all has was with are between information question application student examination main year does each course one that about according please state two student when they who authority full per document page admission institute under their only data such after given date sheet list scheme time".split()
)


def words(text):
    plain = re.sub(r"(?<=[a-z])\.(?=[a-z])", "", text.lower())
    return {
        w.removesuffix("s") if len(w) > 4 and not w.endswith(("ss", "us")) else w
        for w in re.findall(r"[a-z][a-z0-9]{2,}|\b\d{4}\b", plain)
    } - BORING


def view(query, english):
    original = canonical(query).lower()
    text = original + " " + english.lower()
    text += " " + " ".join(w for regex, vocab in VOCAB if regex.search(original) for w in vocab)
    return text, words(text)


def topic_words(s):
    src = s.source
    path = unquote(urlsplit(src.url).path)
    return words(
        " ".join((src.title, path, src.academic_year or "", str(src.examination_year or "")))
    )


def scheme_heading(span):
    label = (span.source.section or "").strip().lower()
    return span.source.source == "MAHADBT" and label not in SCHEME_SECTIONS and len(label) > 15


def contained(order, spans):
    # Preserve text in different versions, sections, rows and disjoint clauses.
    # Keep the best position for a containing window from the same parent.
    from selection import provenance

    slots = {}
    queue = []
    for i in order:
        s = spans[i]
        key = (s.row.id, provenance(s))
        previous = slots.setdefault(key, [])
        for j in previous:
            before = spans[queue[j]]
            if s.start <= before.start and s.end >= before.end:
                queue[j] = i
                break
            if before.start <= s.start and before.end >= s.end:
                break
        else:
            previous.append(len(queue))
            queue.append(i)
    return queue


class Focus(Clauses):
    def __init__(self, base, translator, *, phase="combined"):
        super().__init__(base, translator)
        self.phase = phase
        self.headings = {}
        self.authorities = {}
        self.scheme = {}
        self.body_words = []
        self.kinds = []
        self.sections_words = []
        self.links = {}
        for i, s in enumerate(base.spans):
            v = self.versions[i]
            if v not in self.headings:
                self.headings[v] = topic_words(s)
                self.authorities[v] = s.source.source
            if scheme_heading(s):
                self.scheme.setdefault(v, set()).update(words(self.sections[i]))
            text = self.normal[i]
            self.body_words.append(words(text))
            self.sections_words.append(words(self.sections[i]))
            self.kinds.append({j for j, (_, rx) in enumerate(TYPES) if rx.search(text)})
            if s.source.source in ("MMCOE", "MAHADBT") and (
                s.source.source != "MAHADBT" or self.sections[i] in SCHEME_SECTIONS
            ):
                self.links.setdefault(v, []).append(i)
        for v, terms in self.scheme.items():
            self.headings[v].update(terms)
        self.counts = Counter(k for kinds in self.kinds for k in kinds)

    def search(self, request, record):
        ctx = _ACTIVE.set(request)
        try:
            return super().search(request, record)
        finally:
            _ACTIVE.reset(ctx)

    def extension(self, request, meaning, q):
        if request.filters.topic or request.filters.fact_kind or request.mode == "structured":
            return []
        authority = request.filters.source or named_authority(request.query) or meaning.scope
        years = (
            (request.filters.academic_year,)
            if request.filters.academic_year
            else meaning.profile.years
        )
        candidates = {}
        for v in self.links:
            src = self.authorities[v]
            if authority and src != authority:
                continue
            title = self.headings[v]
            anchor = title & q
            # Institution-wide objectives may have a heading instead of a title.
            if src == "MMCOE":
                anchor = anchor - {"mmcoe"}
                if not anchor and not (authority == "MMCOE" and {"mission", "vision"} & q):
                    continue
            elif len(anchor) < 2 or (
                not authority and len(anchor - {"fee", "tuition", "scholarship", "education"}) < 1
            ):
                continue
            general = src == "MMCOE" and "mmcoe" in q and title == {"mmcoe"}
            candidates[v] = len(anchor) / max(1, len(title)) ** 0.35 + 3 * general
        additions = []
        for v in sorted(candidates, key=lambda v: -candidates[v])[:4]:
            source = self.authorities[v]
            for i in self.links[v][:64]:
                s = self.base.spans[i]
                if (
                    i in self.denied
                    or not allowed(s, request, meaning.profile)
                    or not eligible(s, years)
                ):
                    continue
                if source == "MMCOE":
                    if not q & (self.sections_words[i] | self.body_words[i]):
                        continue
                    if not (self.headings[v] & q - {"mmcoe"}) and not (self.sections_words[i] & q):
                        continue
                additions.append(i)
        return additions[:48]

    def order(self, ids, meaning, terms, wants, docscores, record, english, extra, directory):
        request = _ACTIVE.get()
        previous = {}
        pkg, info, ranked = super().order(
            ids, meaning, terms, wants, docscores, previous, english, extra, directory
        )
        if directory or not ids:
            if record is not None:
                record.update(previous)
            return pkg, info, ranked
        spans = self.base.spans
        text, q = view(request.query, english)
        types = {j for j, (rx, _) in enumerate(TYPES) if rx.search(text)}
        additions = self.extension(request, meaning, q)
        # Use the screened output of the original selector as the fallback.
        order = previous["ordered"]
        population = list(dict.fromkeys([*order, *additions]))
        scores = previous["scores"].copy()
        fieldweights = {
            j: min(6, log1p(len(spans) / self.counts[j])) if self.counts[j] else 0 for j in types
        }
        versions = self.versions
        focus = {}
        for i in population:
            v = versions[i]
            if v not in focus:
                title = self.headings[v]
                overlap = (title & q) - {"mmcoe", "jee", "cet"}
                focus[v] = min(12, 4.5 * len(overlap) / max(1, len(title)) ** 0.3)
        priority = {}
        for rank, i in enumerate(population):
            v = versions[i]
            section = self.sections[i]
            body = self.body_words[i]
            found = body & q
            match = types & self.kinds[i]
            specific = sum(fieldweights[j] for j in sorted(match))
            label = (self.sections_words[i] & q) - {"mmcoe", "jee", "cet"}
            if i not in scores:
                scores[i] = (
                    0,
                    len(ids) + rank,
                    len(found),
                    len(match),
                    focus[v],
                    self.duplicates[self.normal[i]],
                )
            # Distinct titles and clause features must corroborate weak initial hits.
            official = v in self.scheme and section in SCHEME_SECTIONS
            if not (match or label or (official and focus[v] > 2) or len(found) >= 3):
                continue
            concentration = sum(min(6, self.weight.get(k, 3)) for k in sorted(found)) / (
                1 + 0.18 * log1p(len(body) / 18)
            )
            anchor = focus[v]
            if label and "mmcoe" in q and self.headings[v] == {"mmcoe"}:
                # Institute-wide headings outrank identically named department sections.
                anchor += 10
            if official:
                anchor *= 1.6
                if section == "eligibility" and re.search(
                    r"eligib|applic|apply|पात्र|अर्ज|किती|समूह|category|caste|border", text
                ):
                    anchor += 3
                if section == "benefits" and re.search(r"grant|amount|benefit|stipend|अनुदान", text):
                    anchor += 3
            value = (
                anchor
                + specific * 1.75
                + concentration * 0.68
                + min(8, len(label) * 4)
                + 4 / (1 + rank / 10)
            )
            if len(found) or label or (official and anchor):
                priority[i] = value

        promoted = sorted(priority, key=lambda i: -priority[i])
        # Reserve a bounded part of the 24 positions for complementary fields.
        # Limit repetition per original parent until the remaining slots are filled.
        slots = []
        parents = Counter()
        for i in promoted:
            s = spans[i]
            if priority[i] < 7 or len(slots) == 10:
                break
            if parents[s.row.id] >= 1:
                continue
            slots.append(i)
            parents[s.row.id] += 1
        lead = order[:5]
        if self.phase != "package":
            # Rerank only previously selected slots. Prefer a field linked to
            # the requested term over an unrelated definition elsewhere on the page.
            definitions = bool(
                re.search(r"definition|expand|full ?form|poora naam|विस्तार|means|meaning", text)
            )
            periodic = bool(re.search(r"\bmonth|mahin|मही|महिन|दरमहा|मासिक", text))

            def local(i):
                value = priority[i]
                # A stated condition should beat the same topic appearing
                # only in a scheme heading or a list of links.
                if self.authorities[versions[i]] == "MAHADBT":
                    body = self.normal[i]
                    if "border" in q and "border" in body:
                        value += 12
                    if periodic and re.search(r"\bmonth|p[.]m[.]", body) and re.search(r"\d", body):
                        value += 8
                    if re.search(r"किती|कितने|how many|\bkiti\b", text) and re.search(
                        r"\b(?:one|two|three|\d+)\s+(?:\w+ )?(?:course|programme)s?\b", body
                    ):
                        value += 7
                if definitions:
                    defined = set(
                        re.findall(
                            r"\b([a-z]{2,12})\b[ ”'\".:()-]{0,8}(?:means|stands for|is defined as)\b",
                            self.normal[i],
                        )
                    )
                    if defined & q:
                        value += 14
                return value

            shortlist = sorted(slots, key=lambda i: -local(i))
            # Preserve leading semantic anchors. For weaker matches keep more
            # of the prior order rather than making an unconditional swap.
            lift = []
            for i in shortlist:
                if i in lead[:2]:
                    continue
                matches = types & self.kinds[i]
                section = self.sections_words[i] & q
                if (
                    not matches
                    and not section
                    and not (len(self.body_words[i] & q) >= 3 or self.versions[i] in self.scheme)
                ):
                    continue
                if local(i) < 12:
                    continue
                # A request for a recurring payment needs evidence of both
                # amount and period before it displaces a leading match.
                if periodic and self.authorities[versions[i]] == "MAHADBT":
                    if not re.search(r"\bmonth|p[.]m[.]", self.normal[i]) or not re.search(
                        r"\d", self.normal[i]
                    ):
                        continue
                lift.append(i)
                if len(lift) == 3:
                    break
            # A change of subject needs affirmative support. A list of related
            # titles is not enough, particularly for recurring payment amounts.
            present = any(
                re.search(r"\bmonth|p[.]m[.]", self.normal[i]) and re.search(r"\d", self.normal[i])
                for i in lead
            )
            # Dated regulations often cite several circulars. Do not displace
            # direct anchors with general benefits from another revision.
            dates = set(re.findall(r"\b\d{1,2}[./-]\d{1,2}[./-]\d{4}\b", text))
            if dates:
                lift = [i for i in lift if all(date in self.normal[i] for date in dates)]
            if not types or (periodic and present):
                lift = []
            elif not any(types & self.kinds[i] and local(i) >= 18 for i in lift):
                lift = lift[:1]
            lead = list(dict.fromkeys(lead[:2] + lift + lead))
        tail = list(dict.fromkeys([*lead, *slots, *order, *additions]))
        keep, causes = unique_order(spans, contained(tail, spans))
        package = select_passages([spans[i] for i in keep[:24]], meaning.profile)
        if any(
            blocked(x.evidence) or not allowed(x.evidence, request, meaning.profile)
            for x in package
        ):
            raise ValueError("Unsupported scope")
        if record is not None:
            record.update(
                ordered=tail,
                unique=keep,
                dropped=causes,
                scores=scores,
                admitted=list(dict.fromkeys(ids + additions)),
                extensions=additions,
                priority=priority,
                slots=slots,
            )
        # In a native query the literal title and English lexical view can identify
        # competing versions. Preserve four leading originals, and use at most
        # one corroborated answer-bearing version to fill the fifth place.
        documents = pkg.documents
        if self.phase == "combined" and native_tag(request.query):
            # A translated hit can already lead the fused passage order even
            # when its document is missing. Preserve that corroboration for
            # document selection. The translation passed the scope checks
            # before its lane was opened. Only admitted windows can compete.
            corroborated = {self.by_id[id(span)] for span in extra[:5]}
            initial = set(previous["unique"][:5]) - corroborated
            contenders = [
                i for i in keep[:5] if i in slots and i not in initial and priority[i] >= 12
            ]
            original = {v.id for v in documents[:5]}
            # A later challenger cannot evict a better-supported fifth
            # document simply because the first contender is already listed.
            incumbent = max(
                (
                    priority.get(i, 0)
                    for i in keep[:5]
                    if len(documents) >= 5 and spans[i].source.version == documents[4].id
                ),
                default=0,
            )
            additions_docs = {}
            for i in contenders:
                if priority[i] <= incumbent:
                    continue
                src = spans[i].source
                label_hits = self.headings[versions[i]] & q
                body_hits = self.body_words[i] & q
                # A generic field such as training can occur in unrelated
                # departments. Require title corroboration or an identified
                # scheme whose answer is in a separate section.
                if not label_hits or not body_hits:
                    continue
                if not label_hits & body_hits:
                    if versions[i] not in self.scheme or len(label_hits) < 2:
                        continue
                if src.version in original or not (
                    types & self.kinds[i] or focus[versions[i]] >= 3
                ):
                    continue
                additions_docs[src.version] = RankedVersion(src.version, src.url, 1 / 5, 0, 1)
                break
            if additions_docs:
                seen = {}
                for doc in [*documents[:4], *additions_docs.values(), *documents]:
                    seen.setdefault(doc.id, doc)
                documents = [
                    RankedVersion(s.id, s.url, 1 / (rank + 1), 0, 1)
                    for rank, s in enumerate(list(seen.values())[:30])
                ]
        return (
            EvidencePackage("available" if package else "no_match", documents, package),
            {**info, "pool": len(tail), "decision": "focus"},
            [spans[i] for i in tail],
        )
