import { NextRequest, NextResponse } from "next/server";
import {
  BACKEND_ORIGIN,
  relayAuthorization,
  relayClientIpHeaders,
} from "@/lib/backend-proxy";

async function proxy(req: NextRequest, path: string[]) {
  const upstream = new URL(
    `/v1/${path.join("/")}${req.nextUrl.search}`,
    BACKEND_ORIGIN,
  );
  const headers: Record<string, string> = {
    "content-type": req.headers.get("content-type") || "application/json",
    ...relayAuthorization(req),
  };
  relayClientIpHeaders(req, headers);

  const body =
    req.method === "GET" || req.method === "HEAD"
      ? undefined
      : await req.text();

  const response = await fetch(upstream, {
    method: req.method,
    headers,
    body,
  });
  const text = await response.text();

  return new NextResponse(text, {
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

export async function PATCH(
  req: NextRequest,
  { params }: { params: Promise<{ path: string[] }> },
) {
  return proxy(req, (await params).path);
}

export async function DELETE(
  req: NextRequest,
  { params }: { params: Promise<{ path: string[] }> },
) {
  return proxy(req, (await params).path);
}
