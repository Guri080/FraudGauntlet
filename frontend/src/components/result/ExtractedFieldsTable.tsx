import type { ExtractedId } from "@/types/api";

interface ExtractedFieldsTableProps {
  extracted: ExtractedId;
}

function redactIdNumber(value: string | null | undefined): string {
  if (!value) return "—";
  if (value.length <= 4) return value;
  return "•".repeat(value.length - 4) + value.slice(-4);
}

const fieldGroups: {
  label: string;
  fields: { key: keyof ExtractedId; label: string; redact?: boolean }[];
}[] = [
  {
    label: "Identity",
    fields: [
      { key: "first_name", label: "FIRST NAME" },
      { key: "last_name", label: "LAST NAME" },
      { key: "middle_name", label: "MIDDLE NAME" },
    ],
  },
  {
    label: "Document",
    fields: [
      { key: "id_number", label: "ID NUMBER", redact: true },
      { key: "license_class", label: "LICENSE CLASS" },
      { key: "issuing_state", label: "ISSUING STATE" },
      { key: "issue_date", label: "ISSUE DATE" },
      { key: "expiration", label: "EXPIRATION" },
    ],
  },
  {
    label: "Other",
    fields: [
      { key: "dob", label: "DATE OF BIRTH" },
      { key: "address", label: "ADDRESS" },
    ],
  },
];

export function ExtractedFieldsTable({ extracted }: ExtractedFieldsTableProps) {
  return (
    <div className="mt-10 rounded-xl border border-zinc-200 bg-white p-6">
      <h3 className="text-lg font-semibold text-zinc-900">
        Extracted ID fields
      </h3>
      <div className="mt-4 space-y-6">
        {fieldGroups.map((group) => (
          <div key={group.label}>
            <p className="mb-2 text-[10px] font-medium uppercase tracking-widest text-zinc-400">
              {group.label}
            </p>
            <div className="divide-y divide-zinc-100">
              {group.fields.map(({ key, label, redact }) => {
                const raw = extracted[key];
                const value = redact ? redactIdNumber(raw) : raw;

                return (
                  <div
                    key={key}
                    className="flex items-baseline justify-between border-l-2 border-transparent py-2.5 pl-3 transition-colors hover:border-l-emerald-300 hover:bg-zinc-50/50"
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
        ))}
      </div>
    </div>
  );
}
