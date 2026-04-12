"use client";

interface StatusTextProps {
  message: string;
}

export function StatusText({ message }: StatusTextProps) {
  return (
    <div className="mt-6 flex h-7 items-center justify-center">
      <p
        key={message}
        className="animate-fade-up text-center text-lg font-semibold text-zinc-700"
      >
        {message}
      </p>
    </div>
  );
}
