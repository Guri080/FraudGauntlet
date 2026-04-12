import {
  ScanFace,
  FileCheck2,
  QrCode,
  FileText,
  SearchX,
  GitCompare,
  Scale,
  CalendarClock,
} from "lucide-react";
import { cn } from "@/lib/utils";

const checks = [
  {
    icon: <ScanFace />,
    title: "Face match",
    description:
      "Biometric comparison of live selfie against the ID portrait with liveness detection.",
  },
  {
    icon: <FileCheck2 />,
    title: "Document authenticity",
    description:
      "AAMVA-based layout verification against known templates for all 50 states.",
  },
  {
    icon: <QrCode />,
    title: "PDF417 barcode decode",
    description:
      "Extracts and cross-references barcode data with front-of-card fields.",
  },
  {
    icon: <FileText />,
    title: "OCR field extraction",
    description:
      "Structured JSON output of every field — name, address, DOB, class, restrictions.",
  },
  {
    icon: <SearchX />,
    title: "Tampering detection",
    description:
      "Error-level analysis and edge-seam forensics to catch photo swaps and overlays.",
  },
  {
    icon: <GitCompare />,
    title: "Cross-document integrity",
    description:
      "Detects Salone v. Stovall–style mismatches between multiple presented documents.",
  },
  {
    icon: <Scale />,
    title: "Compliance flagging",
    description:
      "Every rule cites its regulatory authority — NIST SP 800-63A, AAMVA, or state statute.",
  },
  {
    icon: <CalendarClock />,
    title: "Expiration & in-state",
    description:
      "Confirms the document is current, issued by the correct jurisdiction, and not recalled.",
  },
];

function Feature({
  title,
  description,
  icon,
  index,
}: {
  title: string;
  description: string;
  icon: React.ReactNode;
  index: number;
}) {
  return (
    <div
      className={cn(
        "group/feature relative flex flex-col py-10 lg:border-r lg:border-zinc-200",
        (index === 0 || index === 4) && "lg:border-l lg:border-zinc-200",
        index < 4 && "lg:border-b lg:border-zinc-200",
      )}
    >
      {index < 4 && (
        <div className="pointer-events-none absolute inset-0 h-full w-full bg-gradient-to-t from-zinc-100 to-transparent opacity-0 transition duration-200 group-hover/feature:opacity-100" />
      )}
      {index >= 4 && (
        <div className="pointer-events-none absolute inset-0 h-full w-full bg-gradient-to-b from-zinc-100 to-transparent opacity-0 transition duration-200 group-hover/feature:opacity-100" />
      )}
      <div className="relative z-10 mb-4 px-10 text-zinc-500">
        {icon}
      </div>
      <div className="relative z-10 mb-2 px-10 text-lg font-semibold">
        <div className="absolute inset-y-0 left-0 h-6 w-1 origin-center rounded-br-full rounded-tr-full bg-zinc-300 transition-all duration-200 group-hover/feature:h-8 group-hover/feature:bg-emerald-500" />
        <span className="inline-block text-zinc-900 transition duration-200 group-hover/feature:translate-x-2">
          {title}
        </span>
      </div>
      <p className="relative z-10 max-w-xs px-10 text-sm leading-relaxed text-zinc-600">
        {description}
      </p>
    </div>
  );
}

export function PipelineSection() {
  return (
    <section id="how-it-works" className="bg-white py-28">
      <div className="mx-auto max-w-6xl px-6 md:px-8">
        <p className="text-xs uppercase tracking-wider text-zinc-500">
          <span className="text-emerald-500">•</span> VERIFICATION PIPELINE
        </p>
        <h2 className="mt-4 text-4xl font-bold tracking-tight text-zinc-900">
          Eight checks, one verdict.
        </h2>

        <div className="relative z-10 mx-auto mt-14 grid max-w-7xl grid-cols-1 md:grid-cols-2 lg:grid-cols-4">
          {checks.map((check, index) => (
            <Feature key={check.title} {...check} index={index} />
          ))}
        </div>
      </div>
    </section>
  );
}
