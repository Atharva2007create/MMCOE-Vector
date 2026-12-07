export async function checkBackendHealth(
  signal: AbortSignal,
  baseUrl = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000",
): Promise<boolean> {
  try {
    const url = new URL("/health", baseUrl);
    if (!["http:", "https:"].includes(url.protocol)) return false;

    const response = await fetch(url, {
      cache: "no-store",
      signal: AbortSignal.any([signal, AbortSignal.timeout(4000)]),
    });
    if (!response.ok) return false;

    const data = await response.json();
    return data?.status === "ok";
  } catch {
    return false;
  }
}
