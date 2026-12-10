import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { AnswerCard } from "../src/components/admissions/answer-card";
import { TopicMenu, Welcome } from "../src/components/admissions/shell-parts";
import {
  topics,
  translate,
  type Locale,
  type Topic,
} from "../src/i18n/admissions";
import {
  createChatApi,
  messageIssue,
  type Answer,
  type Block,
  type Message,
} from "../src/lib/chat-api";
import { citationUrl, portals } from "../src/lib/official-links";

const sessionId = "00000000-0000-0000-0000-000000000001";
const evidence = {
  id: "S1",
  evidence_id: "evidence-1",
  source_family: "MMCOE",
  title: "Fixture fee notice",
  url: "https://mmcoe.edu.in/",
  academic_year: "2099-00",
  page: 4,
};
const answer: Answer = {
  conversation_id: sessionId,
  message_id: "00000000-0000-0000-0000-000000000002",
  timestamp: "2099-01-01T01:00:00Z",
  status: "partially_answered",
  answer: "Fixture response",
  answer_language: "en",
  input_language: "en",
  answer_script: "native",
  localisation_status: "complete",
  conversation_language: "auto",
  intents: [],
  domains: [],
  citations: [evidence],
  blocks: [],
  clarification: [],
  assumptions: [],
  limitations: [],
  follow_up: [],
  provider_status: "deterministic",
};
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

it.each<Locale>(["en", "hi", "mr"])(
  "keeps six cards, four menus and twenty suggestions in %s",
  (locale) => {
    const click = vi.fn();
    const t = translate(locale);
    const { rerender } = render(
      <Welcome locale={locale} t={t} activate={click} />,
    );
    const buttons = screen.getAllByRole("button");
    expect(buttons).toHaveLength(6);
    buttons.forEach((b) => b.click());
    expect(click.mock.calls.flat()).toEqual([
      "about",
      "courses",
      "admission",
      "fees",
      "links",
      "ask",
    ]);
    for (const topic of Object.keys(topics) as Topic[]) {
      rerender(
        <TopicMenu
          topic={topic}
          locale={locale}
          t={t}
          submit={click}
          disabled={false}
        />,
      );
      expect(screen.getAllByRole("button")).toHaveLength(5);
    }
  },
);

it("checks both API sizes without truncating or counting UTF-16 surrogate pairs twice", () => {
  const payload: Message = {
    message: " ",
    response_language: "auto",
    response_script: "roman",
  };
  expect(messageIssue(payload)).toBe("empty");
  expect(messageIssue({ ...payload, message: "अ".repeat(1500) })).toBeNull();
  expect(messageIssue({ ...payload, message: "🤝".repeat(1500) })).toBeNull();
  expect(messageIssue({ ...payload, message: "अ".repeat(1501) })).toBe(
    "length",
  );
  expect(messageIssue({ ...payload, message: "\u0001".repeat(1500) })).toBe(
    "length",
  );
});

it("renders exact typed numbers and uses cited prose for missing structured values", () => {
  const blocks: Block[] = [
    {
      kind: "fee",
      text: "Fixture approved tuition",
      citations: ["S1"],
      values: { INR: "135500.00" },
      uses_original_language: false,
    },
    {
      kind: "scholarship_example",
      text: "The exam component is unavailable.",
      citations: ["S1"],
      values: {},
      uses_original_language: false,
    },
  ];
  render(
    <AnswerCard
      answer={{ ...answer, blocks }}
      t={translate("en")}
      onReply={vi.fn()}
      disabled={false}
    />,
  );
  expect(screen.getByRole("cell", { name: "₹135500.00" })).toBeTruthy();
  expect(
    screen.getByText("The exam component is unavailable.", { exact: false }),
  ).toBeTruthy();
  expect(screen.getByText("Partial evidence")).toBeTruthy();
  expect(screen.getByText("View sources (1)")).toBeTruthy();
});

it("restricts external citations to HTTPS source-specific approved hosts and paths", () => {
  expect(portals).toHaveLength(5);
  expect(citationUrl(evidence)).toBe(evidence.url);
  for (const url of [
    "javascript:alert(1)",
    "https://mmcoe.edu.in.evil.test",
    "https://user@mmcoe.edu.in/",
    "https://mmcoe.edu.in:8000/",
    "http://mmcoe.edu.in/",
    "https://mahafra.org/",
  ]) {
    expect(citationUrl({ ...evidence, url })).toBeNull();
  }
  expect(
    citationUrl({
      ...evidence,
      source_family: "MAHA_CET",
      url: "https://fe2026.mahacet.org/StaticPages/HomePage",
    }),
  ).toBeTruthy();
  expect(
    citationUrl({
      ...evidence,
      source_family: "MAHA_CET",
      url: "https://fe2026.mahacet.org/private",
    }),
  ).toBeNull();
});

it("validates owned answers, captures per-message preferences, and omits credentials from URLs", async () => {
  const fetch = vi
    .fn()
    .mockResolvedValueOnce(Response.json(answer))
    .mockResolvedValueOnce(
      Response.json({
        ...answer,
        conversation_id: "00000000-0000-0000-0000-000000000003",
      }),
    );
  vi.stubGlobal("fetch", fetch);
  const api = createChatApi("http://localhost:8000");
  const session = {
    conversation_id: sessionId,
    token: "T".repeat(43),
    expires_at: "2099-01-01T01:00:00Z",
  };
  const payload: Message = {
    message: "माहिती द्या",
    response_language: "auto",
    response_script: "roman",
  };
  const signal = new AbortController().signal;
  await expect(api.send(session, payload, signal)).resolves.toEqual(answer);
  expect(fetch.mock.calls[0][0].href).not.toContain(session.token);
  expect(fetch.mock.calls[0][1].headers.Authorization).toBe(
    `Bearer ${session.token}`,
  );
  expect(JSON.parse(fetch.mock.calls[0][1].body)).toEqual(payload);
  await expect(api.send(session, payload, signal)).rejects.toMatchObject({
    status: 0,
  });
});
