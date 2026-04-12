import { Shield } from "lucide-react";

export function Footer() {
  return (
    <footer className="mt-24 border-t border-zinc-200 bg-zinc-50 py-8">
      <div className="mx-auto max-w-6xl px-6 md:px-8">
        <p className="text-center text-xs uppercase tracking-wider text-zinc-500">
          <span className="mr-1 text-emerald-500">•</span>
          BUILT ON NIST SP 800-63A · AAMVA DL/ID · ISO/IEC 30107-3 · MISMO V3.6
        </p>

        <div className="my-6 border-t border-zinc-200" />

        <div className="flex flex-col items-center justify-between gap-4 text-sm text-zinc-600 sm:flex-row">
          <div className="flex items-center gap-1.5">
            <Shield className="h-4 w-4" />
            <span>© 2026 Fraud Gauntlet</span>
          </div>
          <div className="flex items-center gap-1">
            <a href="#" className="hover:text-zinc-900">
              Privacy
            </a>
            <span className="text-zinc-300">·</span>
            <a href="#" className="hover:text-zinc-900">
              Terms
            </a>
            <span className="text-zinc-300">·</span>
            <a href="#" className="hover:text-zinc-900">
              Contact
            </a>
          </div>
        </div>
      </div>
    </footer>
  );
}
