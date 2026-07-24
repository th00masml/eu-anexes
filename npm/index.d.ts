// Type definitions for @cra/controls.
// Not legal advice; not a conformity assessment. See DISCLAIMER.md.

export type Annex = "I" | "II";
export type Part = "I" | "II" | null;
export type RequirementType =
  | "product-property"
  | "vulnerability-handling"
  | "user-information";
export type Verifiability = "automatable" | "manual" | "documentary";
export type Status = "draft" | "verified" | "withdrawn";
export type Confidence = "high" | "medium" | "low";

export interface Citation {
  en: string;
  source_url: string;
  retrieved: string;
}

export interface Requirement {
  id: string;
  annex: Annex;
  part: Part;
  point: string;
  subpoint: string | null;
  type: RequirementType;
  verifiability: Verifiability;
  status: Status;
  citation: Citation;
  translation: { pl: string | null };
  interpretation: { split_rationale: string; open_questions: string[] };
  supersedes: string | null;
  superseded_by: string | null;
}

export interface MappingEntry {
  requirement_id: string;
  cwe: string;
  cwe_name: string;
  confidence: Confidence;
  rationale: string;
}

export interface Mappings {
  scope: { annexes: Annex[]; excluded: { annexes: Annex[]; reason: string } };
  reference: { view: string; version: string; retrieved: string };
  entries: MappingEntry[];
  unmapped: { requirement_id: string; reason: string }[];
}

export interface Meta {
  regulation: string;
  version: string;
  content_digest: string;
  disclaimer: string;
  annexes: Annex[];
  count: number;
}

export interface SelectFilter {
  annex?: Annex;
  part?: Part;
  type?: RequirementType;
  verifiability?: Verifiability;
  status?: Status;
}

export const requirements: Requirement[];
export const mappings: Mappings;
export const meta: Meta;
export const oscal: unknown;

export function byId(id: string): Requirement | undefined;
export function select(filter?: SelectFilter): Requirement[];

declare const _default: {
  requirements: Requirement[];
  mappings: Mappings;
  meta: Meta;
  oscal: unknown;
  byId: typeof byId;
  select: typeof select;
};
export default _default;
