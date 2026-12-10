import {
  Bot,
  BookOpenText,
  Landmark,
  ChevronRight,
  CircleHelp,
  ExternalLink,
  IndianRupee,
  ClipboardList,
  Settings,
  ShieldCheck,
  Star,
} from "lucide-react";
import Image from "next/image";
import {
  type Locale,
  type Topic,
  type Translate,
  extraCards,
  local,
  topics,
} from "../../i18n/admissions";
import { portals } from "../../lib/official-links";

const asset = "/mmcoe";
export const languages = { en: "English", hi: "हिन्दी", mr: "मराठी" } as const;
const cards = [
  "about",
  "courses",
  "admission",
  "fees",
  "links",
  "ask",
] as const;
export const cardIcons = {
  about: Landmark,
  courses: BookOpenText,
  admission: Star,
  fees: IndianRupee,
  links: ClipboardList,
  ask: CircleHelp,
};
const shortSources = ["MMCOE", "CET Cell", "JEE Main", "MahaDBT", "FRA"];

export function Brand() {
  return (
    <header className="institution-header">
      <div className="college-brand">
        <Image
          alt="MMCOE"
          width={114}
          height={105}
          src={asset + "/logo.webp"}
          priority
        />
        <span>
          Marathwada Mitra Mandal’s
          <br />
          College of Engineering
          <br />
          (MMCOE), Pune
        </span>
      </div>
      <div className="assistant-brand">
        <Bot aria-hidden="true" />
        <span>AI Admissions Chatbot</span>
      </div>
    </header>
  );
}

export function LanguagePills({
  locale,
  t,
  choose,
  settings,
}: {
  locale: Locale;
  t: Translate;
  choose: (locale: Locale) => void;
  settings: () => void;
}) {
  return (
    <div className="language-pills" role="group" aria-label={t("langGroup")}>
      {(Object.keys(languages) as Locale[]).map((id) => (
        <button
          type="button"
          lang={id}
          key={id}
          aria-pressed={locale === id}
          onClick={() => choose(id)}
        >
          {languages[id]}
        </button>
      ))}
      <button
        type="button"
        className="settings-trigger"
        aria-label={t("settings")}
        onClick={settings}
      >
        <Settings size={17} aria-hidden="true" />
      </button>
    </div>
  );
}

export function Welcome({
  locale,
  t,
  activate,
  resume,
}: {
  locale: Locale;
  t: Translate;
  activate: (action: (typeof cards)[number]) => void;
  resume?: () => void;
}) {
  return (
    <div className="welcome">
      <div className="welcome-art" aria-hidden="true" />
      <div className="greeting">
        <h1>{t("greeting")}</h1>
        <p className="welcome-name">{t("introduction")}</p>
        <p>{t("tagline")}</p>
      </div>
      <div className="cap-divider" aria-hidden="true">
        <Image src={asset + "/divider.webp"} width={30} height={24} alt="" />
      </div>
      <div className="welcome-grid">
        {cards.map((id) => {
          const data =
            id === "links" || id === "ask" ? extraCards[id] : topics[id];
          const Icon = cardIcons[id];
          return (
            <button
              className="welcome-card"
              type="button"
              key={id}
              onClick={() => activate(id)}
            >
              <Icon className="tile-icon" aria-hidden="true" />
              <span>
                <strong>{local(data.title, locale)}</strong>
                <small>{local(data.subtitle, locale)}</small>
              </span>
              <ChevronRight size={16} aria-hidden="true" />
            </button>
          );
        })}
      </div>
      {resume && (
        <button
          type="button"
          className="action primary resume"
          onClick={resume}
        >
          {t("resume")}
        </button>
      )}
    </div>
  );
}

export function TopicMenu({
  topic,
  locale,
  t,
  submit,
  disabled,
}: {
  topic: Topic;
  locale: Locale;
  t: Translate;
  submit: (question: string) => void;
  disabled: boolean;
}) {
  const item = topics[topic];
  const Icon = cardIcons[topic];
  return (
    <section className="topic-menu">
      <div className="topic-heading">
        <Icon aria-hidden="true" />
        <div>
          <h1>{local(item.title, locale)}</h1>
          <p>{local(item.subtitle, locale)}</p>
        </div>
      </div>
      <h2>{t("topicQuestions")}</h2>
      <ul className="navigation-rows">
        {Object.entries(item.questions).map(([key, question]) => (
          <li key={key}>
            <button
              type="button"
              disabled={disabled}
              onClick={() => submit(local(question, locale))}
            >
              <span>{local(question, locale)}</span>
              <ChevronRight size={19} aria-hidden="true" />
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}

export function PortalMenu({
  locale,
  open,
}: {
  locale: Locale;
  open: (id: string) => void;
}) {
  return (
    <section className="portal-menu">
      <h1>{local(extraCards.links.title, locale)}</h1>
      <ul className="navigation-rows">
        {portals.map((portal) => (
          <li key={portal.id}>
            <button type="button" onClick={() => open(portal.id)}>
              <span>
                <strong>{portal.name}</strong>
                <small>{new URL(portal.url).hostname}</small>
              </span>
              <ExternalLink size={18} aria-hidden="true" />
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}

export function TrustFooter({
  t,
  privacy,
}: {
  t: Translate;
  privacy: () => void;
}) {
  return (
    <footer>
      <div className="trust-strip">
        <div>
          <ShieldCheck size={15} aria-hidden="true" /> {t("trust")}
        </div>
        <p>
          {t("sources")}: {shortSources.join(" · ")}
        </p>
        <p>
          {t("privacyWarning")}{" "}
          <button type="button" className="text-button" onClick={privacy}>
            {t("privacy")}
          </button>
        </p>
      </div>
      <div
        className="institution-footer"
        role="img"
        aria-label="येथे बहुजनांचे हित"
        lang="mr"
      />
    </footer>
  );
}
