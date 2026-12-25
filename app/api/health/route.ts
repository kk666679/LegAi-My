import { NextResponse } from "next/server";
import { BACKEND_ORIGIN } from "@/lib/backend-proxy";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function GET() {
  const started = Date.now();
  let backend: { ok: boolean; status?: number; error?: string } = { ok: false };
  try {
    const res = await fetch(`${BACKEND_ORIGIN}/health`, { cache: "no-store", signal: AbortSignal.timeout(5000) });
    backend = { ok: res.ok, status: res.status };
  } catch (err) {
    backend = { ok: false, error: String(err) };
  }
  return NextResponse.json({
    frontend: "ok",
    backend,
    backendOrigin: BACKEND_ORIGIN,
    latencyMs: Date.now() - started,
  });
}
