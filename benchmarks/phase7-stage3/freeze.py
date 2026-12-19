"""Prepare the frozen Stage 3 engineering queries with literal archived anchors."""

import json
from hashlib import sha256

from app.chat.phase7_evaluate import fold
from app.ingestion.__main__ import save
from app.knowledge.__main__ import connect
from audit import CHECKPOINT, HERE, oracle

FORMS = (
    "english",
    "native-hi",
    "native-mr",
    "roman-hi",
    "roman-mr",
    "mixed-hi",
    "mixed-mr",
)

# The expected quote is matched independently to the retained version before
# the retrieval candidate sees the question. No labelled version is supplied to it.
FAMILIES = (
    (
        "pg-computer",
        "46674321",
        "big data analytics",
        (
            "Do the postgraduate Computer Engineering outcomes mention large-scale data analytics?",
            "संगणक अभियांत्रिकी के स्नातकोत्तर अध्ययन में बड़े आँकड़ों का विश्लेषण किस परिणाम में बताया है?",
            "संगणक अभियांत्रिकीच्या पदव्युत्तर अभ्यासातील फलितांमध्ये मोठ्या डेटाचे विश्लेषण येते का?",
            "Computer engineering ke postgraduate programme outcomes mein bade data ka analysis hai kya?",
            "Computer engineering chya padvyuttar abhyaskramat mothya data cha analysis aahe ka?",
            "PG Computer Engineering outcomes में big data analysis का उल्लेख कहाँ है?",
            "Computer Engineering PG च्या शिकण्याच्या फलितांत big data analysis आहे का?",
        ),
    ),
    (
        "power-electronics",
        "add6fdad",
        "design, develop and test power electronic converters and drives",
        (
            "Where does MMCOE say students in the postgraduate power electronics and drives programme design and test converters?",
            "शक्ति इलेक्ट्रॉनिकी और ड्राइव्स के स्नातकोत्तर छात्रों के लिए कन्वर्टर बनाना और जाँचना कहाँ लिखा है?",
            "विद्युत शक्ती इलेक्ट्रॉनिक्स आणि ड्राइव्ह्जच्या पदव्युत्तर अभ्यासात कन्व्हर्टर तयार करणे आणि तपासणे कुठे नमूद आहे?",
            "Power Electronics aur Drives ke postgraduate outcome mein converter design aur testing kahan likha hai?",
            "Power Electronics ani Drives chya PG madhe converters tayar karun tapastat ka?",
            "Power Electronics and Drives PG के learning outcomes में converter design और testing किस जगह दर्ज हैं?",
            "PG Power Electronics and Drives मध्ये converters develop आणि test करायला शिकवतात, याचा संदर्भ कोणता?",
        ),
    ),
    (
        "mechanical-library",
        "22c19f04",
        "books and journals that are required by students of Mechanical Department",
        (
            "What materials are kept specifically for students in the Mechanical Engineering departmental library?",
            "यांत्रिक अभियांत्रिकी के विभागीय पुस्तकालय में विद्यार्थियों के लिए किस तरह की सामग्री रखी जाती है?",
            "यांत्रिकी अभियांत्रिकीच्या विभागीय ग्रंथालयात त्या विभागातील विद्यार्थ्यांसाठी काय ठेवले आहे?",
            "Mechanical Engineering ke vibhagiya pustakalay mein students ke liye kitaab aur journals hote hain kya?",
            "Mechanical Engineering chya vibhagiya granthalayat vidyarthyansathi pustake ani journals ahet ka?",
            "Mechanical departmental library में विद्यार्थियों के लिए books और journals दोनों हैं?",
            "Mechanical च्या विभागीय library मध्ये विद्यार्थ्यांसाठी कोणते वाचन साहित्य ठेवले आहे?",
        ),
    ),
    (
        "library-rule",
        "ebecd861",
        "Use of mobile phones is not permitted in the library",
        (
            "Does the main college library allow students to use their phones inside?",
            "महाविद्यालय के मुख्य पुस्तकालय के अंदर मोबाइल फोन इस्तेमाल करने की अनुमति है क्या?",
            "महाविद्यालयाच्या मुख्य ग्रंथालयात मोबाईल फोन वापरायला चालतो का?",
            "Main college library ke andar mobile phone chalana allowed hai kya?",
            "Mukhya granthalayat mobile phone vaparayla parvangi aahe ka?",
            "Main library के नियमों में mobile phone इस्तेमाल पर क्या पाबंदी है?",
            "मुख्य library मध्ये mobile वापरण्याबाबत कॉलेजचा नियम काय आहे?",
        ),
    ),
    (
        "hsc-eligibility",
        "57a6e16a",
        "Physics and Mathematics as compulsory subjects",
        (
            "Which two HSC subjects are compulsory for the All India first-year engineering candidature?",
            "अखिल भारतीय उम्मीदवारी से प्रथम वर्ष अभियांत्रिकी में प्रवेश के लिए बारहवीं में कौन-से दो विषय अनिवार्य हैं?",
            "अखिल भारतीय उमेदवारीत पहिल्या वर्षाच्या अभियांत्रिकी प्रवेशासाठी बारावीचे कोणते दोन विषय अनिवार्य आहेत?",
            "All India candidature se first-year engineering ke liye HSC ke do compulsory subjects kaun se hain?",
            "All India umedvari ne first year engineering la HSC madhle konte don vishay anivarya ahet?",
            "All India candidature में पहले साल की engineering के लिए HSC के compulsory subjects क्या हैं?",
            "पहिल्या वर्षाच्या अभियांत्रिकीसाठी All India candidature मध्ये HSC चे कोणते विषय अनिवार्य आहेत?",
        ),
    ),
    (
        "minority-allocation",
        "958b34e0",
        "30% scholarship is earmarked for girls students of each minority community",
        (
            "In the archived merit-cum-means minority scholarship rules, what share is set aside for girls in each community?",
            "अल्पसंख्यक समुदायों की योग्यता और आय आधारित छात्रवृत्ति में प्रत्येक समुदाय की छात्राओं के लिए कितना हिस्सा रखा गया है?",
            "अल्पसंख्याकांच्या गुणवत्ता व उत्पन्नाधारित शिष्यवृत्तीत प्रत्येक समाजातील मुलींसाठी किती वाटा ठेवला आहे?",
            "Minority merit cum means scholarship mein har samuday ki ladkiyon ke liye kitna hissa alag rakha hai?",
            "Minority merit cum means scholarship madhye pratyek samajatlya mulinsathi kiti takke aahet?",
            "Minority merit-cum-means scholarship में हर समुदाय की छात्राओं के लिए कौन-सा प्रतिशत तय है?",
            "Minority merit-cum-means योजनेत प्रत्येक समुदायातील मुलींसाठी किती टक्के राखीव आहे?",
        ),
    ),
    (
        "placement-policy",
        "02386d53",
        "One Person One Job",
        (
            "What does MMCOE call the placement cell policy of one job per person?",
            "नियोजन प्रकोष्ठ की एक छात्र के लिए एक नौकरी वाली नीति का प्रकाशित नाम क्या है?",
            "प्रशिक्षण व नियुक्ती कक्षाच्या एका विद्यार्थ्याला एकच नोकरी या धोरणाचे नाव काय आहे?",
            "Placement cell ek student ek naukri wale niyam ko kis naam se batata hai?",
            "Placement cell eka vidyarthyala ek nokri ya dhoranala kay mhanto?",
            "Placement Cell में एक व्यक्ति को एक नौकरी वाली policy किस नाम से दी गई है?",
            "एक विद्यार्थी आणि एक नोकरी या placement policy चे अधिकृत नाव काय आहे?",
        ),
    ),
    (
        "training-notice",
        "0734a5ae",
        "Published May 14, 2026",
        (
            "When was the announcement about introductory hybrid campus training published?",
            "मिश्रित पद्धति के परिचयात्मक परिसर प्रशिक्षण की सूचना किस तारीख को जारी हुई थी?",
            "संकरित पद्धतीच्या प्रारंभिक कॅम्पस प्रशिक्षणाची सूचना कोणत्या दिवशी प्रसिद्ध झाली?",
            "Hybrid campus training ke introductory programmes ka notice kab publish hua tha?",
            "Hybrid campus training chya introductory programme chi suchana kadhi prasiddha zali?",
            "Hybrid campus training के introductory notice की publication date क्या है?",
            "Hybrid mode मधील introductory campus training ची notice कधी प्रकाशित झाली?",
        ),
    ),
    (
        "regulated-fee-document",
        "1c22f5df",
        "Tuition Fee; Fee Rs.: 117826",
        (
            "Which source row records FY B.Tech tuition in the 2026–27 FRA-approved fee schedule?",
            "शुल्क नियामक की २०२६–२७ सूची में प्रथम वर्ष अभियांत्रिकी के शिक्षण शुल्क वाली पंक्ति कहाँ है?",
            "शुल्क नियामकाच्या २०२६–२७ च्या यादीत पहिल्या वर्षाच्या अभियांत्रिकीच्या शिक्षण शुल्काची ओळ कुठे आहे?",
            "FRA approved 2026-27 FY BTech fee schedule ki tuition wali row kahan dekhu?",
            "FRA chya 2026-27 first year BTech fee table madhe tuition chi row kuthe aahe?",
            "FRA 2026–27 दस्तावेज में First Year B.Tech की tuition fee वाली पंक्ति दिखाइए।",
            "FRA 2026–27 शुल्कपत्रकात First Year B.Tech tuition ची ओळ कोणती आहे?",
        ),
    ),
    (
        "historical-employers",
        "327f915e",
        "Employer Feedback 2021-22",
        (
            "Where does the placement support archive list the analysis of employers’ feedback for 2021–22?",
            "नियोक्ताओं की प्रतिक्रिया के विश्लेषण में २०२१–२२ की पुरानी रिपोर्ट कहाँ सूचीबद्ध है?",
            "नियोक्त्यांच्या अभिप्राय विश्लेषणात २०२१–२२ चा जुना अहवाल कुठे दिला आहे?",
            "Placement support ki employer feedback analysis mein 2021-22 ka record kahan listed hai?",
            "Employer feedback analysis madhye 2021-22 cha juna report kontya panavar aahe?",
            "Employer feedback analysis में 2021–22 का archived placement record कहाँ सूची में है?",
            "Placement support च्या employer feedback analysis मध्ये 2021–22 चा report कुठे दिसतो?",
        ),
    ),
)


def main():
    index = json.loads((CHECKPOINT / "catalogue.json").read_bytes())
    engine = connect()
    result = []
    try:
        with engine.connect() as connection:
            for family, prefix, marker, questions in FAMILIES:
                (source,) = [row for row in index if row["id"].startswith(prefix)]
                label = {
                    "url": source["url"],
                    "version_id": source["id"],
                    "passage": marker,
                }
                proof = oracle(connection, label, fold(marker))
                if not proof["supporting_ids"] or not proof["url_matches"]:
                    raise ValueError(f"Archive marker was not verified for {family}")
                label["chunk_ids"] = proof["supporting_ids"]
                for form, question in zip(FORMS, questions, strict=True):
                    result.append(
                        {
                            "id": f"{family}-{form}",
                            "family": family,
                            "component": "confirmation",
                            "form": form,
                            "query": question,
                            "expect": {"evidence": [label]},
                        }
                    )
    finally:
        engine.dispose()
    fixture = HERE / "confirmation.json"
    if fixture.exists():
        raise FileExistsError("The confirmation is already frozen")
    gates = {
        "doc_recall30": 67,
        "doc_hit5": 63,
        "passage_recall24": 67,
        "passage_hit5": 63,
        "form_doc_hit5": 9,
    }
    save(
        fixture,
        {
            "design": "engineering confirmation, ten family-matched queries per input form",
            "gates": gates,
            "cases": result,
        },
    )
    print(sha256(fixture.read_bytes()).hexdigest(), len(result))


if __name__ == "__main__":
    main()
