import type { Locale } from "../i18n/admissions";

export type ReplyLanguage = Locale | "auto";
export type ReplyScript = "native" | "roman";
export type Preference = {
  language: ReplyLanguage;
  script: ReplyScript | null;
};
export type Message = {
  message: string;
  response_language: ReplyLanguage;
  response_script: ReplyScript;
  request_id?: string;
};
export type Session = {
  conversation_id: string;
  token: string;
  expires_at: string;
};
export type Citation = {
  id: string;
  evidence_id: string;
  source_family: string;
  title: string;
  url: string;
  academic_year?: string | null;
  section?: string | null;
  page?: number | null;
  record_id?: string | null;
  published_on?: string | null;
};
export type Block = {
  kind: string;
  text: string;
  citations: string[];
  values: Record<string, string>;
  original_text?: string | null;
  uses_original_language: boolean;
};
const statuses = [
  "answered",
  "partially_answered",
  "clarification_required",
  "information_unavailable",
  "conflicting_evidence",
  "out_of_scope",
  "service_unavailable",
] as const;
export type Answer = {
  conversation_id: string;
  message_id: string;
  timestamp: string;
  status: (typeof statuses)[number];
  answer: string;
  answer_language: Locale;
  input_language: string;
  input_script?: string | null;
  input_form?: string | null;
  requested_language?: ReplyLanguage | null;
  answer_script: ReplyScript;
  localisation_status: "complete" | "contains_original";
  conversation_language: ReplyLanguage;
  academic_year?: string | null;
  intents: string[];
  domains: string[];
  citations: Citation[];
  blocks: Block[];
  clarification: string[];
  assumptions: string[];
  limitations: string[];
  follow_up: string[];
  provider_status: string;
};
type ChatStatus = { available: boolean; generation: string };
export class ApiError extends Error {
  readonly status: number;
  readonly retryAfter?: number;

  constructor(status: number, retryAfter?: number) {
    super("Chat request failed");
    this.status = status;
    this.retryAfter = retryAfter;
  }
}

type ObjectValue = Record<string, unknown>;
const object = (v: unknown): v is ObjectValue =>
  !!v && typeof v === "object" && !Array.isArray(v);
const string = (v: unknown): v is string => typeof v === "string";
const maybeString = (v: unknown) => v == null || string(v);
const list = (v: unknown, check: (entry: unknown) => boolean) =>
  Array.isArray(v) && v.every(check);
const uuid = (v: unknown) =>
  string(v) && /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i.test(v);
const date = (v: unknown) => string(v) && Number.isFinite(Date.parse(v));
const language = (v: unknown) => v === "en" || v === "hi" || v === "mr";
const replyLanguage = (v: unknown) => language(v) || v === "auto";
const script = (v: unknown) => v === "native" || v === "roman";
const citation = (v: unknown): v is Citation =>
  object(v) &&
  ["id", "evidence_id", "source_family", "title", "url"].every((key) =>
    string(v[key]),
  ) &&
  ["academic_year", "section", "record_id", "published_on"].every((key) =>
    maybeString(v[key]),
  ) &&
  (v.page == null ||
    (typeof v.page === "number" && Number.isInteger(v.page) && v.page > 0));
const block = (v: unknown): v is Block =>
  object(v) &&
  string(v.kind) &&
  string(v.text) &&
  list(v.citations, string) &&
  object(v.values) &&
  Object.values(v.values).every(string) &&
  maybeString(v.original_text) &&
  typeof v.uses_original_language === "boolean";
const answer = (v: unknown): v is Answer =>
  object(v) &&
  uuid(v.conversation_id) &&
  uuid(v.message_id) &&
  date(v.timestamp) &&
  statuses.some((status) => status === v.status) &&
  string(v.answer) &&
  language(v.answer_language) &&
  script(v.answer_script) &&
  replyLanguage(v.conversation_language) &&
  (v.requested_language == null || replyLanguage(v.requested_language)) &&
  (v.localisation_status === "complete" ||
    v.localisation_status === "contains_original") &&
  string(v.input_language) &&
  string(v.provider_status) &&
  ["input_script", "input_form", "academic_year"].every((key) =>
    maybeString(v[key]),
  ) &&
  [
    "intents",
    "domains",
    "clarification",
    "assumptions",
    "limitations",
    "follow_up",
  ].every((key) => list(v[key], string)) &&
  list(v.citations, citation) &&
  list(v.blocks, block);
export const isSession = (v: unknown): v is Session =>
  object(v) &&
  uuid(v.conversation_id) &&
  string(v.token) &&
  /^[\w-]{43}$/.test(v.token) &&
  date(v.expires_at);
const chatStatus = (v: unknown): v is ChatStatus =>
  object(v) && typeof v.available === "boolean" && string(v.generation);
const preference = (v: unknown): v is Preference =>
  object(v) &&
  replyLanguage(v.language) &&
  (v.script === null || script(v.script));

export function messageIssue(payload: Message) {
  if (!payload.message.trim()) return "empty";
  return Array.from(payload.message).length > 1500 ||
    new TextEncoder().encode(JSON.stringify(payload)).length > 8192
    ? "length"
    : null;
}

export function createChatApi(
  base = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000",
) {
  async function request(
    path: string,
    method: string,
    signal: AbortSignal,
    session?: Session,
    data?: Message | Preference,
  ) {
    const url = new URL(path, base);
    if (
      !["http:", "https:"].includes(url.protocol) ||
      url.username ||
      url.password
    )
      throw new ApiError(0);
    const headers: Record<string, string> = { Accept: "application/json" };
    if (session) headers.Authorization = `Bearer ${session.token}`;
    if (data) headers["Content-Type"] = "application/json";
    const response = await fetch(url, {
      method,
      signal,
      headers,
      cache: "no-store",
      redirect: "error",
      credentials: "omit",
      body: data ? JSON.stringify(data) : undefined,
    });
    if (!response.ok) {
      const header = response.headers.get("retry-after");
      const seconds =
        header && /^\d+$/.test(header) ? Number(header) : undefined;
      throw new ApiError(response.status, seconds);
    }
    if (method === "DELETE") {
      if (response.status !== 204) throw new ApiError(0);
      return null;
    }
    try {
      return (await response.json()) as unknown;
    } catch {
      throw new ApiError(0);
    }
  }
  function validated<T>(value: unknown, check: (v: unknown) => v is T): T {
    if (!check(value)) throw new ApiError(0);
    return value;
  }
  const root = "/api/v1/chat";
  const path = (id: Session) => `${root}/conversations/${id.conversation_id}`;
  return {
    async availability(signal: AbortSignal) {
      return validated(
        await request(root + "/status", "GET", signal),
        chatStatus,
      );
    },
    async create(signal: AbortSignal) {
      return validated(
        await request(root + "/conversations", "POST", signal),
        isSession,
      );
    },
    async send(id: Session, data: Message, signal: AbortSignal) {
      const result = validated(
        await request(path(id) + "/messages", "POST", signal, id, data),
        answer,
      );
      if (result.conversation_id !== id.conversation_id) throw new ApiError(0);
      return result;
    },
    async history(id: Session, signal: AbortSignal) {
      return validated(
        await request(path(id) + "/messages", "GET", signal, id),
        (v): v is Answer[] =>
          list(
            v,
            (item) =>
              answer(item) && item.conversation_id === id.conversation_id,
          ),
      );
    },
    async getPreference(id: Session, signal: AbortSignal) {
      return validated(
        await request(path(id) + "/language", "GET", signal, id),
        preference,
      );
    },
    async setPreference(id: Session, data: Preference, signal: AbortSignal) {
      return validated(
        await request(path(id) + "/language", "PUT", signal, id, data),
        preference,
      );
    },
    async clear(id: Session, signal: AbortSignal) {
      await request(path(id) + "/context", "DELETE", signal, id);
    },
    async remove(id: Session, signal: AbortSignal) {
      await request(path(id), "DELETE", signal, id);
    },
  };
}
export type ChatApi = ReturnType<typeof createChatApi>;
export const chatApi = createChatApi();
