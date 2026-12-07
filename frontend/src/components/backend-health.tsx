"use client";

import { useEffect, useState } from "react";
import { checkBackendHealth } from "../lib/api";

export function BackendHealth() {
  const [status, setStatus] = useState("Checking backend…");

  useEffect(() => {
    const controller = new AbortController();
    void checkBackendHealth(controller.signal).then((healthy) => {
      if (!controller.signal.aborted) {
        setStatus(
          healthy ? "Backend is reachable." : "Backend is unavailable.",
        );
      }
    });
    return () => controller.abort();
  }, []);

  return (
    <p role="status" className="mt-6 text-sm">
      {status}
    </p>
  );
}
