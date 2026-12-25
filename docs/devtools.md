---
title: Devtools
id: devtools
order: 4
---

# Devtools (Optional / Current Guidance)

This project does not currently include a dedicated in-repo TanStack AI devtools setup by default. The notes below are optional guidance if/when a streaming chat route or TanStack AI client integration is added.

## Current State

```mermaid
flowchart LR
    UI["Next.js UI"] --> Proxy["/api/v1 proxy"]
    Proxy --> API["FastAPI /v1"]
    API --> Health["/health, /health/providers, /metrics"]
    Note["No /api/chat SSE route<br/>No TanStack AI devtools mounted"] -.-> UI
```

- No `app/api/chat/route.ts` streaming route is present.
- Frontend currently uses the `/api/v1` proxy + `clients.ts` for matter/document/RAG/agent operations.
- FastAPI plugin exposes health endpoints (`/health`, `/health/providers`) but no `/api/events/stream` SSE debug endpoint.

## If You Add TanStack AI Streaming Later

### 1. Install packages

```bash
npm install -D @tanstack/react-ai-devtools @tanstack/react-devtools
```

### 2. Mount devtools in the Next.js app (development only)

```tsx
import { TanStackDevtools } from "@tanstack/react-devtools";
import { aiDevtoolsPlugin } from "@tanstack/react-ai-devtools";

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        {children}
        {process.env.NODE_ENV === "development" && (
          <TanStackDevtools
            plugins={[aiDevtoolsPlugin()]}
            eventBusConfig={{ connectToServerBus: true, debug: false }}
          />
        )}
      </body>
    </html>
  );
}
```

### 3. Validate end-to-end

- Confirm your streaming endpoint exists and emits chunks/events.
- Confirm the client hook points to that endpoint.
- Confirm tool calls are registered in the server-side tool registry.

## What to Inspect (When Enabled)

- Prompt/messages sent to the model
- Tool call inputs/outputs
- Streaming chunk timing/order
- Error events and retries

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| No events in panel | No streaming route hooked up | Add/fix streaming endpoint and client connection |
| Panel not visible | Dev-only guard | Run in development mode |
| Tool calls missing | Tool not registered in runtime | Verify tool registration and route wiring |
| Backend errors unclear | Missing server logs/trace IDs | Inspect FastAPI logs and request/trace IDs |
