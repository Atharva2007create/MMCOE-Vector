"use client";

import {
  Bot,
  ChevronLeft,
  Download,
  ExternalLink,
  Paperclip,
  Plus,
  Send,
  Square,
} from "lucide-react";
import { useEffect, useRef, useState, type ReactNode } from "react";
import {
  translate,
  type Label,
  type Locale,
  type Translate,
} from "../../i18n/admissions";
import { messageIssue, type ReplyLanguage } from "../../lib/chat-api";
import { authority, portals } from "../../lib/official-links";
import { AnswerCard } from "./answer-card";
import {
  Brand,
  LanguagePills,
  PortalMenu,
  TopicMenu,
  TrustFooter,
  Welcome,
  languages,
} from "./shell-parts";
import { useAdmissions, type Turn } from "./use-admissions";

type Modal =
  "settings" | "attachment" | "privacy" | "new" | "delete" | { portal: string };
const privateInput =
  /\b[\w.+-]+@[\w.-]+\.[a-z]{2,}\b|(?:aadhaar|aadhar|आधार|application id|password|bank account|api key|पासवर्ड)\s*(?:is\s+|[:=]\s*)\S+|\b\d{4}[ -]?\d{4}[ -]?\d{4}\b|\b[6-9]\d{9}\b/iu;

function Dialog({
  title,
  close,
  children,
}: {
  title: string;
  close: () => void;
  children: ReactNode;
}) {
  const element = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const node = element.current;
    const previous = document.activeElement;
    node?.showModal();
    return () => {
      node?.close();
      if (previous instanceof HTMLElement && previous.isConnected)
        previous.focus();
    };
  }, []);
  return (
    <dialog
      ref={element}
      className="admissions-dialog"
      aria-labelledby="dialog-title"
      onCancel={(event) => {
        event.preventDefault();
        close();
      }}
    >
      <h2 id="dialog-title">{title}</h2>
      {children}
    </dialog>
  );
}

function TranscriptTurn({
  turn,
  t,
  retry,
  onReply,
  busy,
}: {
  turn: Turn;
  t: Translate;
  retry: () => void;
  onReply: (prompt: string) => void;
  busy: boolean;
}) {
  const outcome = turn.outcome;
  const retryAt = outcome.kind === "failed" ? outcome.retryAt : undefined;
  const [elapsed, setElapsed] = useState<number | null>(null);
  useEffect(() => {
    if (!retryAt) return;
    const key = setTimeout(
      () => setElapsed(retryAt),
      Math.max(0, retryAt - Date.now()),
    );
    return () => clearTimeout(key);
  }, [retryAt]);
  const retryBlocked = busy || (!!retryAt && elapsed !== retryAt);
  const retryButton = (
    <button
      type="button"
      className="action secondary"
      disabled={retryBlocked}
      onClick={retry}
    >
      {t("retry")}
    </button>
  );
  let label: Label = "pending";
  if (outcome.kind === "failed") label = outcome.reason;
  if (outcome.kind === "stopped") label = "stopped";
  if (outcome.kind === "finished") label = outcome.reason;
  const uncertain =
    outcome.kind === "failed" || outcome.kind === "stopped"
      ? outcome.uncertain
      : false;
  return (
    <article className="turn">
      {turn.payload && (
        <p className="user-bubble" dir="auto">
          {privateInput.test(turn.payload.message)
            ? `[${t("omitted")}]`
            : turn.payload.message}
        </p>
      )}
      <div className="assistant-label">
        <Bot size={18} aria-hidden="true" /> {t("assistant")}
      </div>
      {outcome.kind === "answer" ? (
        <>
          <AnswerCard
            answer={outcome.answer}
            t={t}
            onReply={onReply}
            disabled={busy}
          />
          {outcome.answer.status === "service_unavailable" &&
            turn.payload &&
            retryButton}
        </>
      ) : (
        <div className="response-card">
          <p className={`notice ${outcome.kind}`} role="status">
            {t(label)}
          </p>
          {uncertain && <p>{t("sameRequest")}</p>}
          {(outcome.kind === "failed" || outcome.kind === "stopped") &&
            retryButton}
          {outcome.kind === "failed" &&
            ["busy", "offline"].includes(outcome.reason) && (
              <a
                className="action secondary"
                href={portals[1].url}
                target="_blank"
                rel="noopener noreferrer"
              >
                {portals[1].name} <ExternalLink size={14} aria-hidden="true" />
              </a>
            )}
        </div>
      )}
    </article>
  );
}

export function AdmissionsApp() {
  const chat = useAdmissions();
  const { region, view } = chat;
  const [modal, setModal] = useState<Modal | null>(null);
  const [deleteFailed, setDeleteFailed] = useState(false);
  const [nearEnd, setNearEnd] = useState(true);
  const [hasOverflow, setHasOverflow] = useState(false);
  const stage = useRef<HTMLDivElement>(null);
  const input = useRef<HTMLTextAreaElement>(null);
  const compositor = useRef(false);
  const t = translate(chat.locale);
  const editing =
    chat.availability === "ready" && !chat.recovering && !chat.deleting;
  const disabled = !editing || !!chat.pending;
  const issue = messageIssue(chat.payloadFor(chat.draft));
  const hasChat = !!chat.session || chat.turns.length > 0;
  const pendingSelectionChanged =
    chat.pending &&
    (chat.pending.payload?.response_language !== chat.replyLanguage ||
      chat.pending.payload.response_script !== chat.script);

  function newest() {
    const node = region.current;
    if (node) node.scrollTo({ top: node.scrollHeight });
  }

  useEffect(() => {
    const frame = requestAnimationFrame(() => {
      if (view === "chat" && nearEnd) newest();
      const node = region.current;
      if (node) setHasOverflow(node.scrollHeight > node.clientHeight + 6);
    });
    return () => cancelAnimationFrame(frame);
    // Read the scroll preference on arrival of new content, not while the user scrolls.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [view, chat.turns]);

  useEffect(() => {
    const element = stage.current;
    const viewport = window.visualViewport;
    if (!element || !viewport) return;
    function sync() {
      if (!element || !viewport) return;
      const compact =
        window.innerHeight - viewport.height > 120 && viewport.scale === 1;
      element.toggleAttribute("data-keyboard", compact);
      if (compact)
        element.style.setProperty(
          "--keyboard-height",
          `${Math.round(viewport.height)}px`,
        );
      else element.style.removeProperty("--keyboard-height");
    }
    viewport.addEventListener("resize", sync);
    sync();
    return () => viewport.removeEventListener("resize", sync);
  }, []);

  function send(message: string) {
    if (
      disabled ||
      messageIssue(chat.payloadFor(message)) ||
      privateInput.test(message)
    )
      return;
    setNearEnd(true);
    void chat.submit(message);
  }

  function newChat() {
    if (hasChat || chat.draft.trim()) setModal("new");
    else chat.startNew();
  }

  function choose(value: Locale) {
    chat.chooseLocale(value);
  }

  const portal =
    typeof modal === "object" && modal ? authority(modal.portal) : null;
  const controls = (confirm: ReactNode, cancel: Label = "cancel") => (
    <div className="dialog-actions">
      <button
        type="button"
        className="action secondary"
        disabled={chat.deleting}
        onClick={() => setModal(null)}
      >
        {t(cancel)}
      </button>
      {confirm}
    </div>
  );
  const close = () => {
    if (!chat.deleting) setModal(null);
  };
  const setReplyLanguage = (value: ReplyLanguage) =>
    chat.setReplyLanguage(value);
  const draftBlocked = privateInput.test(chat.draft);
  return (
    <div className="app-stage" ref={stage}>
      <div className="admissions-shell">
        <Brand />
        <div className="shell-tools">
          <nav aria-label={t("navigation")}>
            {(chat.view !== "home" || hasChat) && (
              <>
                <button
                  type="button"
                  className="text-button"
                  onClick={() => chat.go("home")}
                >
                  <ChevronLeft size={16} aria-hidden />
                  {t("home")}
                </button>
                <button type="button" className="text-button" onClick={newChat}>
                  <Plus size={16} aria-hidden />
                  {t("newChat")}
                </button>
              </>
            )}
          </nav>
          <LanguagePills
            locale={chat.locale}
            t={t}
            choose={choose}
            settings={() => setModal("settings")}
          />
        </div>
        <main
          ref={region}
          className={`shell-content view-${chat.view}`}
          aria-label={view === "chat" ? t("conversation") : undefined}
          onScroll={(event) => {
            const node = event.currentTarget;
            setHasOverflow(node.scrollHeight > node.clientHeight + 6);
            setNearEnd(
              node.scrollHeight - node.scrollTop - node.clientHeight < 60,
            );
          }}
        >
          {chat.availability !== "ready" && (
            <div className="notice service-notice" role="status">
              <span>
                {t(chat.availability === "checking" ? "checking" : "offline")}
              </span>
              {chat.availability === "offline" && (
                <button
                  type="button"
                  className="action secondary"
                  onClick={() => void chat.checkAvailability()}
                >
                  {t("retry")}
                </button>
              )}
            </div>
          )}
          {chat.notice && (
            <p className="notice" role="status">
              {t(chat.notice)}
            </p>
          )}
          {chat.view === "home" && (
            <Welcome
              locale={chat.locale}
              t={t}
              resume={hasChat ? () => chat.go("chat") : undefined}
              activate={(action) =>
                action === "ask" ? input.current?.focus() : chat.go(action)
              }
            />
          )}
          {chat.view === "links" && (
            <PortalMenu
              locale={chat.locale}
              open={(id) => setModal({ portal: id })}
            />
          )}
          {chat.view !== "links" &&
            chat.view !== "chat" &&
            chat.view !== "home" && (
              <TopicMenu
                topic={chat.view}
                locale={chat.locale}
                t={t}
                submit={send}
                disabled={disabled}
              />
            )}
          {chat.view === "chat" && (
            <section className="transcript" aria-label={t("conversation")}>
              {pendingSelectionChanged && (
                <p className="notice" role="status">
                  {t("pendingLanguage")}
                </p>
              )}
              {chat.turns.map((turn) => (
                <TranscriptTurn
                  key={turn.id}
                  turn={turn}
                  t={t}
                  retry={() => void chat.retry(turn)}
                  onReply={send}
                  busy={!!chat.pending || chat.deleting}
                />
              ))}
            </section>
          )}
        </main>
        <div className="composer-area">
          {chat.view === "chat" && hasOverflow && !nearEnd && (
            <button
              type="button"
              className="action secondary jump"
              onClick={newest}
            >
              <Download size={15} aria-hidden="true" /> {t("latest")}
            </button>
          )}
          <form
            className="composer"
            onSubmit={(event) => {
              event.preventDefault();
              send(chat.draft);
            }}
          >
            <button
              type="button"
              className="attachment-info"
              aria-label={t("attachment")}
              title={t("attachmentTitle")}
              onClick={() => setModal("attachment")}
            >
              <Paperclip aria-hidden="true" size={23} />
            </button>
            <label className="sr-only" htmlFor="admission-question">
              {t("placeholder")}
            </label>
            <textarea
              id="admission-question"
              rows={1}
              ref={input}
              value={chat.draft}
              placeholder={t("placeholder")}
              aria-invalid={issue === "length" || draftBlocked}
              aria-describedby={
                issue === "length" || draftBlocked
                  ? "composer-validation"
                  : undefined
              }
              onChange={(event) => chat.setDraft(event.target.value)}
              onCompositionStart={() => {
                compositor.current = true;
              }}
              onCompositionEnd={() => {
                compositor.current = false;
              }}
              onKeyDown={(event) => {
                if (
                  event.key === "Enter" &&
                  !event.shiftKey &&
                  !event.nativeEvent.isComposing &&
                  event.nativeEvent.keyCode !== 229 &&
                  !compositor.current &&
                  window.matchMedia("(hover: hover) and (pointer: fine)")
                    .matches
                ) {
                  event.preventDefault();
                  send(chat.draft);
                }
              }}
            />
            {chat.pending ? (
              <button
                type="button"
                className="send-control"
                aria-label={t("stop")}
                title={t("stop")}
                onClick={chat.stop}
              >
                <Square size={13} fill="currentColor" aria-hidden="true" />
              </button>
            ) : (
              <button
                type="submit"
                className="send-control"
                aria-label={t("send")}
                title={t("send")}
                disabled={disabled || !!issue || draftBlocked}
              >
                <Send size={22} aria-hidden="true" />
              </button>
            )}
          </form>
          {(issue === "length" || draftBlocked) && (
            <p
              id="composer-validation"
              className="composer-warning"
              role="status"
            >
              {t(draftBlocked ? "privateDraft" : "tooLong")}
            </p>
          )}
        </div>
        <TrustFooter
          t={t}
          privacy={() => {
            setDeleteFailed(false);
            setModal("privacy");
          }}
        />
      </div>
      {chat.freshDialog ? (
        <Dialog
          key="fresh"
          title={t("fresh")}
          close={() => chat.dismissFresh(true)}
        >
          <p>{t("freshDetail")}</p>
          <div className="dialog-actions">
            <button
              type="button"
              className="action secondary"
              onClick={() => chat.dismissFresh(false)}
            >
              {t("discardDraft")}
            </button>
            <button
              type="button"
              className="action primary"
              onClick={() => chat.dismissFresh(true)}
            >
              {t("keepDraft")}
            </button>
          </div>
        </Dialog>
      ) : modal === "settings" ? (
        <Dialog key="settings" title={t("settings")} close={close}>
          <p>{t("languageHelp")}</p>
          <fieldset>
            <legend>{t("replyLanguage")}</legend>
            <div className="reply-actions">
              <button
                type="button"
                className="action"
                aria-pressed={chat.replyLanguage === "auto"}
                onClick={() => setReplyLanguage("auto")}
              >
                {t("auto")}
              </button>
              {(Object.keys(languages) as Locale[]).map((id) => (
                <button
                  type="button"
                  className="action"
                  key={id}
                  lang={id}
                  aria-pressed={chat.replyLanguage === id}
                  onClick={() => setReplyLanguage(id)}
                >
                  {languages[id]}
                </button>
              ))}
            </div>
          </fieldset>
          <fieldset>
            <legend>{t("replyScript")}</legend>
            <div className="reply-actions">
              <button
                type="button"
                className="action"
                aria-pressed={chat.script === "native"}
                onClick={() => chat.setScript("native")}
              >
                {t("native")}
              </button>
              <button
                type="button"
                className="action"
                aria-pressed={chat.script === "roman"}
                onClick={() => chat.setScript("roman")}
              >
                {t("roman")}
              </button>
            </div>
          </fieldset>
          {chat.preferenceFailed && (
            <p role="status" className="notice">
              {t("preferenceFailed")}
            </p>
          )}
          {controls(
            chat.preferenceFailed ? (
              <button
                type="button"
                className="action secondary"
                onClick={chat.savePreference}
              >
                {t("retry")}
              </button>
            ) : null,
            "close",
          )}
        </Dialog>
      ) : modal === "attachment" ? (
        <Dialog key="attachment" title={t("attachmentTitle")} close={close}>
          <p>{t("attachmentDetail")}</p>
          {controls(null, "close")}
        </Dialog>
      ) : modal === "privacy" ? (
        <Dialog key="privacy" title={t("privacy")} close={close}>
          <p>{t("privacyDetail")}</p>
          {controls(
            <button
              type="button"
              className="action primary"
              disabled={!chat.session}
              onClick={() => setModal("delete")}
            >
              {t("delete")}
            </button>,
            "close",
          )}
        </Dialog>
      ) : modal === "delete" ? (
        <Dialog key="delete" title={t("confirmDelete")} close={close}>
          <p>{t("deleteDetail")}</p>
          {deleteFailed && (
            <p className="notice" role="alert">
              {t("deleteFailed")}
            </p>
          )}
          {controls(
            <button
              type="button"
              className="action primary"
              disabled={chat.deleting}
              onClick={async () => {
                if (await chat.removeConversation()) setModal(null);
                else setDeleteFailed(true);
              }}
            >
              {t(chat.deleting ? "deleting" : "delete")}
            </button>,
          )}
        </Dialog>
      ) : modal === "new" ? (
        <Dialog key="new" title={t("confirmNew")} close={close}>
          <p>{t("newDetail")}</p>
          {controls(
            <button
              type="button"
              className="action primary"
              onClick={() => {
                chat.startNew();
                setModal(null);
              }}
            >
              {t("newChat")}
            </button>,
          )}
        </Dialog>
      ) : portal ? (
        <Dialog key="portal" title={t("openPortal")} close={close}>
          <p>
            <strong>{new URL(portal.url).hostname}</strong>
          </p>
          <p>{t("externalHelp")}</p>
          {controls(
            <a
              href={portal.url}
              target="_blank"
              rel="noopener noreferrer"
              className="action primary"
              onClick={close}
            >
              {t("openWebsite")} <ExternalLink aria-hidden="true" size={15} />
            </a>,
          )}
        </Dialog>
      ) : null}
    </div>
  );
}
