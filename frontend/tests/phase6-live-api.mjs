import assert from "node:assert/strict";
import { randomUUID } from "node:crypto";
import { setTimeout as pause } from "node:timers/promises";
import { createChatApi } from "../src/lib/chat-api.ts";

const target = process.env.SMOKE_BACKEND_URL ?? "http://127.0.0.1:8000";
const api = createChatApi(target);
const endpoint = target + "/api/v1/chat/conversations";
const timeout = () => AbortSignal.timeout(15000);
const status = (status) => (error) => error.status === status;
const options = (session, method, data) => ({
  method,
  headers: {
    Authorization: `Bearer ${session.token}`,
    "Content-Type": "application/json",
  },
  signal: timeout(),
  body:
    data === undefined
      ? undefined
      : typeof data === "string"
        ? data
        : JSON.stringify(data),
});
let a, b;
const request = {
  request_id: randomUUID(),
  message: "hello",
  response_language: "auto",
  response_script: "native",
};
try {
  a = await api.create(timeout());
  b = await api.create(timeout());
  const aMessages = `${endpoint}/${a.conversation_id}/messages`;
  const owner = a;
  const [first, replay] = await Promise.all([
    api.send(a, request, timeout()),
    api.send(a, request, timeout()),
  ]);
  assert.deepEqual(first, replay);
  assert.equal((await api.history(a, timeout())).length, 1);
  await assert.rejects(
    api.send(a, { ...request, message: "different" }, timeout()),
    status(409),
  );
  await assert.rejects(
    api.history({ ...a, token: b.token }, timeout()),
    status(404),
  );
  await assert.rejects(
    api.remove({ ...a, token: b.token }, timeout()),
    status(404),
  );
  assert.equal((await fetch(aMessages)).status, 401);
  const other = await api.send(b, request, timeout());
  assert.notEqual(other.message_id, first.message_id);
  const privateRequest = {
    ...request,
    request_id: randomUUID(),
    message: "My email is synthetic@example.invalid",
  };
  assert.equal(
    (await api.send(a, privateRequest, timeout())).status,
    "clarification_required",
  );
  await assert.rejects(api.send(a, privateRequest, timeout()), status(410));
  console.log(
    "Live API: atomic duplicate replay, same-owner conflict, cross-owner denial, separate-session isolation, privacy-safe 410.",
  );

  // Leave capacity for the existing rate policy. No limiter configuration is changed.
  await pause(65000);
  for (const [body, expected] of [
    [{ message: " " }, 422],
    [{ message: "अ".repeat(1501) }, 422],
    [{ message: "\u0001".repeat(1500) }, 413],
    ["{invalid", 422],
  ]) {
    const result = await fetch(aMessages, options(owner, "POST", body));
    assert.equal(result.status, expected);
  }
  const allowed = await fetch(
    aMessages,
    options(owner, "POST", {
      ...request,
      request_id: randomUUID(),
      message: "अ".repeat(1500),
    }),
  );
  assert.equal(allowed.status, 200);
  await api.clear(a, timeout());
  assert.equal((await api.history(a, timeout())).length, 0);
  await assert.rejects(api.send(a, request, timeout()), status(410));
  const preflight = await fetch(`${endpoint}/${a.conversation_id}/language`, {
    method: "OPTIONS",
    headers: {
      Origin: "http://127.0.0.1:3000",
      "Access-Control-Request-Method": "PUT",
      "Access-Control-Request-Headers": "authorization,content-type",
    },
  });
  assert.equal(
    preflight.headers.get("access-control-allow-origin"),
    "http://127.0.0.1:3000",
  );
  assert.match(
    preflight.headers.get("access-control-allow-methods") ?? "",
    /\bPUT\b/,
  );
  await api.remove(a, timeout());
  a = null;
  await assert.rejects(api.history(owner, timeout()), status(404));
  console.log(
    "Live API: Unicode request limits, malformed JSON, clear/replay boundary, IPv4 CORS PUT, owned deletion and inaccessible history.",
  );
} finally {
  for (const owned of [a, b]) {
    if (owned)
      await api
        .remove(owned, timeout())
        .catch(() =>
          console.error(
            "Synthetic session cleanup not confirmed; ordinary expiry applies.",
          ),
        );
  }
}
