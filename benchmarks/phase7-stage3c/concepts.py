"""Local, compositional retrieval vocabulary. No translations of full questions or answer text."""

import re
from dataclasses import dataclass
from functools import lru_cache

from app.chat.language import detect
from app.knowledge.common import search_form
from app.knowledge.documentary_query import interpret_documentary_query

# Word stems cover case endings. Transliterated forms are indexed with long vowels folded.
LEXICON = """
objective उद्दिष्ट उद्देश्य उद्देश uddisht uddesh
technology तंत्रज्ञान tantradnyan tantradyan
grievance तक्रार शिकायत takrar
staff कर्मचारी karmachari
citizen नागरिक nagrik nagarik
overseas प्रवासी pravasi
cardholder कार्डधारक
helpdesk मदतकक्ष हेल्पडेस्क
help मदत सहायता
contact संपर्क sampark
brochure पुस्तिका pustika
technical तांत्रिक तकनीकी tantrik
direct थेट सीधे thet
second द्वितीय dusrya
guide मार्गदर्शन
accessible सुलभ sulabh
version आवृत्ती संस्करण avrutti
syllabus अभ्यासक्रमाचा
incorrect चुकी chukiche wrongly
missing अनुपस्थित
entry प्रवेशवर्ष
entry प्रवेशिका
training प्रशिक्षण
postgraduate पदव्युत्तर
institutional संस्थात्मक
deadline मुदत
eligible पात्र
university विश्वविद्यालय विद्यापीठ vidyapeeth
college महाविद्याल कॉलेज कालेज mahavidyalay
institution संस्था संस्थान sanstha
student विद्यार्थ छात्र vidyarth chhatr
central मध्यवर्ती केंद्रीय केन्द्रीय madhyavarti kendriya
library ग्रंथालय पुस्तकालय granthalay pustakalay
department विभाग vibhag
phone फोन मोबाइल मोबाईल mobile
use वापर इस्तेमाल upyog vapar vapr istamal istemal
permit परवानगी अनुमति इजाजत parvangi anumati
prohibit मनाई प्रतिबंध पाबंदी
plagiarism साहित्यचौर्य वाङ्मयचौर्य
software सॉफ्टवेअर सॉफ्टवेयर सॉफ्टवेअर
hostel वसतिगृह छात्रावास vasatigruh
water पाणी पानी pani
hot गरम गर्म गरमपाणी garam
energy ऊर्जा urja
sport क्रीडा खेळ खेल khel
journal नियतकालिक पत्रिक
book पुस्तक पुस्तके pustak
material साहित्य सामग्री
establish स्थापना स्थापित sthapan shuru सुरू शुरू
career करिअर करियर
guidance मार्गदर्शन मार्गदर्शक margadarshan margdarshan
club मंडळ
individual वैयक्तिक व्यक्तिगत प्रत्येक वैयक्तीक
goal ध्येय लक्ष्य उद्दिष्ट
advice सल्ला सलाह सल्ले salah
counselling समुपदेशन परामर्श
interview मुलाखत साक्षात्कार mulakhat
training प्रशिक्षण prashikshan
employment नोकरी नौकरी रोजगार naukri
industry उद्योग औद्योगिक udyog
company कंपनी कम्पन
skill कौशल्य कौशल
education शिक्षण शिक्षा शैक्षणिक shikshan shiksha
policy नीति धोरण niti dhoran
different विविध अलग वेगवेगळ
subject विषय vishay
engineering अभियांत्रिकी अभियंत्रण इंजीनियरिंग abhiyantriki
mechanical यांत्रिक यंत्र yantriki
electrical विद्युत इलेक्ट्रिकल
computer संगणक कंप्यूटर sanganak
management व्यवस्थापन प्रबंधन vyavasthapan prabandhan
postgraduate पदव्युत्तर स्नातकोत्तर padvyuttar
undergraduate पदवी स्नातक padavi
design डिज़ाइन डिजाइन डिझाइन
nursing परिचर्या नर्सिंग
medical वैद्यकीय चिकित्सा
dental दंत दन्त
pharmacy औषधनिर्माण औषधनिर्माणशास्त्र
architecture वास्तुकला वास्तुशास्त्र
planning नियोजन योजना-संरचना
civil स्थापत्य
information माहिती जानकारी mahiti jankari
technology तंत्रज्ञान प्रौद्योगिकी tantradyan
admission प्रवेश दाखिल pravesh dakhila
entrance प्रवेशपरीक्षा
examination परीक्षा pariksha pareeksha
test चाचणी
venue केंद्र केन्द्र कंद्र kendra
nationality नागरिकत्व नागरिकता nagarikatv nagarikta
domicile अधिवास रहिवासी निवासी rahivasi
eligibility पात्रता पात्र योग्य patrata
condition अट शर्त atichi
category वर्ग प्रवर्ग pravarg
reserve आरक्षित आरक्षण राखीव arakshan
minority अल्पसंख्याक अल्पसंख्यक alpasankhyak
professional व्यावसायिक व्यवसायिक vyavsayik vyavasayik vyavasaik
course अभ्यासक्रम पाठ्यक्रम abhyaskram pathyakram
scholarship शिष्यवृत्ती शिष्यवृत्ति छात्रवृत्ति shishyavrutti shishyavritti chhatravritti
stipend विद्यावेतन वृत्ती वृत्ति vidyavetan
other दुसर दूसर अन्य इतर dusar dusr
girl मुलीं मुली छात्राओं छात्राओ लड़क mulin muli
boy मुलग मुलां लड़के
family कुटुंब परिवार kutumb parivar
income उत्पन्न आमदनी आय utpann
scheme योजना yojana yojna
attendance उपस्थित हजेरी हाजिरी hajeri haziri hajiri
renewal नूतनीकरण नवीनीकरण नविनिकरण नुतनीकरण navinikaran
year वर्ष साल varsh sal
current चालू वर्तमान सध्य chalu
fee शुल्क फीस फी shulk
tuition शिक्षणशुल्क
reimbursement प्रतिपूर्ती प्रतिपूर्ति परतावा भरपाई
refund वापस परत परतफेड वापसी परतावा vapas wapas parat wapsi
regulator नियामक विनियामक niyamak
authority प्राधिकरण pradhikaran
report अहवाल रिपोर्ट ahaval ahwal
approved मंजूर मंजुरी स्वीकृत मान्यता manjur
decision निर्णय nirnay
revision वाढ वृद्धि सुधारित संशोधित vadh
record नोंद नोंदी नोंदीत प्रविष्टि nond
row पंक्ति ओळ पंक्ती
total एकूण कुल विभाजन ekun
quota कोटा kota
benefit लाभ सहाय्य
apply अर्ज आवेदन arj avedan apply
applicant अर्जदार आवेदक avedak
candidate उमेदवार उम्मीदवार umedvar
fresh नवीन नव्या नये नए naye
state राज्य rajya
outside बाहेर बाहर महाराष्ट्राबाहेर
study शिकत शिक्षणाभ्यास पढ़ाई
document कागदपत्र दस्तावेज कागद kagaz kagad
scrutiny छाननी जांच जाँच पडताळणी पडताळ जान्च jaanch
verification सत्यापन तपासणी जांच तपास पडताळणी
physical प्रत्यक्ष भौतिक खुद khud
register पंजीकरण नोंदणी nondani nondni
notice सूचना अधिसूचना suchana soochna
application अर्ज आवेदन arj avedan
form फॉर्म आवेदनपत्र
number क्रमांक संख्या नंबर kramank
same एकच समान तोच ekach
both दोन्ही दोनों donhi dono
session सत्र satra
correction दुरुस्ती सुधार बदल बदलणे संशोधन sudhar durusti
change बदल बदलू परिवर्तन
admit प्रवेशपत्र प्रवेशपत्रिका
post डाक टपाल daak takapal tapal
send पाठव भेज
question प्रश्न prashna
answer उत्तर uttar
wrong चुक गलत चुकी
negative नकारात्मक वजा कपात कापतात कटौती
mark गुण अंक gun
challenge आव्हान चुनौती chunauti
key कुंजी
provisional तात्पुरत अस्थायी
unit इकाई एकक
coordinate निर्देशांक
geometry ज्यामिति भूमिती
syllabus अभ्यासक्रम पाठ्यक्रम
paper प्रश्नपत्र प्रश्नपत्रिका
part भाग bhag
first पहिल प्रथम पहले pahil
second दुसऱ दुसर दूसरे dusre
round फेरी फेऱ फेरे चरण
seat जागा सीट
deadline मुदत अंतिम
extension मुदतवाढ विस्तार मुदतवाढी मुदतवाढीच्या
day दिवस दिन divas
date तारख तारी तारीख दिनांक divshi tarakh tarikh
time वेळ समय time
duration कालावधी अवधि कालमर्यादा
minute मिनिट मिनट minut
hour तास घंटे
amount रक्कम राशि
percent टक्के प्रतिशत टक्केवारी
minimum किमान न्यूनतम
maximum कमाल अधिकतम
relaxation सवलत छूट
maharashtra महाराष्ट्र
india भारत
download डाउनलोड
website संकेतस्थळ वेबसाइट
rule नियम
available उपलब्ध
required आवश्यक अनिवार्य जरूरी ज़रूरी
mandatory बंधनकारक
online ऑनलाइन
bank बँक बैंक
payment भुगतान भरणा भुगतान
placement नियुक्ती नियुक्ति
start सुरु प्रारंभ
process प्रक्रिया
level स्तर
address पत्ता पता
contact संपर्क
name नाव नाम nav nam
language भाषा
november नोव्हेंबर नवंबर
october ऑक्टोबर अक्तूबर अक्टूबर
january जानेवारी जनवरी
"""
PHRASES = {
    r"आर्थिक.{0,14}(?:कमज़ोर|कमजोर|दुर्बल)": "ews",
    r"म[ॅै]ट्रि(?:क|को)त्तर|matricottar|post[ -]?matric": "post matric",
    r"इतर मागास|अन्य पिछड़|other backward class": "obc",
    r"संयुक्त प्रवेश परीक्ष|joint entrance exam": "jee",
    r"प्रवेश पत्र|प्रवेशपत्र|pravesh patra|admit card": "admit card",
    r"संगणक प्रणाली|कंप्यूटर प्रणाली": "software",
    r"संगणक अनुप्रयोग|computer applications?": "computer application",
    r"शिक्षण शुल्क|शिक्षणशुल्क": "tuition fee",
    r"शुल्क नियामक|fees? regulat(?:or|ing|ory) authority": "fra",
    r"महाडीबीटी|महा.?डी.?बी.?टी": "mahadbt",
    r"\b(?:b[ .]?tech|b\.e\.)\b": "btech engineering",
    r"\b(?:m[ .]?tech|m\.e\.)\b": "mtech engineering",
    r"(?:राष्ट्रीय|नई|नयी|nayi|new|national) (?:शिक्षा|शिक्षण|shiksha|education) (?:नीति|धोरण|niti|policy)": "nep",
}
TOKEN = re.compile(r"[a-z0-9]+|[\u0900-\u097f]+")
STOP = set(
    "the and are for from which where what when this that there how does can with were these have will per them does their your about according get given should did during under need all must would asked its does page list include show tell provide any such like you may find much many please could know into mention was who out other than college institution university student official information website mmcoe maharashtra have is on at of or as to a in an by if it be do so I me my we no as his her are ka ki ko ke kya kis se hai hain ke liye kab pe par mein mai mujhe wale wali kaun kon kahan kitna kitne kaise tha thi hota hoti nahi che chya madhye madhe chya cha chi var la aahe ahe ahet kay kontya konate konte konti kiti kuthe sathi madhun shakat kara sanga wala te tar milte tyasathi kasa konta karne kya dene milta ek namud konasathi ही तो या हे का के से की को हैं है क्या कैसे कोण कोणती कोणत्या काय च्या चे चा ची आहे आहेत साठी मध्ये किंवा कोणता किती की पर और का व हे आहे एक या वर मला ते का कोणते कोणत्या त्या इस दिया में से लिए किस यह कुठे कहाँ जाता नाही आणि हे एक या आपले अगर क्या ने थे हैं था का आता आहे का".lower().split()
)


def phonetic(s):
    return re.sub("aa+", "a", s.replace("ee", "i").replace("oo", "u").replace("w", "v"))


ALIAS = {}
for line in LEXICON.strip().splitlines():
    en, *equiv = line.split()
    for term in equiv:
        ALIAS.setdefault(phonetic(term), set()).add(en)


@lru_cache(maxsize=30000)
def roots(token):
    if not token.isascii() or not token.isalpha():
        return token
    token = {
        "exam": "examination",
        "examiner": "examiner",
        "duration": "duration",
        "outsider": "outside",
        "centres": "venue",
        "centre": "venue",
        "center": "venue",
        "regulatory": "regulator",
        "regulating": "regulator",
        "registration": "register",
        "registered": "register",
        "admissions": "admission",
        "application": "application",
        "applications": "application",
        "applying": "apply",
        "applicants": "applicant",
        "citizenship": "nationality",
        "counseling": "counselling",
        "permitted": "permit",
        "allowed": "permit",
        "allow": "permit",
        "individual": "personal",
        "personalized": "personal",
        "training": "training",
        "industry": "industry",
        "companies": "company",
        "revision": "revision",
        "revised": "revision",
        "renew": "renewal",
        "studying": "study",
        "approval": "approved",
        "established": "establish",
        "establishment": "establish",
        "penalty": "negative",
        "marking": "mark",
        "refunds": "refund",
        "refundable": "refund",
        "participation": "participate",
        "families": "family",
        "facilities": "facility",
        "prohibited": "prohibit",
        "eligibility": "eligible",
        "sent": "send",
        "admitted": "admission",
        "admitting": "admission",
        "applicable": "apply",
        "applied": "apply",
        "applicant": "applicant",
        "minutes": "minute",
        "timing": "time",
        "candidates": "candidate",
        "software": "software",
        "provisionally": "provisional",
        "opening": "open",
        "provisional": "provisional",
    }.get(token, token)
    if (
        len(token) > 3
        and token.endswith("s")
        and not token.endswith(("ss", "us", "is", "ms", "ds", "cs"))
    ):
        return token[:-1]
    return token


def tokens(text, local=False):
    raw = re.sub(r"\bco[- ]ordinate", "coordinate", search_form(text))
    if not raw.isascii() or local:
        raw += " " + " ".join(
            value for pattern, value in PHRASES.items() if re.search(pattern, raw)
        )
    out = []
    for t in TOKEN.findall(raw):
        if t in STOP or len(t) < 2 and not t.isdigit():
            continue
        mapped = None
        if (local or not t.isascii()) and len(t) < 42:
            key = phonetic(t)
            for k in range(len(key), max(3, len(key) - 9) - 1, -1):
                if key[:k] in ALIAS:
                    mapped = ALIAS[key[:k]]
                    break
        if mapped:
            out.extend(sorted(roots(v) for v in mapped))
        else:
            out.append(roots(t))
    return [w for w in out if w not in STOP]


@dataclass(frozen=True)
class Intent:
    profile: object
    detected: object
    terms: tuple
    concepts: tuple
    normalized: str
    scope: str | None
    parts: tuple


def understand(query):
    p = interpret_documentary_query(query)
    raw = search_form(query)
    extracted = list(tokens(raw, True))
    extracted.extend(tokens(" ".join(p.concepts)))
    terms = set(extracted)
    extracted.extend(tokens(p.canonical, True))
    if re.search(r"मदत कक्ष|help desk", raw):
        extracted.append("helpdesk")
    if re.search(r"प्रश्नोत्तर|prashnottar", raw):
        extracted.append("faq")
    if re.search(r"महाविद्यालयीन", raw):
        extracted.append("college")
    if re.search(r"\b(?:pragati|saksham)\b|प्रगती|प्रगति|सक्षम", raw):
        extracted.append("saksham" if "सक्षम" in raw or "saksham" in raw else "pragati")
    terms = set(extracted)
    if re.search(r"मुदतवाढ|मुदत वाढ|extend(?:ed)?|विस्तार", raw):
        extracted.append("extension")
    if re.search(r"संस्थास्तर|संस्था स्तर|institutional|institute.level", raw):
        extracted.extend(["institute", "level"])
    if "postgraduate" in terms:
        if "engineering" in terms:
            extracted.append("mtech")
        if "management" in terms:
            extracted.append("mba")
        if "computer" in terms and "application" in terms:
            extracted.append("mca")
    if "undergraduate" in terms and "engineering" in terms:
        extracted.append("btech")
    if "jee" in terms or "nta" in terms:
        source = "NTA_JEE"
    elif "mahadbt" in terms or (
        ("scholarship" in terms or "reimbursement" in terms) and "mmcoe" not in raw
    ):
        source = "MAHADBT"
    elif "cet" in terms or "cap" in terms and "fee" not in terms:
        source = "MAHA_CET"
    elif "mmcoe" in raw or terms & {
        "library",
        "department",
        "hostel",
        "placement",
        "counselling",
        "club",
    }:
        source = "MMCOE"
    else:
        source = None
    more = []
    for group in (
        ("name", "nomenclature"),
        ("incorrect", "wrong"),
        ("office", "order"),
        ("nationality", "national"),
        ("register", "registration"),
        ("outside", "out"),
        ("technology", "it"),
        ("admit", "card"),
        ("helpdesk", "helpline"),
        ("objective", "peo"),
        ("year", "academic"),
        ("connect", "contact"),
        ("course", "programme"),
        ("megabyte", "mb"),
        ("entry", "admitted"),
        ("exam", "test"),
    ):
        if set(group) & terms:
            more.extend(group)
    if "fee" in terms and "education" in terms:
        more.append("tuition")
    if "pharmacy" in terms:
        more.append("pharm")
    if "application" in terms and "fee" in terms:
        more.append("admission")
    if terms & {"time", "duration", "hour", "minute"}:
        more.extend(["minute", "duration", "hour"])
    if terms & {"date", "deadline", "extension"}:
        more.extend(["date", "deadline"])
    if terms & {"mark", "negative", "wrong"}:
        more.extend(["mark", "negative"])
    if terms & {"eligible", "required", "condition"}:
        more.extend(["eligible", "mandatory"])
    if terms & {"quota", "category"}:
        more.append("category")
    if "fresh" in terms:
        more.append("fresher")

    if "postgraduate" in terms and "management" in terms:
        more.append("management")
    if terms & {"second", "first", "part", "round", "session"}:
        if "second" in terms or re.search(r"\b(?:two|do|don|2)\b|दोन|दो\b", raw):
            more.extend(["ii", "2"])
        if "first" in terms or "1" in terms:
            more.extend(["first", "1"])
    if "fee" in terms and terms & {"regulator", "authority"}:
        more.append("fra")
    if "post" in terms and "admit" in terms:
        more.append("send")

    if "entrance" in terms and "examination" in terms and "jee" not in terms:
        more.append("cet")
    if "electrical" in terms or "mechanical" in terms:
        more.append("engineering")
    main = tuple(dict.fromkeys(extracted))
    extras = tuple(dict.fromkeys(more))
    # Keep the unaltered dates and the original explicit slots separate from the lexical expansion.
    reformulated = " ".join([*main, *p.years, *extras])
    parts = tuple(
        tuple(tokens(clause, True)) for clause in re.split(r"\s+(?:and|और|आणि|ani|aur)\s+", raw)
    )
    return Intent(p, detect(query), main, extras, reformulated or query, source, parts)
