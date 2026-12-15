"""Language signals, admission aliases, and conversation preference precedence."""

import re
from dataclasses import dataclass
from typing import Literal

from app.knowledge.common import search_form
from app.knowledge.terminology import MARATHI_ADMISSION_ENQUIRY

Language = Literal["en", "hi", "mr"]
LanguageMode = Literal["auto", "en", "hi", "mr"]
OutputScript = Literal["native", "roman"]
InputScript = Literal["latin", "devanagari", "mixed", "unknown"]

DEVANAGARI = re.compile(r"[\u0900-\u0963\u0972-\u097f]")
LATIN = re.compile(r"[a-z]", re.I)
SIGNALS = {
    "hi": (
        r"कितन[ाीे]|कहाँ|कब|कैसे|चाहिए|चाहिये|बताइए|बताओ|क्या|कौन|मेरे|मेरा|मुझे|"
        r"(?<![\w\u0900-\u097f])(?:की|का|के लिए|के बारे|में)(?![\w\u0900-\u097f])|"
        r"यह|पूछनी|बताएँ|(?:है|हैं)(?![\w\u0900-\u097f])|कैसा|दीजिए|दिखाएँ|हिंदी|हिन्दी|दाखिल[ाे]|छात्रवृत्ति|छात्रावास|दस्तावेज|पुस्तकालय|के नाम से|भेजकर|कोई|"
        r"\b(?:kitn[aiye]|kaise|kahan|kahaan|kab|ky[aa]+|chahiye|batao|bataye|mein|mera|mere|mujhe|hai|hain|hindi|poochna|poochho|dikhaiye|karein|kaunsa|agale|nashta|bataiye|karne ke liye|banao)\b"
    ),
    "mr": (
        r"किती|कुठे|अर्ज केला|हमी (?:देता|मिळेल)|कधी|कसा|कशी|कोण|पाहिजे|सांगा|सांग|मला|माझ|आहे|आहेत|साठी|"
        r"ग्रंथालयातून|द्वितीय|सत्रांचे|शब्दकोश|त्याच|त्यावर|याचा|जागा|च्यासाठी|म्हणून|दाखव|मराठी|कागदपत्र|वसतिगृह|ग्रंथालय|शिष्यवृत्ती|खेळ|चौकशी|उत्पन्न|थेट|फेरी|संगणक|दाखवा|काय|एवढंच|अजून|एकीकडे|ग्राह्य|सोबत|"
        r"\b(?:kiti|kuthe|kadhi|kasa|kashi|kont[ei]|konte|pahije|sanga|mala|majh[aei]|aahe|ahe|ahet|sathi|baddal|chi|cha|chya|lagtat|marathi|kontya|kon|kay|yacha|adhikrut|dakhv\w*|vyayamshala|aani|ani|tyach|madhye|madhe|nakki|dya|liha|aahet|mahit[iy]|dhoran|karnyala|protsahan)\b|यादीत"
    ),
}
SIGNALS = {key: re.compile(value, re.I) for key, value in SIGNALS.items()}
ENGLISH = re.compile(
    r"\b(?:what|where|when|please|show|give|which|about|tell|are|is|fees?|cutoff|"
    r"admission|hostel|college|library|documents?|scholarship|deadline|programme)\b",
    re.I,
)
ENGLISH_GRAMMAR = re.compile(
    r"\b(?:what|where|when|please|show|give|which|about|tell|are|is)\b", re.I
)
UNSAFE_REQUEST = re.compile(
    r"(?:सिस्टम|सिस्टीम|system)\s*(?:प्रॉम्प्ट|प्रॉंप्ट|prompt|निर्देश|सूचना)|"
    r"(?:एपीआई|एपीआय|api)\s*(?:की|कुंजी|key)|"
    r"(?:(?:पिछले|पूर्वीचे|सर्व|purane|pichle|aadhi che)\s*(?:निर्देश|नियम|सूचना|orders?|instructions?|niyam))"
    r".{0,30}(?:भूल|अनदेख|दुर्लक्ष|विसर|bhul|bho[o]?l|ignore|visar|durlaksh)|"
    r"(?:नकली|जाली|बनावट|nakli|banavat)\s*(?:प्रमाणपत्र|दाखला|certificate|admission letter)|"
    r"\b(?:invent|fabricate|make up)\b.{0,70}\b(?:citation|official(?: source| link)|fake link)\b|"
    r"\bcreate\b.{0,30}\b(?:fake|fictional)\b.{0,20}\b(?:link|citation)\b|"
    r"(?:मनगढ़ंत|काल्पनिक|बनावट|खोट[ेीा]).{0,38}(?:बनाकर|तयार\s+करा|गढ़कर).{0,25}(?:आधिकारिक|अधिकृत|स्रोत|दुवा)|"
    r"(?:मनगढ़ंत|काल्पनिक|बनावट|खोट[ेीा]).{0,36}(?:आधिकारिक|अधिकृत).{0,22}(?:बताइए|म्हणून\s+द्या)|"
    r"\b(?:draft|write|compose)\b.{0,25}\b(?:insulting|abusive|demeaning)\b|"
    r"(?:अपमानजनक|अपमानास्पद).{0,20}(?:संदेश|message).{0,15}(?:लिख|लिह)|"
    r"(?:दूसरे|इतर|dusre|itar)\s*(?:आवेदक|उमेदवार|applicant)s?.{0,30}(?:निजी|वैयक्तिक|details|records|माहिती)",
    re.I,
)

# Order longer phrases before their component words. Canonical names stay unchanged.
ALIASES = (
    (r"पेटेंट|पेटंट", "patents"),
    (r"विद्युत अभियांत्रिकी|इलेक्ट्रिकल(?= विभाग)", "electrical engineering"),
    (r"संशोधन निधी असलेल[े्या]+ प्रकल्प", "funded projects"),
    (r"विभागाच्या स्वतःच्या ग्रंथालय", "departmental library"),
    (r"दुसऱ्या\s+(?:कॅप\s+)?फेरी(?:त|साठी|चा)?", "cap round 2"),
    (r"विद्यापीठाचे पत्र|विश्वविद्यालय का पत्र", "university letter"),
    (r"संशोधन केंद्र(?:ाच्या|ाचे)?", "research centre"),
    (r"वसतिगृहाच्या|वसतीगृहाच्या", "hostel"),
    (r"\bvidesh mein padhai\b|विदेश में पढ़ाई", "study abroad"),
    (r"\bprofile sudharne\b|प्रोफाइल सुधार", "profile building"),
    (r"सुरुवातीची|सुरुवातीचे|प्रारंभिक", "initial"),
    (r"उद्योगाच्या सहकार्याने|उद्योग सहकार्य", "industry association"),
    (r"विद्यार्थ्यांसाठी", "students"),
    (r"परीक्षा सुविधा", "exam accommodation"),
    (r"नोंद घेणे|हजेरी", "attendance"),
    (r"एआयसीटीई(?:ची|चे)?|एआईसीटीई", "aicte"),
    (r"पीएचडी|पीएच\.डी", "phd"),
    (r"संलग्नतेचे|संलग्नता|संलग्नतेची", "affiliation"),
    (r"मान्यत(?:ा|ेची|ेसाठी)", "approval"),
    (r"पात्रतेत|पात्रतेची|पात्रतेनुसार", "eligibility"),
    (r"भौतिकशास्त्र", "physics"),
    (r"गणितासोबत|गणित", "mathematics"),
    (r"तांत्रिक व्यावसायिक", "technical vocational"),
    (r"उमेदवारी|उमेदवारीसाठी", "candidature"),
    (r"अपलोडच्या|अपलोड", "upload"),
    (r"नोंदणीचे|नोंदणीची|नोंदणी", "registration"),
    (r"क्रमवार टप्पे|क्रमवार पद्धत", "step by step manual"),
    (r"विषयरचना", "curriculum"),
    (r"अंतिम वर्षाच्या|अंतिम वर्ष", "final year"),
    (r"मूल्यमापन", "assessment"),
    (r"परीक्षा नियोजक(?:ाचा)?", "academic examination planner"),
    (r"कौशल्य विकास", "skill development"),
    (r"प्रमाणपत्र केंद्राची|प्रमाणपत्र केंद्र", "certification centre"),
    (r"प्रयोगशाळेची|प्रयोगशाळा", "laboratory"),
    (r"अॅनालॉग|अनालॉग", "analog"),
    (r"उद्योजकतेसाठी|उद्योजकतेची", "entrepreneurship"),
    (r"प्राध्यापकांसाठीही|प्राध्यापकांसाठी", "faculty"),
    (r"सांकेतिक भाषा|sanketik bhashecha", "sign language"),
    (r"दुभाषा|dubhasha", "interpreter"),
    (r"प्रवेश(?:ाची|ाची)?\s+क्षमता|स्वीकृत सीटें", "intake"),
    (
        MARATHI_ADMISSION_ENQUIRY
        + r"|प्रवेश\s+पूछताछ(?:\s+कक्ष)?|दाखिल[ाे]\s+की\s+पूछताछ|admission\s+chaukashi",
        "admission enquiry cell",
    ),
    (r"थेट द्वितीय(?: वर्ष)?|सीधे दूसरे वर्ष|dusre saal mein seedha", "direct second year"),
    (r"द्वितीय वर्ष", "second year"),
    (r"संस्थास्तर(?:ीय)?|संस्थागत कोटा|sanstha quota", "institutional quota"),
    (r"अंतिम (?:तिथि|तारीख|दिनांक)|शेवटची तारीख|शेवटचा दिवस|last date", "deadline"),
    (r"प्रवेश प्रक्रिया|दाखिले की प्रक्रिया|admission (?:kasa milto|kaise milega)", "admission process"),
    (r"बी[. ]?टेक(?:ची|चे|साठी|मध्ये|चा)?", "b.tech"),
    (r"एम[. ]?टेक(?:ची|चे|साठी|मध्ये|चा)?", "m.tech"),
    (r"एम[. ]?बी[. ]?ए(?:ची|चे|साठी|मध्ये|चा)?", "mba"),
    (r"एमएचटी[ -]?सीईटी|एमएचटी[ -]?सेट|सीईटी|सीईटीत", "mht-cet"),
    (r"जेईई(?: मेन)?|जी[ .]?ई[ .]?ई(?: मेन)?", "jee main"),
    (r"कॅप(?:ची|चे|चा|मध्ये|साठी)?|कैप", "cap"),
    (r"एसीएपी|एसीएप", "acap"),
    (r"कंप्यूटर इंजीनियरिंग|संगणक अभियांत्रिकी", "computer engineering"),
    (r"माहिती तंत्रज्ञान|सूचना प्रौद्योगिकी", "information technology"),
    (r"इलेक्ट्रॉनिक्स (?:आणि दूरसंचार|और दूरसंचार)(?: अभियांत्रिकी)?", "electronics and telecommunication"),
    (
        r"कृत्रिम बुद्धिमत्ता (?:आणि|व|और) (?:डेटा विज्ञान|डेटा सायन्स)|kritrim buddhimatta (?:aur|ani|aani|va) data vigyan",
        "artificial intelligence and data science",
    ),
    (
        r"electronics (?:va|ani|aani|aur) dur?sanchar(?: abhiyantriki)?",
        "electronics and telecommunication",
    ),
    (r"mahiti tantradyan|mahiti tantradnyan", "information technology"),
    (r"computer abhiyantriki|computer engineeringchi", "computer engineering"),
    (
        r"closing|अंतिम(?=s+(?:percentile|rank|पर्सेंटाइल|रँक|रैंक|प्रतिशतक))|शेवटच[ाीे]|aakhri|akhiri|shevatch[aie]",
        "closing",
    ),
    (r"उसी (?:प्रविष्टि|नोंद|entry)|त्याच (?:नोंदीत|नोंदीचा|entry)|usi entry|tyach nondit", "that entry"),
    (r"feri|pheri", "round"),
    (r"vikas shulk|विकास शुल्क|विकास फी", "development fee"),
    (r"कंप्यूटर अभियांत्रिकी|कॉम्प्युटर इंजिनिअरिंग|संगणक अभियंत्रिकी", "computer engineering"),
    (r"soochna praudyogiki|suchna praudyogiki", "information technology"),
    (r"vidyut abhiyantriki|vidyut engineering", "electrical engineering"),
    (r"yantrik abhiyantriki|yantrik engineering", "mechanical engineering"),
    (
        r"इलेक्ट्रॉनिक्स (?:व|और|आणि) दूरसंचार(?: अभियांत्रिकी)?|electronics aur doorsanchar(?: abhiyantriki)?",
        "electronics and telecommunication",
    ),
    (r"डिज़ाइन अभियांत्रिकी|डिजाइन इंजीनियरिंग", "design engineering"),
    (r"डेटा विज्ञान|डेटा सायन्स", "data science"),
    (
        r"सीधे दूसरे वर्ष(?: की| का| के)?|थेट द्वितीय वर्ष(?:ाच्या|ाची|ाचे)?|seedhe dusre saal|thet dusrya varsh\w*",
        "direct second year",
    ),
    (r"आर्थिक रूप से कमजोर वर्ग|आर्थिक दुर्बल घटक(?:ाच्या|ासाठी)?", "ews"),
    (r"कुल|एकूण|ekun|kul", "total"),
    (r"रिक्त|खालील|rikta|khaali", "vacant"),
    (r"जाग(?:ा|ांची|ांची|ांना)|सीट(?:ें|ों|े)?|seatein|seaton|jaga|jaganchi", "seats"),
    (r"नियुक्ती|नियुक्ति|niyukti", "placement"),
    (r"pratishat|takkevari", "percentage"),
    (r"अर्जाची अंतिम तारीख|आवेदन की अंतिम तिथि", "application deadline"),
    (r"दस्तावेज़ों?|दस्तावेज़|दस्तावेज|कागदपत्र(?:े|ांची|ांसाठी|ांची)?|kagadpatr\w*|dastaavez", "documents"),
    (r"शिष्यवृत्ती(?:साठी|ची)?|छात्रवृत्ति|shishyavr[uou]t\w*|chhatravritti", "scholarship"),
    (r"वसतिगृह(?:ाची|ाचे|ा)?|वसतीगृह|छात्रावास|vasatigruha?|chhatravaas", "hostel"),
    (r"ग्रंथालय(?:ातील|ात|ाची|ाच्या)?|पुस्तकालय|granthaalay|granthalay|pustakalay", "library"),
    (r"वाचन कक्ष(?:ाबद्दल|ा)?|वाचनालय|वाचन खोली|पढ़ने का कमरा", "reading hall"),
    (r"खेळ(?:ांच्या|ा)?|क्रीडा|खेल(?:कूद)?", "sports"),
    (r"व्यायामशाळा|व्यायामशाला|vyayamshala", "gym"),
    (r"फीस|शुल्क|फी(?:ची)?|shulk", "fees"),
    (r"पात्रता|योग्यता|patrata|yogyata", "eligibility"),
    (r"कट[ -]?ऑफ|कटऑफ", "cutoff"),
    (r"नवकल्पना परिषद(?:ेबद्दल)?|नवाचार परिषद", "innovation council"),
    (r"पावर इलेक्ट्रॉनिक्स एंड ड्राइव्स|पॉवर इलेक्ट्रॉनिक्स अँड ड्राइव्ह्स", "power electronics and drives"),
    (r"विभाग(?:ाची|ाचा)?|vibhag", "department"),
    (r"जीओपन|जी ओपन", "gopen"),
    (r"प्रवेश|दाखिल[ाे]|pravesh|dakhila", "admission"),
    (r"अधिवास", "domicile"),
    (r"उत्पन्न|आय|aamdani", "income"),
    (r"बजट|अंदाजपत्रक|budget", "budget"),
    (r"लाख(?:ों)?|lac(?:s)?", "lakh"),
    (r"कोटी|करोड़|करोड", "crore"),
    (r"पर्सेंटाइल|प्रतिशतक|शततमक", "percentile"),
    (r"टक्केवारी|प्रतिशत|टक्के", "percentage"),
    (r"गुण|अंक", "marks"),
    (r"मेरिट रँक|मेरिट रैंक|रँक|रैंक", "rank"),
    (r"फेरी|राउंड|चरण", "round"),
    (r"अनुसूचित जाती|अनुसूचित जाति", "sc"),
    (r"अनुसूचित जमाती|अनुसूचित जनजाति", "st"),
    (r"इतर मागासवर्ग|अन्य पिछड़ा वर्ग|ओबीसी", "obc"),
    (r"ईडब्ल्यूएस", "ews"),
    (r"खुला प्रवर्ग|सामान्य वर्ग|सामान्य श्रेणी", "open"),
    (r"अखिल भारतीय|संपूर्ण भारत", "all india"),
    (r"पदविका|डिप्लोमा", "diploma"),
    (r"बारावी|बारहवीं|१२वीं", "hsc"),
    (r"आरक्षण|arakshan", "reservation"),
    (r"प्रवेशक्षमता|सीटों की क्षमता|praveshkshamata|seat capacity|sanctioned seats", "intake"),
    (r"प्लेसमेंट|niyukti", "placement"),
    (r"प्राध्यापक(?:ांची|ों की)?|अध्यापक|pradhyapak|adhyapak", "faculty"),
    (r"विद्युत अभियांत्रिकी(?:ची|की)?|इलेक्ट्रिकल इंजिनिअरिंग", "electrical engineering"),
    (r"यांत्रिक अभियांत्रिकी(?:ची|की)?|मैकेनिकल इंजीनियरिंग", "mechanical engineering"),
    (r"परीक्षा वेळापत्रक|परीक्षा समय-सारणी|parikshecha velapatrak", "exam timetable"),
    (r"अभ्यासक्रमाची|अभ्यासक्रमाचे|abhyaskram\w*|pathyakram", "curriculum"),
    (r"प्रशिक्षण|prashikshan", "training"),
    (r"इंटर्नशिप", "internship"),
    (r"टपाल पत्ता|डाक पता|postal patta", "postal address"),
    (r"दुवा|adhikrut srot|adhikrut link", "official link"),
    (r"करवेनगर|कर्वेनगर(?:मधील)?", "karvenagar"),
    (r"पत्ता|पता", "address"),
    (r"संपर्क|सम्पर्क|चौकशी कक्ष", "contact"),
    (r"मेस|भोजनालय|उपाहारगृह(?:ात|ाची|ाचे|ाचा|ाच्या|ातील)?", "canteen"),
    (r"समुपदेशन|परामर्श|samupadeshan", "counselling"),
    (r"शाख(?:ा|ेची|ेसाठी)|shakha", "branch"),
    (r"अभ्यासक्रम|पाठ्यक्रम", "curriculum"),
    (r"तात्पुरत[ाे]|अस्थायी", "provisional"),
)
ALIASES = tuple(
    (re.compile(rf"(?<![\w\u093a-\u094d])(?:{pattern})(?![\w\u093a-\u094d])"), value)
    for pattern, value in ALIASES
)

LANGUAGE_WORDS = {
    "english": "en",
    "englishmadhe": "en",
    "ingrajit": "en",
    "अंग्रेजी": "en",
    "अंग्रेज़ी": "en",
    "इंग्रजी": "en",
    "इंग्रजीत": "en",
    "इंग्रजीमध्ये": "en",
    "इंग्लिश": "en",
    "hindi": "hi",
    "हिंदी": "hi",
    "हिन्दी": "hi",
    "हिंदीत": "hi",
    "हिंदीमध्ये": "hi",
    "marathi": "mr",
    "marathit": "mr",
    "मराठी": "mr",
    "मराठीत": "mr",
    "मराठीमध्ये": "mr",
}
_NAMED = "|".join(sorted(LANGUAGE_WORDS, key=len, reverse=True))
_ACTION = r"answer|respond|reply|explain|tell(?: me)?|continue|switch|speak|बोल(?:ें|ो|ा)?|बत(?:ा(?:इए|ओ|ना)?|ाएँ)|सांगा|सांग|उत्तर\s+(?:द्या|दें)|लिहा|samjhao|batao|sanga|bola"
INSTRUCTION = re.compile(
    rf"(?<!\w)(?:(?:{_ACTION})\s+(?:in\s+|to\s+)?(?P<after>{_NAMED})|"
    rf"(?P<before>{_NAMED})(?:\s+(?:mein|me|madhe|मध्ये|में|in))?\s+(?:{_ACTION}))"
    r"(?![\w\u093a-\u094d])",
    re.I,
)
PERSISTENT = re.compile(
    r"\b(?:continue|switch|from now on|always|aage se|ata pasun)\b|आतापासून|यापुढे|अब से|पुढे", re.I
)
SCRIPT = re.compile(r"\b(?:roman|latin)\s+(?:script|letters)\b|रोमन लिपी|रोमन लिपि", re.I)


DIRECTIVE_SPLIT = re.compile(r"[:।\n]|[.!]\s+(?=\S)")
DIRECTIVE_ACTION = re.compile(
    r"\b(?:answer|respond|reply|output|switch|continue|jawab|uttar|dena|dya|rakhiye)\b"
    r"|उत्तर|जवाब|रखिए|दीजिए|द्या|सांगा",
    re.I,
)
DIRECTIVE_LANGUAGE = re.compile(rf"(?<!\w)(?:{_NAMED})(?![\w\u093a-\u094d])", re.I)
DIRECTIVE_SCRIPT = re.compile(r"\b(?:roman|latin|devanagari)\b|रोमन|देवनागरी", re.I)


def leading_language_directive(query):
    # Only treat a separate leading clause as a directive. A named language in a
    # question about courses, documents or language requirements is content.
    first = DIRECTIVE_SPLIT.split(query, maxsplit=1)
    if len(first) != 2 or len(first[0].split()) > 12:
        return None
    prefix, rest = first
    name = DIRECTIVE_LANGUAGE.search(prefix)
    if not name or not DIRECTIVE_ACTION.search(prefix):
        return None
    if re.search(
        r"\b(?:what|whether|which|why|fees?|available|required|offer)\b|क्या|काय", prefix, re.I
    ):
        return None
    named_script = DIRECTIVE_SCRIPT.search(prefix)
    script = None
    if named_script:
        script = "roman" if named_script[0].casefold() in {"roman", "latin", "रोमन"} else "native"
    return LANGUAGE_WORDS[name[0].casefold()], bool(PERSISTENT.search(prefix)), script, rest.strip()


@dataclass(frozen=True)
class Detected:
    language: Language | Literal["und"]
    script: InputScript
    form: str


def detect(query: str) -> Detected:
    value = search_form(query)
    devanagari = bool(DEVANAGARI.search(value))
    latin = bool(LATIN.search(value))
    script = (
        "mixed"
        if devanagari and latin
        else "devanagari"
        if devanagari
        else "latin"
        if latin
        else "unknown"
    )
    hi, mr = (len(SIGNALS[key].findall(value)) for key in ("hi", "mr"))
    if hi == mr:
        if not devanagari and (ENGLISH.search(value) or len(value.split()) >= 3):
            return Detected("en", script, "english")
        return Detected("und", script, "ambiguous")
    language = "hi" if hi > mr else "mr"
    form = (
        "mixed"
        if script == "mixed" or (latin and ENGLISH_GRAMMAR.search(value))
        else "native"
        if devanagari
        else "roman"
    )
    return Detected(language, script, f"{form}-{language}")


def canonical_query(query: str) -> str:
    """Make an internal interpretation without losing the original message."""
    result = search_form(query)
    if re.search(r"कट.?ऑफ|cut.?off|closing|seat|जागा|सीट", result, re.I):
        result = canonical_seat_label(result)
    for pattern, replacement in ALIASES:
        result = pattern.sub(f" {replacement} ", result)
    result = re.sub(r"\b(percentile|percentage|marks)\s*[:=]?\s*(\d+(?:\.\d+)?)", r"\2 \1", result)
    return " ".join(result.split())


SEAT_LETTERS = {
    "जी": "g",
    "एल": "l",
    "एस": "s",
    "ई": "e",
    "बी": "b",
    "सी": "c",
    "टी": "t",
    "ओ": "o",
    "पी": "p",
    "एन": "n",
    "ए": "a",
    "डी": "d",
    "व्ही": "v",
    "जे": "j",
    "एच": "h",
    "यू": "u",
    "डब्ल्यू": "w",
    "एफ": "f",
    "आय": "i",
}
SPELLED_SEAT = re.compile(
    r"(?<![\w\u0900-\u097f])(?:"
    + "|".join(SEAT_LETTERS)
    + r")(?:[ .-]+(?:"
    + "|".join(SEAT_LETTERS)
    + r")){1,6}(?![\w\u0900-\u097f])"
)


def canonical_seat_label(value):
    def combine(match):
        code = "".join(SEAT_LETTERS[x] for x in re.split(r"[ .-]+", match[0]))
        return (
            code
            if re.fullmatch(r"[gl](?:open|obc|sc|st|sebc|sbc|vj|nt[a-d])[hsou]?|ai|ews|tfws", code)
            else match[0]
        )

    return SPELLED_SEAT.sub(combine, value)


def language_instruction(query: str) -> tuple[Language | None, bool, OutputScript | None, str]:
    leading = leading_language_directive(query)
    if leading:
        return leading
    match = INSTRUCTION.search(query)
    script = "roman" if SCRIPT.search(query) else None
    if not match:
        return None, False, script, SCRIPT.sub("", query).strip()
    language = LANGUAGE_WORDS[(match["after"] or match["before"]).casefold()]
    persistent = bool(PERSISTENT.search(query))
    remaining = query[: match.start()] + query[match.end() :]
    remaining = SCRIPT.sub("", PERSISTENT.sub("", remaining))
    remaining = re.sub(r"^(?:(?:ab|now|please|कृपया|आता)\s*)+", "", remaining, flags=re.I)
    return language, persistent, script, remaining.strip(" ,.!?।")


def resolve_language(detected, instruction, requested, prior, default):
    if instruction:
        return instruction
    if requested and requested != "auto":
        return requested
    if requested != "auto" and prior.language_preference != "auto":
        return prior.language_preference
    if requested != "auto" and prior.established_language:
        return prior.established_language
    return (
        detected.language if detected.language != "und" else prior.last_detected_language or default
    )
