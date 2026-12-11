export type Locale = "en" | "hi" | "mr";
type Copy = readonly [string, string, string];
const index = { en: 0, hi: 1, mr: 2 };
export const local = (copy: Copy, locale: Locale) => copy[index[locale]];

const words = {
  greeting: ["Hello!", "नमस्ते!", "नमस्कार!"],
  introduction: [
    "I’m MMCOE Admission Assistant",
    "मैं MMCOE प्रवेश सहायक हूँ",
    "मी MMCOE प्रवेश सहाय्यक आहे",
  ],
  tagline: [
    "Your smart guide for admissions, courses, and more at MMCOE.",
    "प्रवेश, पाठ्यक्रम और कॉलेज की जानकारी के लिए आपका मार्गदर्शक।",
    "प्रवेश, अभ्यासक्रम आणि महाविद्यालयाच्या माहितीसाठी तुमचा मार्गदर्शक.",
  ],
  home: ["Home", "मुखपृष्ठ", "मुखपृष्ठ"],
  newChat: ["New chat", "नई चैट", "नवीन चॅट"],
  resume: ["Resume chat", "चैट जारी रखें", "चॅट पुढे सुरू करा"],
  topicQuestions: ["Choose a question", "प्रश्न चुनें", "प्रश्न निवडा"],
  placeholder: [
    "Type your admission question…",
    "अपना प्रवेश प्रश्न यहाँ लिखें…",
    "तुमचा प्रवेश प्रश्न येथे लिहा…",
  ],
  send: ["Send question", "प्रश्न भेजें", "प्रश्न पाठवा"],
  stop: ["Stop waiting", "इंतज़ार रोकें", "प्रतीक्षा थांबवा"],
  pending: [
    "Waiting for a verified answer…",
    "सत्यापित उत्तर की प्रतीक्षा है…",
    "पडताळलेल्या उत्तराची प्रतीक्षा आहे…",
  ],
  pendingLanguage: [
    "The pending question keeps its original language settings.",
    "भेजे गए प्रश्न की भाषा सेटिंग वही रहेगी।",
    "पाठवलेल्या प्रश्नाची भाषा सेटिंग तशीच राहील.",
  ],
  assistant: ["MMCOE Assistant", "MMCOE सहायक", "MMCOE सहाय्यक"],
  navigation: ["Chat navigation", "चैट नेविगेशन", "चॅट नेव्हिगेशन"],
  conversation: ["Conversation", "बातचीत", "संभाषण"],
  latest: ["Latest message", "नवीनतम संदेश", "नवीनतम संदेश"],
  langGroup: ["Interface language", "इंटरफ़ेस की भाषा", "इंटरफेसची भाषा"],
  settings: [
    "Reply language & script",
    "उत्तर की भाषा और लिपि",
    "उत्तराची भाषा आणि लिपी",
  ],
  auto: ["Auto", "अपने आप", "आपोआप"],
  native: ["Native script", "मूल लिपि", "मूळ लिपी"],
  roman: ["Roman script", "रोमन लिपि", "रोमन लिपी"],
  replyLanguage: ["Reply language", "उत्तर की भाषा", "उत्तराची भाषा"],
  replyScript: ["Reply script", "उत्तर की लिपि", "उत्तराची लिपी"],
  languageHelp: [
    "Auto detects the question language. Changes apply to future questions.",
    "अपने आप मोड प्रश्न की भाषा पहचानता है। बदलाव आगे के प्रश्नों पर लागू होंगे।",
    "आपोआप मोड प्रश्नाची भाषा ओळखतो. बदल पुढील प्रश्नांना लागू होतील.",
  ],
  close: ["Close", "बंद करें", "बंद करा"],
  cancel: ["Cancel", "रद्द करें", "रद्द करा"],
  confirmNew: ["Start a new chat?", "नई चैट शुरू करें?", "नवीन चॅट सुरू करायची?"],
  newDetail: [
    "A new chat starts without the previous context. Your chosen language stays. Any pending reply will be discarded from this view.",
    "नई चैट में पिछला संदर्भ नहीं रहेगा। चुनी हुई भाषा बनी रहेगी। लंबित उत्तर इस दृश्य में नहीं दिखेगा।",
    "नवीन चॅटमध्ये आधीचा संदर्भ राहणार नाही. निवडलेली भाषा कायम राहील. प्रलंबित उत्तर या दृश्यात दाखवले जाणार नाही.",
  ],
  privacy: ["Privacy & data", "गोपनीयता और डेटा", "गोपनीयता व डेटा"],
  privacyWarning: [
    "Do not share private IDs or bank details.",
    "निजी पहचान या बैंक विवरण साझा न करें।",
    "खासगी ओळख किंवा बँक तपशील देऊ नका.",
  ],
  privacyDetail: [
    "No registration is required. Chat uses temporary, owner-authorised context. This browser keeps the draft and visible transcript in memory while the page is open. Do not share Aadhaar, bank details, passwords, credentials or private certificates.",
    "पंजीकरण आवश्यक नहीं है। चैट में अस्थायी संदर्भ तक केवल सत्र के स्वामी की पहुँच होती है। पेज खुला रहने तक मसौदा और दिखने वाली बातचीत इसी ब्राउज़र की मेमोरी में रहते हैं। आधार, बैंक विवरण, पासवर्ड, लॉगिन जानकारी या निजी प्रमाणपत्र साझा न करें।",
    "नोंदणी आवश्यक नाही. चॅटमधील तात्पुरत्या संदर्भावर फक्त सत्राच्या मालकाचा प्रवेश असतो. पान उघडे असताना मसुदा आणि दिसणारे संभाषण ब्राउझरच्या मेमरीत राहतात. आधार, बँक तपशील, पासवर्ड, लॉगिन माहिती किंवा खासगी प्रमाणपत्रे देऊ नका.",
  ],
  delete: ["Delete conversation", "बातचीत हटाएँ", "संभाषण हटवा"],
  confirmDelete: [
    "Delete this conversation?",
    "यह बातचीत हटाएँ?",
    "हे संभाषण हटवायचे?",
  ],
  deleteDetail: [
    "This requests deletion of the current conversation and its saved context.",
    "इससे वर्तमान बातचीत और उसका सहेजा गया संदर्भ हटाने का अनुरोध भेजा जाएगा।",
    "यामुळे सध्याचे संभाषण आणि जतन केलेला संदर्भ हटवण्याची विनंती जाईल.",
  ],
  deleted: ["Conversation deleted.", "बातचीत हटा दी गई।", "संभाषण हटवले."],
  deleting: [
    "Deleting conversation…",
    "बातचीत हटाई जा रही है…",
    "संभाषण हटवत आहे…",
  ],
  deleteFailed: [
    "Deletion could not be confirmed. Try again from Privacy & data.",
    "हटाने की पुष्टि नहीं हुई। गोपनीयता और डेटा से फिर कोशिश करें।",
    "संभाषण हटवल्याची खात्री झाली नाही. गोपनीयता व डेटा येथून पुन्हा प्रयत्न करा.",
  ],
  attachment: [
    "Why are attachments disabled?",
    "फ़ाइल क्यों नहीं जोड़ सकते?",
    "फाइल का जोडता येत नाही?",
  ],
  attachmentTitle: [
    "Attachments are not available",
    "फ़ाइल जोड़ने की सुविधा उपलब्ध नहीं है",
    "फाइल जोडण्याची सुविधा उपलब्ध नाही",
  ],
  attachmentDetail: [
    "This release accepts text questions only. Please do not share private documents.",
    "इस संस्करण में केवल लिखित प्रश्न पूछ सकते हैं। निजी दस्तावेज़ साझा न करें।",
    "या आवृत्तीत फक्त मजकूर स्वरूपातील प्रश्न स्वीकारले जातात. खासगी कागदपत्रे देऊ नका.",
  ],
  trust: [
    "AI guidance · Official source references",
    "AI मार्गदर्शन · आधिकारिक स्रोत संदर्भ",
    "AI मार्गदर्शन · अधिकृत स्रोत संदर्भ",
  ],
  sources: ["Sources", "स्रोत", "स्रोत"],
  viewSources: ["View sources", "स्रोत देखें", "स्रोत पाहा"],
  page: ["Page", "पृष्ठ", "पृष्ठ"],
  openPortal: [
    "Open official portal?",
    "आधिकारिक पोर्टल खोलें?",
    "अधिकृत पोर्टल उघडायचे?",
  ],
  externalHelp: [
    "Opens in a new tab. This chat stays available.",
    "नई टैब में खुलेगा। यह चैट उपलब्ध रहेगी।",
    "नवीन टॅबमध्ये उघडेल. ही चॅट उपलब्ध राहील.",
  ],
  openWebsite: ["Open website", "वेबसाइट खोलें", "संकेतस्थळ उघडा"],
  officialContact: [
    "Official MMCOE portal",
    "MMCOE का आधिकारिक पोर्टल",
    "MMCOE चे अधिकृत पोर्टल",
  ],
  retry: ["Retry", "फिर कोशिश करें", "पुन्हा प्रयत्न करा"],
  offline: [
    "Chat is unavailable. Official links remain available.",
    "चैट उपलब्ध नहीं है। आधिकारिक लिंक खुले हैं।",
    "चॅट उपलब्ध नाही. अधिकृत दुवे उपलब्ध आहेत.",
  ],
  checking: [
    "Checking chat availability…",
    "चैट की उपलब्धता जाँची जा रही है…",
    "चॅटची उपलब्धता तपासत आहे…",
  ],
  network: [
    "No response was received. The service may have accepted the question.",
    "उत्तर प्राप्त नहीं हुआ। संभव है कि सेवा ने प्रश्न स्वीकार कर लिया हो।",
    "उत्तर मिळाले नाही. सेवेने प्रश्न स्वीकारला असण्याची शक्यता आहे.",
  ],
  sameRequest: [
    "Retry checks the same request.",
    "फिर कोशिश करने पर उसी अनुरोध की स्थिति जाँची जाएगी।",
    "पुन्हा प्रयत्न केल्यावर त्याच विनंतीची स्थिती तपासली जाईल.",
  ],
  busy: [
    "The service is busy. Wait before trying again.",
    "सेवा व्यस्त है। दोबारा कोशिश करने से पहले थोड़ा इंतज़ार करें।",
    "सेवा व्यस्त आहे. पुन्हा प्रयत्न करण्यापूर्वी थोडे थांबा.",
  ],
  invalid: [
    "This question could not be submitted. Review it and try again.",
    "प्रश्न नहीं भेजा जा सका। उसे जाँचकर फिर कोशिश करें।",
    "प्रश्न पाठवता आला नाही. तो तपासून पुन्हा प्रयत्न करा.",
  ],
  unexpected: [
    "The service returned an unexpected response.",
    "सेवा से अप्रत्याशित उत्तर मिला।",
    "सेवेकडून अनपेक्षित उत्तर मिळाले.",
  ],
  tooLong: [
    "This question exceeds the message limit. Shorten it before sending.",
    "प्रश्न तय सीमा से लंबा है। भेजने से पहले इसे छोटा करें।",
    "प्रश्न मर्यादेपेक्षा मोठा आहे. पाठवण्यापूर्वी तो छोटा करा.",
  ],
  stopped: [
    "Stopped waiting. The server may still finish the request.",
    "इंतज़ार रोक दिया गया है। सर्वर अनुरोध पूरा कर सकता है।",
    "प्रतीक्षा थांबवली. सर्व्हरवर विनंती पूर्ण होऊ शकते.",
  ],
  unavailableSession: [
    "This conversation is no longer accessible.",
    "इस बातचीत तक अब पहुँच नहीं है।",
    "हे संभाषण आता उपलब्ध नाही.",
  ],
  expired: [
    "This session has expired.",
    "इस सत्र की अवधि समाप्त हो गई।",
    "या सत्राची मुदत संपली आहे.",
  ],
  fresh: ["Start a fresh session?", "नया सत्र शुरू करें?", "नवीन सत्र सुरू करायचे?"],
  freshDetail: [
    "Earlier context is unavailable. You can review your unsent draft before sending it again.",
    "पिछला संदर्भ उपलब्ध नहीं है। दोबारा भेजने से पहले अपना मसौदा जाँच सकते हैं।",
    "आधीचा संदर्भ उपलब्ध नाही. पुन्हा पाठवण्यापूर्वी मसुदा तपासू शकता.",
  ],
  keepDraft: ["Keep draft", "मसौदा रखें", "मसुदा ठेवा"],
  discardDraft: ["Discard draft", "मसौदा छोड़ें", "मसुदा काढून टाका"],
  restored: [
    "Only saved assistant replies are available after refresh.",
    "रीफ़्रेश के बाद केवल सहेजे गए सहायक उत्तर उपलब्ध हैं।",
    "पान पुन्हा उघडल्यावर फक्त जतन केलेली सहाय्यकाची उत्तरे उपलब्ध असतात.",
  ],
  historyUnavailable: [
    "Saved replies could not be loaded.",
    "सहेजे गए उत्तर लोड नहीं हो सके।",
    "जतन केलेली उत्तरे उघडता आली नाहीत.",
  ],
  replyUnavailable: [
    "The request completed and its reply is unavailable for recovery.",
    "अनुरोध पूरा हो गया, लेकिन उसका उत्तर फिर से प्राप्त नहीं किया जा सकता।",
    "विनंती पूर्ण झाली आहे, पण तिचे उत्तर पुन्हा मिळवता येत नाही.",
  ],
  requestConflict: [
    "This request identifier was already used. Send a new question to continue.",
    "इस अनुरोध का पहचान क्रमांक पहले इस्तेमाल हो चुका है। आगे बढ़ने के लिए नया प्रश्न भेजें।",
    "हा विनंती क्रमांक आधी वापरला आहे. पुढे जाण्यासाठी नवीन प्रश्न पाठवा.",
  ],
  preferenceFailed: [
    "Reply settings could not be saved to this conversation.",
    "इस बातचीत के लिए उत्तर की सेटिंग सहेजी नहीं जा सकी।",
    "या संभाषणासाठी उत्तराची सेटिंग जतन झाली नाही.",
  ],
  publishedOn: ["Published", "प्रकाशित", "प्रकाशित"],
  tuition: ["Tuition", "शिक्षण शुल्क", "शिक्षण शुल्क"],
  developmentFee: ["Development fee", "विकास शुल्क", "विकास शुल्क"],
  hostelMess: ["Hostel and mess", "छात्रावास और भोजन", "वसतिगृह व भोजन"],
  refundableDeposit: [
    "Refundable deposit",
    "वापसी योग्य जमा",
    "परत मिळणारी अनामत",
  ],
  hostelTotal: [
    "Published hostel total",
    "प्रकाशित कुल आवास शुल्क",
    "प्रकाशित एकूण निवास शुल्क",
  ],
  partial: ["Partial evidence", "आंशिक प्रमाण", "अंशतः उपलब्ध पुरावे"],
  conflict: ["Conflicting evidence", "परस्पर विरोधी प्रमाण", "परस्परविरोधी पुरावे"],
  unavailable: ["Not verified", "सत्यापित नहीं", "पडताळणी झालेली नाही"],
  clarify: ["More details needed", "और जानकारी चाहिए", "अधिक माहिती आवश्यक"],
  scope: ["Admissions guidance", "प्रवेश मार्गदर्शन", "प्रवेश मार्गदर्शन"],
  historical: [
    "Historical · no prediction",
    "ऐतिहासिक · पूर्वानुमान नहीं",
    "ऐतिहासिक · अंदाज नाही",
  ],
  approvedFee: ["Published fee", "प्रकाशित शुल्क", "प्रकाशित शुल्क"],
  conditional: [
    "Conditional guidance",
    "शर्तों पर आधारित मार्गदर्शन",
    "अटींवर आधारित मार्गदर्शन",
  ],
  estimate: ["Estimate or example", "अनुमान या उदाहरण", "अंदाज किंवा उदाहरण"],
  eligibility: ["Preliminary eligibility", "प्रारंभिक पात्रता", "प्राथमिक पात्रता"],
  documents: ["Document checklist", "दस्तावेज़ सूची", "कागदपत्रांची यादी"],
  required: ["Mandatory", "अनिवार्य", "अनिवार्य"],
  ifApplicable: ["If applicable", "लागू होने पर", "लागू असल्यास"],
  confirmInstitution: [
    "Confirm with the institution",
    "संस्थान से पुष्टि करें",
    "संस्थेकडून खात्री करा",
  ],
  comparison: [
    "Verified comparison evidence",
    "तुलना के लिए सत्यापित प्रमाण",
    "तुलनेसाठी पडताळलेले पुरावे",
  ],
  roadmap: ["Admission guidance", "प्रवेश मार्गदर्शन", "प्रवेश मार्गदर्शन"],
  deadline: ["Published dates", "प्रकाशित तिथियाँ", "प्रकाशित तारखा"],
  intake: ["Published intake", "प्रकाशित प्रवेश क्षमता", "प्रकाशित प्रवेशक्षमता"],
  contact: ["Official contact", "आधिकारिक संपर्क", "अधिकृत संपर्क"],
  amount: ["Amount", "राशि", "रक्कम"],
  cutoff: ["Reported cutoff", "दर्ज कटऑफ", "नोंदवलेला कटऑफ"],
  evidence: ["Official evidence", "आधिकारिक प्रमाण", "अधिकृत पुरावे"],
  notes: ["Limitations", "सीमाएँ", "मर्यादा"],
  quotation: [
    "Original source quotation",
    "स्रोत का मूल उद्धरण",
    "स्रोताचा मूळ उतारा",
  ],
  omitted: [
    "Private or unsafe content omitted",
    "निजी या असुरक्षित सामग्री हटाई गई",
    "खासगी किंवा असुरक्षित मजकूर वगळला",
  ],
  privateDraft: [
    "Remove private identifiers before sending.",
    "भेजने से पहले निजी पहचान विवरण हटाएँ।",
    "पाठवण्यापूर्वी खासगी ओळख तपशील काढा.",
  ],
} satisfies Record<string, Copy>;

export type Label = keyof typeof words;
export type Translate = (key: Label) => string;
export const translate =
  (locale: Locale): Translate =>
  (key) =>
    local(words[key], locale);

export const topics = {
  about: {
    title: ["About MMCOE", "MMCOE के बारे में", "MMCOE विषयी"],
    subtitle: [
      "Know more about our college",
      "कॉलेज की जानकारी",
      "महाविद्यालयाची माहिती",
    ],
    questions: {
      autonomy: [
        "Is MMCOE autonomous?",
        "क्या MMCOE स्वायत्त है?",
        "MMCOE स्वायत्त आहे का?",
      ],
      location: [
        "What is the postal address of the MMCOE campus in Karvenagar?",
        "कर्वेनगर में MMCOE परिसर का डाक पता क्या है?",
        "कर्वेनगरमधील MMCOE परिसराचा टपाल पत्ता काय आहे?",
      ],
      accreditation: [
        "What accreditations does MMCOE have?",
        "MMCOE को कौन-से प्रत्यायन प्राप्त हैं?",
        "MMCOE ला कोणती अधिस्वीकृती मिळाली आहे?",
      ],
      facilities: [
        "What facilities are available?",
        "MMCOE में कौन-सी सुविधाएँ हैं?",
        "MMCOE मध्ये कोणत्या सुविधा आहेत?",
      ],
      campus: [
        "Tell me about campus life at MMCOE.",
        "MMCOE में कैंपस जीवन कैसा है?",
        "MMCOE मधील विद्यार्थी जीवन कसे आहे?",
      ],
    },
  },
  courses: {
    title: ["Courses & Branches", "कोर्स और शाखाएँ", "अभ्यासक्रम व शाखा"],
    subtitle: [
      "Explore available courses",
      "उपलब्ध पाठ्यक्रम देखें",
      "उपलब्ध अभ्यासक्रम पाहा",
    ],
    questions: {
      engineering: [
        "Which engineering branches are offered?",
        "इंजीनियरिंग की कौन-सी शाखाएँ उपलब्ध हैं?",
        "अभियांत्रिकीच्या कोणत्या शाखा उपलब्ध आहेत?",
      ],
      comparison: [
        "Compare Computer Engineering and IT.",
        "Computer Engineering और IT की तुलना करें।",
        "Computer Engineering आणि IT यांची तुलना करा.",
      ],
      intake: [
        "What is the approved branch intake?",
        "शाखावार स्वीकृत प्रवेश क्षमता कितनी है?",
        "शाखानिहाय मंजूर प्रवेशक्षमता किती आहे?",
      ],
      postgraduate: [
        "Are M.Tech and MBA available?",
        "क्या M.Tech और MBA उपलब्ध हैं?",
        "M.Tech आणि MBA उपलब्ध आहेत का?",
      ],
      dse: [
        "What are the direct second-year options?",
        "सीधे दूसरे वर्ष में प्रवेश के क्या विकल्प हैं?",
        "थेट द्वितीय वर्ष प्रवेशासाठी कोणते पर्याय आहेत?",
      ],
    },
  },
  admission: {
    title: ["Admission Process", "प्रवेश प्रक्रिया", "प्रवेश प्रक्रिया"],
    subtitle: ["Steps, eligibility & more", "पात्रता और चरण", "पात्रता आणि टप्पे"],
    questions: {
      cap: [
        "How do I apply through CAP?",
        "CAP के माध्यम से आवेदन कैसे करें?",
        "CAP द्वारे अर्ज कसा करायचा?",
      ],
      eligibility: [
        "Am I eligible for admission?",
        "क्या मैं प्रवेश के लिए पात्र हूँ?",
        "मी प्रवेशासाठी पात्र आहे का?",
      ],
      cutoffs: [
        "What were the historical cutoffs?",
        "पिछले वर्षों के कटऑफ क्या थे?",
        "मागील वर्षांचे कटऑफ किती होते?",
      ],
      documents: [
        "What documents are required?",
        "कौन-से दस्तावेज़ आवश्यक हैं?",
        "कोणती कागदपत्रे आवश्यक आहेत?",
      ],
      quota: [
        "How does institutional quota work?",
        "संस्थागत कोटे से प्रवेश कैसे होता है?",
        "संस्थास्तरीय कोट्यातून प्रवेश कसा होतो?",
      ],
    },
  },
  fees: {
    title: ["Fees & Scholarships", "फीस और छात्रवृत्ति", "शुल्क व शिष्यवृत्ती"],
    subtitle: [
      "Get details on fees and aid",
      "फीस और आर्थिक सहायता",
      "शुल्क व आर्थिक मदत",
    ],
    questions: {
      approved: [
        "What is the approved annual fee?",
        "स्वीकृत वार्षिक शुल्क कितना है?",
        "मंजूर वार्षिक शुल्क किती आहे?",
      ],
      aid: [
        "Which scholarships may apply?",
        "कौन-सी छात्रवृत्तियाँ लागू हो सकती हैं?",
        "कोणत्या शिष्यवृत्ती लागू होऊ शकतात?",
      ],
      mahadbt: [
        "What documents does MahaDBT need?",
        "MahaDBT के लिए कौन-से दस्तावेज़ चाहिए?",
        "MahaDBT साठी कोणती कागदपत्रे लागतात?",
      ],
      net: [
        "How much might I pay after aid?",
        "आर्थिक सहायता के बाद अनुमानित शुल्क कितना होगा?",
        "आर्थिक मदतीनंतर अंदाजे शुल्क किती असेल?",
      ],
      hostel: [
        "What are the hostel and mess charges?",
        "छात्रावास और भोजन शुल्क कितना है?",
        "वसतिगृह व भोजन शुल्क किती आहे?",
      ],
    },
  },
} satisfies Record<
  string,
  { title: Copy; subtitle: Copy; questions: Record<string, Copy> }
>;

export type Topic = keyof typeof topics;
export const extraCards = {
  links: {
    title: ["Important Links", "महत्वपूर्ण लिंक", "महत्त्वाचे दुवे"],
    subtitle: ["Access official portals", "आधिकारिक पोर्टल", "अधिकृत पोर्टल"],
  },
  ask: {
    title: ["Ask Anything", "कुछ भी पूछें", "काहीही विचारा"],
    subtitle: ["Ask an admission question", "अपना प्रश्न लिखें", "तुमचा प्रश्न लिहा"],
  },
} satisfies Record<string, { title: Copy; subtitle: Copy }>;
