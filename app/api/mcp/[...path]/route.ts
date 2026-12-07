import { NextRequest, NextResponse } from "next/server";
import {
  BACKEND_ORIGIN,
  relayAuthorization,
  relayClientIpHeaders,
} from "@/lib/backend-proxy";

async function proxy(req: NextRequest, path: string[]) {
  const headers: Record<string, string> = {
    "content-type": req.headers.get("content-type") || "application/json",
    ...relayAuthorization(req),
  };
  relayClientIpHeaders(req, headers);

  const body =
    req.method === "GET" || req.method === "HEAD"
      ? undefined
      : await req.text();

  const response = await fetch(
    new URL(`/mcp/${path.join("/")}${req.nextUrl.search}`, BACKEND_ORIGIN),
    { method: req.method, headers, body },
  );

  return new NextResponse(await response.text(), {
    status: response.status,
    headers: {
      "content-type":
        response.headers.get("content-type") || "application/json",
    },
  });
}

export async function GET(
  req: NextRequest,
  { params }: { params: Promise<{ path: string[] }> },
) {
  return proxy(req, (await params).path);
}

export async function POST(
  req: NextRequest,
  { params }: { params: Promise<{ path: string[] }> },
) {
  return proxy(req, (await params).path);
}
