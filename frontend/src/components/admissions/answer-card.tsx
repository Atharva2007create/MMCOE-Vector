import { ExternalLink, FileText } from "lucide-react";
import { type Label, type Translate } from "../../i18n/admissions";
import { type Answer, type Block, type Citation } from "../../lib/chat-api";
import { authority, citationUrl, portals } from "../../lib/official-links";

const statusLabels: Partial<Record<Answer["status"], Label>> = {
  partially_answered: "partial",
  clarification_required: "clarify",
  information_unavailable: "unavailable",
  conflicting_evidence: "conflict",
  out_of_scope: "scope",
  service_unavailable: "offline",
};
const groupLabels: Record<string, Label> = {
  historical_cutoff: "historical",
  fee: "approvedFee",
  fee_total: "approvedFee",
  scholarship_rule: "conditional",
  scholarship_benefits: "conditional",
  scholarship_assessment: "conditional",
  scholarship_example: "estimate",
  admission_rule: "roadmap",
  eligibility_component: "eligibility",
  candidature_rule: "eligibility",
  document_checklist: "documents",
  document_item: "documents",
  placement: "comparison",
  deadline: "deadline",
  intake: "intake",
  contact: "contact",
  contact_address: "contact",
};
const requirements: Record<string, Label> = {
  mandatory: "required",
  conditional: "ifApplicable",
  institution_confirmation_required: "confirmInstitution",
};
const feeLabels: Record<string, Label> = {
  tuition: "tuition",
  development: "developmentFee",
  approved_total: "approvedFee",
  fee_and_mess: "hostelMess",
  refundable_deposit: "refundableDeposit",
  total: "hostelTotal",
};

function SourceList({ sources, t }: { sources: Citation[]; t: Translate }) {
  if (!sources.length) return null;
  return (
    <details className="source-list">
      <summary>
        {t("viewSources")} ({sources.length})
      </summary>
      <ul>
        {sources.map((source) => {
          const url = citationUrl(source);
          const display = (
            <>
              <FileText size={18} aria-hidden="true" />
              <span>
                <strong>
                  [{source.id}] {source.title}
                </strong>
                <small>
                  {[
                    authority(source.source_family)?.name,
                    source.academic_year,
                    source.published_on &&
                      `${t("publishedOn")} ${source.published_on}`,
                    source.page != null && `${t("page")} ${source.page}`,
                    source.section,
                  ]
                    .filter(Boolean)
                    .join(" · ")}
                </small>
              </span>
              {url && <ExternalLink size={15} aria-hidden="true" />}
            </>
          );
          return (
            <li key={source.id}>
              {url ? (
                <a href={url} target="_blank" rel="noopener noreferrer">
                  {display}
                </a>
              ) : (
                <div>{display}</div>
              )}
            </li>
          );
        })}
      </ul>
    </details>
  );
}

function BlockGroup({ group, t }: { group: Block[]; t: Translate }) {
  const kind = group[0].kind;
  const text = (block: Block) => (
    <>
      {block.kind === "fee" &&
      Object.hasOwn(feeLabels, block.values.fee_component) ? (
        <>
          <strong>{t(feeLabels[block.values.fee_component])}</strong>
          <br />
          {[
            block.values.programme,
            block.values.academic_year,
            block.values.route,
          ]
            .filter(Boolean)
            .join(" · ")}
        </>
      ) : (
        block.text
      )}
      {block.citations.length > 0 && (
        <span className="citation-mark">
          {" "}
          {block.citations.map((id) => `[${id}]`).join(" ")}
        </span>
      )}
    </>
  );
  const money =
    kind === "fee" || kind === "fee_total" || kind === "scholarship_example";
  const valueKey = money
    ? "INR"
    : kind === "historical_cutoff"
      ? "recorded_cutoff"
      : kind === "placement"
        ? "percentage"
        : null;
  const rows = valueKey && group.every((block) => !!block.values[valueKey]);
  const label = groupLabels[kind];
  return (
    <section className="answer-block">
      {label && <h3 className="badge">{t(label)}</h3>}
      {rows ? (
        <table className="evidence-table">
          <thead>
            <tr>
              <th scope="col">{t("evidence")}</th>
              <th scope="col">
                {t(money || kind === "placement" ? "amount" : "cutoff")}
              </th>
            </tr>
          </thead>
          <tbody>
            {group.map((block, i) => (
              <tr key={i}>
                <td>{text(block)}</td>
                <td className="verified-value">
                  {money ? "₹" : ""}
                  {block.values[valueKey]}
                  {kind === "placement" && "%"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : kind === "document_item" ? (
        <ul className="document-list">
          {group.map((block, i) => (
            <li key={i}>
              {text(block)}
              {Object.hasOwn(requirements, block.values.requirement) && (
                <small>{t(requirements[block.values.requirement])}</small>
              )}
            </li>
          ))}
        </ul>
      ) : (
        group.map((block, i) => <p key={i}>{text(block)}</p>)
      )}
    </section>
  );
}

export function AnswerCard({
  answer,
  t,
  onReply,
  disabled,
}: {
  answer: Answer;
  t: Translate;
  onReply: (message: string) => void;
  disabled: boolean;
}) {
  const status = statusLabels[answer.status];
  const scholarship = answer.blocks.some((block) =>
    block.kind.startsWith("scholarship_"),
  );
  const supplementary = answer.blocks.filter(
    (block) =>
      scholarship &&
      block.kind === "admission_rule" &&
      (block.uses_original_language ||
        (block.original_text ?? block.text).startsWith(
          "Official source excerpt:",
        )),
  );
  const visible = answer.blocks.filter(
    (block) => !supplementary.includes(block),
  );
  const groups: Block[][] = [];
  for (const block of visible) {
    const previous = groups.at(-1);
    if (previous?.[0].kind === block.kind) previous.push(block);
    else groups.push([block]);
  }
  const visibleCitations = new Set(visible.flatMap((block) => block.citations));
  const otherCitations = new Set(
    supplementary.flatMap((block) => block.citations),
  );
  const sources = answer.citations.filter(
    (source) =>
      !otherCitations.has(source.id) || visibleCitations.has(source.id),
  );
  const clarifications = answer.clarification.filter(
    (line) => line !== answer.answer,
  );
  const limitations = [...new Set(answer.limitations)].filter(
    (line) => line !== answer.answer,
  );
  const safeReplies = [...new Set(answer.follow_up)].filter(
    (prompt) => prompt.trim() && Array.from(prompt).length <= 1500,
  );
  const contact = visible.some((block) => block.kind.startsWith("contact"));
  return (
    <div className="response-card">
      {status && <p className="badge">{t(status)}</p>}
      <div lang={answer.answer_language} className="answer-text">
        {groups.length ? (
          groups.map((group, i) => <BlockGroup group={group} t={t} key={i} />)
        ) : (
          <p>{answer.answer}</p>
        )}
        {clarifications.length > 0 && (
          <ul>
            {clarifications.map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
        )}
        {limitations.length > 0 && (
          <div className="answer-limits">
            <strong>{t("notes")}</strong>
            <ul>
              {limitations.map((line) => (
                <li key={line}>{line}</li>
              ))}
            </ul>
          </div>
        )}
      </div>
      {safeReplies.length > 0 && (
        <div className="reply-actions">
          {safeReplies.map((prompt) => (
            <button
              type="button"
              key={prompt}
              className="action secondary"
              disabled={disabled}
              onClick={() => onReply(prompt)}
            >
              {prompt}
            </button>
          ))}
        </div>
      )}
      {contact && (
        <a
          className="action secondary"
          href={portals[0].url}
          target="_blank"
          rel="noopener noreferrer"
        >
          {t("officialContact")} <ExternalLink size={14} aria-hidden="true" />
        </a>
      )}
      <SourceList sources={sources} t={t} />
      {supplementary.length > 0 && (
        <details className="source-list">
          <summary>{t("quotation")}</summary>
          {supplementary.map((block, i) => (
            <p key={i}>
              {block.text} {block.citations.map((id) => `[${id}]`).join(" ")}
            </p>
          ))}
          <SourceList
            sources={answer.citations.filter((source) =>
              otherCitations.has(source.id),
            )}
            t={t}
          />
        </details>
      )}
    </div>
  );
}
