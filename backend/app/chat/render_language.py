"""Localise audited answer templates while retaining original evidence and typed values."""

import re
import unicodedata

from .render_templates import CONDITIONS, GUIDANCE

# These are answer templates, independent of the source of the values.
TEXT = {
    "Official MMCOE Admission Enquiry Cell page.": (
        "MMCOE के प्रवेश पूछताछ कक्ष का आधिकारिक पृष्ठ।",
        "MMCOE प्रवेश चौकशी कक्षाचे अधिकृत पान.",
    ),
    "Which academic year should I use?": (
        "आप किस शैक्षणिक वर्ष की जानकारी चाहते हैं?",
        "तुम्हाला कोणत्या शैक्षणिक वर्षाची माहिती हवी आहे?",
    ),
    "Which academic year should the comparison use?": (
        "तुलना किस शैक्षणिक वर्ष के लिए करें?",
        "तुलना कोणत्या शैक्षणिक वर्षासाठी करायची?",
    ),
    "Which programme should I use, B.Tech, M.Tech or MBA?": (
        "किस कार्यक्रम के लिए जानकारी चाहिए, B.Tech, M.Tech या MBA?",
        "कोणत्या अभ्यासक्रमाची माहिती हवी आहे, B.Tech, M.Tech की MBA?",
    ),
    "Which examination or official merit list are you using?": (
        "आप किस परीक्षा या आधिकारिक मेरिट सूची की बात कर रहे हैं?",
        "तुम्ही कोणती परीक्षा किंवा अधिकृत गुणवत्ता यादी वापरत आहात?",
    ),
    "Do you have the official merit rank or percentile? Marks and qualifying percentages cannot be compared with those cutoffs.": (
        "आपकी आधिकारिक मेरिट रैंक या पर्सेंटाइल क्या है? अंक और अर्हता प्रतिशत की तुलना इस कटऑफ से नहीं की जा सकती।",
        "तुमचा अधिकृत गुणवत्ता क्रमांक किंवा पर्सेंटाइल किती आहे? गुण आणि पात्रतेची टक्केवारी या कटऑफशी तुलना करण्यासाठी वापरता येत नाही.",
    ),
    "Which exam and merit measure does your score refer to, such as JEE Main percentile or rank?": (
        "आपका स्कोर किस परीक्षा का है और वह पर्सेंटाइल है या रैंक, जैसे JEE Main की रैंक?",
        "तुमचा स्कोअर कोणत्या परीक्षेचा आहे आणि तो पर्सेंटाइल आहे की गुणवत्ता क्रमांक, उदाहरणार्थ JEE Main चा क्रमांक?",
    ),
    "Verified information is unavailable for this request.": (
        "इस सवाल के लिए सत्यापित जानकारी उपलब्ध नहीं है।",
        "या प्रश्नासाठी पडताळलेली माहिती उपलब्ध नाही.",
    ),
    "No applicable published passage was found for this part of the question.": (
        "सवाल के इस हिस्से के लिए लागू प्रकाशित जानकारी नहीं मिली।",
        "प्रश्नाच्या या भागासाठी लागू असलेली प्रकाशित माहिती सापडली नाही.",
    ),
    "The knowledge service is temporarily unavailable.": (
        "जानकारी सेवा फिलहाल उपलब्ध नहीं है।",
        "माहिती सेवा सध्या उपलब्ध नाही.",
    ),
    "The official archive cannot confirm this request. Please contact the relevant admission or campus office.": (
        "आधिकारिक अभिलेख से इसकी पुष्टि नहीं हो सकी। संबंधित प्रवेश या परिसर कार्यालय से संपर्क करें।",
        "अधिकृत नोंदींवरून याची खात्री करता आली नाही. संबंधित प्रवेश किंवा परिसर कार्यालयाशी संपर्क साधा.",
    ),
    "Please send your question without personal identifiers, contact details or document numbers.": (
        "अपना सवाल निजी पहचान, संपर्क विवरण या दस्तावेज़ नंबर दिए बिना भेजें।",
        "वैयक्तिक ओळख, संपर्क तपशील किंवा कागदपत्र क्रमांक न देता प्रश्न विचारा.",
    ),
    "I can help with published MMCOE admissions information and official sources.": (
        "मैं MMCOE में प्रवेश की प्रकाशित जानकारी और आधिकारिक स्रोतों के बारे में मदद कर सकता हूँ।",
        "मी MMCOE प्रवेशाची प्रकाशित माहिती आणि अधिकृत स्रोत यांबद्दल मदत करू शकतो.",
    ),
    "Ask about MMCOE, its courses, Maharashtra admissions, entrance exams or scholarships.": (
        "MMCOE, उसके पाठ्यक्रमों, महाराष्ट्र प्रवेश, प्रवेश परीक्षाओं या छात्रवृत्तियों के बारे में पूछें।",
        "MMCOE, त्यातील अभ्यासक्रम, महाराष्ट्रातील प्रवेश, प्रवेश परीक्षा किंवा शिष्यवृत्ती यांबद्दल विचारा.",
    ),
    "I can help with MMCOE courses, fees, admissions, scholarships and official links.": (
        "मैं MMCOE के पाठ्यक्रम, शुल्क, प्रवेश, छात्रवृत्ति और आधिकारिक लिंक की जानकारी दे सकता हूँ।",
        "मी MMCOE चे अभ्यासक्रम, शुल्क, प्रवेश, शिष्यवृत्ती आणि अधिकृत दुवे यांची माहिती देऊ शकतो.",
    ),
    "Language updated. What would you like to know?": (
        "भाषा बदल दी गई है। आप क्या जानना चाहते हैं?",
        "भाषा बदलली आहे. तुम्हाला काय जाणून घ्यायचे आहे?",
    ),
    "Historical cutoffs do not guarantee admission. Verify your eligibility and candidature with the official authority.": (
        "पिछले कटऑफ से प्रवेश की गारंटी नहीं मिलती। अपनी पात्रता और उम्मीदवारी की पुष्टि संबंधित प्राधिकरण से करें।",
        "मागील कटऑफवरून प्रवेशाची हमी मिळत नाही. तुमची पात्रता आणि उमेदवारी संबंधित अधिकृत प्राधिकरणाकडून तपासून घ्या.",
    ),
    "A verified fee for the requested route or quota is unavailable. The general academic fee cannot establish that amount.": (
        "इस प्रवेश मार्ग या कोटे का सत्यापित शुल्क उपलब्ध नहीं है। सामान्य शैक्षणिक शुल्क से उसकी राशि तय नहीं की जा सकती।",
        "या प्रवेश मार्गाचे किंवा कोट्याचे पडताळलेले शुल्क उपलब्ध नाही. सर्वसाधारण शैक्षणिक शुल्कावरून ही रक्कम ठरवता येत नाही.",
    ),
    "Applicable fee records disagree. A total cannot be calculated.": (
        "लागू शुल्क अभिलेखों में अंतर है, इसलिए कुल राशि नहीं निकाली जा सकती।",
        "लागू शुल्क नोंदींमध्ये तफावत असल्याने एकूण रक्कम काढता येत नाही.",
    ),
    "Published fee components disagree with the total.": (
        "प्रकाशित शुल्क घटक कुल राशि से मेल नहीं खाते।",
        "प्रकाशित शुल्क घटकांची बेरीज एकूण रकमेशी जुळत नाही.",
    ),
    "Applicable passages are marked conflicting. Confirm the current information with the institution.": (
        "लागू प्रकाशित विवरण एक-दूसरे से मेल नहीं खाते। मौजूदा जानकारी की पुष्टि संस्थान से करें।",
        "लागू प्रकाशित माहितीत विसंगती आहे. सध्याची माहिती संस्थेकडून खात्री करून घ्या.",
    ),
    "An academic marks check is advisory. Confirm candidature, citizenship, the qualification path, subject or degree requirements, and applicable entrance results. Meeting requirements does not guarantee a seat.": (
        "अंकों की जाँच प्रारंभिक मार्गदर्शन है। उम्मीदवारी, नागरिकता, अर्हता मार्ग, विषय या डिग्री की शर्तें और लागू प्रवेश परीक्षा के नतीजे जाँचें। पात्रता से सीट की गारंटी नहीं मिलती।",
        "गुणांची तपासणी प्राथमिक मार्गदर्शनासाठी आहे. उमेदवारी, नागरिकत्व, पात्रतेचा मार्ग, विषय किंवा पदवीच्या अटी आणि लागू प्रवेश परीक्षेचा निकाल तपासा. पात्रता पूर्ण झाली तरी जागेची हमी मिळत नाही.",
    ),
    "An academic marks check is advisory. Confirm citizenship, the qualification path, subject or degree requirements, and applicable entrance results. Meeting requirements does not guarantee a seat.": (
        "अंकों की जाँच प्रारंभिक मार्गदर्शन है। नागरिकता, अर्हता मार्ग, विषय या डिग्री की शर्तें और लागू प्रवेश परीक्षा के नतीजे जाँचें। पात्रता से सीट की गारंटी नहीं मिलती।",
        "गुणांची तपासणी प्राथमिक मार्गदर्शनासाठी आहे. नागरिकत्व, पात्रतेचा मार्ग, विषय किंवा पदवीच्या अटी आणि लागू प्रवेश परीक्षेचा निकाल तपासा. पात्रता पूर्ण झाली तरी जागेची हमी मिळत नाही.",
    ),
    "The official application is linked from the cited MahaDBT scheme. Confirm the application window, individual eligibility, approval and actual payable fees separately.": (
        "आधिकारिक आवेदन का लिंक दिए गए MahaDBT योजना पृष्ठ पर है। आवेदन अवधि, व्यक्तिगत पात्रता, मंजूरी और वास्तविक देय शुल्क अलग से जाँचें।",
        "अधिकृत अर्जाचा दुवा दिलेल्या MahaDBT योजनेच्या पानावर आहे. अर्जाचा कालावधी, वैयक्तिक पात्रता, मंजुरी आणि प्रत्यक्ष देय शुल्क वेगळे तपासा.",
    ),
    "Fresh applicants need SSC and later marksheets, Maharashtra domicile evidence, prior-year income evidence, the family-beneficiary undertaking and the CAP document. Renewal requires prior-year income evidence and marksheet.": (
        "नए आवेदकों को SSC और बाद की अंकतालिकाएँ, महाराष्ट्र अधिवास और पिछले वर्ष की आय का प्रमाण, परिवार में लाभार्थियों का घोषणापत्र और CAP दस्तावेज़ देना होगा। नवीनीकरण के लिए पिछले वर्ष की आय का प्रमाण और अंकतालिका चाहिए।",
        "नवीन अर्जदारांना SSC व त्यानंतरची गुणपत्रके, महाराष्ट्र अधिवास व मागील वर्षाच्या उत्पन्नाचा पुरावा, कुटुंबातील लाभार्थ्यांबाबत हमीपत्र आणि CAP कागदपत्र द्यावे लागते. नूतनीकरणासाठी मागील वर्षाच्या उत्पन्नाचा पुरावा व गुणपत्रक आवश्यक आहे.",
    ),
    "Complete the authority's prescribed seat acceptance or self-scrutiny before reporting when applicable.": (
        "लागू होने पर संस्थान में रिपोर्टिंग से पहले प्राधिकरण की सीट स्वीकृति या स्व-जाँच पूरी करें।",
        "लागू असल्यास संस्थेत रिपोर्टिंगपूर्वी प्राधिकरणाने सांगितलेली जागा स्वीकृती किंवा स्व-पडताळणी पूर्ण करा.",
    ),
    "Submit the required original documents supporting your claims at the allotted institute and pay the requisite fee on schedule to confirm admission.": (
        "प्रवेश की पुष्टि के लिए आवंटित संस्थान में अपने दावों के मूल दस्तावेज़ जमा करें और नियत समय पर निर्धारित शुल्क भरें।",
        "प्रवेश निश्चित करण्यासाठी जागा मिळालेल्या संस्थेत दाव्यांचे मूळ पुरावे जमा करा आणि नियोजित वेळेत आवश्यक शुल्क भरा.",
    ),
    "The supplied qualifying marks meet the standard threshold.": (
        "दिए गए अर्हता अंक सामान्य न्यूनतम सीमा पूरी करते हैं।",
        "दिलेल्या पात्रता गुणांनी सर्वसाधारण किमान मर्यादा पूर्ण होते.",
    ),
    "The supplied qualifying marks fall below both thresholds for this path.": (
        "दिए गए अर्हता अंक इस मार्ग की दोनों न्यूनतम सीमाओं से कम हैं।",
        "दिलेली पात्रता गुणसंख्या या मार्गासाठीच्या दोन्ही किमान मर्यादांपेक्षा कमी आहे.",
    ),
    "The supplied qualifying marks meet the lower threshold. Maharashtra concession eligibility needs confirmation.": (
        "अर्हता अंक कम न्यूनतम सीमा पूरी करते हैं। महाराष्ट्र की छूट के लिए पात्रता की पुष्टि करें।",
        "पात्रतेचे गुण कमी किमान मर्यादा पूर्ण करतात. महाराष्ट्रातील सवलतीची पात्रता पडताळणे आवश्यक आहे.",
    ),
    "Published coverage is 50% of tuition and exam fees for male students and 100% for female students, paid in two instalments through MahaDBT after approval.": (
        "प्रकाशित लाभ में छात्रों के शिक्षण और परीक्षा शुल्क का 50% तथा छात्राओं का 100% शामिल है। मंजूरी के बाद MahaDBT से दो किस्तों में भुगतान होता है।",
        "प्रकाशित नियमानुसार विद्यार्थ्यांच्या शिक्षण व परीक्षा शुल्काच्या 50% आणि विद्यार्थिनींच्या 100% रकमेचा समावेश आहे. मंजुरीनंतर MahaDBT मार्फत दोन हप्त्यांत रक्कम दिली जाते.",
    ),
    "The published total could not be verified.": (
        "प्रकाशित कुल राशि सत्यापित नहीं हो सकी।",
        "प्रकाशित एकूण रक्कम पडताळता आली नाही.",
    ),
    "No applicable published seat record was found for this scope.": (
        "इस कार्यक्रम और प्रवेश विवरण के लिए सीटों का कोई लागू प्रकाशित रिकॉर्ड नहीं मिला।",
        "या अभ्यासक्रम आणि प्रवेश तपशीलांसाठी जागांची लागू प्रकाशित नोंद सापडली नाही.",
    ),
    "Do you need mess fees for a hostel resident or a day scholar?": (
        "आपको छात्रावास निवासी या बाहर से आने वाले विद्यार्थी का भोजन शुल्क चाहिए?",
        "तुम्हाला वसतिगृहात राहणाऱ्या की बाहेरून येणाऱ्या विद्यार्थ्याचे भोजन शुल्क हवे आहे?",
    ),
    "Is this about campus accessibility or an examination accommodation?": (
        "यह परिसर की सुगम्यता के बारे में है या परीक्षा के लिए विशेष सुविधा के बारे में?",
        "हा प्रश्न परिसराच्या सुलभतेबद्दल आहे की परीक्षेसाठीच्या विशेष सुविधेबद्दल?",
    ),
    "Which college and branch should I compare with MMCOE, and for which academic year?": (
        "MMCOE से किस कॉलेज और शाखा की तुलना करनी है, और किस शैक्षणिक वर्ष के लिए?",
        "MMCOE शी कोणत्या महाविद्यालयाची आणि शाखेची तुलना करायची आहे, आणि कोणत्या शैक्षणिक वर्षासाठी?",
    ),
    "Are you looking for help with applying for admission or for personal counselling?": (
        "आपको प्रवेश आवेदन में मदद चाहिए या व्यक्तिगत परामर्श चाहिए?",
        "तुम्हाला प्रवेश अर्जासाठी मदत हवी आहे की वैयक्तिक समुपदेशन हवे आहे?",
    ),
    "Which programme or branch are you considering, and for which academic year?": (
        "आप किस कार्यक्रम या शाखा और किस शैक्षणिक वर्ष पर विचार कर रहे हैं?",
        "तुम्ही कोणत्या अभ्यासक्रमाचा किंवा शाखेचा आणि कोणत्या शैक्षणिक वर्षाचा विचार करत आहात?",
    ),
    "The archive does not provide current seat inventory.": (
        "अभिलेख में मौजूदा खाली सीटों की संख्या नहीं है।",
        "अभिलेखात सध्या रिक्त असलेल्या जागांची संख्या उपलब्ध नाही.",
    ),
    "Provide the applicable entrance scorecard where the selected qualification path uses one. A school leaving certificate is required when used to substantiate a claim.": (
        "जिस योग्यता मार्ग में प्रवेश परीक्षा लागू है, वहाँ उसका स्कोरकार्ड दें। किसी दावे के प्रमाण के लिए लागू होने पर स्कूल छोड़ने का प्रमाणपत्र दें।",
        "निवडलेल्या पात्रता मार्गाला प्रवेश परीक्षा लागू असल्यास तिचे गुणपत्रक द्या. दावा सिद्ध करण्यासाठी लागू असल्यास शाळा सोडल्याचा दाखला द्या.",
    ),
    "This is the published CAP application checklist for the selected scope. Confirm category evidence, any additional claims and the institute reporting checklist separately.": (
        "यह चुने हुए CAP आवेदन की प्रकाशित सूची है। श्रेणी प्रमाण, अतिरिक्त दावे और संस्थान में रिपोर्टिंग की सूची अलग से जाँचें।",
        "ही निवडलेल्या CAP अर्जाची प्रकाशित यादी आहे. प्रवर्गाचे पुरावे, इतर दावे आणि संस्थेत रिपोर्टिंगची यादी वेगळी तपासा.",
    ),
    "Eligibility depends on the complete current rules and official document verification.": (
        "पात्रता सभी लागू नियमों और आधिकारिक दस्तावेज़ सत्यापन पर निर्भर करती है।",
        "पात्रता सर्व लागू नियमांवर आणि कागदपत्रांच्या अधिकृत पडताळणीवर अवलंबून आहे.",
    ),
    "Check the applicable scheme cycle and official approval. A scholarship is not an automatic fee deduction, and combining awards requires published permission.": (
        "लागू योजना वर्ष और आधिकारिक मंजूरी की पुष्टि करें। छात्रवृत्ति अपने आप शुल्क से नहीं कटती। एक साथ लाभ लेने के लिए नियमों में अनुमति होनी चाहिए।",
        "लागू योजना वर्ष आणि अधिकृत मंजुरी तपासा. शिष्यवृत्तीची रक्कम शुल्कातून आपोआप वजा होत नाही. एकत्र लाभ घेण्यासाठी नियमांनुसार परवानगी आवश्यक आहे.",
    ),
}

LABELS = {
    "Accommodation": ("आवास", "निवास"),
    "Tuition": ("शिक्षण शुल्क", "शिक्षण शुल्क"),
    "Development": ("विकास शुल्क", "विकास शुल्क"),
    "Approved academic fee": ("स्वीकृत शैक्षणिक शुल्क", "मंजूर शैक्षणिक शुल्क"),
    "Hostel and mess": ("छात्रावास और भोजन शुल्क", "वसतिगृह व भोजन शुल्क"),
    "Refundable deposit": ("वापस मिलने वाली जमा राशि", "परत मिळणारी अनामत"),
    "Published hostel total": ("प्रकाशित कुल आवास शुल्क", "प्रकाशित एकूण निवास शुल्क"),
    "historical cutoff": ("पिछला कटऑफ", "मागील कटऑफ"),
    "Published closing merit rank": ("प्रकाशित अंतिम मेरिट रैंक", "प्रकाशित अंतिम गुणवत्ता क्रमांक"),
    "percentile": ("पर्सेंटाइल", "पर्सेंटाइल"),
    "rank": ("मेरिट रैंक", "गुणवत्ता क्रमांक"),
    "round": ("राउंड", "फेरी"),
    "branch": ("शाखा", "शाखा"),
    "academic year": ("शैक्षणिक वर्ष", "शैक्षणिक वर्ष"),
    "admission route": ("प्रवेश मार्ग", "प्रवेश मार्ग"),
    "published seat category": ("प्रकाशित सीट श्रेणी", "प्रकाशित जागा प्रवर्ग"),
    "Principal office email": ("प्राचार्य कार्यालय का ईमेल", "प्राचार्य कार्यालयाचा ईमेल"),
    "College email": ("कॉलेज का ईमेल", "महाविद्यालयाचा ईमेल"),
    "Official address": ("आधिकारिक पता", "अधिकृत पत्ता"),
    "mandatory": ("अनिवार्य", "अनिवार्य"),
    "conditional": ("शर्त लागू होने पर", "अट लागू असल्यास"),
    "CAP criteria": ("CAP के मानदंड", "CAP चे निकष"),
    "See source": ("स्रोत देखें", "स्रोत पाहा"),
}
LABEL_PATTERNS = [(re.compile(rf"\b{re.escape(key)}\b"), value) for key, value in LABELS.items()]
PATTERNS = [
    (
        r"(.+) · Department-wise placement percentage: ([\d.]+)%\.",
        "{} · विभागवार प्लेसमेंट प्रतिशत: {}%।",
        "{} · विभागनिहाय प्लेसमेंटची टक्केवारी: {}%.",
    ),
    (
        r"No comparable verified placement statistic was found for (.+) in (\S+)\.",
        "{} के लिए {} में प्लेसमेंट का कोई सत्यापित तुलनीय आँकड़ा नहीं मिला।",
        "{} साठी {} मध्ये प्लेसमेंटची पडताळलेली तुलनीय आकडेवारी सापडली नाही.",
    ),
    (
        r"No comparable intake record was found for (.+)\.",
        "{} के लिए प्रवेश क्षमता का कोई तुलनीय अभिलेख नहीं मिला।",
        "{} साठी प्रवेश क्षमतेची तुलनीय नोंद सापडली नाही.",
    ),
    (
        r"Application submission: (\d{4}-\d{2}-\d{2}) \((.+)\)\.",
        "आवेदन जमा करने की तारीख: {} ({})।",
        "अर्ज सादर करण्याची तारीख: {} ({}).",
    ),
    (
        r"Estimated tuition component only: (₹[\d.,]+) if approved\. The exam fee component is unavailable for this estimate\.",
        "स्वीकृति मिलने पर केवल शिक्षण शुल्क का अनुमान {} है। इस अनुमान के लिए परीक्षा शुल्क की राशि उपलब्ध नहीं है।",
        "मंजुरी मिळाल्यास केवळ शिक्षण शुल्काचा अंदाज {} आहे. या अंदाजासाठी परीक्षा शुल्काची रक्कम उपलब्ध नाही.",
    ),
    (
        r"Please specify the (.+) for the cutoff\.",
        "कटऑफ के लिए बताएं: {}।",
        "कटऑफसाठी ही माहिती द्या: {}.",
    ),
    (
        r"No verified (approved academic|hostel) fee was found for (\S+)\.",
        "{} का सत्यापित शुल्क नहीं मिला। ({})",
        "{} साठी पडताळलेले शुल्क सापडले नाही. ({})",
    ),
    (
        r"No verified comparable cutoff was found for (.+) under those filters\.",
        "इन शर्तों पर {} का सत्यापित तुलनीय कटऑफ नहीं मिला।",
        "या निकषांवर {} चा पडताळलेला तुलनीय कटऑफ सापडला नाही.",
    ),
    (
        r"A conflicting official record reports (.+)\.",
        "एक असंगत आधिकारिक अभिलेख में {} दर्ज है।",
        "एका विसंगत अधिकृत नोंदीत {} नमूद आहे.",
    ),
    (
        r"Your supplied (rank|percentile) is stronger than the historical cutoff\.",
        "आपकी {} पिछले कटऑफ से बेहतर है।",
        "तुमचा {} मागील कटऑफपेक्षा चांगला आहे.",
    ),
    (
        r"Your supplied (rank|percentile) is weaker than the historical cutoff\.",
        "आपकी {} पिछले कटऑफ से कमज़ोर है।",
        "तुमचा {} मागील कटऑफपेक्षा कमी अनुकूल आहे.",
    ),
    (
        r"Your supplied (rank|percentile) is equal to the historical cutoff\.",
        "आपकी {} पिछले कटऑफ के बराबर है।",
        "तुमचा {} मागील कटऑफइतकाच आहे.",
    ),
    (
        r"The covered components in that hypothetical example total (₹[\d.,]+)\.",
        "उस उदाहरण के पात्र घटकों का कुल {} है।",
        "त्या उदाहरणातील पात्र घटकांची एकूण रक्कम {} आहे.",
    ),
    (
        r"The example maintenance allowance is (₹[\d.,]+)\.",
        "उदाहरण में निर्वाह भत्ता {} है।",
        "या उदाहरणातील निर्वाह भत्ता {} आहे.",
    ),
    (
        r"No final applicable admission timetable was verified for (\S+)\.",
        "{} की अंतिम प्रवेश समय-सारणी सत्यापित नहीं हो सकी।",
        "{} चे अंतिम प्रवेश वेळापत्रक पडताळता आले नाही.",
    ),
    (
        r"Published academic and hostel totals add to (₹[\d,.]+) for (\S+)\. This includes any listed refundable deposit and leaves unverified charges separate\.",
        "प्रकाशित शैक्षणिक और छात्रावास शुल्क मिलाकर {} हैं। यह राशि {} के लिए है। सूची में दर्ज वापसी योग्य जमा इसमें शामिल है। असत्यापित शुल्क अलग हैं।",
        "प्रकाशित शैक्षणिक आणि वसतिगृह शुल्क मिळून {} होतात. ही रक्कम {} साठी आहे. यादीतील परत मिळणारी अनामत यात समाविष्ट आहे. पडताळणी न झालेले शुल्क वेगळे आहे.",
    ),
]

DESCRIPTIONS = {
    "Reading Hall facility for extended hours during exam period": (
        "परीक्षा के दिनों में वाचन कक्ष अधिक समय तक खुला रहता है।",
        "परीक्षेच्या काळात वाचन कक्ष अधिक वेळ उघडा असतो.",
    ),
    "Canteen is a place where students unwind and relax with friends to enjoy good quality, delicious and healthy food at nominal rates.": (
        "छात्र कैंटीन में दोस्तों के साथ आराम कर सकते हैं और कम दाम पर अच्छा, स्वादिष्ट और पौष्टिक भोजन ले सकते हैं।",
        "विद्यार्थी उपाहारगृहात मित्रांसोबत विश्रांती घेऊ शकतात आणि वाजवी दरात चांगले, चवदार व पौष्टिक जेवण घेऊ शकतात.",
    ),
    "A multipurpose hall serves as an indoor sports hub accommodating activities such as Gymnasium, Table Tennis, Carrom and Chess.": (
        "बहुउद्देशीय हॉल में जिम, टेबल टेनिस, कैरम और शतरंज जैसी इनडोर गतिविधियों की सुविधा है।",
        "बहुउद्देशीय सभागृहात व्यायामशाळा, टेबल टेनिस, कॅरम आणि बुद्धिबळ यांसारख्या मैदानी नसलेल्या खेळांची सुविधा आहे.",
    ),
    "To achieve this objective, MIC has facilitated the establishment of Institution’s Innovation Councils (IICs) in Higher Education Institutions across the country.": (
        "MIC ने देश भर के उच्च शिक्षण संस्थानों में Institution’s Innovation Councils (IICs) की स्थापना में सहयोग किया है।",
        "MIC ने देशभरातील उच्च शिक्षण संस्थांमध्ये Institution’s Innovation Councils (IICs) स्थापन करण्यास मदत केली आहे.",
    ),
    "The Department of Computer Engineering at MMCOE was established in 2006 with a vision to produce competent professionals equipped to meet the evolving demands of the technology-driven world.": (
        "MMCOE का Computer Engineering विभाग 2006 में स्थापित हुआ। इसका उद्देश्य बदलती तकनीकी ज़रूरतों के लिए सक्षम पेशेवर तैयार करना है।",
        "MMCOE चा Computer Engineering विभाग 2006 मध्ये स्थापन झाला. बदलत्या तंत्रज्ञानाच्या गरजा पूर्ण करणारे सक्षम व्यावसायिक घडवणे हा त्याचा उद्देश आहे.",
    ),
    "Design and develop Embedded systems to provide solutions in the field of Electronics and Telecommunication Engineering.": (
        "Electronics and Telecommunication Engineering में समस्याओं के समाधान के लिए एंबेडेड सिस्टम का डिज़ाइन और विकास करना शामिल है।",
        "Electronics and Telecommunication Engineering क्षेत्रातील समस्यांवर उपाय शोधण्यासाठी एम्बेडेड सिस्टीमची रचना व विकास करणे याचा समावेश आहे.",
    ),
    "M.Tech in Power Electronics and Drives is a postgraduate program that delves into advanced technologies and applications of power electronics systems.": (
        "M.Tech in Power Electronics and Drives एक स्नातकोत्तर कार्यक्रम है जिसमें पावर इलेक्ट्रॉनिक्स प्रणालियों की उन्नत तकनीक और उनके उपयोग का अध्ययन होता है।",
        "M.Tech in Power Electronics and Drives हा पदव्युत्तर अभ्यासक्रम आहे. त्यात पॉवर इलेक्ट्रॉनिक्स प्रणालींचे प्रगत तंत्रज्ञान आणि उपयोग शिकवले जातात.",
    ),
    "Institute ID –Cards is must for Library transaction.": (
        "पुस्तकालय में लेन-देन के लिए संस्थान का पहचान पत्र आवश्यक है।",
        "ग्रंथालयातील व्यवहारांसाठी संस्थेचे ओळखपत्र आवश्यक आहे.",
    ),
}
ACADEMIC_PATHS = {
    "For the PCM path, a qualifying 10+2 subject aggregate and a positive JEE Main score or nonzero PCM MHT-CET 2026 score. JEE Main takes preference.": (
        "PCM मार्ग के लिए 10+2 के निर्धारित विषयों में अर्हता अंक चाहिए। JEE Main में सकारात्मक स्कोर या PCM MHT-CET 2026 में शून्य से अधिक स्कोर चाहिए। JEE Main को प्राथमिकता दी जाती है।",
        "PCM मार्गासाठी 10+2 मधील निर्धारित विषयांचे पात्रता गुण आवश्यक आहेत. JEE Main चा सकारात्मक स्कोअर किंवा PCM MHT-CET 2026 चा शून्यापेक्षा जास्त स्कोअर आवश्यक आहे. JEE Main ला प्राधान्य दिले जाते.",
    ),
    "10+2 with Physics, Mathematics and an approved third subject, plus a nonzero PCM MHT-CET 2026 score for Maharashtra candidature.": (
        "महाराष्ट्र उम्मीदवारी के लिए 10+2 में भौतिकी, गणित और एक मान्य तीसरा विषय तथा PCM MHT-CET 2026 में शून्य से अधिक स्कोर चाहिए।",
        "महाराष्ट्र उमेदवारीसाठी 10+2 मध्ये भौतिकशास्त्र, गणित आणि मान्य तिसरा विषय, तसेच PCM MHT-CET 2026 मध्ये शून्यापेक्षा जास्त स्कोअर आवश्यक आहे.",
    ),
    "The diploma path requires an approved engineering or technology diploma of at least three years, or two years through lateral entry. The B.Sc. and D.Voc. paths have separate conditions.": (
        "डिप्लोमा मार्ग के लिए इंजीनियरिंग या प्रौद्योगिकी का मान्य डिप्लोमा चाहिए। नियमित मार्ग में कम से कम तीन वर्ष और लेटरल एंट्री में दो वर्ष चाहिए। B.Sc. और D.Voc. की शर्तें अलग हैं।",
        "पदविका मार्गासाठी अभियांत्रिकी किंवा तंत्रज्ञानाची मान्यताप्राप्त पदविका आवश्यक आहे. नियमित मार्गात किमान तीन वर्षे आणि थेट प्रवेशाच्या मार्गात दोन वर्षे आवश्यक आहेत. B.Sc. आणि D.Voc. च्या अटी वेगळ्या आहेत.",
    ),
    "A recognised bachelor’s degree of at least three years. The Maharashtra candidature path requires a nonzero MAH-MBA/MMS-CET 2026 score.": (
        "कम से कम तीन वर्ष की मान्य स्नातक डिग्री चाहिए। महाराष्ट्र उम्मीदवारी मार्ग में MAH-MBA/MMS-CET 2026 का स्कोर शून्य से अधिक होना चाहिए।",
        "किमान तीन वर्षांची मान्यताप्राप्त पदवी आवश्यक आहे. महाराष्ट्र उमेदवारीच्या मार्गासाठी MAH-MBA/MMS-CET 2026 चा स्कोअर शून्यापेक्षा जास्त असावा.",
    ),
    "The degree must meet the university’s relevant discipline and recognition requirements. The published GATE/GPAT and sponsorship alternatives have separate conditions.": (
        "डिग्री में संबंधित विषय और विश्वविद्यालय की मान्यता की शर्तें पूरी होनी चाहिए। प्रकाशित GATE/GPAT और प्रायोजन विकल्पों की अलग शर्तें हैं।",
        "पदवीने संबंधित विषय आणि विद्यापीठाच्या मान्यतेच्या अटी पूर्ण केल्या पाहिजेत. प्रकाशित GATE/GPAT आणि प्रायोजित प्रवेश पर्यायांच्या अटी वेगळ्या आहेत.",
    ),
}

VOWELS = dict(
    zip(
        "अआइईउऊऋएऐओऔॲऑ",
        ("a", "aa", "i", "ee", "u", "oo", "ri", "e", "ai", "o", "au", "e", "o"),
        strict=True,
    )
)
MATRA = dict(
    zip("ािीुूृेैोौॅॉ", ("aa", "i", "ee", "u", "oo", "ri", "e", "ai", "o", "au", "e", "o"), strict=True)
)
CONSONANTS = dict(
    zip(
        "कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसहळ",
        "k kh g gh ng ch chh j jh ny t th d dh n t th d dh n p ph b bh m y r l v sh sh s h l".split(),
        strict=True,
    )
)


def romanise(text):
    chars = unicodedata.normalize("NFC", text)
    parts = []
    for i, char in enumerate(chars):
        following = chars[i + 1 : i + 2]
        if char in CONSONANTS:
            parts.append(CONSONANTS[char])
            if (
                following
                and following not in MATRA
                and following not in "्ंँः़"
                and (following in CONSONANTS or following in VOWELS)
            ):
                parts.append("a")
        elif char in MATRA:
            parts.append(MATRA[char])
        elif char in VOWELS:
            parts.append(VOWELS[char])
        elif char in "ंँः":
            parts.append("n" if char != "ः" else "h")
        elif char not in "़्":
            parts.append("." if char == "।" else char)
    return "".join(parts)


def labels(text, index):
    for pattern, terms in LABEL_PATTERNS:
        text = pattern.sub(terms[index], text)
    return text


def translate_text(text, language):
    if language == "en":
        return text
    index = language == "mr"
    if terms := GUIDANCE.get(text) or TEXT.get(text):
        return terms[index]
    if text.startswith("Official source: "):
        title = text.removeprefix("Official source: ")
        return f"अधिकृत स्रोत: {title}" if index else f"आधिकारिक स्रोत: {title}"
    excerpt = re.fullmatch(r"Official source excerpt: “(.+)”", text)
    if excerpt and excerpt[1] in DESCRIPTIONS:
        return DESCRIPTIONS[excerpt[1]][index]
    scoped = re.fullmatch(r"(\d{4}-\d{2}.*?)\. (.+)", text)
    if scoped and scoped[2] in GUIDANCE:
        scope = scoped[1]
        if scope.endswith(" candidature"):
            scope = scope.removesuffix(" candidature") + (" उमेदवारी" if index else " उम्मीदवारी")
        return f"{scope}. {GUIDANCE[scoped[2]][index]}"
    claim = re.fullmatch(r"For a (.+) claim: (.+)", text)
    if claim and claim[2] in GUIDANCE:
        claim_type = claim[1]
        documents = GUIDANCE[claim[2]][index]
        return (
            f"{claim_type} चा दावा करण्यासाठी: {documents}"
            if index
            else f"{claim_type} का दावा करने के लिए: {documents}"
        )
    institutional = re.fullmatch(
        r"(.+) · (Institutional quota|Vacant seats after CAP|Institute-level admission) · (\d{4}-\d{2})\. "
        r"Obtain document verification through the Competent Authority and apply to the institute under its notified process\.",
        text,
    )
    if institutional:
        routes = {
            "Institutional quota": ("संस्थागत कोटा", "संस्थास्तरीय कोटा"),
            "Vacant seats after CAP": ("CAP के बाद की रिक्त सीटें", "CAP नंतरच्या रिक्त जागा"),
            "Institute-level admission": ("संस्थान स्तर पर प्रवेश", "संस्थास्तरीय प्रवेश"),
        }
        programme = institutional[1]
        if programme == "Technical programme":
            programme = "तांत्रिक अभ्यासक्रम" if index else "तकनीकी पाठ्यक्रम"
        scope = f"{programme} · {routes[institutional[2]][index]} · {institutional[3]}"
        return (
            f"{scope}. सक्षम प्राधिकरणामार्फत कागदपत्रांची पडताळणी करून घ्या आणि संस्थेने जाहीर केलेल्या प्रक्रियेनुसार अर्ज करा."
            if index
            else f"{scope}। सक्षम प्राधिकारी से दस्तावेज़ों का सत्यापन कराएँ और संस्थान की घोषित प्रक्रिया के अनुसार आवेदन करें।"
        )
    condition, separator, caveat = text.partition(" The source's remaining")
    if separator:
        caveat = "The source's remaining" + caveat
        if condition in GUIDANCE and caveat in GUIDANCE:
            return f"{GUIDANCE[condition][index]} {GUIDANCE[caveat][index]}"
    for pattern, hi, mr in PATTERNS:
        match = re.fullmatch(pattern, text)
        if match:
            if match[1] in {"approved academic", "hostel"}:
                scope = "छात्रावास" if match[1] == "hostel" else "स्वीकृत शैक्षणिक"
                if index:
                    scope = "वसतिगृह" if match[1] == "hostel" else "मंजूर शैक्षणिक"
                return (mr if index else hi).format(match[2], scope)
            return (mr if index else hi).format(*(labels(group, index) for group in match.groups()))
    return None


def assessment_text(block, index):
    results = {
        "appears_satisfied": (
            "दी गई जानकारी पर शर्तें पूरी होती दिखती हैं",
            "दिलेल्या माहितीनुसार अटी पूर्ण होत असल्याचे दिसते",
        ),
        "not_satisfied": ("सभी शर्तें पूरी नहीं हैं", "सर्व अटी पूर्ण होत नाहीत"),
        "additional_information_required": ("और जानकारी आवश्यक है", "अधिक माहिती आवश्यक आहे"),
    }
    statuses = {
        "yes": ("हाँ", "होय"),
        "no": ("नहीं", "नाही"),
        "missing": ("जानकारी नहीं दी गई", "माहिती दिलेली नाही"),
    }
    outcome = results.get(block.values.get("outcome"))
    details = []
    for key, status in block.values.items():
        if key == "outcome":
            continue
        if key not in CONDITIONS or status not in statuses:
            return None
        details.append(f"{CONDITIONS[key][index]} — {statuses[status][index]}")
    if outcome is None or not details:
        return None
    statement = ", ".join(details)
    return (
        f"प्राथमिक निष्कर्ष: {outcome[index]}. {statement}. अधिकृत पडताळणी आवश्यक आहे."
        if index
        else f"प्रारंभिक निष्कर्ष: {outcome[index]}। {statement}। आधिकारिक सत्यापन आवश्यक है।"
    )


def source_quote(block, index, script):
    excerpt = re.fullmatch(r"Official source excerpt: “(.+)”", block.text, flags=re.DOTALL)
    if excerpt:
        quote = excerpt[1]
    elif block.kind == "document_item" and not block.values:
        quote = block.text
    else:
        return None
    purpose = {
        "admission_rule": (
            "प्रवेश की शर्तें समझने के लिए उद्धृत नियम को अपने कार्यक्रम और प्रवेश मार्ग के अनुसार पढ़ें।",
            "प्रवेशाच्या अटींसाठी उद्धृत नियम आपल्या अभ्यासक्रम आणि प्रवेशमार्गानुसार वाचा.",
        ),
        "document_item": (
            "दस्तावेज़ की यह शर्त लागू है या नहीं, इसकी पुष्टि अपने प्रवेश मार्ग और श्रेणी के अनुसार करें।",
            "कागदपत्राची ही अट लागू आहे का, ते आपल्या प्रवेशमार्ग आणि प्रवर्गानुसार तपासा.",
        ),
        "document_checklist": (
            "यह दस्तावेज़ सूची का अंश है। अपने प्रवेश मार्ग और श्रेणी की पूरी सूची मूल सूचना में देखें।",
            "हा कागदपत्रांच्या यादीतील उतारा आहे. आपल्या प्रवेशमार्ग आणि प्रवर्गाची पूर्ण यादी मूळ सूचनेत पाहा.",
        ),
        "examination": (
            "परीक्षा से जुड़े निर्देशों के लिए अधिसूचना में परीक्षा का नाम और वर्ष मिलाएँ।",
            "परीक्षेच्या सूचनांसाठी अधिसूचनेतील परीक्षेचे नाव आणि वर्ष जुळते का ते तपासा.",
        ),
        "scholarship_rule": (
            "छात्रवृत्ति के लिए इस नियम की पात्रता शर्तें लागू योजना और शैक्षणिक वर्ष के अनुसार जाँचें।",
            "शिष्यवृत्तीसाठी या नियमातील पात्रता अटी लागू योजना आणि शैक्षणिक वर्षानुसार तपासा.",
        ),
    }
    explanation = purpose.get(
        block.kind,
        (
            "इस अंश का पूरा संदर्भ और लागू शर्तें उद्धृत स्रोत में देखें।",
            "या उताऱ्याचा संपूर्ण संदर्भ आणि लागू अटी उद्धृत स्रोतात पाहा.",
        ),
    )
    label = "मूळ भाषेतील अधिकृत उद्धरण" if index else "मूल भाषा में आधिकारिक उद्धरण"
    introduction = f"{explanation[index]} {label}: "
    if script == "roman":
        introduction = romanise(introduction)
    return block.model_copy(
        update={
            "text": f"{introduction}“{quote}”",
            "original_text": block.text,
            "uses_original_language": True,
        }
    )


def localise_block(block, language, script):
    if language == "en":
        return block
    index = language == "mr"
    original = block.text
    translation = translate_text(original, language)
    if translation is None and block.kind in {"fee", "contact_address", "contact"}:
        candidate = labels(original, index)
        if candidate != original:
            translation = candidate
    if translation is None and block.kind == "historical_cutoff":
        translation = labels(original, index)
        compare = re.search(r"Your supplied .+\.$", original)
        if compare and (translated := translate_text(compare[0], language)):
            translation = translation[: translation.index("Your supplied ")] + translated
    if translation is None and block.kind == "intake":
        translation = original.replace(
            "published intake", "प्रकाशित प्रवेशक्षमता" if index else "प्रकाशित प्रवेश क्षमता"
        )
        translation = translation.replace(" seats.", " जागा." if index else " सीटें।")
        translation = translation.replace("Choice code", "निवड संकेतांक" if index else "विकल्प कोड")
    if translation is None and block.kind in {"seat_matrix", "vacancy"}:
        translation = original.replace("Round ", "फेरी " if index else "राउंड ")
        translation = translation.replace(
            "Published vacancy count", "प्रकाशित रिक्त जागा" if index else "प्रकाशित रिक्त सीटें"
        )
        translation = translation.replace(
            "Published seat allocation", "प्रकाशित जागावाटप" if index else "प्रकाशित सीट आवंटन"
        )
        translation = translation.replace(" seats.", " जागा." if index else " सीटें।")
    if translation is None and block.kind == "admission_rule":
        rule = re.fullmatch(
            r"(.+?)\. (.+) The published marks thresholds are (\d+)% and (\d+)% for eligible Maharashtra concessions\.",
            original,
        )
        if rule and rule[2] in ACADEMIC_PATHS:
            scope = labels(rule[1], index).replace(
                "Maharashtra candidature pathway",
                "महाराष्ट्र उमेदवारी मार्ग" if index else "महाराष्ट्र उम्मीदवारी मार्ग",
            )
            tail = (
                f"प्रकाशित किमान गुण {rule[3]}% आहेत. पात्र महाराष्ट्र सवलतीसाठी ते {rule[4]}% आहेत."
                if index
                else f"प्रकाशित न्यूनतम अंक {rule[3]}% हैं। महाराष्ट्र की लागू छूट के तहत ये {rule[4]}% हैं।"
            )
            translation = f"{scope}. {ACADEMIC_PATHS[rule[2]][index]} {tail}"
    if (
        translation is None
        and block.kind == "scholarship_rule"
        and original.startswith(
            "Rajarshi Chhatrapati Shahu Maharaj Shikshan Shulkh Shishyavrutti Yojna (technical education, 2025–26)."
        )
    ):
        scheme = "Rajarshi Chhatrapati Shahu Maharaj Shikshan Shulkh Shishyavrutti Yojna"
        translation = (
            f"{scheme} (तांत्रिक शिक्षण, 2025–26). भारतीय नागरिकत्व, महाराष्ट्र अधिवास, मान्य अभ्यासक्रमात पात्र EBC/EWS उमेदवार म्हणून CAP प्रवेश, कुटुंबाचे वार्षिक उत्पन्न ₹8 लाखांपर्यंत, त्याच काळात दुसरी शिष्यवृत्ती किंवा विद्यावेतन न घेणे, कुटुंबातील जास्तीत जास्त दोन लाभार्थी आणि शिक्षणातील खंड दोन वर्षांपेक्षा कमी असणे या अटी आहेत. नव्याने प्रवेश घेतलेल्या विद्यार्थ्यांच्या पहिल्या सत्राचा अपवाद वगळता, मागील सत्रात किमान 50% उपस्थिती आवश्यक आहे."
            if index
            else f"{scheme} (तकनीकी शिक्षा, 2025–26)। भारतीय नागरिकता, महाराष्ट्र अधिवास, मान्य पाठ्यक्रम में पात्र EBC/EWS उम्मीदवार के रूप में CAP प्रवेश, परिवार की सालाना आय ₹8 लाख तक, साथ में कोई दूसरी छात्रवृत्ति या वजीफ़ा न लेना, परिवार में अधिकतम दो लाभार्थी और पढ़ाई में दो वर्ष से कम का अंतर ज़रूरी है। नए प्रवेश के पहले सेमेस्टर को छोड़कर पिछले सेमेस्टर में कम से कम 50% उपस्थिति चाहिए।"
        )
    if translation is None and block.kind == "document_checklist":
        cap = re.fullmatch(
            r"(.+)\. CAP application: SSC marksheet, (.+), qualifying-examination marksheet and proof of Indian nationality for domestic candidates\.",
            original,
        )
        if cap:
            qualifications = {
                "relevant bachelor’s degree marksheets": (
                    "संबंधित स्नातक डिग्री की अंकतालिकाएँ",
                    "संबंधित पदवीची गुणपत्रके",
                ),
                "diploma, B.Sc. or other applicable qualifying marksheets": (
                    "डिप्लोमा, B.Sc. या अन्य लागू परीक्षा की अंकतालिकाएँ",
                    "पदविका, B.Sc. किंवा इतर लागू पात्रता परीक्षेची गुणपत्रके",
                ),
                "applicable HSC or equivalent marksheet or qualifying diploma marksheet": (
                    "लागू HSC, समकक्ष परीक्षा या डिप्लोमा की अंकतालिका",
                    "लागू HSC, समकक्ष परीक्षा किंवा पात्र पदविकेचे गुणपत्रक",
                ),
            }
            if cap[2] in qualifications:
                degree = qualifications[cap[2]][index]
                translation = (
                    f"{labels(cap[1], index)}. CAP अर्जासाठी SSC गुणपत्रक, {degree}, पात्रता परीक्षेचे गुणपत्रक आणि देशांतर्गत उमेदवारांसाठी भारतीय राष्ट्रीयत्वाचा पुरावा द्या."
                    if index
                    else f"{labels(cap[1], index)}। CAP आवेदन के लिए SSC अंकतालिका, {degree}, अर्हता परीक्षा की अंकतालिका और घरेलू उम्मीदवारों के लिए भारतीय राष्ट्रीयता का प्रमाण दें।"
                )
    if translation is None and block.kind in {
        "eligibility_component",
        "candidature_rule",
        "scholarship_assessment",
    }:
        translation = assessment_text(block, index)
    if translation is None:
        if quoted := source_quote(block, index, script):
            return quoted
        return block.model_copy(
            update={
                "text": localise_message(original, language, script),
                "original_text": original,
                "uses_original_language": True,
            }
        )
    return block.model_copy(
        update={
            "text": romanise(translation) if script == "roman" else translation,
            "original_text": original,
        }
    )


def localise_message(text, language, script, *, clarification=False):
    if language == "en":
        return text
    translation = translate_text(text, language)
    if translation is None:
        if clarification:
            translation = (
                "योग्य माहिती शोधण्यासाठी कृपया अभ्यासक्रम, शैक्षणिक वर्ष आणि लागू प्रवेश निकष सांगा."
                if language == "mr"
                else "सही जानकारी खोजने के लिए कृपया कार्यक्रम, शैक्षणिक वर्ष और लागू प्रवेश विवरण बताएँ।"
            )
        else:
            translation = f"मूळ इंग्रजी नोंद: {text}" if language == "mr" else f"मूल अंग्रेज़ी विवरण: {text}"
    return romanise(translation) if script == "roman" else translation
