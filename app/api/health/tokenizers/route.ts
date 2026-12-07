import { NextRequest, NextResponse } from "next/server";
import {
  BACKEND_ORIGIN,
  relayAuthorization,
  relayClientIpHeaders,
} from "@/lib/backend-proxy";

export async function GET(req: NextRequest) {
  const headers: Record<string, string> = { ...relayAuthorization(req) };
  relayClientIpHeaders(req, headers);

  const response = await fetch(`${BACKEND_ORIGIN}/health/tokenizers`, { headers });
  return new NextResponse(await response.text(), {
    status: response.status,
    headers: {
      "content-type":
        response.headers.get("content-type") || "application/json",
    },
  });
}
