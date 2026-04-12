import type { ExtractedId, BarcodeResult, ComplianceResult } from "@/types/api";
import { ShieldCheck, ShieldAlert, ShieldX } from "lucide-react";

interface ExtractedFieldsTableProps {
  extracted: ExtractedId;
  barcode?: BarcodeResult;
  compliance?: ComplianceResult;
}

function redactIdNumber(value: string | null | undefined): string {
  if (!value) return "—";
  if (value.length <= 4) return value;
  return "•".repeat(value.length - 4) + value.slice(-4);
}

/** Merge OCR extracted fields with barcode decoded fields as fallback */
function mergeField(
  ocrValue: string | null | undefined,
  barcodeValue: string | null | undefined,
): string | null | undefined {
  return ocrValue ?? barcodeValue ?? null;
}

function getIdValidity(compliance?: ComplianceResult): {
  label: string;
  className: string;
  icon: typeof ShieldCheck;
} {
  if (!compliance || compliance.days_to_expiration == null) {
    return { label: "Unknown", className: "text-zinc-400", icon: ShieldAlert };
  }
  const days = compliance.days_to_expiration;
  if (days < 0) {
    return { label: "Expired", className: "text-rose-600 font-semibold", icon: ShieldX };
  }
  if (days <= 30) {
    return { label: `Expires in ${days} days`, className: "text-amber-600 font-semibold", icon: ShieldAlert };
  }
  return { label: "Valid", className: "text-emerald-600", icon: ShieldCheck };
}

const fieldGroups: {
  label: string;
  fields: {
    key: keyof ExtractedId;
    barcodeKey?: keyof BarcodeResult;
    label: string;
    redact?: boolean;
  }[];
}[] = [
  {
    label: "Identity",
    fields: [
      { key: "first_name", barcodeKey: "first_name", label: "FIRST NAME" },
      { key: "last_name", barcodeKey: "last_name", label: "LAST NAME" },
      { key: "middle_name", barcodeKey: "middle_name", label: "MIDDLE NAME" },
    ],
  },
  {
    label: "Document",
    fields: [
      { key: "id_number", barcodeKey: "id_number", label: "ID NUMBER", redact: true },
      { key: "license_class", barcodeKey: "license_class", label: "LICENSE CLASS" },
      { key: "issuing_state", barcodeKey: "issuing_state", label: "ISSUING STATE" },
      { key: "issue_date", barcodeKey: "issue_date", label: "ISSUE DATE" },
      { key: "expiration", barcodeKey: "expiration", label: "EXPIRATION" },
    ],
  },
  {
    label: "Other",
    fields: [
      { key: "dob", barcodeKey: "dob", label: "DATE OF BIRTH" },
      { key: "address", barcodeKey: "address", label: "ADDRESS" },
    ],
  },
];

export function ExtractedFieldsTable({
  extracted,
  barcode,
  compliance,
}: ExtractedFieldsTableProps) {
  const validity = getIdValidity(compliance);
  const ValidityIcon = validity.icon;

  return (
    <div className="mt-10 rounded-xl border border-zinc-200 bg-white p-6">
      <h3 className="text-lg font-semibold text-zinc-900">
        Extracted ID fields
      </h3>

      {/* ID Validity status */}
      <div className="mt-4 flex items-center justify-between rounded-lg border border-zinc-100 bg-zinc-50/50 px-4 py-3">
        <div className="flex items-center gap-2">
          <ValidityIcon className={`h-4 w-4 ${validity.className}`} />
          <span className="text-xs uppercase tracking-wider text-zinc-500">
            ID VALIDITY
          </span>
        </div>
        <span className={`font-mono text-sm ${validity.className}`}>
          {validity.label}
        </span>
      </div>

      <div className="mt-4 space-y-6">
        {fieldGroups.map((group) => (
          <div key={group.label}>
            <p className="mb-2 text-[10px] font-medium uppercase tracking-widest text-zinc-400">
              {group.label}
            </p>
            <div className="divide-y divide-zinc-100">
              {group.fields.map(({ key, barcodeKey, label, redact }) => {
                const ocrVal = extracted[key];
                const barcodeVal = barcodeKey
                  ? (barcode?.[barcodeKey] as string | null | undefined)
                  : undefined;
                const merged = mergeField(ocrVal, barcodeVal);
                const display = redact ? redactIdNumber(merged) : merged;
                const fromBarcode = !ocrVal && !!barcodeVal;

                return (
                  <div
                    key={key}
                    className="flex items-baseline justify-between border-l-2 border-transparent py-2.5 pl-3 transition-colors hover:border-l-emerald-300 hover:bg-zinc-50/50"
                  >
                    <span className="flex items-center gap-2 text-xs uppercase tracking-wider text-zinc-500">
                      {label}
                      {fromBarcode && (
                        <span className="rounded bg-zinc-100 px-1 py-0.5 text-[9px] normal-case tracking-normal text-zinc-400">
                          barcode
                        </span>
                      )}
                    </span>
                    <span
                      className={`font-mono text-sm ${
                        display && display !== "—"
                          ? "text-zinc-900"
                          : "text-zinc-400"
                      }`}
                    >
                      {display ?? "—"}
                    </span>
                  </div>
                );
              })}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
