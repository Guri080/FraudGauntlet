// AUTO-GENERATED from backend/app/schemas. Do not edit by hand.
// Regenerate: `python scripts/export_ts_types.py > ../frontend/src/types/api.ts`

export type Verdict = "PASS" | "REVIEW" | "FAIL";

/** Regulatory citation attached to every flag. */
export interface RuleCitation {
  authority?: string | null;
  section?: string | null;
  description: string;
  refs?: Array<string>;
}

/** A single fraud / compliance signal with its regulatory citation. */
export interface Flag {
  code: string;
  severity: "HARD_FAIL" | "SOFT_WARN";
  rule: RuleCitation;
}

/** Output of `VisionClient.face_match(selfie, id_front)`. */
export interface FaceMatchResult {
  passed: boolean;
  confidence: number;
  similarity: number;
  threshold: number;
  flags?: Array<Flag>;
}

/** Structured output from OCR of an ID front. All fields optional — */
export interface ExtractedId {
  first_name?: string | null;
  last_name?: string | null;
  middle_name?: string | null;
  dob?: string | null;
  id_number?: string | null;
  expiration?: string | null;
  issue_date?: string | null;
  address?: string | null;
  license_class?: string | null;
  issuing_state?: string | null;
}

/** PDF417 (AAMVA) barcode decoded from the ID back. */
export interface BarcodeResult {
  decoded: boolean;
  first_name?: string | null;
  last_name?: string | null;
  middle_name?: string | null;
  dob?: string | null;
  id_number?: string | null;
  expiration?: string | null;
  issue_date?: string | null;
  license_class?: string | null;
  address?: string | null;
  issuing_state?: string | null;
  flags?: Array<Flag>;
}

/** Output of `VisionClient.authenticity(id_front, id_back)` — layout, */
export interface AuthenticityScore {
  overall_score: number;
  flags?: Array<Flag>;
}

/** Composite result for `POST /verify/id`. */
export interface IdVerificationResult {
  passed: boolean;
  confidence: number;
  extracted: ExtractedId;
  barcode: BarcodeResult;
  authenticity: AuthenticityScore;
  flags?: Array<Flag>;
}

/** A single per-field comparison between the ID and a secondary doc. */
export interface FieldMatch {
  field: string;
  id_value?: string | null;
  doc_value?: string | null;
  match: boolean;
  confidence: number;
  flag?: Flag | null;
}

/** A field that differs between pages of a multi-page document. */
export interface PageDiscrepancy {
  page: number;
  field: string;
  expected: string;
  found: string;
}

/** Composite result for `POST /verify/cross-doc`. */
export interface CrossDocResult {
  passed: boolean;
  confidence: number;
  fields: Array<FieldMatch>;
  multi_page_consistent?: boolean;
  pages_analyzed?: number;
  page_discrepancies?: Array<PageDiscrepancy>;
  flags?: Array<Flag>;
}

/** Output of `VisionClient.tampering(id_front)`. */
export interface TamperingResult {
  passed: boolean;
  confidence: number;
  ela_score: number;
  edge_seam_score: number;
  photo_region_bbox?: Array<number> | null;
  flags?: Array<Flag>;
}

/** Optional request-side input for `POST /verify` compliance checks. */
export interface ComplianceContext {
  transaction_state?: string | null;
  notary_commission_state?: string | null;
  notary_commission_expires?: string | null;
}

/** Composite result for `POST /compliance/check` / pipeline compliance step. */
export interface ComplianceResult {
  passed: boolean;
  confidence: number;
  expiration_ok: boolean;
  state_ok: boolean;
  id_type_ok?: boolean;
  notary_commission_ok?: boolean;
  days_to_expiration?: number | null;
  flags?: Array<Flag>;
}

/** Per-check breakdown that feeds the scoring engine. */
export interface Checks {
  face_match: FaceMatchResult;
  id_verification: IdVerificationResult;
  cross_doc?: CrossDocResult | null;
  tampering: TamperingResult;
  compliance: ComplianceResult;
}

/** Structured ask: "please have the user retake this specific file". */
export interface RetakeHint {
  field: "selfie" | "id_front" | "id_back" | "secondary_doc";
  code: string;
  message: string;
  hint: string;
}

/** The master response for `POST /verify`. Locked per PMD §4.2. */
export interface VerificationResult {
  request_id: string;
  timestamp: string;
  verdict: Verdict;
  trust_score: number;
  reasons?: Array<string>;
  checks: Checks;
  retake_required?: Array<RetakeHint>;
}
