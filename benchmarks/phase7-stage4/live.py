"""Synthetic HTTP verification. Do not persist sessions, tokens or conversation text."""

import json
import time
from statistics import quantiles
from uuid import uuid4

import httpx
from check import HERE, cases


def main():
    saved = json.loads((HERE / "verified.json").read_bytes())
    rows = []
    with httpx.Client(
        base_url="http://127.0.0.1:8000/api/v1/chat/", trust_env=False, timeout=30
    ) as api:
        assert api.get("status").json() == {
            "available": True,
            "generation": "deterministic",
        }
        for language, turns in cases():
            s = api.post("conversations").raise_for_status().json()
            path = "conversations/" + s["conversation_id"]
            auth = {"Authorization": "Bearer " + s["token"]}
            try:
                for label, query, expected, year in turns:
                    payload = {
                        "message": query,
                        "request_id": str(uuid4()),
                        "response_language": language,
                    }
                    start = time.perf_counter()
                    response = api.post(path + "/messages", headers=auth, json=payload)
                    ms = round(1000 * (time.perf_counter() - start), 2)
                    a = response.raise_for_status().json()
                    ref = saved["rows"][len(rows)]
                    ok = (
                        a["status"] == expected
                        and a["answer_language"] == language
                        and a["academic_year"] == ref["year"]
                        and not ref["errors"]
                        and sorted(c["evidence_id"] for c in a["citations"])
                        == sorted(ref["refs"])
                    )
                    rows.append(
                        {
                            "id": language + "-" + label,
                            "status": a["status"],
                            "passed": ok,
                            "ms": ms,
                        }
                    )
            finally:
                api.delete(path, headers=auth).raise_for_status()
            print(language, rows[-6:], flush=True)
            if language != "mr":
                time.sleep(61)
    with (HERE / "http-verified.json").open("x") as f:
        json.dump(
            {
                "rows": rows,
                "p95_ms": round(
                    quantiles([r["ms"] for r in rows], n=20, method="inclusive")[-1], 2
                ),
            },
            f,
            indent=2,
        )


if __name__ == "__main__":
    main()
