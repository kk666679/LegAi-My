import { NextRequest, NextResponse } from "next/server";
import {
  BACKEND_ORIGIN,
  relayAuthorization,
  relayClientIpHeaders,
} from "@/lib/backend-proxy";

export async function POST(req: NextRequest) {
  const headers: Record<string, string> = {
    "content-type": req.headers.get("content-type") || "application/json",
    ...relayAuthorization(req),
  };
  relayClientIpHeaders(req, headers);

  const response = await fetch(`${BACKEND_ORIGIN}/mcp`, {
    method: "POST",
    headers,
    body: await req.text(),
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
