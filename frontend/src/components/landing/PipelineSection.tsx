import {
  ScanFace,
  FileCheck2,
  QrCode,
  FileText,
  SearchX,
  GitCompare,
  Scale,
  CalendarClock,
  AlertTriangle,
  Check,
} from "lucide-react";
import { Reveal } from "@/components/common/Reveal";
import { PipelineCard } from "./PipelineCard";

/* ── Mini-visuals for each card ───────────────────────────────── */

function FaceMatchVisual() {
  return (
    <div className="w-full">
      <div className="mb-1 font-mono text-xs text-zinc-600">
        similarity <span className="font-semibold text-zinc-900">0.91</span>
      </div>
      <div className="h-1 overflow-hidden rounded-full bg-zinc-100">
        <div className="h-full w-[91%] rounded-full bg-emerald-500" />
      </div>
    </div>
  );
}

function AuthenticityVisual() {
  return (
    <div className="relative aspect-[16/10] w-full rounded-md border border-dashed border-zinc-300 bg-zinc-50 p-2">
      <div className="absolute left-2 top-2 h-3 w-8 rounded-sm border border-dashed border-emerald-400" />
      <div className="absolute left-1/2 top-1/2 h-4 w-12 -translate-x-1/2 -translate-y-1/2 rounded-sm border border-dashed border-emerald-400" />
      <div className="absolute bottom-2 right-2 h-3 w-10 rounded-sm border border-dashed border-emerald-400" />
    </div>
  );
}

function BarcodeVisual() {
  return (
    <div className="space-y-0.5 font-mono text-[11px] leading-snug text-zinc-700">
      <div>
        DAA: STOVALL,JOHN <span className="text-emerald-600">✓</span>
      </div>
      <div>
        DBB: 1985-04-12 <span className="text-emerald-600">✓</span>
      </div>
      <div>
        DAQ: D123-456 <span className="text-emerald-600">✓</span>
      </div>
    </div>
  );
}

function OcrVisual() {
  return (
    <div
      className="font-mono text-[11px] text-zinc-700"
      style={{
        maskImage: "linear-gradient(to bottom, black 60%, transparent)",
        WebkitMaskImage: "linear-gradient(to bottom, black 60%, transparent)",
      }}
    >
      <div>{"{"}</div>
      <div>{"  \"first_name\": \"John\","}</div>
      <div>{"  \"dob\": \"1985-04-12\","}</div>
      <div>{"  \"id_number\": \"D123…\","}</div>
    </div>
  );
}

function TamperingVisual() {
  return (
    <div className="relative">
      <div className="h-[60px] w-[60px] rounded bg-zinc-100" />
      <div className="absolute bottom-0 right-0 h-6 w-6 rounded border border-dashed border-rose-500" />
      <span className="absolute -bottom-4 right-0 font-mono text-[9px] text-rose-500">
        bbox
      </span>
    </div>
  );
}

function CrossDocVisual() {
  return (
    <div className="flex gap-2 font-mono text-[11px]">
      <div className="rounded border border-zinc-200 bg-zinc-50 px-2 py-1">
        DOB: 04-12-85 <span className="text-emerald-600">✓</span>
      </div>
      <div className="rounded border border-rose-200 bg-rose-50 px-2 py-1">
        DOB: 04-12-83 <span className="text-rose-500">✗</span>
      </div>
    </div>
  );
}

function ComplianceVisual() {
  return (
    <span className="inline-flex rounded-md border border-zinc-200 bg-zinc-50 px-2.5 py-1.5 font-mono text-[11px] text-zinc-700">
      NIST SP 800-63A · §5.1.1
    </span>
  );
}

function ExpirationVisual() {
  return (
    <span className="inline-flex items-center gap-1.5 rounded-md border border-amber-200 bg-amber-50 px-2.5 py-1.5 text-[11px] text-amber-800">
      <AlertTriangle className="h-3 w-3" />
      Expires in 12 days
    </span>
  );
}

/* ── Card data ────────────────────────────────────────────────── */

const cards = [
  {
    icon: ScanFace,
    title: "Face match",
    description:
      "Biometric comparison of live selfie against the ID portrait with liveness detection.",
    visual: <FaceMatchVisual />,
  },
  {
    icon: FileCheck2,
    title: "Document authenticity",
    description:
      "AAMVA-based layout verification against known templates for all 50 states.",
    visual: <AuthenticityVisual />,
  },
  {
    icon: QrCode,
    title: "PDF417 barcode decode",
    description:
      "Extracts and cross-references barcode data with front-of-card fields.",
    visual: <BarcodeVisual />,
  },
  {
    icon: FileText,
    title: "OCR field extraction",
    description:
      "Structured JSON output of every field — name, address, DOB, class, restrictions.",
    visual: <OcrVisual />,
  },
  {
    icon: SearchX,
    title: "Tampering detection",
    description:
      "Error-level analysis and edge-seam forensics to catch photo swaps and overlays.",
    visual: <TamperingVisual />,
  },
  {
    icon: GitCompare,
    title: "Cross-document integrity",
    description:
      "Detects Salone v. Stovall–style mismatches between multiple presented documents.",
    visual: <CrossDocVisual />,
  },
  {
    icon: Scale,
    title: "Compliance flagging",
    description:
      "Every rule cites its regulatory authority — NIST SP 800-63A, AAMVA, or state statute.",
    visual: <ComplianceVisual />,
  },
  {
    icon: CalendarClock,
    title: "Expiration & in-state validation",
    description:
      "Confirms the document is current, issued by the correct jurisdiction, and not recalled.",
    visual: <ExpirationVisual />,
  },
];

/* ── Section ──────────────────────────────────────────────────── */

export function PipelineSection() {
  return (
    <section id="how-it-works" className="bg-zinc-50/50 py-24">
      <div className="mx-auto max-w-6xl px-6 md:px-8">
        <p className="text-xs uppercase tracking-wider text-zinc-500">
          <span className="text-emerald-500">•</span> VERIFICATION PIPELINE
        </p>
        <h2 className="mt-4 text-4xl font-bold tracking-tight text-zinc-900">
          Eight checks, one verdict.
        </h2>

        <div className="mt-14 grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-4">
          {cards.map((card, i) => (
            <Reveal key={card.title} delay={i * 80}>
              <PipelineCard {...card} />
            </Reveal>
          ))}
        </div>
      </div>
    </section>
  );
}

// Suppress unused import warnings — icons are used in the visual components
void Check;
