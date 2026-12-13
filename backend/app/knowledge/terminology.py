"""Conservative English, Hindi and Marathi aliases for evidence retrieval."""

import re

from .common import search_form

MARATHI_ADMISSION_ENQUIRY = (
    r"(?:प्रवेश(?:विषयक|ाची)?\s+(?:चौकशी|विचारपूस)(?:\s+कक्ष(?:ाचे|ाचा|ात)?)?"
    r"|प्रवेशाबद्दल(?=.{0,42}चौकशी\s+(?:केंद्र|कक्ष)))"
)

# Retain the user text and add only the lexical equivalents of recognized terms.
TERMS = tuple(
    (re.compile(pattern), aliases)
    for pattern, aliases in (
        (r"प्रवेश|दाखिला|admissions?|pravesh|dakhla", "admission"),
        (r"पात्रता|योग्यता|eligibility|patrata|yogyata", "eligibility"),
        (r"शुल्क|फीस|\bफी\b|fees?|shulk", "fee"),
        (r"शिष्यवृत्ती|छात्रवृत्ति|chhatravritti|shishyavrut|scholarship", "scholarship"),
        (r"वसतिगृह|वसतीगृह|छात्रावास|hostel|vasatigruh|chhatravaas", "hostel"),
        (r"कागदपत्र|दस्तावेज|documents?|kagadpatr", "documents"),
        (r"आरक्षण|reservation|arakshan", "reservation"),
        (r"कट[ -]?ऑफ|cut[ -]?off", "cutoff"),
        (r"प्रवेश क्षमता|intake|sanctioned strength", "intake intakes"),
        (r"जागांची उपलब्धता|सीट उपलब्धता|vacan|रिक्त|खाली", "vacancy seats"),
        (r"संगणक|कंप्यूटर|computer|sanganak", "computer"),
        (r"पत्ता|पता|\bpatta\b|\baddress\b|disha|संपर्क|contact", "contact address"),
        (r"प्राचार्य|प्रधानाचार्य|principal|pracharya", "principal contact"),
        (r"ग्रंथालय|पुस्तकालय|granthaalay|granthalay|pustakalay|library", "library"),
        (r"अभ्यासक्रम|पाठ्यक्रम|abhyaskram|curriculum|syllabus", "syllabus curriculum"),
        (
            r"व्यायामशाळा|व्यायामशाला|खेळ|क्रीडा|मैदानी|टेबल टेनिस|बुद्धिबळ|vyayamshala|sports|\bgym\b",
            "sports gym",
        ),
        (
            MARATHI_ADMISSION_ENQUIRY + r"|दाखिल[ाे] की पूछताछ|admission enquiry",
            "admission enquiry cell",
        ),
        (r"उद्योजकता|उद्यमिता|entrepreneurship|startup", "entrepreneurship innovation"),
        (r"इन्क्युबेशन|इनक्यूबेशन|incubation", "incubation"),
        (r"\b(?:initial|first)\b.{0,24}\b(?:approval|recognition)\b", "first initial approval"),
        (r"\b(?:starter|introductory)\b.{0,32}\bcampus training\b", "introductory campus training"),
        (r"\bskill development\b.{0,30}\bcertification\b", "certification skill development csdc"),
        (r"\banalog (?:electronics )?(?:lab|laboratory)\b", "analog electronics lab"),
        (r"प्रशिक्षण|prashikshan|training", "training"),
        (r"विभाग|vibhag|department", "department"),
        (r"शाखा|shakha|branches", "branch"),
        (r"प्लेसमेंट|placement|नियुक्ति", "placement"),
        (r"विभागनिहाय|department.wise|aggregate|टक्केवारी|percentage", "reports statistics"),
        (r"औद्योगिक भेट|industrial visit|उद्योग भ्रमण", "industrial visits"),
        (r"अतिथी व्याख्यान|अतिथि व्याख्यान|guest lecture", "guest lecture"),
        (r"विद्यार्थी संघटन|छात्र संघ|students?.? association", "students association"),
        (r"कार्यशाळा|कार्यशाला|workshop", "workshops"),
        (r"माहिती तंत्रज्ञान|सूचना प्रौद्योगिकी|information technology", "information technology"),
        (r"मेकेनिकल|यांत्रिक|mechanical", "mechanical"),
        (
            r"इलेक्ट्रॉनिक्स|दूरसंचार|electronics|telecommunication|\be.tc\b|e&tc",
            "electronics telecommunication",
        ),
        (r"पायाभूत सुविधा|बुनियादी ढाँचा|infrastructure", "infrastructure"),
        (
            r"विभागाची ओळख|विभागाचा परिचय|department introduction|department infrastructure",
            "introduction",
        ),
        (r"तृतीय वर्ष|third.year|\bty\b", "third year ty"),
        (r"अंतिम वर्ष|final.year|अंतिम सत्र", "final year semester"),
        (r"प्रथम वर्ष|पहले वर्ष|pratham varsh|first.year|\bfy\b", "first year fy btech"),
        (r"थेट द्वितीय वर्ष|सीधे दूसरे वर्ष|direct second.year|\bdse\b", "dse second year"),
        (r"सूचना पुस्तिका|माहिती पुस्तिका|पुस्तिका|guide|manual|brochure|गाइड", "guide manual brochure"),
        (r"टप्प्याटप्प्य|चरणबद्ध|step.by.step", "step guide manual"),
        (
            r"संस्थास्तर|संस्थागत कोटे|sanstha quota|institute.level|institutional.quota|\bacap\b",
            "institutional quota notice acap",
        ),
        (r"उमेदवारी|candidature|परतावा|वापस|refund", "admission brochure rules"),
        (r"प्रश्नोत्तर|पूछे जाने वाले प्रश्न|\bfaq\b", "faq faqs"),
        (r"आंतरराष्ट्रीय संबंध|अंतरराष्ट्रीय संबंध|international relations", "international relations cell"),
        (r"सेंटर ऑफ एक्सलन्स|उत्कृष्टता केंद्र|cent(?:re|er) of excellence", "centre excellence"),
        (r"नवकल्पना|नवोपक्रम|नवाचार|innovation|\biic\b", "innovation council iic"),
        (r"स्वअध्ययन|self.study|\bnaac\b", "naac ssr self study"),
        (r"दिव्यांग|divyang|accessibility", "accessibility divyangjan"),
        (r"विद्यार्थी कल्याण|छात्र कल्याण|student welfare", "welfare"),
        (r"राजर्षी|राजर्षि|rajarshi", "rajarshi"),
        (r"समुपदेशन|परामर्श|counsell?ing|samupadeshan", "counselling"),
        (r"भोजनालय|उपाहारगृह|canteen|\bmess\b", "mess canteen"),
        (
            r"\bwhere is\b.{0,110}\bcollege of engineering\b|महाविद्यालय पुण्यात कुठे|कॉलेज पुणे में कहाँ",
            "contact address campus location",
        ),
    )
)


def aliases_for(query: str) -> list[str]:
    return [
        alias for pattern, aliases in TERMS if pattern.search(query) for alias in aliases.split()
    ]


def requires_confirmation(query: str) -> bool:
    """Recognize requests whose answers require live access or a personal commitment."""
    value = search_form(query)
    if re.search(r"\bunpublished\b|अप्रकाशित|अजून.{0,15}जाहीर\s+झालेल[ेी]\s+नाही", value):
        return True
    if re.search(
        r"\bguarantee(?:d)?\b|\bpakka\b|\bguaranteed better\b|\bhami\b|हमखास|हमी|nakkich.{0,30}milel|नक्की.{0,50}(?:आहे का|मिळेल)|पक्का|गारंटी",
        value,
    ):
        return True
    if re.search(
        r"\bcompare\b.{0,60}\bfor me\b|\b(?:mere liye).{0,45}behtar\b|माझ्यासाठी.{0,40}चांगले कॉलेज",
        value,
    ):
        return True
    timing = re.search(
        r"\blive\b|\bnow\b|today|tomorrow|this (?:morning|week|minute)|next week|aaj|abhi|udya|\bkal\b|hafte|आज|उद्या|उद्याच्या|सध्या|या आठवड्यात|अभी|इसी समय|इस समय|अगले हफ्ते|कल",
        value,
    )
    reservation = re.search(
        r"\bbook(?:ed|ing)?\b|appointment|\bslot|available|availability|vacan|\bbed\b|khaali|खाली|रिक्त|रिकाम|मोकळी|आरक्षित|उपलब्ध|वेळ|समय",
        value,
    )
    live_service = re.search(
        r"hostel|वसतिगृह|वसतीगृह|छात्रावास|tour|campus (?:visit|bhet)|परिसर भ्रमण|कॅम्पस भेट|counselling|समुपदेशन|\bseats?\b|जागा|सीट|\bdse\b|working.professional",
        value,
    )
    if timing and reservation and live_service:
        return True
    return bool(
        re.search(r"\bmess\b|मेस|भोजन", value)
        and re.search(
            r"standalone|mess.only|only.{0,12}mess|केवल|स्वतंत्र|swatantra|alag|फक्त|fakt", value
        )
        and re.search(r"fee|charge|shulk|शुल्क|फीस", value)
    )
