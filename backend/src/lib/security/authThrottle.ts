type ThrottlePolicy = { limit: number; windowMs: number; blockMs: number };
type Entry = { failures: number[]; blockedUntil: number };

const store = new Map<string, Entry>();

function getEntry(key: string): Entry {
  const existing = store.get(key);
  if (existing) return existing;
  const created: Entry = { failures: [], blockedUntil: 0 };
  store.set(key, created);
  return created;
}

function prune(entry: Entry, policy: ThrottlePolicy, now = Date.now()) {
  const cutoff = now - policy.windowMs;
  entry.failures = entry.failures.filter((t) => t >= cutoff);
  if (entry.blockedUntil <= now) entry.blockedUntil = 0;
}

export const LOGIN_POLICY: ThrottlePolicy = { limit: 5, windowMs: 15 * 60_000, blockMs: 15 * 60_000 };
export const SIGNUP_POLICY: ThrottlePolicy = { limit: 20, windowMs: 15 * 60_000, blockMs: 15 * 60_000 };

export function loginAccountKey(email: string): string {
  return `login:account:${String(email || "").trim().toLowerCase()}`;
}

export function loginAddressKey(ip: string | undefined, email: string): string {
  const addr = String(ip || "").trim().toLowerCase() || "unknown";
  return `login|${addr}|${String(email || "").trim().toLowerCase()}`;
}

export function signupKey(ip: string | undefined): string {
  const addr = String(ip || "").trim().toLowerCase() || "unknown";
  return `signup|${addr}`;
}

export function registerKey(ip: string): string {
  return `register:${String(ip || "").trim().toLowerCase()}`;
}

export function orgKey(ip: string, slug: string): string {
  return `org:${String(ip || "").trim().toLowerCase()}:${String(slug || "").trim().toLowerCase()}`;
}

export function recordThrottleFailure(key: string, policy: ThrottlePolicy, now = Date.now()): void {
  const entry = getEntry(key);
  prune(entry, policy, now);
  entry.failures.push(now);
  if (entry.failures.length >= policy.limit) {
    entry.blockedUntil = Math.max(entry.blockedUntil, now + policy.blockMs);
  }
}

export function isThrottled(key: string, policy: ThrottlePolicy, now = Date.now()): boolean {
  const entry = getEntry(key);
  prune(entry, policy, now);
  return entry.blockedUntil > now;
}

export function throttleRetryAfterMs(key: string, policy: ThrottlePolicy, now = Date.now()): number {
  const entry = getEntry(key);
  prune(entry, policy, now);
  return Math.max(0, entry.blockedUntil - now);
}

export function clearThrottleFailures(keys: string[]): void {
  for (const key of keys) store.delete(key);
}
