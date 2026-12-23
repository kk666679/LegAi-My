import type { NextRequest } from "next/server";

/**
 * Origin of the FastAPI plugin backend, for server-side relays only.
 *
 * Deliberately uses the server-side backend origin only.
 */
export const BACKEND_ORIGIN = (
  process.env.BACKEND_URL
  || "http://localhost:8000"
).replace(/\/$/, "");

/**
 * Header relay for the Next.js -> FastAPI hops.
 *
 * The browser always reaches the backend through one of these route handlers
 * (or through Caddy, which sets the header itself). Node's fetch does not add
 * X-Forwarded-For, so without an explicit relay the backend sees this app's own
 * socket address as the client IP — which collapses per-IP rate limiting into a
 * single bucket shared by every user.
 *
 * Only the client-IP headers are relayed. Hop-by-hop headers, cookies and
 * arbitrary browser headers are deliberately not forwarded.
 */
const RELAYED_IP_HEADERS = ["x-forwarded-for", "fly-client-ip", "x-real-ip"] as const;

export function relayClientIpHeaders(
  req: NextRequest,
  into: Record<string, string> = {},
): Record<string, string> {
  for (const name of RELAYED_IP_HEADERS) {
    const value = req.headers.get(name);
    if (value) into[name] = value;
  }
  return into;
}

/** The Authorization header, when the caller supplied one. */
export function relayAuthorization(req: NextRequest): Record<string, string> {
  const authorization = req.headers.get("authorization");
  return authorization ? { authorization } : {};
}