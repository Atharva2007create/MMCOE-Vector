"""Preserve the original question and expose reusable documentary search concepts."""

import re
from dataclasses import dataclass

from app.chat.contracts import Context
from app.chat.query import plan_query
from app.knowledge.common import search_form
from app.knowledge.retrieval_catalogue import words

# Link admissions concepts rather than translating entire questions. Each match
# leaves the original wording, dates, polarity and source identifiers available.
CONCEPTS = {
    "postgraduate": r"पदव्युत्तर|स्नातकोत्तर|padvyuttar",
    "undergraduate": r"स्नातक(?!ोत्तर)|पदवी(?!धर)|padavi",
    "computer engineering": r"संगणक\s+अभियांत्रिकी|कंप्यूटर\s+इंजीनियरिंग",
    "mechanical engineering": r"यांत्रिक(?:ी)?\s+अभियांत्रिकी|यंत्र\s+अभियांत्रिकी|मैकेनिकल",
    "electrical engineering": r"विद्युत\s+अभियांत्रिकी|विद्युत\s+अभियंत्रण",
    "power electronics": r"शक्ती?\s+इलेक्ट्रॉनिकी?|शक्ति\s+इलेक्ट्रॉनिकी|पॉवर\s+इलेक्ट्रॉनिक्स",
    "drives": r"ड्राइ[वव्ह]्?ज|ड्राइव",
    "data analytics": r"(?:आँकड[़ेों]*|आंकड[़ेों]*|माहिती|डेटा)\s*(?:का|चे|चा|यांचे)?\s*विश्लेषण",
    "programme outcomes": r"(?:शिक्षण|अभ्यासक्रम|शिकण्याच्या|अध्ययन)\s*(?:की|के|चे|तील)?\s*फलित|विद्याभ्यासाचे परिणाम",
    "department": r"विभागीय|विभाग|vibhagiya",
    "employer feedback": r"नियोक्ता(?:ओं)?[ओं]*\s*(?:की|का|के)?\s*(?:प्रतिक्रिया|अभिप्राय)|नियोक्त्यां?च्या\s+(?:अभिप्राय|प्रतिक्रिया)",
    "placement": r"नियुक्ती\s+कक्ष|नियोजन\s+प्रकोष्ठ|नोकरी\s+(?:मेळावा|नियोजन)|रोजगार\s+(?:प्रकोष्ठ|कक्ष)",
    "campus training": r"(?:कॅम्पस|परिसर)\s+प्रशिक्षण|परिसर\s+में\s+प्रशिक्षण",
    "hybrid": r"संकरित|मिश्रित\s+पद्धति|मिश्र\s+पद्धत",
    "tuition fee": r"शिक्षण\s+शुल्क|शिक्षणशुल्क|शिक्षण\s+फी|पढ़ाई\s+की\s+फीस",
    "fee regulatory authority fra": r"शुल्क\s+नियामक|शुल्क\s+विनियामक|शुल्क\s+विनियमन\s+प्राधिकरण",
    "scholarship": r"छात्रवृत्ति|शिष्यवृत्ती",
    "minority": r"अल्पसंख्यक|अल्पसंख्याक",
    "merit means": r"(?:गुणवत्ता|योग्यता).{0,24}(?:उत्पन्न|आय)[ा-ॿ]*",
    "first year": r"प्रथम\s+वर्ष|पहिल्या\s+वर्ष|पहले\s+साल|pahilya\s+varsh",
    "hsc": r"बारहवीं|बारावी|उच्च\s+माध्यमिक",
    "all india candidature": r"अखिल\s+भारतीय\s+(?:उम्मीदवारी|उमेदवारी)|all india umedvari",
    "direct second year": r"थेट\s+दुसऱ्या\s+वर्ष|सीधे\s+द्वितीय\s+वर्ष",
    "college library": r"मुख्य\s+(?:ग्रंथालय|पुस्तकालय)|mukhya\s+granthalay",
    "mobile phone": r"मोबाईल|मोबाइल|दूरभाष",
    "authority": r"प्राधिकरण|प्राधिकृत\s+संस्था",
    "document": r"कागदपत्र|दस्तावेज|दस्तावेज़",
    "hostel": r"वसतिगृह|छात्रावास|वासतीगृह",
    "mahadbt": r"महा\s*डी\s*बी\s*टी|महाडीबीटी|महा\s*डीबीटी",
    "state common entrance test cell": r"राज्य\s+सामाईक\s+प्रवेश\s+परीक्षा\s+(?:कक्ष|कक्षाचे)",
    "national testing agency": r"राष्ट्रीय\s+परीक्षा\s+(?:एजेंसी|संस्था)",
    "year": r"शैक्षणिक\s+वर्ष|शैक्षिक\s+वर्ष",
}
CONCEPT_PATTERNS = tuple((concept, re.compile(pattern)) for concept, pattern in CONCEPTS.items())

RELATION = {
    "eligibility": r"\b(?:eligible|eligibility|qualif(?:y|ying)|candidature|compulsory)\b|पात्र|अनिवार्य|आवश्यक\s+विषय|उमेदवारी",
    "exception": r"\b(?:except|exempt|unless|only if|relaxation)\b|अपवाद|सूट|शिवाय|केवल",
    "prohibition": r"\b(?:ban|prohibit|not permitted|not allowed|allow|permission)\b|परवानगी|अनुमति|मनाई|पाबंदी",
    "date": r"\b(?:published|publication|deadline|when|date)\b|तारीख|दिनांक|कधी|प्रसिद्ध|प्रकाशित",
    "comparison": r"\b(?:compare|versus|difference|instead|than)\b|तुलना|फरक|अंतर",
    "amount": r"\b(?:amount|fee|quota|percent|share|how much)\b|किती|कितना|टक्के|प्रतिशत|शुल्क",
    "location": r"\b(?:address|located|location|where|which page|link)\b|पत्ता|ठिकाण|कुठे|कहाँ",
}
RELATION_PATTERNS = tuple((name, re.compile(pattern)) for name, pattern in RELATION.items())
YEAR = re.compile(r"(?<![0-9])(20[0-9]{2})\s*[-–—/]\s*(?:20)?([0-9]{2})(?![0-9])")
NEGATION = re.compile(r"\b(?:not|without|never|no|nahi|nahin)\b|नहीं|नाही|विना")


@dataclass(frozen=True)
class DocumentaryQuery:
    original: str
    canonical: str
    terms: frozenset[str]
    concepts: tuple[str, ...]
    relationships: tuple[str, ...]
    years: tuple[str, ...]
    explicit: dict
    inferred: dict
    negated: bool


def interpret_documentary_query(question):
    raw = search_form(question)
    matches = tuple(concept for concept, pattern in CONCEPT_PATTERNS if pattern.search(raw))
    plan = plan_query(question, Context())
    canonical = " ".join(filter(None, (plan.normalized, *matches)))
    parsed = plan.context.parameters.model_dump(exclude_defaults=True, exclude_none=True)
    return DocumentaryQuery(
        original=question,
        canonical=canonical,
        terms=frozenset(words(question)) | frozenset(words(canonical)),
        concepts=matches,
        relationships=tuple(name for name, pattern in RELATION_PATTERNS if pattern.search(raw)),
        years=tuple(dict.fromkeys(f"{first}-{last}" for first, last in YEAR.findall(raw))),
        explicit={key: parsed[key] for key in plan.explicit if key in parsed},
        inferred={key: parsed[key] for key in plan.inferred if key in parsed},
        negated=bool(NEGATION.search(raw)),
    )
