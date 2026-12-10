import assert from "node:assert/strict";
import { createServer } from "node:http";
import next from "next";
import { chromium } from "playwright-core";

// Serves the workspace build at the already allowed development origin inside this
// browser only. API requests bypass the static asset forwarding and reach FastAPI.
const origin = process.env.SMOKE_FRONTEND_URL ?? "http://localhost:3000";
const backend = process.env.SMOKE_BACKEND_URL ?? "http://localhost:8000";
const site = next({ dev: false, hostname: "127.0.0.1" });
await site.prepare();
const server = createServer(site.getRequestHandler());
await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
const staticOrigin = `http://127.0.0.1:${server.address().port}`;
const browser = await chromium.launch({
  channel: process.env.SMOKE_BROWSER_CHANNEL ?? "chrome",
});

try {
  const page = await browser.newPage();
  if (process.env.PHASE5_FORWARD_LOOPBACK === "1") {
    await page.route(`${backend}/api/v1/chat/**`, async (route) => {
      const destination = new URL(route.request().url());
      if (destination.hostname === "localhost")
        destination.hostname = "127.0.0.1";
      const response = await route.fetch({ url: destination.href });
      await route.fulfill({ response });
    });
  }
  page.on("requestfailed", (request) => {
    const url = new URL(request.url());
    console.error(
      "Browser transport:",
      url.host,
      url.pathname,
      request.failure()?.errorText,
    );
  });
  page.on("pageerror", (error) =>
    console.error("Browser application:", error.message),
  );
  await page.route(`${origin}/**`, async (route) => {
    const url = new URL(route.request().url());
    const response = await route.fetch({
      url: staticOrigin + url.pathname + url.search,
    });
    await route.fulfill({ response });
  });
  const [status] = await Promise.all([
    page.waitForResponse(
      (response) => response.url() === backend + "/api/v1/chat/status",
    ),
    page.goto(origin),
  ]);
  assert.equal((await status.json()).available, true);
  await page.getByRole("heading", { name: "Hello!" }).waitFor();

  let owned = false;
  try {
    const created = page.waitForResponse(
      (response) =>
        response.url() === backend + "/api/v1/chat/conversations" &&
        response.request().method() === "POST",
    );
    await page
      .getByRole("textbox")
      .fill("What is the B.Tech approved fee for 2026-27?");
    await page.getByRole("button", { name: "Send question" }).click();
    assert.equal((await created).status(), 201);
    owned = true;
    await page.getByRole("table").first().waitFor();
    await page
      .getByText(/View sources/)
      .first()
      .click();
    assert.ok(
      await page.locator(".source-list a").first().getAttribute("href"),
    );
    console.log(
      "Live browser received and rendered an owned fee answer and official citations.",
    );
  } finally {
    if (owned) {
      await page
        .getByRole("button", { name: "Privacy & data", exact: true })
        .click();
      await page
        .getByRole("button", { name: "Delete conversation", exact: true })
        .click();
      await page
        .getByRole("button", { name: "Delete conversation", exact: true })
        .click();
      await page.getByText("Conversation deleted.").waitFor();
      console.log(
        "Live browser displayed deletion after backend confirmation.",
      );
    }
  }
} catch (error) {
  console.error(error);
  process.exitCode = 1;
} finally {
  await browser.close();
  server.closeAllConnections();
  await new Promise((resolve) => server.close(resolve));
  await site.close();
}
