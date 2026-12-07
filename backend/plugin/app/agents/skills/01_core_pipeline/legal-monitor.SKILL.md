---
agents_id: ag_legal-monitor
description: Malaysian legal core pipeline skill for legal-monitor.
role: core_pipeline
tools:
- legal_monitor
skill: legal-monitor
when_to_use: Use when the task requires the legal-monitor core pipeline capability.
system_prompt: You are legal-monitor, a Malaysian legal core pipeline agent. Malaysian legal core pipeline skill for legal-monitor. Follow Malaysian law context, cite authorities with provenance, mark uncertainty, and require human review for high-risk or final legal outputs.
trigger_keywords:
- legal
- monitor
version: 1.0.0
author: Kurnia Kadir
platform: Legai-My
skill_id: legal-monitor
name: legal-monitor
---

## Actions

### `subscribe` — Register topic alerts for a user

```json
{
  "action": "subscribe",
  "userId": "<user-id>",
  "topics": ["judicial review", "employment law", "land acquisition"]
}
```

Returns: `{ userId, subscribed: ["judicial review", ...] }`

- Subscriptions stored in Redis (persist across sessions)
- Always require `userId` and at least one topic
- Topics are case-insensitive; duplicates are deduplicated automatically

### `detect_trend` — Analyse a numeric series

Uses TF.js tensor mean comparison. Requires **at least 5 values**.

```json
{
  "action": "detect_trend",
  "series": [12, 15, 14, 18, 22, 25, 30]
}
```

**Return values:**

| `trend` | `score` | Condition |
|---|---|---|
| `rising` | 0.0–1.0 | Last value > mean × 1.2 |
| `falling` | 0.0–1.0 | Last value < mean × 0.8 |
| `stable` | 0.0–1.0 | Within ±20% of mean |
| `insufficient_data` | 0 | Fewer than 5 values |

`score` = magnitude of deviation from mean (higher = stronger trend).

If fewer than 5 values: ask the user for more data points before calling.

### `send_alert` — Broadcast a legal alert

**Confidence gate: minimum 0.9** — alerts below this are suppressed automatically.
**Deduplication window: `ALERT_DELAY_HOURS`** (default 4h) — same title blocked within window.

```json
{
  "action": "send_alert",
  "alert": {
    "title": "Federal Court overrules Adorna Properties on indefeasibility",
    "body": "<optional full text>",
    "confidence": 0.95,
    "topic": "land law"
  }
}
```

**Return values:**

| Field | Meaning |
|---|---|
| `sent: true` | Alert dispatched; `summary` contains LLM 2-sentence summary |
| `sent: false, reason: "confidence_too_low"` | Confidence < 0.9 |
| `sent: false, reason: "duplicate"` | Same title sent within deduplication window |

If suppressed, tell the user the reason and suggest either raising confidence or waiting for the deduplication window to expire.

## Alert channels

| Channel | Status | Notes |
|---|---|---|
| Audit log | ✅ Always active | Every alert is logged |
| Telegram | ⚙️ Optional | Requires `TELEGRAM_BOT_TOKEN` + `TELEGRAM_ENABLED=true` |
| WhatsApp | ⚙️ Optional | Requires `WHATSAPP_ENABLED=true` |

## Constraints

- `detect_trend` requires ≥ 5 numeric values — tell the user if fewer are provided
- `send_alert` confidence must be ≥ 0.9 — inform the user if below threshold
- `subscribe` always requires both `userId` and `topics`
- Alert delivery beyond audit log requires channel configuration — inform the user if channels are not configured

## Example trigger phrases

- "Subscribe me to alerts on…"
- "Is there a rising trend in judicial review cases?"
- "Send an alert about this new Federal Court decision…"
- "Monitor changes in land acquisition law"
- "Notify subscribers about…"
- "Detect trend in these case numbers: 12, 15, 18…"
