import { createCipheriv, createDecipheriv, createHmac, randomBytes, randomUUID } from "node:crypto";

function keyMaterial(): Buffer {
  const secret = process.env.SESSION_SECRET || "dev-secret";
  // Deterministic 32-byte key for AES-256-GCM from SESSION_SECRET.
  return Buffer.from(createHmac("sha256", "lawmate-cred-key").update(secret).digest());
}

export function encrypt(plaintext: string): string {
  const iv = randomBytes(12);
  const cipher = createCipheriv("aes-256-gcm", keyMaterial(), iv);
  const body = Buffer.concat([cipher.update(String(plaintext), "utf8"), cipher.final()]);
  const tag = cipher.getAuthTag();
  return `${iv.toString("hex")}:${tag.toString("hex")}:${body.toString("hex")}`;
}

export function decrypt(ciphertext: string): string {
  const [ivHex, tagHex, bodyHex] = String(ciphertext).split(":");
  if (!ivHex || !tagHex || !bodyHex) throw new Error("Invalid ciphertext");
  const decipher = createDecipheriv("aes-256-gcm", keyMaterial(), Buffer.from(ivHex, "hex"));
  decipher.setAuthTag(Buffer.from(tagHex, "hex"));
  const out = Buffer.concat([decipher.update(Buffer.from(bodyHex, "hex")), decipher.final()]);
  return out.toString("utf8");
}

export function hashKeyRef(value: string): string {
  return createHmac("sha256", "lawmate-keyref").update(String(value)).digest("hex").slice(0, 16);
}

export function redactKey(value: string): string {
  const s = String(value || "");
  if (s.length < 8) return "***";
  return `${s.slice(0, 4)}...${s.slice(-4)}`;
}

export function sanitizeError(err: unknown): string {
  let msg = err instanceof Error ? err.message : String(err);
  msg = msg.replace(/Bearer\s+[A-Za-z0-9._\-]+/gi, "Bearer [REDACTED]");
  msg = msg.replace(/\b(sk|rk|pk|AIza)[A-Za-z0-9_\-]{8,}\b/g, "[REDACTED]");
  msg = msg.replace(/(api[_-]?key|token|secret|password)\s*[:=]\s*["']?[^"',\s]+["']?/gi, "$1=[REDACTED]");
  return msg;
}

export function generateKeyRef(): string {
  return `lm_${randomUUID().replace(/-/g, "")}`;
}
