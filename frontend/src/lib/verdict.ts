import type { Verdict } from "@/types/api";

export function verdictClasses(v: Verdict): {
  bg: string;
  text: string;
  border: string;
} {
  switch (v) {
    case "PASS":
      return {
        bg: "bg-emerald-50",
        text: "text-emerald-700",
        border: "border-emerald-200",
      };
    case "REVIEW":
      return {
        bg: "bg-amber-50",
        text: "text-amber-800",
        border: "border-amber-200",
      };
    case "FAIL":
      return {
        bg: "bg-rose-50",
        text: "text-rose-700",
        border: "border-rose-200",
      };
  }
}

export function severityClasses(s: "HARD_FAIL" | "SOFT_WARN"): string {
  return s === "HARD_FAIL"
    ? "bg-rose-600 text-white"
    : "bg-amber-100 text-amber-900";
}

export function trustScoreTier(
  score: number,
): "high" | "medium" | "low" {
  if (score >= 0.8) return "high";
  if (score >= 0.5) return "medium";
  return "low";
}

export function trustScoreBarClass(score: number): string {
  const tier = trustScoreTier(score);
  switch (tier) {
    case "high":
      return "bg-emerald-500";
    case "medium":
      return "bg-amber-500";
    case "low":
      return "bg-rose-500";
  }
}

export function formatDaysToExpiration(
  days: number | null | undefined,
): string {
  if (days == null) return "Expiration unknown";

  if (days >= 0) {
    if (days >= 365) {
      const futureDate = new Date();
      futureDate.setDate(futureDate.getDate() + days);
      return `Valid until ${futureDate.toLocaleDateString("en-US", { month: "short", year: "numeric" })}`;
    }
    if (days >= 30) {
      return `Valid for ~${Math.round(days / 30)} months`;
    }
    return `Expires in ${days} days`;
  }

  const absDays = Math.abs(days);
  if (absDays >= 30) {
    return `Expired ~${Math.round(absDays / 30)} months ago`;
  }
  return `Expired ${absDays} days ago`;
}
