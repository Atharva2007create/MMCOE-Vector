import assert from "node:assert/strict";
import { chromium } from "playwright-core";

const frontend = process.env.SMOKE_FRONTEND_URL ?? "http://localhost:3000";
const backend = process.env.SMOKE_BACKEND_URL ?? "http://localhost:8000";
const browser = await chromium.launch({
  channel: process.env.SMOKE_BROWSER_CHANNEL ?? "chrome",
});

try {
  const page = await browser.newPage();
  const healthUrl = new URL("/health", backend).href;
  // The development frontend can abort an initial fetch during hydration.
  const healthResponse = page
    .waitForEvent(
      "requestfinished",
      (request) => request.url() === healthUrl && request.method() === "GET",
    )
    .then(async (request) => {
      const response = await request.response();
      assert.ok(response, "Completed health request must have a response");
      return { status: response.status(), body: await response.json() };
    });
  const [health] = await Promise.all([healthResponse, page.goto(frontend)]);
  await page.getByRole("heading", { name: "MMCOE Vector" }).waitFor();
  assert.equal(health.status, 200);
  assert.deepEqual(health.body, { status: "ok" });
  await page.getByText("Backend is reachable.").waitFor();
  console.log(
    "Browser loaded the development page and received the live API health response.",
  );
} finally {
  await browser.close();
}
