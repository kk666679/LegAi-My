import { NextRequest } from 'next/server';
import { z } from 'zod';
import { BACKEND_ORIGIN, relayClientIpHeaders } from '@/lib/backend-proxy';

const messageSchema = z.object({
  role: z.enum(['user', 'assistant', 'system']),
  content: z.string().trim().min(1).max(12000),
}).strict();
const requestSchema = z.object({
  messages: z.array(messageSchema).min(1).max(40),
  matterId: z.string().uuid().optional(),
  matter_id: z.string().uuid().optional(),
}).strict();

/**
 * Frontend streaming chat route.
 *
 * Per docs/wiring.md the streaming chat path is `app/api/chat/route.ts`,
 * Forwards matter-scoped questions to the FastAPI RAG endpoint.
 */
export async function POST(req: NextRequest) {
  const parsed = requestSchema.safeParse(await req.json());
  if (!parsed.success) {
    return new Response(JSON.stringify({ error: 'Invalid chat request' }), {
      status: 400,
      headers: { 'Content-Type': 'application/json' },
    });
  }

  const traceId = req.headers.get('x-trace-id') ?? crypto.randomUUID();

  const matterId = parsed.data.matterId ?? parsed.data.matter_id;
  if (!matterId) {
    return new Response(JSON.stringify({
      error: "A matterId is required by the FastAPI RAG endpoint",
    }), {
      status: 400,
      headers: { "Content-Type": "application/json" },
    });
  }

  const latestUserMessage = [...parsed.data.messages].reverse()
    .find((message) => message.role === "user");
  if (!latestUserMessage) {
    return new Response(JSON.stringify({ error: "A user message is required" }), {
      status: 400,
      headers: { "Content-Type": "application/json" },
    });
  }

  const upstream = await fetch(`${BACKEND_ORIGIN}/v1/matters/${matterId}/rag/query`, {
    method: 'POST',
    headers: {
      'content-type': 'application/json',
      'x-trace-id': traceId,
      ...(req.headers.get('authorization') ? { authorization: req.headers.get('authorization')! } : {}),
      ...relayClientIpHeaders(req),
    },
    body: JSON.stringify({
      query: latestUserMessage.content,
      top_k: 8,
      verified_only: false,
      include_context: false,
    }),
  }).catch((err) => {
    return new Response(JSON.stringify({ error: 'Chat upstream unreachable', details: String(err) }), {
      status: 502,
      headers: { 'Content-Type': 'application/json' },
    });
  });

  if (!(upstream instanceof Response)) return upstream;
  if (!upstream.ok || !upstream.body) {
    const text = await upstream.text().catch(() => '');
    return new Response(text || JSON.stringify({ error: 'Chat upstream failed' }), {
      status: upstream.status,
      headers: { 'Content-Type': upstream.headers.get('content-type') ?? 'application/json' },
    });
  }

  return new Response(upstream.body, {
    status: 200,
    headers: {
      'Content-Type': upstream.headers.get('content-type') ?? 'application/json',
      'Cache-Control': 'no-store',
      'X-Trace-Id': traceId,
    },
  });
}

export const runtime = 'nodejs';
export const dynamic = 'force-dynamic';