import { ShieldCheck, FileBadge, ScanLine, Building2 } from "lucide-react";

const items = [
  { icon: ShieldCheck, label: "NIST IAL2" },
  { icon: FileBadge, label: "AAMVA COMPLIANT" },
  { icon: ScanLine, label: "ISO/IEC 30107-3" },
  { icon: Building2, label: "MISMO V3.6" },
];

export function TrustStrip() {
  return (
    <div className="border-y border-zinc-200 bg-zinc-50 py-5">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-center gap-x-10 gap-y-3 px-6 text-xs uppercase tracking-wider text-zinc-500">
        {items.map((item, i) => (
          <span key={item.label} className="flex items-center gap-2">
            {i > 0 && (
              <span className="mr-8 hidden text-zinc-300 sm:inline">•</span>
            )}
            <item.icon className="h-4 w-4" />
            {item.label}
          </span>
        ))}
      </div>
    </div>
  );
}
