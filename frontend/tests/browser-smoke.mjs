import assert from "node:assert/strict";
import { chromium } from "playwright-core";

const frontend = process.env.SMOKE_FRONTEND_URL ?? "http://localhost:3000";
const backend = process.env.SMOKE_BACKEND_URL ?? "http://localhost:8000";
const browser = await chromium.launch({
  channel: process.env.SMOKE_BROWSER_CHANNEL ?? "chrome",
});

try {
  const page = await browser.newPage();
  const [health] = await Promise.all([
    page.waitForResponse(
      (result) => result.url() === new URL("/health", backend).href,
    ),
    page.goto(frontend),
  ]);
  await page.getByRole("heading", { name: "MMCOE Vector" }).waitFor();
  assert.equal(health.status(), 200);
  assert.deepEqual(await health.json(), { status: "ok" });
  await page.getByText("Backend is reachable.").waitFor();
  console.log(
    "Browser loaded the development page and received the live API health response.",
  );
} finally {
  await browser.close();
}
