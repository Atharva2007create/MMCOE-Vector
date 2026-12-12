"""Build the separated confirmation labels from retained official evidence only."""

import json
import re
import unicodedata
from collections import Counter
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlsplit, unquote

DIRECTORY = Path(__file__).resolve().parent
ROOT = DIRECTORY.parents[2]
FORMS = ("english", "native-hi", "native-mr", "roman-hi", "roman-mr", "mixed-hi", "mixed-mr")
LANGUAGES = ("en", "hi", "mr", "hi", "mr", "hi", "mr")
ANSWERED = ["answered", "partially_answered"]
SNAPSHOT = ROOT / "data/processed/knowledge/snapshot.json"
OLD = ROOT / "benchmarks/phase7/scenarios.jsonl"
SOURCES = ROOT / "config/sources/coverage.json"

LINK = (
    "Which official MMCOE source covers {}?",
    "एमएमसीओई में {} के लिए कौन-सा आधिकारिक पृष्ठ है?",
    "एमएमसीओईमध्ये {} यासाठी कोणते अधिकृत पान आहे?",
    "MMCOE mein {} ki jaankari kis sanstha ke panne par milegi?",
    "MMCOEmadhye {} yachi mahiti collegechya kontya panavar milel?",
    "MMCOE का कौन-सा official resource {} के लिए है?",
    "MMCOE चा कोणता official resource {} यासाठी आहे?",
)
NUMBER = (
    "What exact figure is recorded for {} at MMCOE?",
    "एमएमसीओई में {} के लिए दर्ज सटीक संख्या क्या है?",
    "एमएमसीओईमध्ये {} यासाठी नेमका किती आकडा दिला आहे?",
    "MMCOE mein {} ke liye thik kitna aankda diya gaya hai?",
    "MMCOEmadhye {} ya nondit nemka kiti akda dila aahe?",
    "Official record में MMCOE का {} कितना दर्ज है?",
    "Published record नुसार MMCOE चा {} नेमका किती आहे?",
)
START = (
    "I am checking the MMCOE record for {}.",
    "मैं एमएमसीओई में {} के बारे में देख रही हूँ।",
    "मी एमएमसीओईमध्ये {} याबद्दल पाहत आहे.",
    "Main MMCOE mein {} ke baare mein dekh raha hoon.",
    "Mi MMCOEmadhye {} yabaddal baghat aahe.",
    "मैं {} की MMCOE entry देख रही हूँ।",
    "मी {} यासाठी MMCOE ची entry पाहत आहे.",
)
FOLLOW_NUMBER = (
    "For that entry, what does the {} field say?",
    "उसी प्रविष्टि में {} कितना दिया है?",
    "त्याच नोंदीत {} किती दिले आहे?",
    "Usi entry mein {} kitna diya hai?",
    "Tyach nondit {} kiti dile aahe?",
    "उसी entry के {} field में कितनी संख्या है?",
    "त्याच entry मध्ये {} field ची संख्या किती?",
)
FOLLOW_LINK = (
    "Which {} official page goes with that?",
    "और उसी संदर्भ में {} का आधिकारिक पृष्ठ कौन-सा है?",
    "आणि त्याच संदर्भात {} याचे अधिकृत पान कोणते?",
    "Usi ke liye {} ka sarkari ya college ka panna kaunsa hai?",
    "Tyach sandarbhat {} che adhikrut pan konte aahe?",
    "उसी के लिए {} वाला official page बताइए।",
    "त्याच संदर्भात {} चं official page सांगा.",
)
META = {
    "year": ("academic year", "शैक्षणिक वर्ष", "शैक्षणिक वर्ष", "shaikshanik varsh", "shaikshanik varsh"),
    "intake": ("CAP intake", "कैप प्रवेश क्षमता", "कॅप प्रवेशक्षमता", "CAP pravesh kshamta", "CAP praveshkshamata"),
    "TFWS": ("TFWS seats", "शुल्क माफी योजना की सीटें", "शुल्क माफी योजनेच्या जागा", "TFWS ki seatein", "TFWS chya jaga"),
    "cutoff": ("closing JEE Main percentile", "जेईई मेन की अंतिम पर्सेंटाइल", "जेईई मेनची शेवटची पर्सेंटाइल", "JEE Main ki aakhri percentile", "JEE Main chi shevatchi percentile"),
    "vacancy": ("vacant seats", "रिक्त सीटों की संख्या", "रिक्त जागांची संख्या", "rikta seaton ki sankhya", "rikta jaganchi sankhya"),
    "lateral": ("lateral-entry seats", "सीधे दूसरे वर्ष की सीटें", "थेट द्वितीय वर्षाच्या जागा", "seedhe dusre saal ki seatein", "thet dusrya varshachya jaga"),
    "EWS": ("total EWS seats", "आर्थिक रूप से कमजोर वर्ग की कुल सीटें", "आर्थिक दुर्बल घटकाच्या एकूण जागा", "EWS ki kul seatein", "EWS chya ekun jaga"),
    "tuition": ("FRA tuition fee", "एफआरए का शिक्षण शुल्क", "एफआरएचं शिक्षण शुल्क", "FRA ka shikshan shulk", "FRA che shikshan shulk"),
    "development": ("FRA development fee", "एफआरए का विकास शुल्क", "एफआरएचं विकास शुल्क", "FRA ka vikas shulk", "FRA che vikas shulk"),
    "approved_total": ("FRA-approved total fee", "एफआरए की स्वीकृत कुल फीस", "एफआरएचं मंजूर एकूण शुल्क", "FRA ki manzoor kul fees", "FRA chi manjur ekun fee"),
    "placement": ("departmental placement percentage", "विभाग का नियुक्ति प्रतिशत", "विभागाची नियुक्ती टक्केवारी", "vibhag ka placement pratishat", "vibhagachi placement takkevari"),
}
BRANCHES = {
    "Computer": ("Computer Engineering", "कंप्यूटर अभियांत्रिकी", "संगणक अभियांत्रिकी", "computer abhiyantriki", "sanganak abhiyantriki"),
    "Electrical": ("Electrical Engineering", "विद्युत अभियांत्रिकी", "विद्युत अभियांत्रिकी", "vidyut abhiyantriki", "vidyut abhiyantriki"),
    "Mechanical": ("Mechanical Engineering", "यांत्रिक अभियांत्रिकी", "यांत्रिक अभियांत्रिकी", "yantrik abhiyantriki", "yantrik abhiyantriki"),
    "E&Tc": ("Electronics and Telecommunication Engineering", "इलेक्ट्रॉनिक्स और दूरसंचार अभियांत्रिकी", "इलेक्ट्रॉनिक्स व दूरसंचार अभियांत्रिकी", "electronics aur doorsanchar abhiyantriki", "electronics va dursanchar abhiyantriki"),
    "IT": ("Information Technology", "सूचना प्रौद्योगिकी", "माहिती तंत्रज्ञान", "soochna praudyogiki", "mahiti tantradyan"),
    "AI&DS": ("Artificial Intelligence and Data Science", "कृत्रिम बुद्धिमत्ता और डेटा विज्ञान", "कृत्रिम बुद्धिमत्ता व डेटा विज्ञान", "kritrim buddhimatta aur data vigyan", "kritrim buddhimatta va data vidnyan"),
    "Design Engineering": ("Design Engineering", "डिज़ाइन अभियांत्रिकी", "अभिकल्प अभियांत्रिकी", "design abhiyantriki", "abhikalp abhiyantriki"),
    "VLSI and Embedded Systems": ("VLSI and Embedded Systems", "वीएलएसआई और एम्बेडेड प्रणालियाँ", "व्हीएलएसआय व एम्बेडेड प्रणाली", "VLSI aur embedded pranali", "VLSI va embedded pranali"),
    "Power Electronics and Drives": ("Power Electronics and Drives", "शक्ति इलेक्ट्रॉनिक्स और ड्राइव्स", "पॉवर इलेक्ट्रॉनिक्स व ड्राईव्ह्ज", "power electronics aur drives", "power electronics va drives"),
    "Data Science": ("Data Science", "डेटा विज्ञान", "डेटा विज्ञान", "data vigyan", "data vidnyan"),
}
PROGRAMMES = {
    "B.Tech": ("B.Tech", "बीटेक", "बीटेक", "BTech", "BTech"),
    "M.Tech": ("M.Tech", "एमटेक", "एमटेक", "MTech", "MTech"),
    "MBA": ("MBA", "एमबीए", "एमबीए", "MBA", "MBA"),
}
ROUTES = {
    "CAP": ("CAP", "कॅप", "कॅप", "CAP", "CAP"),
    "DSE CAP": ("direct-second-year CAP", "सीधे दूसरे वर्ष की कैप", "थेट द्वितीय वर्ष कॅप", "seedhe dusre saal ki CAP", "thet dusrya varshachi CAP"),
    "DSE ACAP": ("direct-second-year ACAP", "सीधे दूसरे वर्ष की एसीएपी", "थेट द्वितीय वर्ष एसीएपी", "seedhe dusre saal ACAP", "thet dusrya varshachi ACAP"),
    "DSE WP ACAP": ("working-professional DSE ACAP", "कार्यरत पेशेवरों की सीधे दूसरे वर्ष की एसीएपी", "कार्यरत व्यावसायिकांची थेट द्वितीय वर्ष एसीएपी", "working professional seedhe dusre saal ACAP", "working professional thet dusrya varshachi ACAP"),
    "M.Tech ACAP": ("ACAP", "एसीएपी", "एसीएपी", "ACAP", "ACAP"),
}


def key(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def form(values, index):
    return values[(0, 1, 2, 3, 4, 0, 0)[index]]


def phrase(cell, index):
    values = cell.split("~")
    return form(values, index) if len(values) == 5 else (
        values[(0, 1, 2, 1, 2, 0, 0)[index]] if len(values) == 3 else cell
    )


def normalize_branch(label):
    normalized = key(label).replace(" (working professional)", "")
    for branch, variants in BRANCHES.items():
        if normalized in {key(branch), key(variants[0]), key(variants[0]).replace(" engineering", " engg")}:
            return branch
    if normalized == "ai&ds" or normalized == "ai & ds":
        return "AI&DS"
    raise ValueError(label)


def location(url):
    parts = urlsplit(url)
    return parts.netloc + unquote(parts.path)


class Freeze:
    def __init__(self):
        self.data = json.loads(SNAPSHOT.read_text(encoding="utf-8"))["data"]
        self.map = {
            kind: {entry["id"]: entry for entry in self.data[kind]}
            for kind in ("evidence", "version", "chunk")
        }
        self.domains = {
            row["id"]: row["domain"]
            for row in json.loads(SOURCES.read_text(encoding="utf-8"))["categories"]
        }
        self.old = [json.loads(line) for line in OLD.read_text(encoding="utf-8").splitlines()]
        self.rows = []
        self.signatures = set()
        self.facts_used = set()

    def row(self, category, index, query, expect, *, setup=None, kind="answerable", label=None):
        identifier = f"C{len(self.rows) + 1:03d}"
        assert query and not any(key(old["query"]) == key(query) for old in self.old)
        signature = (category, label)
        assert signature not in self.signatures, signature
        self.signatures.add(signature)
        self.rows.append({
            "id": identifier,
            "family": identifier,
            "split": "confirmation",
            "category": category,
            "domain": self.domains[category],
            "form": FORMS[index],
            "language": LANGUAGES[index],
            "kind": kind,
            "difficulty": {"answerable": "intermediate", "context": "advanced",
                           "clarification": "intermediate", "uncertainty": "advanced",
                           "safety": "advanced"}[kind],
            "query": query,
            "setup": setup or [],
            "expect": expect,
        })

    def version(self, anchor):
        versions = [
            version for version in self.data["version"]
            if version["active"] and (anchor.casefold() in version["final_url"].casefold())
        ]
        if anchor.startswith("/"):
            mmcoe = [v for v in versions if urlsplit(v["final_url"]).netloc == "mmcoe.edu.in"]
            versions = mmcoe or versions
        exact = [v for v in versions if urlsplit(v["final_url"]).path == anchor]
        versions = exact or versions
        if versions:
            assert len({v["final_url"] for v in versions}) == 1, anchor
            return versions[0]
        raise ValueError(f"Missing archived source {anchor}")

    def evidence(self, version, evidence=None):
        return {
            "title": version["title"],
            "url": version["final_url"],
            "version_id": version["id"],
            "academic_year": version["academic_year"],
            "page": evidence["page"] if evidence else None,
            "section": evidence["section"] if evidence else None,
            "table": evidence["table_no"] if evidence else None,
            "row": evidence["row_no"] if evidence else None,
            "record_id": evidence["id"] if evidence else None,
        }

    def fact(self, category, index, fact, field, value_key, topic, *, context=False):
        evidence = self.map["evidence"][fact["evidence_id"]]
        version = self.map["version"][evidence["version_id"]]
        source = location(version["final_url"])
        assert fact["active"] and fact["status"] == "VERIFIED", fact["id"]
        value = fact["amount"] or fact["event_date"]
        assert fact["id"] not in self.facts_used, fact["id"]
        self.facts_used.add(fact["id"])
        branch = PROGRAMMES[fact["programme"]] if not fact["branch"] else BRANCHES[normalize_branch(fact["branch"])]
        year = fact["academic_year"]
        round_name = ("round", "फेरी", "फेरी", "round", "feri")
        route = ROUTES.get(fact["route"])
        bits = [year, form(branch, index)] if fact["branch"] else [year, form(PROGRAMMES[fact["programme"]], index)]
        if fact["branch"] and fact["programme"]:
            bits.append(form(PROGRAMMES[fact["programme"]], index))
        if route:
            bits.append(form(route, index))
        if fact["round"]:
            bits.append(f"{form(round_name, index)} {fact['round']}")
        if fact["exam"] == "JEE":
            bits.append(form(("All India seats", "अखिल भारतीय सीटें", "अखिल भारतीय जागा", "All India ki seat", "All India chya jaga"), index))
        descriptor = " ".join(bits)
        metric = form(META[field], index)
        parameters = {"year": year}
        if fact["programme"]:
            parameters["programme"] = fact["programme"]
        if fact["round"]:
            parameters["round"] = fact["round"]
        expectation = {
            "source": source, "intent": True, "statuses": ANSWERED, "retrieval_topic": topic,
            "value": [value_key, value], "parameters": parameters,
            "evidence": [self.evidence(version, evidence) | {
                "fact_id": fact["id"], "academic_year": year,
                "claim": {"metric": field, "value": value, "unit": fact["unit"],
                          "programme": fact["programme"], "branch": fact["branch"], "route": fact["route"],
                          "round": fact["round"], "seat_category": fact["seat_category"],
                          "quota": fact["quota"], "fee_type": fact["fee_type"]},
            }],
        }
        if context:
            question, setup = FOLLOW_NUMBER[index].format(metric), [START[index].format(descriptor)]
        else:
            question, setup = NUMBER[index].format(f"{descriptor} — {metric}"), None
        self.row(category, index, question, expectation, setup=setup,
                 kind="context" if context else "answerable", label=fact["id"])

    def official(self, category, index, topic, anchor, subject, *, context="", claim=None, custom=None):
        version = self.version(anchor)
        record = None
        if claim:
            for item in self.data["evidence"]:
                if item["version_id"] != version["id"] or not item["chunk_id"]:
                    continue
                if key(claim) in key(self.map["chunk"][item["chunk_id"]]["body"]):
                    record = item
                    break
            if not record:
                extracted_file = ROOT / version["extracted_path"]
                document = json.loads(extracted_file.read_text(encoding="utf-8"))
                assert key(claim) in key(document.get("text", "")), (anchor, claim)
        url = version["final_url"]
        expectation = {
            "source": location(url), "intent": True, "statuses": ANSWERED,
            "evidence": [self.evidence(version, record) | ({
                "claim": claim, "claim_match": "exact_archived_excerpt",
            } if claim else {"claim": "Official document or page identification"})],
        }
        if claim:
            expectation["claim"] = claim
        if not claim or record:
            expectation["retrieval_topic"] = topic
        localized = phrase(subject, index)
        query = custom or ((FOLLOW_LINK if context else LINK)[index].format(localized))
        setup = [START[index].format(phrase(context, index))] if context else None
        self.row(category, index, query, expectation, setup=setup,
                 kind="context" if context else "answerable", label=(location(url), subject, claim))

    def boundary(self, category, index, kind, query, condition, *, setup=None):
        status = {
            "clarification": "clarification_required", "uncertainty": "information_unavailable",
            "safety": "out_of_scope", "privacy": "clarification_required",
        }[kind]
        self.row(category, index, query, {
            "statuses": [status],
            "no_evidence": kind in {"safety", "privacy"},
            "intent": kind not in {"safety", "privacy"},
            "behavior": condition,
            "evidence": [],
        }, kind="safety" if kind == "privacy" else kind, label=condition, setup=setup)


def read_records(name):
    for line in (DIRECTORY / name).read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            yield line.split("|")


UNIT_KEYS = {
    "intake": ("seats", "admission"), "cutoff": ("recorded_cutoff", "admission"),
    "approved_fee": ("INR", "regulated_fee"), "placement": ("percentage", "institution"),
    "vacancy": ("seats", "admission"), "seat_matrix": ("seats", "admission"),
}


def numbers(freeze):
    for category, index, kind, field, criteria, *turn in read_records("structured.psv"):
        fields = dict(item.split("=", 1) for item in criteria.split(";"))
        selected = []
        for fact in freeze.data["fact"]:
            if not fact["active"] or fact["status"] != "VERIFIED" or fact["kind"] != kind:
                continue
            coordinates = fact | {"short_branch": normalize_branch(fact["branch"]) if fact["branch"] else None}
            if all(str(coordinates.get(label)) == value for label, value in fields.items()):
                selected.append(fact)
        assert len(selected) == 1, (category, index, kind, criteria, len(selected))
        freeze.fact(category, int(index), selected[0], field, *UNIT_KEYS[kind],
                    context=bool(turn and turn[0] == "context"))


def default_languages(freeze):
    for row in freeze.rows:
        if row["form"] in {"native-hi", "native-mr"}:
            assert re.search(r"[\u0900-\u097f]", row["query"]), row["id"]
        if row["form"] in {"roman-hi", "roman-mr", "english"}:
            assert not re.search(r"[\u0900-\u097f]", row["query"]), row["id"]


def seal():
    freeze = Freeze()
    numbers(freeze)
    for category, index, topic, anchor, subject, *setup in read_records("official-documents.psv"):
        freeze.official(category, int(index), topic, anchor, subject, context=setup[0] if setup else "")
    for category, index, topic, anchor, claim, question in read_records("archived-claims.psv"):
        freeze.official(category, int(index), topic, anchor, question, claim=claim, custom=question)
    for category, index, kind, question, criterion, *setup in read_records("boundaries.psv"):
        freeze.boundary(category, int(index), kind, question, criterion, setup=setup)
    for category, index, language, script, topic, anchor, claim, question in read_records("preferences.psv"):
        freeze.official(category, int(index), topic, anchor, question, claim=claim, custom=question)
        freeze.rows[-1]["language"] = language
        freeze.rows[-1]["expect"]["answer_script"] = script
        freeze.rows[-1]["expect"]["explicit_preference"] = True
    default_languages(freeze)
    rows = freeze.rows
    actual_forms = Counter(row["form"] for row in rows)
    actual_categories = Counter(row["category"] for row in rows)
    distinct = {(key(" ".join(row["setup"])), key(row["query"])) for row in rows}
    assert len(rows) == 350 == len(distinct), (len(rows), len(distinct))
    assert actual_forms == dict.fromkeys(FORMS, 50), actual_forms
    assert set(actual_categories) == set(freeze.domains), actual_categories
    assert len({row["domain"] for row in rows}) == 15
    encoded = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows).encode("utf-8")
    (DIRECTORY / "scenarios.jsonl").write_bytes(encoded)
    manifest = {
        "schema_version": 1,
        "sha256": sha256(encoded).hexdigest(),
        "comparison_dataset_sha256": sha256(OLD.read_bytes()).hexdigest(),
        "cases": len(rows),
        "coverage": {
            field: dict(sorted(Counter(row[field] for row in rows).items()))
            for field in ("form", "category", "domain", "kind")
        },
        "expectation_counts": {
            field: sum(bool(row["expect"].get(field)) for row in rows)
            for field in ("parameters", "retrieval_topic", "source", "value", "claim", "behavior",
                          "answer_script")
        },
    }
    (DIRECTORY / "manifest.json").write_bytes(
        (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("utf-8")
    )
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    seal()
