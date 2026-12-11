import assert from "node:assert/strict";
import { randomUUID } from "node:crypto";
import { mkdir } from "node:fs/promises";
import { createServer } from "node:http";
import { join } from "node:path";
import next from "next";
import { chromium } from "playwright-core";

const screenshots = process.env.PHASE5_EVIDENCE;
if (screenshots) await mkdir(screenshots, { recursive: true });

const site = next({ dev: false, hostname: "127.0.0.1" });
await site.prepare();
const server = createServer(site.getRequestHandler());
await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
const base = `http://127.0.0.1:${server.address().port}`;
const browser = await chromium.launch({
  channel: process.env.SMOKE_BROWSER_CHANNEL ?? "chrome",
});
const regions = [".institution-header", ".composer", ".trust-strip"];
const report = [];
const check = (name) => {
  report.push(name);
  console.log("PASS", name);
};
const picture = (page, name) =>
  screenshots && page.screenshot({ path: join(screenshots, name + ".png") });

async function open(page) {
  await page.goto(base);
  await page.getByRole("heading", { name: "Hello!" }).waitFor();
  await page
    .getByText("Checking chat availability…")
    .waitFor({ state: "hidden" });
}

try {
  let available = true;
  let messageResponse = "partially_answered";
  let waitForRelease;
  let receivedMessage;
  let outstanding = false;
  let messages = [];
  const sessions = new Map();
  const preferences = new Map();
  const context = await browser.newContext({
    viewport: { width: 1440, height: 1024 },
    reducedMotion: "reduce",
  });
  await context.route("**/api/v1/chat/**", async (route) => {
    const request = route.request();
    const url = new URL(request.url());
    const parts = url.pathname.split("/");
    const respond = (data, status = 200) =>
      route.fulfill({ status, json: data });
    if (parts.at(-1) === "status")
      return respond({ available, generation: "deterministic" });
    if (parts.at(-1) === "conversations") {
      const id = randomUUID();
      const token = "T".repeat(43);
      sessions.set(id, []);
      preferences.set(id, { language: "auto", script: null });
      return respond(
        {
          conversation_id: id,
          token,
          expires_at: new Date(Date.now() + 3600000).toISOString(),
        },
        201,
      );
    }
    const id = parts[5];
    const history = sessions.get(id);
    if (
      !history ||
      request.headers().authorization !== `Bearer ${"T".repeat(43)}`
    )
      return respond({}, 404);
    if (request.method() === "DELETE") {
      sessions.delete(id);
      preferences.delete(id);
      return route.fulfill({ status: 204 });
    }
    if (parts.at(-1) === "language") {
      if (request.method() === "PUT")
        preferences.set(id, request.postDataJSON());
      return respond(preferences.get(id));
    }
    if (request.method() === "GET") return respond(history);
    const payload = request.postDataJSON();
    messages.push(payload);
    receivedMessage?.();
    const status = messageResponse;
    if (outstanding)
      await new Promise((resolve) => {
        waitForRelease = resolve;
      });
    if (status === "network") return route.abort().catch(() => {});
    if (status === "timed-out") return route.abort("timedout").catch(() => {});
    if (status === "malformed") return respond({ status: "answered" });
    if (status === "busy") return respond({}, 429);
    const record = {
      conversation_id: id,
      message_id: randomUUID(),
      timestamp: new Date().toISOString(),
      status: status === "unsafe-markup" ? "answered" : status,
      answer:
        status === "unsafe-markup"
          ? '<img src="phase6-test" alt="Fixture markup">'
          : "Fixture response for browser QA.",
      input_language: "en",
      answer_language:
        payload.response_language === "auto" ? "en" : payload.response_language,
      answer_script: payload.response_script,
      localisation_status: "complete",
      conversation_language: "auto",
      academic_year: "2099-00",
      provider_status: "deterministic",
      intents: [],
      domains: [],
      assumptions: [],
      follow_up: [],
      clarification:
        status === "clarification_required"
          ? ["Which academic year should I use?"]
          : [],
      limitations:
        status === "partially_answered"
          ? ["The exam component is unavailable in this fixture."]
          : [],
      citations:
        status === "partially_answered"
          ? [
              {
                id: "S1",
                evidence_id: "fixture",
                source_family: "MMCOE",
                title: "Fixture fee notice",
                academic_year: "2099-00",
                page: 4,
                url: "https://mmcoe.edu.in/",
              },
            ]
          : [],
      blocks:
        status === "partially_answered"
          ? [
              {
                kind: "fee",
                text: "Fixture dated academic tuition.",
                values: { INR: "135500.00" },
                citations: ["S1"],
                uses_original_language: false,
              },
            ]
          : [],
    };
    if (
      ![
        "clarification_required",
        "out_of_scope",
        "service_unavailable",
      ].includes(status)
    )
      history.push(record);
    return respond(record).catch(() => {});
  });
  const page = await context.newPage();
  await open(page);
  await picture(page, "welcome-desktop-en");
  assert.equal(await page.locator(".welcome-card").count(), 6);
  for (const title of [
    "About MMCOE",
    "Courses & Branches",
    "Admission Process",
    "Fees & Scholarships",
  ]) {
    await page
      .getByRole("button", { name: new RegExp(title.replace("&", "&")) })
      .click();
    assert.equal(await page.locator(".topic-menu li").count(), 5);
    if (title === "Admission Process")
      await picture(page, "admission-menu-desktop");
    await page.getByRole("button", { name: "Home", exact: true }).click();
  }
  await page.getByRole("button", { name: /Important Links/ }).click();
  assert.equal(await page.locator(".portal-menu li").count(), 5);
  await picture(page, "official-portals");
  const portal = page.getByRole("button", { name: /State CET Cell/ });
  await portal.click();
  await page.getByRole("dialog").waitFor();
  assert.equal(
    await page.getByRole("link", { name: "Open website" }).getAttribute("href"),
    "https://cetcell.mahacet.org/",
  );
  await picture(page, "portal-confirmation");
  await page.keyboard.press("Escape");
  assert.ok(await portal.evaluate((node) => document.activeElement === node));
  await page.goBack();
  await page.getByRole("heading", { name: "Hello!" }).waitFor();
  await page.goForward();
  await page.getByRole("heading", { name: "Important Links" }).waitFor();
  await page.getByRole("button", { name: "Home", exact: true }).click();
  const input = page.locator("textarea");
  await page.getByRole("button", { name: /Ask Anything/ }).click();
  assert.ok(await input.evaluate((node) => document.activeElement === node));
  check(
    "6 cards, 20 prompts, 5 portals, focus restoration and browser history",
  );

  await page.getByRole("button", { name: "हिन्दी", exact: true }).click();
  await page.getByRole("heading", { name: "नमस्ते!" }).waitFor();
  await picture(page, "welcome-desktop-hi");
  await page.getByRole("button", { name: "मराठी", exact: true }).click();
  await page.getByRole("heading", { name: "नमस्कार!" }).waitFor();
  await picture(page, "welcome-desktop-mr");
  await page.getByRole("button", { name: "English", exact: true }).click();
  await page.getByRole("button", { name: "Reply language & script" }).click();
  await page.getByRole("button", { name: "Auto", exact: true }).click();
  await page.getByRole("button", { name: "Roman script", exact: true }).click();
  await picture(page, "language-settings");
  await page.getByRole("button", { name: "Close", exact: true }).click();
  await input.fill("   ");
  assert.ok(
    await page.getByRole("button", { name: "Send question" }).isDisabled(),
  );
  await input.fill("a".repeat(1501));
  await page.getByText(/exceeds the message limit/).waitFor();
  assert.equal((await input.inputValue()).length, 1501);
  await input.fill("application id: fixture-private");
  await page.getByText("Remove private identifiers before sending.").waitFor();
  await input.fill("first line");
  await input.press("Shift+Enter");
  await page.keyboard.type("second line");
  assert.match(await input.inputValue(), /first line\nsecond line/);
  await input.dispatchEvent("compositionstart");
  await input.press("Enter");
  assert.equal(messages.length, 0);
  await input.dispatchEvent("compositionend");
  check(
    "locale switching, Auto/Roman settings, blank/length/private validation, multiline and IME",
  );

  outstanding = true;
  await input.fill("Fixture fee question");
  const firstMessage = new Promise((resolve) => {
    receivedMessage = resolve;
  });
  await page
    .getByRole("button", { name: "Send question" })
    .evaluate((button) => {
      button.click();
      button.click();
    });
  await page.getByText("Waiting for a verified answer…").waitFor();
  await firstMessage;
  receivedMessage = undefined;
  assert.equal(messages.length, 1);
  assert.equal(messages[0].response_language, "auto");
  assert.equal(messages[0].response_script, "roman");
  await picture(page, "pending");
  await page.getByRole("button", { name: "हिन्दी", exact: true }).click();
  await page.getByText("भेजे गए प्रश्न की भाषा सेटिंग वही रहेगी।").waitFor();
  outstanding = false;
  waitForRelease?.();
  await page.getByText("₹135500.00", { exact: true }).waitFor();
  await page.getByRole("button", { name: "English", exact: true }).click();
  await page.getByText("View sources (1)").click();
  assert.equal(
    await page
      .getByRole("link", { name: /Fixture fee notice/ })
      .getAttribute("target"),
    "_blank",
  );
  await picture(page, "structured-desktop");
  await page.getByRole("button", { name: "Home", exact: true }).click();
  await page.getByRole("button", { name: "Resume chat" }).click();
  await page.getByText("₹135500.00", { exact: true }).waitFor();
  check(
    "single submission, pending locale isolation, exact fee, sources, Home and Resume",
  );

  async function send(text) {
    await input.fill(text);
    await page.getByRole("button", { name: "Send question" }).click();
  }
  for (const [status, label] of [
    ["clarification_required", "Which academic year should I use?"],
    ["answered", "Fixture response for browser QA."],
    ["information_unavailable", "Not verified"],
    ["conflicting_evidence", "Conflicting evidence"],
    ["out_of_scope", "Admissions guidance"],
  ]) {
    messageResponse = status;
    await send("Fixture " + status);
    await page.getByText(label, { exact: true }).last().waitFor();
  }
  messageResponse = "network";
  await send("Fixture lost request");
  await page.getByText(/No response was received/).waitFor();
  await picture(page, "network-error");
  messageResponse = "answered";
  await page.getByRole("button", { name: "Retry", exact: true }).click();
  await page.getByText(/No response was received/).waitFor({ state: "hidden" });
  assert.equal(
    await page
      .locator(".user-bubble")
      .filter({ hasText: "Fixture lost request" })
      .count(),
    1,
  );
  messageResponse = "busy";
  await send("Fixture busy request");
  await page.getByText(/The service is busy/).waitFor();
  assert.ok(
    await page.getByRole("button", { name: "Retry", exact: true }).isDisabled(),
  );
  check(
    "clarification follow-up, unavailable/conflict/scope, network, retry and rate limit",
  );

  messageResponse = "timed-out";
  await send("Fixture transport timeout");
  await page
    .locator(".turn")
    .last()
    .getByText(/No response was received/)
    .waitFor();
  messageResponse = "malformed";
  await send("Fixture malformed answer");
  await page
    .getByText("The service returned an unexpected response.")
    .waitFor();
  messageResponse = "unsafe-markup";
  await send("Fixture answer containing markup");
  await page
    .getByText('<img src="phase6-test" alt="Fixture markup">')
    .waitFor();
  assert.equal(await page.locator('img[src="phase6-test"]').count(), 0);
  check("transport timeout, malformed answer and literal markup safety");

  messageResponse = "answered";
  outstanding = true;
  await send("Fixture stopped request");
  await page.getByRole("button", { name: "Stop waiting" }).click();
  await page.getByText(/Stopped waiting/).waitFor();
  outstanding = false;
  waitForRelease?.();
  await page.getByRole("button", { name: "New chat", exact: true }).click();
  await picture(page, "new-chat-confirmation");
  await page.getByRole("button", { name: "Cancel", exact: true }).click();
  await page.getByText("Fixture stopped request", { exact: true }).waitFor();
  await page.reload();
  await page.getByText(/Only saved assistant replies/).waitFor();
  assert.equal(await page.locator(".user-bubble").count(), 0);
  assert.equal(
    await page.evaluate(() =>
      JSON.stringify(sessionStorage).includes("Fixture stopped request"),
    ),
    false,
  );
  await page
    .getByRole("button", { name: "Privacy & data", exact: true })
    .click();
  await picture(page, "privacy");
  await page
    .getByRole("button", { name: "Delete conversation", exact: true })
    .click();
  await page
    .getByRole("button", { name: "Delete conversation", exact: true })
    .click();
  await page.getByText("Conversation deleted.").waitFor();
  assert.equal(sessions.size, 0);
  await page
    .getByRole("button", { name: "Why are attachments disabled?" })
    .click();
  await page
    .getByRole("heading", { name: "Attachments are not available" })
    .waitFor();
  assert.equal(await page.locator('input[type="file"]').count(), 0);
  await page.keyboard.press("Escape");
  check(
    "local Stop, new-chat cancel, partial reload, delete and disabled attachment help",
  );

  outstanding = true;
  const oldRequest = new Promise((resolve) => {
    receivedMessage = resolve;
  });
  await send("Fixture old-session question");
  await oldRequest;
  receivedMessage = undefined;
  await page.getByRole("button", { name: "New chat", exact: true }).click();
  await page
    .getByRole("dialog")
    .getByRole("button", { name: "New chat", exact: true })
    .click();
  await page.getByRole("heading", { name: "Hello!" }).waitFor();
  outstanding = false;
  waitForRelease?.();
  await send("Fixture new-session question");
  await page
    .getByText("Fixture response for browser QA.", { exact: true })
    .waitFor();
  assert.equal(
    await page
      .getByText("Fixture old-session question", { exact: true })
      .count(),
    0,
  );
  assert.equal(sessions.size, 2);
  check("confirmed new chat isolates a pending request and its stale result");

  await page.evaluate(() =>
    sessionStorage.setItem(
      "mmcoe:owner-session",
      JSON.stringify({
        conversation_id: "00000000-0000-0000-0000-000000000001",
        token: "T".repeat(43),
        expires_at: new Date(0).toISOString(),
      }),
    ),
  );
  await page.reload();
  await page.getByText("This session has expired.").waitFor();
  available = false;
  await page.reload();
  await page.getByText(/Chat is unavailable/).waitFor();
  await picture(page, "backend-unavailable");
  await page.getByRole("button", { name: /Important Links/ }).click();
  assert.equal(await page.locator(".portal-menu li").count(), 5);
  available = true;
  await page.getByRole("button", { name: "Retry", exact: true }).click();
  await page.getByText(/Chat is unavailable/).waitFor({ state: "hidden" });
  check("known expiry and offline entry with portal access and retry");

  await page.getByRole("button", { name: "Home", exact: true }).click();
  for (const [width, height] of [
    [320, 640],
    [360, 760],
    [390, 844],
    [430, 920],
    [768, 960],
    [1024, 768],
    [1366, 768],
    [1920, 1080],
    [844, 390],
    [1280, 480],
  ]) {
    await page.setViewportSize({ width, height });
    const result = await page.evaluate(
      ({ regions }) => {
        const shell = document
          .querySelector(".admissions-shell")
          .getBoundingClientRect();
        return {
          overflow: document.documentElement.scrollWidth > innerWidth,
          internalOverflow:
            document.querySelector("main").scrollWidth >
            document.querySelector("main").clientWidth,
          fits: regions.every((selector) => {
            const rect = document
              .querySelector(selector)
              .getBoundingClientRect();
            return rect.top >= 0 && rect.bottom <= innerHeight + 1;
          }),
          left: shell.left,
          right: shell.right,
          columns: getComputedStyle(
            document.querySelector(".welcome-grid"),
          ).gridTemplateColumns.split(" ").length,
        };
      },
      { regions },
    );
    assert.equal(result.overflow, false, `${width} page overflow`);
    assert.equal(result.internalOverflow, false, `${width} internal overflow`);
    assert.equal(result.fits, true, `${width} core controls`);
    if (width < 600) assert.equal(result.left, 0);
    else
      assert.ok(
        result.left >= 15 && Math.abs(width - result.right - result.left) < 2,
      );
    assert.equal(result.columns, width < 340 ? 1 : width < 1024 ? 2 : 3);
    if ([320, 390, 768, 1366, 1920].includes(width))
      await picture(page, `welcome-${width}x${height}`);
    check(`responsive ${width}×${height}`);
  }
  await page.setViewportSize({ width: 390, height: 844 });
  await page.getByRole("button", { name: "मराठी", exact: true }).click();
  await picture(page, "welcome-mobile-mr");
  await page.getByRole("button", { name: /शुल्क व शिष्यवृत्ती/ }).click();
  await picture(page, "fee-menu-mobile-mr");
  await page.getByRole("button", { name: "English", exact: true }).click();
  messageResponse = "partially_answered";
  await send("Mobile fixture");
  await page.getByText("₹135500.00", { exact: true }).waitFor();
  await page.getByText("View sources (1)").click();
  await picture(page, "structured-mobile");
  assert.ok(
    await page
      .locator(".send-control")
      .evaluate((node) => node.getBoundingClientRect().width >= 44),
  );
  await page.evaluate(() => {
    document.documentElement.style.fontSize = "200%";
  });
  assert.ok(
    await page.evaluate(
      () => document.documentElement.scrollWidth === innerWidth,
    ),
  );
  check(
    "mobile Devanagari menu, structured evidence, 44px Send and 200% text reflow",
  );
  console.log(
    `${report.length} browser verification groups passed (API fixtures).`,
  );
} catch (error) {
  console.error(error);
  process.exitCode = 1;
} finally {
  await browser.close();
  server.closeAllConnections();
  await new Promise((resolve) => server.close(resolve));
  await site.close();
}
