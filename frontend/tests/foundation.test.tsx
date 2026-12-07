import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import Page from "../src/app/page";
import { checkBackendHealth } from "../src/lib/api";

afterEach(cleanup);

it("identifies the project and reports a successful health response", async () => {
  const fetch = vi.fn().mockResolvedValue(Response.json({ status: "ok" }));
  vi.stubGlobal("fetch", fetch);
  vi.stubEnv("NEXT_PUBLIC_API_BASE_URL", "http://localhost:9090");
  render(<Page />);
  expect(screen.getByRole("heading", { name: "MMCOE Vector" })).toBeTruthy();
  expect(screen.getByText("Checking backend…")).toBeTruthy();
  expect(await screen.findByText("Backend is reachable.")).toBeTruthy();
  expect(fetch.mock.calls[0][0].href).toBe("http://localhost:9090/health");
});

it("shows unavailable after a network failure", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockRejectedValue(new TypeError("Network failure")),
  );
  render(<Page />);
  expect(await screen.findByText("Backend is unavailable.")).toBeTruthy();
});

it("rejects unexpected payloads and unsuccessful responses", async () => {
  const fetch = vi
    .fn()
    .mockResolvedValueOnce(Response.json({ status: "unexpected" }))
    .mockResolvedValueOnce(new Response(null, { status: 503 }));
  vi.stubGlobal("fetch", fetch);
  const signal = new AbortController().signal;
  await expect(checkBackendHealth(signal)).resolves.toBe(false);
  await expect(checkBackendHealth(signal)).resolves.toBe(false);
});
