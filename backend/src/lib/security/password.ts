import { randomBytes, scryptSync, timingSafeEqual, createHmac } from "node:crypto";

export const SCRYPT_N = 65536;
export const SCRYPT_R = 8;
export const SCRYPT_P = 1;
const KEYLEN = 64;
const SALT_BYTES = 16;

const hashScrypt = (password: string, salt: Buffer, n = SCRYPT_N, r = SCRYPT_R, p = SCRYPT_P) =>
  scryptSync(password.normalize("NFKC"), salt, KEYLEN, { N: n, r, p, maxmem: 256 * n * r });

export async function hashPassword(password: string): Promise<string> {
  const salt = randomBytes(SALT_BYTES);
  const key = hashScrypt(password, salt);
  return `scrypt$${SCRYPT_N}$${SCRYPT_R}$${SCRYPT_P}$${salt.toString("hex")}$${key.toString("hex")}`;
}

function parseScrypt(hash: string): { n: number; r: number; p: number; salt: Buffer; key: Buffer } | null {
  const parts = hash.split("$");
  if (parts.length !== 6 || parts[0] !== "scrypt") return null;
  const n = Number(parts[1]);
  const r = Number(parts[2]);
  const p = Number(parts[3]);
  const saltHex = parts[4] ?? "";
  const keyHex = parts[5] ?? "";
  if (!Number.isInteger(n) || !Number.isInteger(r) || !Number.isInteger(p)) return null;
  if (n < 16384 || n > 131072 || r < 1 || r > 16 || p < 1 || p > 16) return null;
  if (!/^[0-9a-f]{32}$/i.test(saltHex) || !/^[0-9a-f]{128}$/i.test(keyHex)) return null;
  return { n, r, p, salt: Buffer.from(saltHex, "hex"), key: Buffer.from(keyHex, "hex") };
}

function parseLegacy(hash: string): { salt: string; mac: Buffer } | null {
  const idx = hash.indexOf(":");
  if (idx <= 0) return null;
  const salt = hash.slice(0, idx);
  const macHex = hash.slice(idx + 1);
  if (!/^[0-9a-f]+$/i.test(salt) || !/^[0-9a-f]{64}$/i.test(macHex)) return null;
  return { salt, mac: Buffer.from(macHex, "hex") };
}

export async function verifyPassword(password: string, hash: string | null | undefined): Promise<boolean> {
  const normalized = typeof hash === "string" ? hash : "";
  const parsedScrypt = parseScrypt(normalized);
  if (parsedScrypt) {
    try {
      const actual = hashScrypt(password, parsedScrypt.salt, parsedScrypt.n, parsedScrypt.r, parsedScrypt.p);
      return timingSafeEqual(actual, parsedScrypt.key);
    } catch {
      return false;
    }
  }

  const legacy = parseLegacy(normalized);
  // Always burn a full scrypt derivation so legacy/missing/malformed paths
  // do not create an account-enumeration timing oracle.
  try {
    const burnSalt = randomBytes(SALT_BYTES);
    hashScrypt(password || "dummy", burnSalt);
  } catch {
    // fail closed
  }

  if (legacy) {
    const secret = process.env.SESSION_SECRET || "dev-secret";
    const expected = createHmac("sha256", secret).update(legacy.salt + password).digest();
    return timingSafeEqual(expected, legacy.mac);
  }

  return false;
}

export function needsRehash(hash: string | null | undefined): boolean {
  if (typeof hash !== "string" || !hash) return true;
  const parsed = parseScrypt(hash);
  if (!parsed) return true;
  return parsed.n < SCRYPT_N || parsed.r < SCRYPT_R || parsed.p < SCRYPT_P;
}
