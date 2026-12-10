import assert from "node:assert/strict";
import { chromium } from "playwright-core";

const frontend = process.env.SMOKE_FRONTEND_URL ?? "http://localhost:3000";
const backend = process.env.SMOKE_BACKEND_URL ?? "http://localhost:8000";
const browser = await chromium.launch({
  channel: process.env.SMOKE_BROWSER_CHANNEL ?? "chrome",
});

try {
  const page = await browser.newPage();
  const health = await page.request.get(new URL("/health", backend).href);
  assert.equal(health.status(), 200);
  assert.deepEqual(await health.json(), { status: "ok" });
  const chatUrl = new URL("/api/v1/chat/status", backend).href;
  const chatResponse = page
    .waitForEvent(
      "requestfinished",
      (request) => request.url() === chatUrl && request.method() === "GET",
    )
    .then(async (request) => {
      const response = await request.response();
      assert.ok(
        response,
        "Completed browser chat status request must have a response",
      );
      return { status: response.status(), body: await response.json() };
    });
  const [chat] = await Promise.all([chatResponse, page.goto(frontend)]);
  await page.getByRole("heading", { name: "Hello!" }).waitFor();
  assert.equal(chat.status, 200);
  assert.equal(typeof chat.body.available, "boolean");
  await page
    .getByText("Checking chat availability…")
    .waitFor({ state: "hidden" });
  await page
    .getByRole("textbox", { name: "Type your admission question…" })
    .fill("What is MMCOE?");
  assert.equal(
    await page.getByRole("button", { name: "Send question" }).isEnabled(),
    chat.body.available,
  );
  console.log(
    "Browser loaded the Phase 5 welcome and received live chat availability. The existing health endpoint also passed.",
  );
} finally {
  await browser.close();
}
