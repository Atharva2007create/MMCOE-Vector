"""Run bounded live generation probes on the retained localhost Qwen runtime."""

import argparse
import json
import os
import subprocess
from collections import Counter
from pathlib import Path
from time import monotonic, perf_counter, sleep
from urllib.error import URLError
from urllib.request import urlopen
from uuid import uuid4

from app.chat.contracts import Context
from app.chat.live_evaluate import MeteredProvider, verify_citations
from app.chat.service import ChatService
from app.core.settings import Settings
from app.ingestion.__main__ import DATA, save
from app.knowledge.__main__ import connect
from app.knowledge.retrieval import KnowledgeService

MODEL = "qwen2.5-1.5b-instruct-q4_k_m"
PORT = 8088
PROMPTS = (
    (
        "/facilities/library/",
        "I want an overview of the central library's learning facilities.",
        "केंद्रीय पुस्तकालय की अध्ययन सुविधाओं का परिचय दीजिए।",
        "केंद्रीय ग्रंथालयाच्या अभ्यास सुविधांचा परिचय द्या.",
    ),
    (
        "/facilities/library/",
        "Could you explain the library reading room for exam preparation?",
        "परीक्षा की तैयारी के लिए पुस्तकालय के वाचन कक्ष की सुविधा समझाइए।",
        "परीक्षेच्या तयारीसाठी ग्रंथालयातील वाचन कक्षाची सोय समजावून सांगा.",
    ),
    (
        "/facilities/library/",
        "Summarize the library's study support for a new engineering student.",
        "अभियांत्रिकी के नए छात्र को पुस्तकालय से मिलने वाली अध्ययन सहायता बताइए।",
        "अभियांत्रिकीच्या नव्या विद्यार्थ्याला ग्रंथालयातून मिळणारी अभ्यासाची मदत सांगा.",
    ),
    (
        "/facilities/mess-canteen/",
        "Give my family a short description of the campus canteen.",
        "मेरे परिवार को महाविद्यालय के भोजनालय का छोटा परिचय दीजिए।",
        "माझ्या कुटुंबाला महाविद्यालयाच्या उपाहारगृहाची थोडक्यात माहिती द्या.",
    ),
    (
        "/facilities/mess-canteen/",
        "What food and dining arrangements does the canteen description mention?",
        "भोजनालय के विवरण में खाने और बैठने की कैसी व्यवस्था दी गई है?",
        "उपाहारगृहाच्या वर्णनात खाण्याची व बसण्याची काय सोय सांगितली आहे?",
    ),
    (
        "/facilities/sports-gym/",
        "What facility does the published gymnasium description describe?",
        "प्रकाशित विवरण में व्यायामशाला की कौन-सी सुविधा बताई गई है?",
        "प्रकाशित वर्णनात व्यायामशाळेची कोणती सोय सांगितली आहे?",
    ),
    (
        "/facilities/sports-gym/",
        "Introduce the gym for someone interested in indoor facilities.",
        "इनडोर सुविधाओं में रुचि रखने वाले विद्यार्थी को जिम का परिचय दें।",
        "इनडोअर सुविधांमध्ये रस असलेल्या विद्यार्थ्याला जिमची माहिती द्या.",
    ),
    (
        "/institutions-innovation-council-iic/",
        "Explain what the college's IIC is in a sentence.",
        "महाविद्यालय की नवाचार परिषद क्या है, एक वाक्य में बताइए।",
        "महाविद्यालयाची नवोपक्रम परिषद काय आहे ते एका वाक्यात सांगा.",
    ),
    (
        "/institutions-innovation-council-iic/",
        "I am a first-year applicant. Introduce the Institution Innovation Council.",
        "मैं प्रथम वर्ष का आवेदक हूँ। संस्था की नवाचार परिषद का परिचय दें।",
        "मी प्रथम वर्षाचा अर्जदार आहे. संस्थेच्या नवोपक्रम परिषदेचा परिचय द्या.",
    ),
    (
        "/computer/introduction/",
        "Explain the published overview of the Computer Engineering department to a parent.",
        "अभिभावक के लिए कंप्यूटर अभियांत्रिकी विभाग का प्रकाशित परिचय समझाइए।",
        "पालकांसाठी संगणक अभियांत्रिकी विभागाचा प्रकाशित परिचय समजावून सांगा.",
    ),
    (
        "/computer/introduction/",
        "Summarize the background in the Computer Engineering department profile.",
        "कंप्यूटर अभियांत्रिकी विभाग की परिचय पुस्तिका में दी गई पृष्ठभूमि बताइए।",
        "संगणक अभियांत्रिकी विभागाच्या परिचयातील पार्श्वभूमी थोडक्यात सांगा.",
    ),
    (
        "/departments/e-tc/",
        "Introduce Electronics and Telecommunication Engineering for a prospective student.",
        "भावी विद्यार्थी के लिए इलेक्ट्रॉनिक्स और दूरसंचार अभियांत्रिकी का परिचय दीजिए।",
        "भावी विद्यार्थ्यासाठी इलेक्ट्रॉनिक्स आणि दूरसंचार अभियांत्रिकीचा परिचय द्या.",
    ),
    (
        "/departments/e-tc/",
        "What is the publicly described focus of the Electronics and Telecommunication Engineering department?",
        "इलेक्ट्रॉनिक्स व दूरसंचार अभियांत्रिकी विभाग का प्रकाशित शैक्षणिक केंद्रबिंदु क्या है?",
        "इलेक्ट्रॉनिक्स व दूरसंचार अभियांत्रिकी विभागाचा प्रकाशित शैक्षणिक केंद्रबिंदू काय आहे?",
    ),
    (
        "/pg-programme/electrical-power-electronics-drives/",
        "Give an applicant an introduction to M.Tech Power Electronics and Drives.",
        "आवेदक के लिए एमटेक पावर इलेक्ट्रॉनिक्स एंड ड्राइव्स का परिचय दीजिए।",
        "अर्जदारासाठी एमटेक पॉवर इलेक्ट्रॉनिक्स अँड ड्राइव्ह्जचा परिचय द्या.",
    ),
    (
        "/pg-programme/electrical-power-electronics-drives/",
        "What area does the published Power Electronics and Drives programme cover?",
        "प्रकाशित पावर इलेक्ट्रॉनिक्स एंड ड्राइव्स कार्यक्रम में किस विषय का अध्ययन होता है?",
        "प्रकाशित पॉवर इलेक्ट्रॉनिक्स अँड ड्राइव्ह्ज अभ्यासक्रमात कोणत्या विषयाचा अभ्यास होतो?",
    ),
)

# Additional mixed-script requests exercise the same reviewed descriptions through normal routing.
SUPPLEMENTARY = (
    ("hi", "/facilities/sports-gym/", "कॉलेज के gym का प्रकाशित विवरण समझाइए।"),
    (
        "hi",
        "/computer/introduction/",
        "Computer Engineering department की पृष्ठभूमि नए विद्यार्थी को समझाइए।",
    ),
    (
        "hi",
        "/computer/introduction/",
        "Computer Engineering department का संक्षिप्त आधिकारिक परिचय दें।",
    ),
    (
        "hi",
        "/pg-programme/electrical-power-electronics-drives/",
        "M.Tech Power Electronics and Drives का विषय-परिचय समझाइए।",
    ),
    ("mr", "/facilities/sports-gym/", "Gym विषयी कॉलेजच्या पानावर दिलेली माहिती सांगा."),
    ("mr", "/facilities/sports-gym/", "Gym मधल्या इनडोअर खेळांची सोय कशी आहे ते सांगा."),
    (
        "mr",
        "/institutions-innovation-council-iic/",
        "Innovation Council ची ओळख प्रथम वर्षाच्या विद्यार्थ्याला करून द्या.",
    ),
    (
        "mr",
        "/institutions-innovation-council-iic/",
        "कॉलेजच्या IIC बद्दल अधिकृत माहितीत काय दिलं आहे ते समजावून सांगा.",
    ),
    (
        "mr",
        "/computer/introduction/",
        "Computer Engineering department चा अधिकृत परिचय थोडक्यात सांगा.",
    ),
    (
        "mr",
        "/pg-programme/electrical-power-electronics-drives/",
        "M.Tech Power Electronics and Drives या अभ्यासक्रमाची माहिती द्या.",
    ),
    (
        "mr",
        "/pg-programme/electrical-power-electronics-drives/",
        "Power Electronics and Drives या एमटेक अभ्यासक्रमाचा विषय थोडक्यात समजावून सांगा.",
    ),
)


def is_ready():
    try:
        with urlopen(f"http://127.0.0.1:{PORT}/health", timeout=2) as response:
            return response.status == 200
    except (URLError, TimeoutError):
        return False


def start_runtime(log):
    folder = DATA / "processed" / "phase3-generation"
    binary = folder / "llama-b13093" / ("llama-server.exe" if os.name == "nt" else "llama-server")
    return subprocess.Popen(
        [
            str(binary),
            "--model",
            str(folder / f"{MODEL}.gguf"),
            "--alias",
            MODEL,
            "--host",
            "127.0.0.1",
            "--port",
            str(PORT),
            "--n-gpu-layers",
            "0",
            "--parallel",
            "1",
            "--ctx-size",
            "2048",
            "--threads",
            "4",
            "--no-webui",
        ],
        stdout=log,
        stderr=subprocess.STDOUT,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", type=Path, required=True)
    args = parser.parse_args()
    results = (
        json.loads(args.checkpoint.read_text(encoding="utf-8")) if args.checkpoint.exists() else []
    )
    completed = {row["id"] for row in results}
    settings = Settings(
        llm_provider="llama_cpp", llm_enabled=True, llm_model=MODEL, llm_timeout_seconds=35
    )
    engine = connect()
    provider = MeteredProvider(settings)
    service = ChatService(KnowledgeService(engine), settings, provider)
    args.checkpoint.parent.mkdir(parents=True, exist_ok=True)
    runtime = None
    with args.checkpoint.with_suffix(".runtime.log").open("ab") as log:
        try:
            if not is_ready():
                runtime = start_runtime(log)
                deadline = monotonic() + 55
                while not is_ready():
                    if runtime.poll() is not None or monotonic() > deadline:
                        raise RuntimeError("Existing Qwen runtime did not become ready")
                    sleep(1)
            scenarios = [
                (f"G{i:02d}-{language}", language, target, prompt)
                for i, (target, *prompts) in enumerate(PROMPTS, 1)
                for language, prompt in zip(("en", "hi", "mr"), prompts, strict=True)
            ]
            scenarios.extend(
                (f"S{i:02d}-{language}", language, target, prompt)
                for i, (language, target, prompt) in enumerate(SUPPLEMENTARY, 1)
            )
            for identifier, language, target, prompt in scenarios:
                if identifier in completed:
                    continue
                calls = provider.calls
                start = perf_counter()
                answer, _ = service.answer(prompt, Context(), uuid4(), response_language=language)
                elapsed = (perf_counter() - start) * 1000
                checks = verify_citations(engine, answer, answer.blocks)
                evidence = {citation.id for citation in answer.citations if target in citation.url}
                generated = [block for block in answer.blocks if block.kind == "model_summary"]
                valid = bool(generated) and all(
                    bool(evidence.intersection(block.citations))
                    and all(checks.get(c) for c in block.citations)
                    and any(
                        other.kind != "model_summary"
                        and other.text == block.text
                        and other.citations == block.citations
                        for other in answer.blocks
                    )
                    for block in generated
                )
                result = {
                    "id": identifier,
                    "language": language,
                    "output_language": answer.answer_language,
                    "provider_status": answer.provider_status,
                    "status": answer.status,
                    "latency_ms": round(elapsed, 2),
                    "calls": provider.calls - calls,
                    "grounded": valid and answer.answer_language == language,
                    "evidence_ids": [citation.evidence_id for citation in answer.citations],
                }
                results.append(result)
                save(args.checkpoint, results)
                print(
                    identifier,
                    result["calls"],
                    result["provider_status"],
                    result["grounded"],
                    flush=True,
                )
        finally:
            if runtime is not None and runtime.poll() is None:
                runtime.terminate()
                runtime.wait(timeout=10)
            engine.dispose()
    print(json.dumps(dict(Counter(row["provider_status"] for row in results))))


if __name__ == "__main__":
    main()
