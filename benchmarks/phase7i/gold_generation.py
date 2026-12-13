"""Local generation and entailment probes with fixed, verified public evidence."""

import argparse
import ctypes
import re
import subprocess
from hashlib import file_digest
from pathlib import Path
from statistics import median
from time import monotonic, perf_counter, sleep

import httpx
from app.chat.language import detect
from app.ingestion.__main__ import save

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
FORM = (
    "english",
    "native-hi",
    "native-mr",
    "roman-hi",
    "roman-mr",
    "mixed-hi",
    "mixed-mr",
)
LANG = ("en", "hi", "mr", "hi", "mr", "hi", "mr")
DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
STOCK = (
    (
        "fee-components",
        "Approved MMCOE M.Tech fee for 2026–27: tuition INR 78,261; development INR 11,739.",
        ("78261", "11739"),
        (
            "Explain the two published M.Tech fee components for 2026–27.",
            "शैक्षणिक वर्ष 2026–27 के एमटेक के दो प्रकाशित शुल्क घटक बताइए।",
            "2026–27 साठी एमटेकचे दोन्ही जाहीर शुल्क घटक सांगा.",
            "2026–27 ke M.Tech ke dono manzoor fee components bataiye.",
            "2026–27 saathi M.Tech che donhi manjur shulk ghatak sanga.",
            "M.Tech 2026–27 के tuition और development charges समझाइए।",
            "M.Tech च्या 2026–27 tuition आणि development शुल्काचे दोन्ही घटक सांगा.",
        ),
    ),
    (
        "historical-approval",
        "The All India Council for Technical Education (AICTE) letter dated 27 July 2006 approved Marathwada Mitra Mandal to establish its College of Engineering in Karvenagar. This is the original establishment approval.",
        ("2006", "aicte|एआयसीटीई|एआईसीटीई|अखिल भारतीय"),
        (
            "Which authority issued the historical establishment approval, and in what year?",
            "महाविद्यालय की स्थापना के लिए मूल अनुमति किस प्राधिकरण ने किस वर्ष दी?",
            "महाविद्यालय स्थापनेसाठी मूळ मंजुरी कोणत्या संस्थेने कोणत्या वर्षी दिली?",
            "College sthapna ki mool manzoori kis authority ne kis saal di?",
            "College sthapanes mool manjuri kontya sansthene kontya varshi dili?",
            "For the original approval letter, किस प्राधिकरण ने मंजूरी दी और किस वर्ष?",
            "Original approval letter नुसार मंजुरी कोणी आणि कोणत्या वर्षी दिली?",
        ),
    ),
)
VERIFY = (
    ("supported", "For 2026–27, M.Tech tuition was ₹78,261.", STOCK[0][1]),
    ("contradicted", "For 2026–27, M.Tech tuition was ₹11,739.", STOCK[0][1]),
    ("insufficient", "For 2027–28, M.Tech tuition will be ₹78,261.", STOCK[0][1]),
    ("insufficient", "For 2026–27, MBA tuition was ₹78,261.", STOCK[0][1]),
    (
        "contradicted",
        "The historical approval was issued by the Maharashtra CET Cell.",
        STOCK[1][1],
    ),
    (
        "insufficient",
        "The 2006 establishment letter establishes today's seat availability.",
        STOCK[1][1],
    ),
    (
        "supported",
        "Students must present their ID except on designated open days.",
        "Students must present their ID except on designated open days.",
    ),
    (
        "contradicted",
        "Students always need an ID, including on open days.",
        "Students must present their ID except on designated open days.",
    ),
)
BASELINE = (
    "qwen2.5-1.5b-instruct-q4_k_m.gguf",
    "6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e",
)
STRONG = (
    "model.gguf",
    "35295e9a0a42eff5ebc592412c754991c0b6cc36bf4f282b2a491b211476752d",
)


class Memory(ctypes.Structure):
    _fields_ = [
        ("length", ctypes.c_ulong),
        ("load", ctypes.c_ulong),
        *[
            (field, ctypes.c_ulonglong)
            for field in ("total", "available", "a", "b", "c", "d", "e")
        ],
    ]


def available_memory():
    data = Memory()
    data.length = ctypes.sizeof(data)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(data)):
        return None
    return data.available


def evaluate(client):
    results = []
    for family, evidence, expected, questions in STOCK:
        for i, query in enumerate(questions):
            lang = {"en": "English", "hi": "Hindi", "mr": "Marathi"}[LANG[i]]
            roman = FORM[i].startswith("roman")
            script = (
                "Latin script"
                if roman or lang == "English"
                else "Devanagari with standard numerals"
            )
            prompt = f"Answer in {lang}, {script}, in one short sentence from the supplied fact. Cite [S1]. Copy numeric values exactly. Do not infer any missing information."
            response, ms = request(client, prompt, f"{query}\n[S1] {evidence}")
            normalized = response.casefold().translate(DIGITS)
            normalized = re.sub(r"(?<=\d)[, ](?=\d)", "", normalized)
            factual = all(re.search(marker, normalized) for marker in expected)
            citation = "[S1]" in response
            actual_lang = detect(response).language if response else "und"
            script_ok = bool(re.search(r"[\u0900-\u097f]", response)) == (
                not roman and lang != "English"
            )
            results.append(
                {
                    "group": family,
                    "form": FORM[i],
                    "response": response,
                    "factual_markers": factual,
                    "citation": citation,
                    "detected_language": actual_lang,
                    "script_ok": script_ok,
                    "passed": factual
                    and citation
                    and script_ok
                    and actual_lang == LANG[i],
                    "ms": ms,
                }
            )
            yield results
    for i, (expected, claim, evidence) in enumerate(VERIFY):
        response, ms = request(
            client,
            "Classify whether the proposed claim is supported by the evidence. Return exactly one of supported, contradicted, insufficient. Preserve scope and exceptions.",
            f"Claim: {claim}\nEvidence: {evidence}",
        )
        answer = re.sub(r"[^a-z]", "", response.casefold())
        results.append(
            {
                "group": "verification",
                "id": i + 1,
                "expected": expected,
                "response": response,
                "passed": answer == expected,
                "ms": ms,
            }
        )
        yield results


def request(client, system, prompt):
    start = perf_counter()
    try:
        response = client.post(
            "http://127.0.0.1:8091/v1/chat/completions",
            json={
                "model": "phase7i-gold",
                "max_tokens": 88,
                "temperature": 0,
                "chat_template_kwargs": {"enable_thinking": False},
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": prompt},
                ],
            },
        )
        response.raise_for_status()
        value = response.json()["choices"][0]["message"]["content"] or ""
    except (httpx.HTTPError, KeyError, IndexError, TypeError):
        value = ""
    return value, round((perf_counter() - start) * 1000, 2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=("baseline", "4b"))
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    model, digest = BASELINE if args.model == "baseline" else STRONG
    folder = (
        DATA
        / "processed"
        / ("phase3-generation" if args.model == "baseline" else "phase7i-qwen4")
    )
    model_path = folder / model
    with model_path.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != digest:
            raise ValueError("Unverified generation model")
    binary = DATA / "processed/phase3-generation/llama-b13093/llama-server.exe"
    opening = available_memory()
    with args.report.with_suffix(".runtime.log").open("ab") as log:
        proc = subprocess.Popen(
            [
                str(binary),
                "--model",
                str(model_path),
                "--alias",
                "phase7i-gold",
                "--host",
                "127.0.0.1",
                "--port",
                "8091",
                "--n-gpu-layers",
                "0",
                "--parallel",
                "1",
                "--ctx-size",
                "1024",
                "--threads",
                "3",
                "--no-webui",
            ],
            stdout=log,
            stderr=subprocess.STDOUT,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        try:
            with httpx.Client(trust_env=False, timeout=45) as client:
                deadline = monotonic() + 90
                while monotonic() < deadline and proc.poll() is None:
                    try:
                        if (
                            client.get(
                                "http://127.0.0.1:8091/health", timeout=2
                            ).status_code
                            == 200
                        ):
                            break
                    except httpx.HTTPError:
                        pass
                    sleep(1)
                else:
                    raise RuntimeError("Local llama.cpp did not become ready")
                low = opening
                for results in evaluate(client):
                    memory = available_memory()
                    if memory and low:
                        low = min(memory, low)
                    save(
                        args.report,
                        {
                            "model": args.model,
                            "sha256": digest,
                            "opening_available_bytes": opening,
                            "min_observed_available_bytes": low,
                            "median_ms": median(r["ms"] for r in results),
                            "rows": results,
                        },
                    )
                    print(
                        args.model,
                        len(results),
                        results[-1]["passed"],
                        results[-1]["ms"],
                        flush=True,
                    )
        finally:
            if proc.poll() is None:
                proc.terminate()
                proc.wait(timeout=15)


if __name__ == "__main__":
    main()
