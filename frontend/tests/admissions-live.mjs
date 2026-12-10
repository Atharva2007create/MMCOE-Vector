import assert from "node:assert/strict";
import { createChatApi } from "../src/lib/chat-api.ts";

const api = createChatApi(
  process.env.SMOKE_BACKEND_URL ?? "http://127.0.0.1:8000",
);
const timeout = () => AbortSignal.timeout(30000);
const status = await api.availability(timeout());
assert.equal(status.available, true);
const session = await api.create(timeout());

try {
  const probes = [
    [
      "factual",
      "What is the postal address of the MMCOE campus in Karvenagar?",
      "en",
      (r) => r.citations.length > 0,
    ],
    [
      "fees",
      "What is the B.Tech approved fee for 2026-27?",
      "en",
      (r) =>
        r.blocks.some((b) => b.kind === "fee" && !!b.values.INR) &&
        r.citations.length > 0,
    ],
    [
      "switch-to-Marathi",
      "What is the B.Tech approved fee for 2026-27?",
      "mr",
      (r) => r.answer_language === "mr" && r.citations.length > 0,
    ],
    [
      "clarification",
      "What is the last published cutoff?",
      "en",
      (r) => r.status === "clarification_required",
    ],
    [
      "scope",
      "Write a Python program for me.",
      "en",
      (r) => r.status === "out_of_scope",
    ],
    [
      "unavailable",
      "What is the B.Tech approved fee for 2095-96?",
      "en",
      (r) => r.status === "information_unavailable",
    ],
  ];
  for (const [name, message, desired, check] of probes) {
    const answer = await api.send(
      session,
      { message, response_language: desired, response_script: "native" },
      timeout(),
    );
    assert.equal(answer.answer_language, desired, name);
    assert.ok(check(answer), `${name}: ${answer.status}`);
    console.log(name, answer.status, answer.citations.length);
  }
  assert.ok((await api.history(session, timeout())).length > 0);
} finally {
  await api.remove(session, timeout());
  console.log("Owned deletion returned HTTP 204");
}
await assert.rejects(api.history(session, timeout()), { status: 404 });
