// @cra/controls -- Annex I and II of Regulation (EU) 2024/2847 as data.
//
// This package supports preparation for compliance with the Cyber Resilience Act. It is NOT
// legal advice and NOT a conformity assessment within the meaning of Annex VIII. Article and
// annex numbers must be verified against the text on EUR-Lex. See DISCLAIMER.md.
//
// catalogue.json and oscal-catalog.json are generated from the Python source of truth and
// copied here at pack time; they are never hand-edited. See scripts/build-npm.mjs.

import catalogue from "./catalogue.json" with { type: "json" };
import oscalCatalog from "./oscal-catalog.json" with { type: "json" };

/** All requirement records, sorted by identifier. */
export const requirements = catalogue.requirements;

/** { scope, reference, entries, unmapped } -- the CWE mappings. */
export const mappings = catalogue.mappings;

/** { regulation, version, content_digest, disclaimer, annexes, count }. */
export const meta = catalogue.meta;

/** The full OSCAL catalog document. */
export const oscal = oscalCatalog;

/** Look up one requirement by its identifier, e.g. "CRA-A1-P2-01". Case-insensitive. */
export function byId(id) {
  const wanted = String(id).toLowerCase();
  return requirements.find((r) => r.id.toLowerCase() === wanted);
}

/** Requirements filtered by predicate fields. Omitted filters match everything. */
export function select({ annex, part, type, verifiability, status } = {}) {
  return requirements.filter(
    (r) =>
      (annex === undefined || r.annex === annex) &&
      (part === undefined || r.part === part) &&
      (type === undefined || r.type === type) &&
      (verifiability === undefined || r.verifiability === verifiability) &&
      (status === undefined || r.status === status),
  );
}

export default { requirements, mappings, meta, oscal, byId, select };
