"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import type { Locale, Topic } from "../../i18n/admissions";
import {
  ApiError,
  chatApi,
  isSession,
  messageIssue,
  type Answer,
  type ChatApi,
  type Message,
  type ReplyLanguage,
  type ReplyScript,
  type Session,
} from "../../lib/chat-api";

export type View = "home" | "links" | "chat" | Topic;
type Failure =
  "network" | "busy" | "invalid" | "tooLong" | "offline" | "unexpected";
type Outcome =
  | { kind: "pending" }
  | { kind: "answer"; answer: Answer }
  | { kind: "failed"; reason: Failure; uncertain: boolean; retryAt?: number }
  | { kind: "stopped"; uncertain: boolean }
  | { kind: "recovered" };
export type Turn = {
  id: string;
  payload?: Message;
  outcome: Outcome;
};
const sessionKey = "mmcoe:owner-session";
const allowedViews = new Set<View>([
  "home",
  "links",
  "chat",
  "about",
  "courses",
  "admission",
  "fees",
]);
const storedTurns = (answers: Answer[]): Turn[] =>
  answers.map((answer) => ({
    id: answer.message_id,
    outcome: { kind: "answer", answer },
  }));

function getStoredSession(): Session | null {
  try {
    const value: unknown = JSON.parse(
      sessionStorage.getItem(sessionKey) ?? "null",
    );
    return isSession(value) ? value : null;
  } catch {
    return null;
  }
}

function storeSession(session: Session | null) {
  try {
    if (session) sessionStorage.setItem(sessionKey, JSON.stringify(session));
    else sessionStorage.removeItem(sessionKey);
  } catch {
    // The in-memory conversation still works without session storage.
  }
}

function failure(error: unknown, uncertain: boolean): Outcome {
  if (error instanceof ApiError) {
    if (error.status === 429) {
      const retryAt =
        Date.now() + Math.max(1, Math.min(3600, error.retryAfter ?? 60)) * 1000;
      return { kind: "failed", reason: "busy", retryAt, uncertain: false };
    }
    if (error.status === 413)
      return { kind: "failed", reason: "tooLong", uncertain: false };
    if (error.status === 415 || error.status === 422)
      return { kind: "failed", reason: "invalid", uncertain: false };
    return {
      kind: "failed",
      reason: error.status >= 500 ? "offline" : "unexpected",
      uncertain,
    };
  }
  return { kind: "failed", reason: "network", uncertain };
}

export function useAdmissions(api: ChatApi = chatApi) {
  const [view, setView] = useState<View>("home");
  const [locale, setLocale] = useState<Locale>("en");
  const [replyLanguage, setReplyLanguage] = useState<ReplyLanguage>("auto");
  const [script, setScript] = useState<ReplyScript>("native");
  const [draft, setDraft] = useState("");
  const [availability, setAvailability] = useState<
    "checking" | "ready" | "offline"
  >("checking");
  const [session, setSession] = useState<Session | null>(null);
  const [turns, setTurns] = useState<Turn[]>([]);
  const [notice, setNotice] = useState<
    "deleted" | "restored" | "expired" | "unavailableSession" | null
  >(null);
  const [recovering, setRecovering] = useState(true);
  const [freshDialog, setFreshDialog] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const active = useRef<{
    id: string;
    controller: AbortController;
    submitted: boolean;
  } | null>(null);
  const owner = useRef<Session | null>(null);
  const deleteAction = useRef<AbortController | null>(null);
  const scrollPositions = useRef(new Map<View, number>());
  const region = useRef<HTMLElement>(null);
  const currentView = useRef<View>("home");
  const known = useRef(new Set<string>());
  const attemptedAt = useRef(new Map<string, number>());

  const changeView = useCallback(
    (target: View, historyMode: "push" | "replace" | "pop" = "push") => {
      if (region.current)
        scrollPositions.current.set(
          currentView.current,
          region.current.scrollTop,
        );
      if (target !== currentView.current || historyMode === "replace") {
        const url =
          target === "home"
            ? window.location.pathname + window.location.search
            : "#" + target;
        if (historyMode === "push") window.history.pushState(null, "", url);
        if (historyMode === "replace")
          window.history.replaceState(null, "", url);
        currentView.current = target;
        setView(target);
        requestAnimationFrame(() => {
          if (region.current && currentView.current === target)
            region.current.scrollTop = scrollPositions.current.get(target) ?? 0;
        });
      }
    },
    [],
  );

  const updateOwner = useCallback((value: Session | null) => {
    owner.current = value;
    setSession(value);
    storeSession(value);
  }, []);

  const endRequest = useCallback(() => {
    const request = active.current;
    active.current = null;
    request?.controller.abort();
    return request;
  }, []);

  const checkAvailability = useCallback(
    async (signal = AbortSignal.timeout(6000)) => {
      setAvailability("checking");
      let ready = false;
      try {
        ready = (await api.availability(signal)).available;
      } catch {
        // A failed availability check keeps portal navigation available.
      }
      if (!signal.aborted || signal.reason?.name === "TimeoutError")
        setAvailability(ready ? "ready" : "offline");
    },
    [api],
  );

  useEffect(() => {
    const lifetime = new AbortController();
    const handlePop = () => {
      const candidate = window.location.hash.slice(1) as View;
      const next =
        allowedViews.has(candidate) &&
        (candidate !== "chat" || owner.current || active.current)
          ? candidate
          : "home";
      changeView(next, "pop");
    };
    window.addEventListener("popstate", handlePop);
    window.addEventListener("hashchange", handlePop);

    async function restore() {
      const saved = getStoredSession();
      if (!saved) {
        setRecovering(false);
        return;
      }
      if (Date.parse(saved.expires_at) <= Date.now()) {
        updateOwner(null);
        setNotice("expired");
        setRecovering(false);
        return;
      }
      try {
        const answers = await api.history(
          saved,
          AbortSignal.any([lifetime.signal, AbortSignal.timeout(9000)]),
        );
        if (lifetime.signal.aborted) return;
        updateOwner(saved);
        known.current = new Set(answers.map((answer) => answer.message_id));
        setTurns(storedTurns(answers));
        setNotice("restored");
        if (answers.length) changeView("chat", "replace");
      } catch (error) {
        if (lifetime.signal.aborted) return;
        if (error instanceof ApiError && [401, 404].includes(error.status)) {
          updateOwner(null);
          setNotice("unavailableSession");
        } else {
          // Keep an owned handle so a temporary outage can be retried without discarding it.
          updateOwner(saved);
          setNotice("restored");
        }
      } finally {
        if (!lifetime.signal.aborted) setRecovering(false);
      }
    }
    queueMicrotask(() => {
      if (lifetime.signal.aborted) return;
      handlePop();
      void checkAvailability(
        AbortSignal.any([lifetime.signal, AbortSignal.timeout(6000)]),
      );
      void restore();
    });
    return () => {
      lifetime.abort();
      endRequest();
      deleteAction.current?.abort();
      window.removeEventListener("popstate", handlePop);
      window.removeEventListener("hashchange", handlePop);
    };
  }, [api, changeView, checkAvailability, endRequest, updateOwner]);

  function setOutcome(id: string, outcome: Outcome) {
    setTurns((entries) =>
      entries.map((entry) => (entry.id === id ? { ...entry, outcome } : entry)),
    );
  }

  function clearConversation() {
    endRequest();
    updateOwner(null);
    known.current.clear();
    attemptedAt.current.clear();
    scrollPositions.current.delete("chat");
    setTurns([]);
    changeView("home", "replace");
  }

  function loseSession(
    reason: "expired" | "unavailableSession",
    question?: string,
  ) {
    clearConversation();
    setNotice(reason);
    if (question) setDraft((current) => current || question);
    setFreshDialog(true);
  }

  const payloadFor = (message: string): Message => ({
    message,
    response_language: replyLanguage,
    response_script: script,
  });

  async function run(payload: Message, previous?: Turn) {
    if (
      active.current ||
      deleteAction.current ||
      recovering ||
      messageIssue(payload)
    )
      return;
    if (!previous && availability !== "ready") return;
    if (
      previous?.outcome.kind === "failed" &&
      (previous.outcome.retryAt ?? 0) > Date.now()
    )
      return;
    if (owner.current && Date.parse(owner.current.expires_at) <= Date.now()) {
      loseSession("expired", payload.message);
      return;
    }

    const id = previous?.id ?? crypto.randomUUID();
    const controller = new AbortController();
    const request = { id, controller, submitted: false };
    active.current = request;
    const signal = AbortSignal.any([
      controller.signal,
      AbortSignal.timeout(65000),
    ]);
    const isCurrent = () => active.current === request;
    changeView("chat");
    if (previous) setOutcome(id, { kind: "pending" });
    else {
      setTurns((entries) => [
        ...entries,
        { id, payload, outcome: { kind: "pending" } },
      ]);
      if (draft === payload.message) setDraft("");
    }

    try {
      let owned = owner.current;
      const uncertain =
        previous?.outcome.kind === "stopped" ||
        previous?.outcome.kind === "failed"
          ? previous.outcome.uncertain
          : false;
      if (owned && uncertain) {
        const existing = await api.history(owned, signal);
        if (!isCurrent()) return;
        // History carries assistant replies but cannot prove which prompt produced one.
        const candidates = existing.filter(
          (item) =>
            !known.current.has(item.message_id) &&
            Date.parse(item.timestamp) >=
              (attemptedAt.current.get(id) ?? Infinity),
        );
        if (candidates.length) {
          candidates.forEach((item) => known.current.add(item.message_id));
          setOutcome(id, { kind: "recovered" });
          setTurns((items) => [...items, ...storedTurns(candidates)]);
          return;
        }
      }
      if (!owned) {
        owned = await api.create(signal);
        if (!isCurrent()) return;
        updateOwner(owned);
      }
      attemptedAt.current.set(id, Date.now());
      request.submitted = true;
      const result = await api.send(owned, payload, signal);
      if (!isCurrent()) return;
      known.current.add(result.message_id);
      setOutcome(id, { kind: "answer", answer: result });
    } catch (error) {
      if (!isCurrent()) return;
      if (error instanceof ApiError && [401, 404].includes(error.status))
        loseSession("unavailableSession", payload.message);
      else {
        setOutcome(id, failure(error, request.submitted));
        setDraft((current) => current || payload.message);
      }
    } finally {
      if (isCurrent()) active.current = null;
    }
  }

  async function removeConversation() {
    if (!owner.current || deleteAction.current) return false;
    const controller = new AbortController();
    deleteAction.current = controller;
    setDeleting(true);
    const pending = endRequest();
    if (pending)
      setOutcome(pending.id, { kind: "stopped", uncertain: pending.submitted });
    try {
      await api.remove(
        owner.current,
        AbortSignal.any([controller.signal, AbortSignal.timeout(15000)]),
      );
      clearConversation();
      setDraft("");
      setNotice("deleted");
      return true;
    } catch {
      return false;
    } finally {
      if (deleteAction.current === controller) deleteAction.current = null;
      setDeleting(false);
    }
  }

  function chooseLocale(value: Locale) {
    setLocale(value);
    setReplyLanguage(value);
  }
  useEffect(() => {
    document.documentElement.lang = locale;
  }, [locale]);

  return {
    view,
    locale,
    chooseLocale,
    replyLanguage,
    setReplyLanguage,
    script,
    setScript,
    draft,
    setDraft,
    availability,
    checkAvailability,
    session,
    turns,
    notice,
    freshDialog,
    region,
    go: changeView,
    payloadFor,
    submit: (message: string) => run(payloadFor(message)),
    retry: (turn: Turn) => {
      if (
        turn.payload &&
        (turn.outcome.kind === "failed" ||
          turn.outcome.kind === "stopped" ||
          (turn.outcome.kind === "answer" &&
            turn.outcome.answer.status === "service_unavailable"))
      ) {
        return run(turn.payload, turn);
      }
    },
    stop: () => {
      const pending = endRequest();
      if (pending)
        setOutcome(pending.id, {
          kind: "stopped",
          uncertain: pending.submitted,
        });
    },
    startNew: () => {
      clearConversation();
      setDraft("");
      setNotice(null);
    },
    dismissFresh: (keep: boolean) => {
      if (!keep) setDraft("");
      setFreshDialog(false);
    },
    deleting,
    recovering,
    removeConversation,
    pending: turns.find((turn) => turn.outcome.kind === "pending"),
  };
}
