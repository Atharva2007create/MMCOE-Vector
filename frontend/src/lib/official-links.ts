import sources from "./source-links.json";
import type { Citation } from "./chat-api";

export const portals: {
  id: string;
  name: string;
  url: string;
  scopes: { host: string; paths: string[]; prefixes: string[] }[];
}[] = sources;
export const authority = (id: string) =>
  portals.find((source) => source.id === id);

export function citationUrl(citation: Citation) {
  const source = authority(citation.source_family);
  if (!source) return null;
  try {
    const url = new URL(citation.url);
    if (url.protocol !== "https:" || url.username || url.password || url.port)
      return null;
    return source.scopes.some(
      (scope) =>
        scope.host === url.hostname &&
        (scope.paths.includes(url.pathname) ||
          scope.prefixes.some((prefix) => url.pathname.startsWith(prefix))),
    )
      ? url.href
      : null;
  } catch {
    return null;
  }
}
