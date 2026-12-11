import assert from "node:assert/strict";
import { mkdir, writeFile } from "node:fs/promises";
import { join } from "node:path";
import { chromium } from "playwright-core";

const base = process.env.SMOKE_FRONTEND_URL ?? "http://localhost:3000";
const output = process.env.PHASE6_EVIDENCE;
const only = new Set(process.env.PHASE6_ONLY?.split(",") ?? []);
const admissions = [
  [
    "institution",
    "What is the postal address of the MMCOE campus in Karvenagar?",
  ],
  ["programmes", "Which engineering branches are offered?"],
  ["branch", "Describe Computer Engineering at MMCOE."],
  [
    "admissions",
    "Explain the first-year B.Tech admission process for 2026-27.",
  ],
  ["eligibility", "Am I eligible for admission?"],
  ["cap", "How do I apply through CAP for B.Tech in 2026-27?"],
  [
    "cutoff",
    "What was the 2025-26 Computer Engineering DSE CAP round 1 GOPEN cutoff?",
    "historical_cutoff",
  ],
  ["fees", "What is the B.Tech approved fee for 2026-27?", "fee"],
  ["hostel", "What is the hostel fee for 2026-27?", "fee"],
  [
    "scholarship",
    "Panjabrao scholarship eligibility and hostel allowance for 2025-26",
  ],
  [
    "net",
    "What would I pay after scholarship reimbursement for B.Tech in 2026-27?",
  ],
  [
    "documents",
    "B.Tech institutional quota reporting documents for 2026-27",
    "document_checklist",
  ],
  [
    "second-year",
    "What are the direct second-year diploma eligibility rules in 2026-27?",
  ],
  ["postgraduate", "What is the MBA eligibility for 2026-27?"],
  [
    "comparison",
    "Compare placement percentages for Information Technology and Mechanical Engineering 2024-25.",
    "placement",
  ],
  ["contact", "Show the official MMCOE admission enquiry cell."],
  [
    "future",
    "What is the B.Tech approved fee for 2032-33?",
    "information_unavailable",
  ],
  ["vacancy", "Are there current vacancies in Computer Engineering?"],
  [
    "partial",
    "Compare placement percentages for Information Technology and Robotics 2023-24.",
    "partially_answered",
  ],
  [
    "reimbursement-example",
    "How much Rajarshi EBC scholarship for a male student in 2025-26 with hypothetical tuition 2310.25 exam fee 115.75?",
    "scholarship_example",
  ],
];
// Representative scenarios from the frozen Phase 4 suite.
const localeProbes = {
  en: [
    ["What is the approved B.Tech fee for 2026-27?", "english", "btech-fee"],
    [
      "What was the 2025-26 Computer Engineering DSE CAP round 1 GOPEN cutoff?",
      "english",
      "dse-cutoff",
    ],
    [
      "What is the postal address of the MMCOE campus in Karvenagar?",
      "english",
      "postal-address",
    ],
  ],
  hi: [
    ["२०२६–२७ में बी.टेक की मंजूर फीस कितनी है?", "native-hi", "btech-fee"],
    ["BTech ki fees kitni hai 2026-27?", "roman-hi", "btech-fee"],
    ["B.Tech की approved fees 2026-27 में कितनी है?", "mixed-hi", "btech-fee"],
    [
      "२०२५–२६ में कंप्यूटर इंजीनियरिंग के सीधे दूसरे वर्ष की कैप राउंड १ जीओपन कटऑफ क्या थी?",
      "native-hi",
      "dse-cutoff",
    ],
    [
      "2025-26 Computer Engineering DSE CAP round 1 GOPEN cutoff kya tha?",
      "roman-hi",
      "dse-cutoff",
    ],
    [
      "2025-26 DSE CAP round 1 Computer Engineering GOPEN का cutoff क्या था?",
      "mixed-hi",
      "dse-cutoff",
    ],
    ["करवेनगर में कॉलेज का पता क्या है?", "native-hi", "postal-address"],
    ["Karvenagar campus ka address kya hai?", "roman-hi", "postal-address"],
    [
      "Karvenagar campus का postal address क्या है?",
      "mixed-hi",
      "postal-address",
    ],
  ],
  mr: [
    ["२०२६–२७ मध्ये बी.टेकची मंजूर फी किती आहे?", "native-mr", "btech-fee"],
    ["2026-27 la BTech chi fee kiti aahe?", "roman-mr", "btech-fee"],
    ["B.Tech ची approved fee 2026-27 मध्ये किती आहे?", "mixed-mr", "btech-fee"],
    [
      "२०२५–२६ थेट द्वितीय वर्ष संगणक अभियांत्रिकी कॅप फेरी १ जीओपन कटऑफ किती होता?",
      "native-mr",
      "dse-cutoff",
    ],
    [
      "2025-26 Computer Engineering DSE CAP round 1 GOPEN cutoff kiti hota?",
      "roman-mr",
      "dse-cutoff",
    ],
    [
      "2025-26 DSE CAP round 1 Computer Engineering GOPEN चा cutoff किती होता?",
      "mixed-mr",
      "dse-cutoff",
    ],
    ["कर्वेनगरमधील महाविद्यालयाचा पत्ता सांगा.", "native-mr", "postal-address"],
    ["Karvenagar campus cha patta sanga.", "roman-mr", "postal-address"],
    ["Karvenagar campus चा postal address सांगा.", "mixed-mr", "postal-address"],
  ],
};

const browser = await chromium.launch({
  channel: process.env.SMOKE_BROWSER_CHANNEL ?? "chrome",
});
const page = await browser.newPage({ viewport: { width: 1366, height: 768 } });
page.setDefaultTimeout(15000);
const results = [];
let lastSend = 0;
let session = null;
const pause = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
async function pace() {
  await pause(Math.max(0, 6800 - (Date.now() - lastSend)));
  lastSend = Date.now();
}
const button = (name) => page.getByRole("button", { name, exact: true });
const input = () => page.getByRole("textbox");
const chatResponse = (response, method, suffix) =>
  response.request().method() === method &&
  new URL(response.url()).pathname.endsWith(suffix);
function row(group, label, passed, info = {}) {
  const result = { group, label, passed, ...info };
  results.push(result);
  console.log(JSON.stringify(result));
}
async function submit(label, action, verify, group) {
  await pace();
  const started = performance.now();
  const [response] = await Promise.all([
    page.waitForResponse((candidate) =>
      chatResponse(candidate, "POST", "/messages"),
    ),
    action(),
  ]);
  if (response.status() !== 200) {
    row(group, label, false, { http: response.status() });
    return null;
  }
  const answer = await response.json();
  session = answer.conversation_id;
  await page.locator(".turn").last().locator(".response-card").waitFor();
  await page
    .getByRole("button", { name: "Stop waiting", exact: true })
    .waitFor({ state: "hidden" });
  const last = page.locator(".turn").last();
  const body = response.request().postDataJSON();
  const passed = !!body.request_id && (await verify(answer, last));
  row(group, label, passed, {
    status: answer.status,
    language: answer.answer_language,
    inputForm: answer.input_form,
    citations: answer.citations.length,
    kinds: answer.blocks.map((item) => item.kind),
    ms: Math.round(performance.now() - started),
  });
  return answer;
}
function ask(text) {
  return async () => {
    await input().fill(text);
    await button("Send question").click();
  };
}
const supported = (answer) =>
  !["out_of_scope", "service_unavailable"].includes(answer.status);
const expectedLocaleClaims = {
  "btech-fee": (answer) =>
    answer.blocks.some(
      (block) => block.values.INR === "135500" && block.citations.length,
    ),
  "dse-cutoff": (answer) =>
    answer.blocks.some(
      (block) =>
        block.values.recorded_cutoff === "91.90" && block.citations.length,
    ),
  "postal-address": (answer) =>
    answer.citations.some((citation) =>
      new URL(citation.url).pathname.startsWith("/contact-us/"),
    ),
};
try {
  if (output) await mkdir(output, { recursive: true });
  const start = performance.now();
  await page.goto(base);
  await page.locator(".welcome-grid button").last().waitFor();
  await page
    .getByText("Checking chat availability…")
    .waitFor({ state: "hidden" });
  assert.equal(await page.locator(".service-notice").count(), 0);
  row("connectivity", "genuine browser welcome and API status", true, {
    ms: Math.round(performance.now() - start),
  });
  for (const size of [
    [320, 640],
    [360, 760],
    [390, 844],
    [430, 920],
    [768, 960],
    [1024, 768],
    [1366, 768],
    [1920, 1080],
  ]) {
    await page.setViewportSize({ width: size[0], height: size[1] });
    assert.equal(
      await page.evaluate(
        () => document.documentElement.scrollWidth > innerWidth,
      ),
      false,
    );
    assert.ok(await page.locator(".composer").isVisible());
    if (output && [390, 1366].includes(size[0]))
      await page.screenshot({ path: join(output, `final-${size[0]}.png`) });
    row("viewport", size.join("x"), true);
  }
  await page.setViewportSize({ width: 1366, height: 768 });
  await page.getByRole("button", { name: /Ask Anything/ }).click();
  assert.ok(await input().evaluate((node) => node === document.activeElement));
  await page.getByRole("button", { name: /Important Links/ }).click();
  for (const host of [
    "mmcoe.edu.in",
    "cetcell.mahacet.org",
    "jeemain.nta.nic.in",
    "mahadbt.maharashtra.gov.in",
    "mahafra.org",
  ]) {
    await page.getByText(host, { exact: true }).click();
    assert.equal(
      new URL(
        await page
          .getByRole("link", { name: "Open website" })
          .getAttribute("href"),
      ).hostname,
      host,
    );
    await page.keyboard.press("Escape");
    row("portal", host, true);
  }
  await button("Home").click();

  if (process.env.PHASE6_PROBES === "lifecycle") {
    await submit(
      "first fee",
      ask(admissions[7][1]),
      (a) => a.blocks.some((b) => b.kind === "fee"),
      "lifecycle",
    );
    await submit(
      "hostel follow-up",
      ask("What about hostel charges?"),
      (a) =>
        a.blocks.some((b) => b.kind === "fee") && a.academic_year === "2026-27",
      "lifecycle",
    );
    await submit(
      "clarification",
      ask("What is the last published cutoff?"),
      (a) => a.status === "clarification_required",
      "lifecycle",
    );
    await submit(
      "clarification reply",
      ask("2025-26 Computer Engineering DSE CAP round 1 GOPEN"),
      (a) => a.intents.includes("Q06") && supported(a),
      "lifecycle",
    );
    await submit(
      "switch cutoff branch",
      ask("What about Information Technology?"),
      (a) =>
        a.intents.includes("Q06") &&
        a.academic_year === "2025-26" &&
        (a.blocks.some(
          (block) =>
            block.kind === "historical_cutoff" &&
            block.values.branch === "Information Technology",
        ) ||
          a.limitations.some((limit) =>
            limit.includes("Information Technology"),
          )),
      "lifecycle",
    );
    await submit(
      "switch academic year",
      ask("What was the approved B.Tech fee for 2023-24 instead?"),
      (a) =>
        a.academic_year === "2023-24" &&
        a.blocks.some((block) => block.values.INR === "80000"),
      "lifecycle",
    );
    await button("Home").click();
    await button("Resume chat").click();
    assert.equal(await page.locator(".user-bubble").count(), 6);
    row("lifecycle", "Home and Resume retain turns", true);
    await button("Reply language & script").click();
    await pace();
    const saved = page.waitForResponse((response) =>
      chatResponse(response, "PUT", "/language"),
    );
    await page
      .getByRole("dialog")
      .getByRole("button", { name: "मराठी", exact: true })
      .click();
    assert.equal((await saved).status(), 200);
    await pace();
    const savedScript = page.waitForResponse((response) =>
      chatResponse(response, "PUT", "/language"),
    );
    await page
      .getByRole("dialog")
      .getByRole("button", { name: /Roman/ })
      .click();
    assert.equal((await savedScript).status(), 200);
    await button("Close").click();
    await pace();
    const restored = page.waitForResponse((response) =>
      chatResponse(response, "GET", "/language"),
    );
    await page.reload();
    assert.deepEqual(await (await restored).json(), {
      language: "mr",
      script: "roman",
    });
    await page.getByText(/Only saved assistant replies/).waitFor();
    assert.equal(await page.locator(".user-bubble").count(), 0);
    row(
      "lifecycle",
      "owned partial refresh and persisted Marathi reply preference",
      true,
    );
    await submit(
      "persisted preference respected on send",
      ask(admissions[7][1]),
      (a) => a.answer_language === "mr" && a.answer_script === "roman",
      "lifecycle",
    );
    const retryQuestion = "What is the approved MBA fee for 2026-27?";
    const dropPattern = "**/api/v1/chat/conversations/*/messages";
    let lost;
    await page.route(
      dropPattern,
      async (route) => {
        const response = await route.fetch();
        assert.equal(response.status(), 200);
        lost = {
          reply: await response.json(),
          request: route.request().postDataJSON(),
        };
        await route.abort();
      },
      { times: 1 },
    );
    await pace();
    await ask(retryQuestion)();
    await page.getByText(/No response was received/).waitFor();
    await pace();
    const retried = page.waitForResponse((response) =>
      chatResponse(response, "POST", "/messages"),
    );
    const retryStarted = performance.now();
    await button("Retry").click();
    const response = await retried;
    assert.equal(response.status(), 200);
    assert.equal(
      response.request().postDataJSON().request_id,
      lost.request.request_id,
    );
    assert.equal((await response.json()).message_id, lost.reply.message_id);
    assert.equal(
      await page
        .locator(".user-bubble")
        .filter({ hasText: retryQuestion })
        .count(),
      1,
    );
    row(
      "lifecycle",
      "lost accepted response replays the same answer and bubble",
      true,
      { ms: Math.round(performance.now() - retryStarted) },
    );
    await button("New chat").click();
    await button("Cancel").click();
    assert.equal((await page.locator(".turn").count()) > 0, true);
    row("lifecycle", "new chat cancel", true);
    const old = session;
    await button("Privacy & data").click();
    await button("Delete conversation").click();
    await pace();
    const deletion = page.waitForResponse((candidate) =>
      chatResponse(candidate, "DELETE", `/conversations/${old}`),
    );
    await button("Delete conversation").click();
    assert.equal((await deletion).status(), 204);
    await page.getByText("Conversation deleted.").waitFor();
    session = null;
    row("lifecycle", "confirmed live deletion", true);
    await submit(
      "fresh session",
      ask("hello"),
      (a) => a.conversation_id !== old,
      "lifecycle",
    );
  } else {
    const menus = only.size
      ? []
      : [
          "About MMCOE",
          "Courses & Branches",
          "Admission Process",
          "Fees & Scholarships",
        ];
    for (const title of menus) {
      for (let i = 0; i < 5; i++) {
        await page.getByRole("button", { name: new RegExp(title) }).click();
        const menu = page.locator(".topic-menu li button");
        assert.equal(await menu.count(), 5);
        const question = await menu.nth(i).innerText();
        await submit(question, () => menu.nth(i).click(), supported, "guided");
        await button("Home").click();
      }
    }
    for (const [label, question, expected] of admissions) {
      if (only.size && !only.has(label)) continue;
      await submit(
        label,
        ask(question),
        (a, last) => {
          if (!supported(a)) return false;
          if (!expected) return true;
          if (
            expected === "information_unavailable" ||
            expected === "partially_answered"
          )
            return a.status === expected;
          const block = a.blocks.find((b) => b.kind === expected);
          if (!block) return false;
          if (expected === "scholarship_example") {
            return (
              block.values.INR === "1213.00" &&
              block.values.estimate === "hypothetical_reimbursement" &&
              block.citations.length > 0 &&
              a.limitations.length > 0
            );
          }
          const key = {
            fee: "INR",
            historical_cutoff: "recorded_cutoff",
            placement: "percentage",
          }[expected];
          return key
            ? last
                .getByText(block.values[key], { exact: false })
                .count()
                .then(Boolean)
            : true;
        },
        "admission",
      );
    }
    for (const [language, cases] of Object.entries(localeProbes)) {
      for (const [query, form, scenario] of cases) {
        if (only.size && !only.has(`${form}/${scenario}`)) continue;
        await submit(
          `${form}/${scenario}`,
          ask(query),
          (a) =>
            a.answer_language === language &&
            a.input_form === form &&
            ["answered", "partially_answered"].includes(a.status) &&
            expectedLocaleClaims[scenario](a),
          "language",
        );
      }
    }
  }
} catch (error) {
  console.error(error);
  process.exitCode = 1;
} finally {
  if (session) {
    try {
      await button("Privacy & data").click({ timeout: 3000 });
      await button("Delete conversation").click({ timeout: 3000 });
      await pace();
      await button("Delete conversation").click({ timeout: 3000 });
      await page.getByText("Conversation deleted.").waitFor({ timeout: 5000 });
    } catch {
      console.error(
        "Synthetic session cleanup was not confirmed; normal expiry applies.",
      );
    }
  }
  if (output)
    await writeFile(
      join(output, `live-${process.env.PHASE6_PROBES ?? "coverage"}.json`),
      JSON.stringify(results, null, 2),
    );
  await browser.close();
  if (results.some((entry) => !entry.passed)) process.exitCode = 1;
}
