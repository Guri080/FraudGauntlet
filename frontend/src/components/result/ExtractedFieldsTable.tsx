import type { ExtractedId } from "@/types/api";

interface ExtractedFieldsTableProps {
  extracted: ExtractedId;
}

function redactIdNumber(value: string | null | undefined): string {
  if (!value) return "—";
  if (value.length <= 4) return value;
  return "•".repeat(value.length - 4) + value.slice(-4);
}

const fields: { key: keyof ExtractedId; label: string; redact?: boolean }[] = [
  { key: "first_name", label: "FIRST NAME" },
  { key: "last_name", label: "LAST NAME" },
  { key: "middle_name", label: "MIDDLE NAME" },
  { key: "dob", label: "DATE OF BIRTH" },
  { key: "id_number", label: "ID NUMBER", redact: true },
  { key: "expiration", label: "EXPIRATION" },
  { key: "issue_date", label: "ISSUE DATE" },
  { key: "address", label: "ADDRESS" },
  { key: "license_class", label: "LICENSE CLASS" },
  { key: "issuing_state", label: "ISSUING STATE" },
];

export function ExtractedFieldsTable({ extracted }: ExtractedFieldsTableProps) {
  return (
    <div className="mt-8 rounded-xl border border-zinc-200 bg-white p-6">
      <h3 className="text-lg font-semibold text-zinc-900">
        Extracted ID fields
      </h3>
      <div className="mt-4 divide-y divide-zinc-100">
        {fields.map(({ key, label, redact }) => {
          const raw = extracted[key];
          const value = redact ? redactIdNumber(raw) : raw;

          return (
            <div
              key={key}
              className="flex items-baseline justify-between py-2.5"
            >
              <span className="text-xs uppercase tracking-wider text-zinc-500">
                {label}
              </span>
              <span
                className={`font-mono text-sm ${
                  value && value !== "—"
                    ? "text-zinc-900"
                    : "text-zinc-400"
                }`}
              >
                {value ?? "—"}
              </span>
            </div>
          );
        })}
      </div>
    </div>
  );
}
