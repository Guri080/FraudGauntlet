import type { LucideIcon } from "lucide-react";
import type { ReactNode } from "react";

interface PipelineCardProps {
  icon: LucideIcon;
  title: string;
  description: string;
  visual: ReactNode;
}

export function PipelineCard({
  icon: Icon,
  title,
  description,
  visual,
}: PipelineCardProps) {
  return (
    <div className="flex min-h-[280px] flex-col overflow-hidden rounded-xl border border-zinc-200 bg-white p-6 transition-all duration-200 hover:border-zinc-300 hover:shadow-sm">
      <div className="flex h-20 items-end">{visual}</div>
      <div className="mt-5 flex items-center gap-2">
        <Icon className="h-5 w-5 text-zinc-700" />
        <span className="text-base font-semibold text-zinc-900">{title}</span>
      </div>
      <p className="mt-2 text-sm leading-relaxed text-zinc-600">
        {description}
      </p>
    </div>
  );
}
