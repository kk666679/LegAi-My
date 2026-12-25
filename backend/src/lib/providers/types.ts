const BLOCKED_HOSTS = new Set([
  "169.254.169.254",
  "metadata.google.internal",
  "metadata",
  "100.100.100.200",
]);

export function isBlockedUrl(value: string): boolean {
  try {
    const url = new URL(String(value));
    if (!["https:", "http:"].includes(url.protocol)) return true;
    const host = url.hostname.toLowerCase();
    if (BLOCKED_HOSTS.has(host)) return true;
    if (host === "localhost" || host.endsWith(".localhost") || host.endsWith(".internal")) return true;
    // block link-local / metadata IP range
    if (/^169\.254\./.test(host) || /^127\./.test(host) || host === "0.0.0.0" || host === "::1") return true;
    return false;
  } catch {
    return true;
  }
}
