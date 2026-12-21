"""Lock two reviewed prompts per archive family, with exact safe text or original table cells."""

import json
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path

from app.chat.phase7_evaluate import fold
from app.ingestion.__main__ import save
from app.knowledge.__main__ import connect
from app.knowledge.disclosure import restricted_passage
from sqlalchemy import text

ROOT = Path(__file__).resolve().parents[2]
HERE = ROOT / "benchmarks/phase7-stage3b"
sys.path.insert(0, str(ROOT / "benchmarks/phase7-stage3"))
from audit import ORACLE

FORMS = (
    "english",
    "native-hi",
    "native-mr",
    "roman-hi",
    "roman-mr",
    "mixed-hi",
    "mixed-mr",
)
# Source-specific identifiers are confined to the scorer. The questions are
# reviewed paraphrases in a two-form rotation, so each form has ten examples.
FAMILIES = (
    (
        "incubation-centre",
        "0b27285c",
        "FMCIII",
        "Which centre does the college's incubation facilities page link to?",
        "MMCOE ke udyam incubation wale panne par kaun se kendra ka web link hai?",
    ),
    (
        "campus-training-audience",
        "d4ad4b6c",
        "Seminars for First Year & Second Year Students",
        "महाविद्यालय के परिसर प्रशिक्षण की सूचना में परिचयात्मक संगोष्ठी किन दो वर्ष के विद्यार्थियों के लिए थी?",
        "Campus training che mahatva samjavnyasathi MMCOE ne kontya don varshanchya vidyarthyansathi seminars ghoshit kele?",
    ),
    (
        "data-science-chapter-history",
        "dc3bbd14",
        "student chapter was established in 2023-24",
        "कृत्रिम बुद्धिमत्ता आणि माहिती विज्ञान विभागातील विद्यार्थी शाखेची स्थापना कोणत्या शैक्षणिक वर्षी झाली?",
        "AI and Data Science के student chapter की स्थापना का academic year क्या था?",
    ),
    (
        "reliance-scholarship-link",
        "10018d7e",
        "Reliance Foundation Scholarship",
        "MMCOE ki scholarship portal links wali suchi mein Reliance ki foundation scholarship ka zikr hai?",
        "MMCOE च्या शिष्यवृत्ती दुव्यांच्या यादीत Reliance Foundation scholarship कुठे आहे?",
    ),
    (
        "industry-employability-partners",
        "892a5a4f",
        "Barclays in association with NASSCOM, NSDC",
        "Udyog ani sanstha samparkat Youth Employability Initiative sathi Barclays barobar konte sanghatan hote?",
        "Which associations partnered with Barclays for the MMCOE Youth Employability Initiative?",
    ),
    (
        "computing-student-chapter-history",
        "bdba1c0a",
        "CSI student chapter for MMCOE is established in the year 2015",
        "Computer Society of India की MMCOE student chapter कब स्थापित हुई?",
        "भारतीय संगणक सोसायटी की महाविद्यालयीन विद्यार्थी शाखा किस वर्ष शुरू हुई थी?",
    ),
    (
        "innovation-council-functions",
        "e94ff4fe",
        "entrepreneurship, and start-up development within the institution",
        "Institution's Innovation Council च्या कामात entrepreneurship आणि नवे उद्योग वाढवणे नमूद आहे का?",
        "महाविद्यालयाच्या नवोपक्रम परिषदेच्या कामांमध्ये उद्योजकता आणि नवउद्योगांना चालना देणे समाविष्ट आहे का?",
    ),
    (
        "engineering-chapter-event",
        "0a7a9254",
        "43 teams and 158 participants",
        "How many teams and participants did the Computer department's ISTE chapter record for its October 2021 Hacksprint v3?",
        "Computer department ki ISTE branch ke October 2021 Hacksprint v3 mein kitni teams aur kitne participants the?",
    ),
    (
        "udaan-exhibition",
        "609629db",
        "featuring 120 projects, with 44 shortlisted",
        "उड़ान परियोजना प्रदर्शनी में कितनी परियोजनाएँ दिखाई गईं और उनमें से कितनी चुनी गईं?",
        "Udaan prakalp pradarshanat kiti prakalp mandale hote ani tyapaiki kiti nivadle?",
    ),
    (
        "pragati-entry-year",
        "e5f271de",
        "admitted to first year of degree level course or second year of degree",
        "मुलींसाठीच्या प्रगती शिष्यवृत्तीच्या पदवी मार्गदर्शक सूचनांनुसार प्रवेश कोणकोणत्या वर्षात असू शकतो?",
        "Pragati scholarship में degree के किन प्रवेश वर्षों के लिए नियम दिया है?",
    ),
    (
        "staff-grievance-governance",
        "3ec7268d",
        "AICTE Approval Process Handbook 2024-27",
        "MMCOE ki staff grievance redressal committee ne AICTE ke kaun se period ke handbook ka reference diya?",
        "कर्मचारी तक्रार निवारण आदेशाने कोणत्या काळच्या AICTE approval handbookचा उल्लेख केला आहे?",
    ),
    (
        "it-education-objective",
        "e343c57a",
        "capabilities to excel as IT professionals",
        "Mahiti tantradnyan vibhagachya pahilya shikshan uddishtat kontya vyavsayik kshamatecha ullekh aahe?",
        "What professional capability appears in the IT department's first programme educational objective?",
    ),
    (
        "cet-cap-ii-all-india",
        "3cac881c",
        "cut off list for all india seats of cap round - ii",
        "Maharashtra CET Cell के 2026–27 CAP round II में All India seats की cutoff सूची का मद कहाँ है?",
        "महाराष्ट्र राज्य प्रवेश परीक्षा कक्ष की २०२६–२७ की केंद्रीकृत प्रवेश प्रक्रिया के दूसरे फेरे की अखिल भारतीय सीटों की कटऑफ सूची कहाँ है?",
    ),
    (
        "cet-extension-date",
        "25c06897",
        "२१.१०.२०२४",
        "Institute-level registration extension in 2024–25 च्या नोटिशीत ऑक्टोबरमधली अंतिम तारीख कोणती होती?",
        "२०२४–२५ च्या संस्थास्तर प्रवेश मुदतवाढीच्या सूचनेनुसार ऑक्टोबरमधील अंतिम तारीख कोणती होती?",
    ),
    (
        "cet-dse-archive-matrix",
        "925c9147",
        "Provisional Seat Matrix for the Academic Year 2023-24",
        "Which provisional seat matrix appears on the older 2024 Maharashtra direct second-year engineering portal?",
        "Maharashtra ke purane 2024 direct second year engineering portal par provisional seat matrix kis academic year ki hai?",
    ),
    (
        "cet-examination-scheme-section",
        "3869ad8d",
        "3 Scheme Of Examination 5",
        "राज्य प्रवेश परीक्षा कक्ष की २०२६ की अद्यतन प्रवेश परीक्षा पुस्तिका में परीक्षा की रूपरेखा किस खंड में है?",
        "MHT CET 2026 chya sudharit mahiti pustiket parikshechi yojana kontya vibhagat dili aahe?",
    ),
    (
        "cet-technical-courses-coverage",
        "d8dd7c4b",
        "Direct Second Year of Pharmacy (B.Pharm.)",
        "२०२६–२७ च्या महाराष्ट्र तांत्रिक प्रवेश पुस्तिकेत औषधनिर्माणशास्त्राच्या थेट द्वितीय वर्षाचा समावेश आहे का?",
        "Maharashtra technical admissions 2026–27 की पुस्तिका में B.Pharm direct second year शामिल है?",
    ),
    (
        "cet-mba-lateral-helpdesk",
        "441ed273",
        "MBA Second Year( Lateral Entry)",
        "Maharashtra CET ke 2025-26 CAP helpdesk ka alag entry MBA lateral second year ke liye hai kya?",
        "2025–26 CET Cell च्या CAP helpdesk मध्ये MBA lateral second year साठी वेगळी नोंद आहे का?",
    ),
    (
        "nta-2025-syllabus-accessible",
        "4577c578",
        "Accessible Version : View(1 MB)",
        "2025 JEE Main abhyaskramachya NTA panavar sulabh avrutti kiti megabytes chi dava dakhavte?",
        "What file size does the NTA list for the accessible version of the JEE Main 2025 syllabus?",
    ),
    (
        "nta-2026-archive-bulletin",
        "09741c85",
        "2 Information Bulletin View PDF",
        "NTA के 2026 JEE Main archive में information bulletin किस link entry में दिया है?",
        "राष्ट्रीय परीक्षा एजेंसी के २०२६ के संयुक्त प्रवेश परीक्षा संग्रह में सूचना पुस्तिका किस मद में है?",
    ),
    (
        "nta-general-helpdesk",
        "94ebc58f",
        "NTA Helpdesk Sr.No.",
        "JEE Main च्या NTA Contact Us page वर general helpdesk कोणत्या heading खाली आहे?",
        "संयुक्त प्रवेश परीक्षेच्या संपर्क पृष्ठावर राष्ट्रीय परीक्षा संस्थेचा सर्वसाधारण मदत कक्ष कोणत्या मथळ्याखाली दिला आहे?",
    ),
    (
        "nta-binomial-content",
        "bae43e07",
        "Binomial theorem for a positiveintegral index",
        "Does the NTA’s 2027 engineering entrance mathematics syllabus specify a positive integral index for the binomial theorem?",
        "2027 ki engineering entrance ki NTA maths syllabus mein binomial theorem ke liye positive integer index hai kya?",
    ),
    (
        "nta-oci-registration",
        "236ca59e",
        "Overseas Citizen of India (OCI) Cardholders may register",
        "राष्ट्रीय परीक्षा एजेंसी के २०२७ के संयुक्त प्रवेश परीक्षा प्रश्नोत्तर में भारत के प्रवासी नागरिक कार्डधारकों को पंजीकरण की अनुमति है क्या?",
        "NTA chya 2027 JEE Main prashnottaramadhe Overseas Citizen of India cardholders nondani karu shaktat ka?",
    ),
    (
        "nta-information-bulletin-vision",
        "259b48c4",
        "give India her demographic dividend",
        "२०२७ संयुक्त प्रवेश परीक्षेच्या माहिती पुस्तिकेत योग्य उमेदवारांना उत्तम संस्थांत प्रवेश मिळण्यामागे कोणता व्यापक लाभ सांगितला आहे?",
        "NTA JEE Main 2027 bulletin के Vision में सही उम्मीदवारों को अच्छे संस्थानों में लेने से भारत को क्या व्यापक लाभ बताया गया है?",
    ),
    (
        "dbt-popup-guidance",
        "3c3d2e0b",
        "पॉप-अप ब्लॉकर मार्गदर्शन",
        "MahaDBT ke Marathi citizen manual mein pop-up rokne wale browser option ke liye kaunsi guide hai?",
        "महाडीबीटीच्या वापरकर्ता पुस्तिका विभागात browser pop-ups अडवले जात असतील तर कोणते मार्गदर्शन आहे?",
    ),
    (
        "dbt-course-label-support",
        "3f3bf517",
        "incorrect nomenclature of the course",
        "Aaple Sarkar DBT chya course disat naslyachya help madhe abhyaskramache naav chukiche asne hi samasya lihili aahe ka?",
        "Where does Aaple Sarkar DBT mention a wrongly named course in the guidance for courses that are missing?",
    ),
    (
        "dbt-mandatory-field-guide",
        "44c4fcae",
        "All * marks fields are mandatory",
        "MahaDBT के Find Eligible Schemes पृष्ठ में asterisk वाले form fields का क्या मतलब है?",
        "महाडीबीटी पर पात्र योजनाएँ खोजने के फ़ॉर्म में तारक चिह्न लगे खानों के बारे में क्या निर्देश है?",
    ),
    (
        "dbt-bank-seeding-guidance",
        "1a480bbf",
        "seed/re-seed his/her Aadhaar in Bank/NPCI",
        "MahaDBT च्या Undisbursement guide मध्ये Aadhaar disabled असल्यास bank/NPCI संबंधी कोणती सूचना दिली आहे?",
        "महाडीबीटीवर लाभ जमा न झाल्यास आधार निष्क्रिय असलेल्या लाभार्थ्याला बँकेशी संबंधित कोणती सूचना दिली आहे?",
    ),
    (
        "dbt-bank-capacity-guidance",
        "4521aa41",
        "Account reached maximum Credit limit set on account by Bank",
        "Which MahaDBT non-payment reason mentions the bank's maximum permitted credit to the account?",
        "MahaDBT par account mein paisa na aane ke kaun se reason mein bank ki maximum credit limit likhi hai?",
    ),
    (
        "dbt-ebc-processing-guide",
        "9948d46b",
        "अर्ज कालमर्यादा 21 कामाचे दिवस",
        "महाडीबीटी के महाविद्यालयीन विद्यार्थी पटल पर राजर्षि छत्रपति शाहू महाराज शिक्षण शुल्क योजना की आवेदन समयसीमा कितने कार्य दिवस है?",
        "MahaDBT college vidyarthi panavar Rajarshi Shahu Maharaj shikshan shulk yojanechi arj kalmaryada kiti kamache divas aahe?",
    ),
    (
        "fra-engineering-2023",
        "95d71083",
        "",
        "२०२३–२४ साठी पहिल्या वर्षाच्या अभियांत्रिकीचा शुल्कनिर्णय शुल्क नियामकाच्या कोणत्या अधिकृत अहवालातील महाविद्यालयाच्या ओळीत आहे?",
        "FRA के 2023–24 First Year B.Tech report में MMCOE का approved fee row कहाँ है?",
    ),
    (
        "fra-mba-2024",
        "4c7c9c66",
        "",
        "FRA ke 2024-25 MBA official report ki EN6156 wali row kahan dekhun?",
        "2024–25 MBA शुल्कासाठी FRA report मधील MMCOE ची अधिकृत row कुठे मिळेल?",
    ),
    (
        "fra-mtech-2025",
        "188b65bb",
        "",
        "2025-26 chya M.Tech sathi FRA report madhli approved fee chi official row kuthe aahe?",
        "Which official FRA report row records MMCOE’s M.Tech approval for 2025–26?",
    ),
    (
        "fra-mba-2026",
        "675c96e4",
        "",
        "FRA के 2026–27 MBA fee report में MMCOE की official approval row कहाँ है?",
        "२०२६–२७ के प्रबंधन स्नातकोत्तर शुल्क के लिए शुल्क नियामक की अधिकृत सूची में महाविद्यालय की कौन-सी पंक्ति है?",
    ),
    (
        "fra-engineering-2026",
        "b3529787",
        "",
        "2026–27 FRA approval report मधली First Year B.Tech साठीची MMCOE row कोणती?",
        "२०२६–२७ च्या शुल्क नियामकाच्या अधिकृत अभियांत्रिकी अहवालात पहिल्या वर्षाच्या महाविद्यालयाच्या मंजुरीची ओळ कुठे आहे?",
    ),
)


def label(connection, prefix, marker):
    (meta,) = (
        connection.execute(
            text("""
        SELECT v.id,v.extracted_path,r.url,r.source_id
        FROM kb_version v JOIN kb_resource r ON r.id=v.resource_id
        WHERE left(v.id,8)=:prefix AND v.active AND v.review_status<>'WITHHELD'
    """),
            {"prefix": prefix},
        )
        .mappings()
        .all()
    )
    base = {"version_id": meta["id"], "url": meta["url"]}
    if marker:
        for row in connection.execute(ORACLE, {"version": meta["id"]}).mappings():
            if (
                row["body"]
                and not restricted_passage(row["body"], meta["url"])
                and fold(marker) in fold(row["body"])
            ):
                return meta["source_id"], {
                    **base,
                    "passage": marker,
                    "chunk_id": row["id"],
                    "page": row["page"],
                    "section": row["section"],
                    "table": row["table_no"],
                    "row": row["row_no"],
                }
        raise ValueError(f"Unverified literal reference {prefix}")
    cells, table, row, ref = connection.execute(
        text("""
        SELECT f.details->'as_printed',e.table_no,e.row_no,e.id
        FROM kb_fact f JOIN kb_evidence e ON e.id=f.evidence_id
        WHERE e.version_id=:version AND e.active AND f.active AND f.status='VERIFIED' AND f.fee_type='approved_total'
    """),
        {"version": meta["id"]},
    ).one()
    extraction = json.loads((ROOT / meta["extracted_path"]).read_bytes())
    if not any(
        part["table"] == table
        and item["row"] == row
        and [cell["value"] for cell in item["cells"]] == cells
        for part in extraction["tables"]
        for item in part["rows"]
    ):
        raise ValueError(f"Original FRA cells were not verified {prefix}")
    proof = " ".join(cells[-5:])
    if restricted_passage(" ".join(cells), meta["url"]):
        raise ValueError(f"Restricted table row {prefix}")
    return meta["source_id"], {
        **base,
        "passage": proof,
        "evidence_id": ref,
        "table": table,
        "row": row,
    }


def main():
    target = HERE / "confirmation.json"
    if target.exists():
        raise FileExistsError("The Stage 3B fixture is already frozen")
    cases = []
    engine = connect()
    try:
        with engine.connect() as con:
            for index, (name, prefix, marker, left, right) in enumerate(FAMILIES):
                authority, expected = label(con, prefix, marker)
                for form, question in (
                    (FORMS[index % 7], left),
                    (FORMS[(index + 3) % 7], right),
                ):
                    cases.append(
                        {
                            "id": f"{name}-{form}",
                            "family": name,
                            "authority": authority,
                            "form": form,
                            "query": question,
                            "component": "confirmation",
                            "expect": {"evidence": [expected]},
                        }
                    )
    finally:
        engine.dispose()
    assert len(FAMILIES) == 35 and Counter(
        row["form"] for row in cases
    ) == dict.fromkeys(FORMS, 10)
    assert {row["authority"] for row in cases} == {
        "MMCOE",
        "MAHA_CET",
        "MAHADBT",
        "MAHA_FRA",
        "NTA_JEE",
    }
    save(
        target,
        {
            "method": "Expected active official version plus original literal passage in the bounded retriever output. Query scope is interpreted from question text.",
            "gates": {
                "recall30": 67,
                "document5": 63,
                "passage24": 67,
                "passage5": 63,
                "each_form_document5": 9,
            },
            "cases": cases,
        },
    )
    print(len(cases), sha256(target.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
