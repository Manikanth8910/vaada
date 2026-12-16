# Vaada — 4-Pillar Business Memory Intelligence (Vaada + ReturnSense + BazaarBrain + ShopShield)

> *The business that never forgets. The business that learns.*

Vaada unifies four Hindsight-powered memory engines for small Indian businesses (demonstrated on made-to-order boutiques & retail fabric shops):
1. **Vaada (Promise Intelligence)**: Captures WhatsApp/voice commitments in English, Hinglish, and Tenglish, calibrates safe delivery dates from real history, and turns recurring delays into owner-approved rules.
2. **ReturnSense (Return & Supplier Intelligence)**: Tracks product return causes (`sizing_fit`, `supplier_defect`, `misleading_expectation`, `care_installation`), builds a supplier quality scorecard, and surfaces preventive checks before new orders start.
3. **BazaarBrain (Local Market & Event Intelligence)**: Learns how local temple festivals, wedding muhurthams, heavy monsoon rain, school holidays, and road closures shift demand and delivery turnaround.
4. **ShopShield (Hidden Loss & Discrepancy Intelligence)**: Audits daily cash/UPI settlements, duplicate vendor payments, short deliveries, unrecorded refunds, and pricing mistakes, retaining owner resolutions in Hindsight.

---

## Architecture & Division of Responsibility

- **PostgreSQL (`vaada-postgres`, port `5433`)**: Source of truth for shops, customers, staff, orders, events, rules, suggestions, and simulation runs.
- **Deterministic Stats Engine (`backend/app/stats/calibration.py`)**: Computes comparable-order median, P80 turnaround, late rates, confidence labels (`Low, not enough history` when `n < 3`, hiding numeric percentages), and working-day safe dates without LLM hallucination.
- **Hindsight (`vaada-hindsight`, API `8888`, UI `9999`)**: Self-hosted open-source experience memory isolated **one memory bank per shop** (`shop_lakshmi_boutique`, `shop_ananya_tailors`):
  - **Retain**: Stores promises made, delivery outcomes with causes, customer fit preferences, returns, tailor notes, and owner rule approvals with structured metadata (`customer_id`, `order_id`, `item_type`, `embellishment`).
  - **Recall**: Retrieves customer history, similar-order bottlenecks, and active rules before quoting a new promise or rendering Customer Cards and Morning Briefings.
  - **Reflect**: Synthesizes recurring delays and complaints into **Proposed Rules** (`POST /reflect`) that only become active once the shop owner edits/approves them.
- **Groq LLM & Whisper (`backend/app/agents/`)**: Structured extraction (`openai/gpt-oss-120b` / `qwen/qwen3-32b` with Pydantic validation, repair retry, and deterministic fallback), read-only tool calling (`backend/app/agents/promise_agent.py`) with malformed/failed tool-call recovery, grounded risk explanation, and Hindi/Telugu/English audio transcription (`whisper-large-v3-turbo`) with mandatory owner confirmation.
- **Next.js UI (`frontend/`, port `3000`)**: Chat Intake (with Voice + Demo Memory OFF toggle), Orders Board & Outcome Capture, Morning Briefing, Customer Memory Cards, Shop Rules, Memory Time Machine (with Interaction 1 → 5 → 20+ progression), Memory Inspector (edit/delete), How Hindsight Works (`/hindsight`), and public read-only Customer Promise Page (`/promise/[token]`).

## Hackathon Integrations & Documentation

- **Hindsight Cloud or Self-Hosted**: Works with local Docker (`docker compose up -d hindsight`) or Hindsight Cloud (`https://ui.hindsight.vectorize.io`, promo code `MEMHACK1218` in billing).
- **Band AI Desktop (Required by Hackathon)**: Download and use Band AI Desktop from [https://www.band.ai](https://www.band.ai).
- **OpenClaw Hindsight Plugin (Optional)**: [https://hindsight.vectorize.io/sdks/integrations/openclaw](https://hindsight.vectorize.io/sdks/integrations/openclaw).
- **Hackathon Docs & Deliverables**:
  - [docs/HINDSIGHT_MEMORY_EXPLANATION.md](docs/HINDSIGHT_MEMORY_EXPLANATION.md)
  - [docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md)
  - [docs/CONTENT_DELIVERABLES.md](docs/CONTENT_DELIVERABLES.md)
  - [docs/SUBMISSION_CHECKLIST.md](docs/SUBMISSION_CHECKLIST.md)

---

## Quick Start

### 1. Configure environment

```bash
cp .env.example .env
# Add your GROQ_API_KEY in .env (for Groq LLM extraction, Whisper voice, and Hindsight retain/reflect)
```

### 2. Start PostgreSQL and self-hosted Hindsight

```bash
docker compose up -d postgres hindsight
```

### 3. Start the FastAPI backend (port `8010`)

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8010
```

### 4. Start the Next.js frontend (port `3000`)

```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

---

## Running Tests

```bash
cd backend
.venv/bin/pytest -v
```

Tests verify:
- Calibration math, comparable-order widening, working-day snapping, and `n < 3` percentage suppression
- English/Hinglish/Tenglish date resolution and weekday ambiguity detection
- Extraction schema contracts on 20 sample messages + prompt-injection resistance
- Memory Time Machine determinism (`seed=42`) and `Memory ON` beating `Memory OFF`
- End-to-end API flows (chat, idempotent order creation, public promise card, outcome capture, customer card, reflect/approve rules, memory inspector edit/delete, briefing, voice endpoint)

---

## Synthetic Data & Simulation Disclaimer

All shops (`Lakshmi Boutique, Guntur` and `Ananya Tailors, Vijayawada`), customers, phone IDs (`+91-90000-...`), orders, and transcripts are **100% fictional synthetic data**. No real personal data is stored or sent to any LLM.

The **Memory Time Machine** runs a synthetic benchmark powered by a hidden ground-truth delay model with a fixed random seed; the agent never inspects the ground-truth model, and improvements in `Memory ON` come solely from retaining and recalling resolved outcomes. Cost savings shown in the Time Machine are clearly labeled as assumption-based estimates.
