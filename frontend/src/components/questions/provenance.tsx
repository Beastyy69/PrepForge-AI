import { Badge } from "@/components/ui";
import { SOURCE_LABELS, label } from "@/lib/utils";

export type PatternBasis = {
  source_title: string;
  source_url: string;
  confidence: string;
  test_name: string | null;
  topic: string;
};

type Source = {
  source_type: string;
  source_url?: string | null;
  source_name?: string | null;
  verification_status?: string;
  year?: number | null;
  recruitment_round?: string | null;
  similar_to?: string | null;
  check_summary?: string | null;
  answer_check_label?: string | null;
  answer_source?: { title: string; url: string } | null;
  pattern_basis?: PatternBasis[];
  tags?: string[];
};

// Authentic slot ke liye auto-generated question (backend tag: PATTERN_GENERATED_TAG).
const PATTERN_GENERATED = "pattern-generated";

const CONFIDENCE: Record<string, string> = {
  official: "official page",
  multiple_reports: "multiple reports",
  single_report: "single report",
};

/** "Calculated by code" / "Verified by running code" / "Matches published source" / "Checked by AI". */
export function AnswerCheckBadge({ text }: { text?: string | null }) {
  if (!text) return null;
  const tone = text === "Checked by AI" ? "warning" : "success";
  return (
    <span title="How this question's answer key was checked">
      <Badge tone={tone}>{text}</Badge>
    </span>
  );
}

/** "Pattern based on: <source> · <company test> · <topic>" with links to the public pattern evidence. */
export function PatternBasisLine({ basis }: { basis?: PatternBasis[] }) {
  if (!basis || basis.length === 0) return null;
  return (
    <p className="text-xs text-muted">
      Pattern based on:{" "}
      {basis.map((b, i) => (
        <span key={b.source_url + i}>
          {i > 0 && "; "}
          <a href={b.source_url} target="_blank" rel="noopener noreferrer" className="text-primary underline">
            {b.source_title}
          </a>
          {` (${CONFIDENCE[b.confidence] ?? b.confidence})`}
          {b.test_name && ` · ${b.test_name}`} · {b.topic}
        </span>
      ))}
    </p>
  );
}

export function AnswerSourceLine({ source }: { source?: { title: string; url: string } | null }) {
  if (!source) return null;
  return (
    <p className="text-xs text-muted">
      Answer source:{" "}
      <a href={source.url} target="_blank" rel="noopener noreferrer" className="text-primary underline">
        {source.title}
      </a>
    </p>
  );
}

/** Question kahan se aaya. Official sample ke alawa kabhi "asli past paper" jaisa nahi dikhata. */
export function Provenance({ source }: { source: Source }) {
  const tone =
    source.source_type === "authentic" || source.source_type === "official_sample"
      ? "success"
      : source.source_type === "original_practice"
        ? "primary"
        : "warning";
  return (
    <div className="space-y-1">
      <span className="inline-flex flex-wrap items-center gap-1.5">
        {source.similar_to && (
          <span title="An original practice question of the same type and topic as this company's publicly reported test. Not an actual past question.">
            <Badge tone="primary">Similar type: {source.similar_to}</Badge>
          </span>
        )}
        {source.tags?.includes(PATTERN_GENERATED) ? (
          <span title="Written automatically from this company's publicly documented test pattern, with original wording, options and explanation, and answer-checked automatically. Not an actual past question.">
            <Badge tone="primary">Pattern-based, auto-generated</Badge>
          </span>
        ) : (
          <Badge tone={tone}>{label(SOURCE_LABELS, source.source_type)}</Badge>
        )}
        <AnswerCheckBadge text={source.answer_check_label} />
        {source.verification_status === "verified" && <Badge tone="success">Reviewed by admin</Badge>}
        {source.verification_status === "reviewed" && <Badge tone="success">Reviewed</Badge>}
        {source.verification_status === "unverified" && !source.answer_check_label && <Badge>Not reviewed</Badge>}
        {(source.year || source.recruitment_round) && (
          <Badge>{[source.year, source.recruitment_round].filter(Boolean).join(" / ")}</Badge>
        )}
        {source.source_url && (
          <a href={source.source_url} target="_blank" rel="noopener noreferrer" className="text-xs text-primary underline">
            {source.source_name ? `Source: ${source.source_name}` : "Source"}
          </a>
        )}
        {source.check_summary && <span className="text-xs text-muted">· {source.check_summary}</span>}
      </span>
      <AnswerSourceLine source={source.answer_source} />
      <PatternBasisLine basis={source.pattern_basis} />
    </div>
  );
}
