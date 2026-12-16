# How Vaada Uses Hindsight Memory

> **Core idea:** Existing shop tools record *what happened*. Vaada uses **Hindsight** to learn *why promises fail* and stop small businesses from repeating the same late deliveries and fitting errors.

## 1. Architecture Separation

Vaada enforces a strict four-layer boundary in `backend/app/`:

1. **PostgreSQL (`models/entities.py`)** — Source of truth for exact facts: order IDs, customer records, promised/actual dates, prices, statuses, and idempotency keys.
2. **Deterministic Calibration Engine (`stats/calibration.py`)** — Pure math computing comparable-order sample size (`n`), median and P80 turnaround, late rates (suppressed when `n < 3`), working-day safe dates, and confidence labels (`Low, not enough history`, `Medium`, `High`).
3. **Hindsight Memory Gateway (`memory/hindsight_client.py`)** — Single-module wrapper isolating all Hindsight operations (`acreate_bank`, `aretain`, `arecall`, `areflect`, `memory.update_memory`, `documents.delete_document`) with timeouts and graceful offline fallback.
4. **Groq Tool-Calling Agent (`agents/promise_agent.py`, `agents/extraction.py`)** — Extracts structured promises from English/Hinglish/Tenglish messages (`openai/gpt-oss-120b` / `qwen/qwen3-32b`) and invokes read-only calibration + Hindsight recall tools with full recovery for malformed tool arguments, unknown tools, and Groq `tool_use_failed` errors.

---

## 2. One Hindsight Bank Per Shop

Each shop receives an isolated Hindsight bank (`Shop.hindsight_bank_id`):
- `shop_lakshmi_boutique` (**Lakshmi Boutique, Guntur**)
- `shop_ananya_tailors` (**Ananya Tailors, Vijayawada**)

Customer preferences, vendor delays, and shop rules retained for Lakshmi Boutique never leak into Ananya Tailors. You can switch shops in the UI sidebar or view `GET /banks/isolation` (`/hindsight`) to verify bank separation.

---

## 3. How the Three Hindsight Verbs Work in Vaada

| Verb | Client Method | Trigger in Vaada | What Happens |
|---|---|---|---|
| **Retain** | `client.aretain(...)` | Order confirmed (`POST /orders`), outcome captured (`PATCH /orders/{id}/outcome`), rule decided (`PATCH /rules/{id}`), sync (`POST /memories/sync`) | Writes natural-language experience memories with `document_id`, `metadata` (`customer_id`, `order_id`, `item_type`, `embellishment`, `fabric`, `tailor`), and `tags`. |
| **Recall** | `client.arecall(...)` | New WhatsApp intake (`POST /chat`), customer detail (`GET /customers/{id}`), morning briefing (`GET /briefing`) | Retrieves relevant customer fit history, vendor delays, and past outcomes with explicit `"why recalled"` citations shown in the UI. |
| **Reflect** | `client.areflect(..., response_schema=...)` | Owner clicks **"Learn from this week"** (`POST /reflect`) | Synthesizes delayed orders and complaints into structured **Proposed Rules** (`Rule(status="proposed")`) for owner approval. |

---

## 4. Privacy, Trust & Memory Curation

In `/memories` (**Memory Inspector**):
- `PATCH /memories/{id}` calls `client.memory.update_memory(...)` to edit a memory unit in place.
- `DELETE /memories/{id}` calls `client.documents.delete_document(...)` (or invalidates via `update_memory(state="invalidated")`) and scrubs `Rule.source_memory_refs` in PostgreSQL.

---

## 5. Hindsight Cloud, Self-Hosted Docker & OpenClaw

- **Self-hosted Docker (default in `docker-compose.yml`)**: `ghcr.io/vectorize-io/hindsight:latest` on ports `8888` (API) and `9999` (Hindsight UI) backed by Groq (`HINDSIGHT_API_LLM_PROVIDER=groq`).
- **Hindsight Cloud**: Set `HINDSIGHT_BASE_URL=https://api.hindsight.vectorize.io` (or your Cloud endpoint from `https://ui.hindsight.vectorize.io`) and `HINDSIGHT_API_KEY` in `.env` (hackathon credits promo: `MEMHACK1218` in billing after registering).
- **OpenClaw Integration**: Teams building OpenClaw agents can connect via Vectorize's official plugin at `https://hindsight.vectorize.io/sdks/integrations/openclaw`.
