export const SESSION_SECRET = process.env.SESSION_SECRET || "";

const WEAK = new Set(["change-me-in-production", "changeme", "secret", "password", "default"]);

export function requireSecret(name: string, opts?: { devFallback?: string }): string {
  const value = process.env[name];
  const nodeEnv = process.env.NODE_ENV || "development";
  if (value && value.trim()) {
    if (nodeEnv === "production") {
      if (WEAK.has(value)) throw new Error(`${name} must not use a placeholder value in production`);
      if (value.length < 32) throw new Error(`${name} must be at least 32 characters in production`);
    }
    return value;
  }
  if (nodeEnv === "production") {
    throw new Error(`${name} must be configured in production`);
  }
  return opts?.devFallback ?? "";
}
