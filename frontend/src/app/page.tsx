"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";

export default function HomePage() {
  const router = useRouter();
  useEffect(() => {
    router.replace("/data-quality");
  }, [router]);

  return (
    <div className="p-8 text-xs text-[var(--ink-muted)]">
      Redirecting to Stage 01 · Data Fetching & Quality...
    </div>
  );
}
