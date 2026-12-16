# Vaada Hackathon Submission Checklist

## Built & Verified in Repository
- [x] **4-Pillar Unification (Vaada + ReturnSense + BazaarBrain + ShopShield)**: Promise calibration (`/`, `/dashboard`), Return & Supplier intelligence (`/returns`), Neighbourhood market/event learning (`/bazaar`), and Hidden Loss anomaly detection (`/shield`), all sharing cross-pillar signals in `/chat` & `/briefing` and persisting lessons into Hindsight.
- [x] **Hindsight Memory Core (`retain`, `recall`, `reflect`, bank per shop, edit/delete)**: Implemented in `backend/app/memory/hindsight_client.py` with `hindsight-client` and self-hosted Docker (`ghcr.io/vectorize-io/hindsight:latest`) plus Hindsight Cloud support via `.env`.
- [x] **Groq LLM & Function Calling Error Recovery**: Configured for `openai/gpt-oss-120b`, `qwen/qwen3-32b`, and `whisper-large-v3-turbo` in `backend/app/agents/promise_agent.py`, `extraction.py`, and `voice.py` with unit-tested tool-call error recovery (`backend/tests/test_tool_calling.py`).
- [x] **Learning Curve Proof**: Interaction `1 -> 5 -> 20+` milestones and 4-week rolling miss-rate Time Machine in `backend/app/sim/simulator.py` and `frontend/app/time-machine/page.tsx`.
- [x] **All MVP + Should-Have UI Screens**: Chat Intake (with Hindi/Telugu voice + Memory OFF toggle), Orders Board + Outcome Capture, Morning Briefing, Customer Cards, Shop Rules (`Reflect`), Time Machine, Memory Inspector, How Hindsight Works (`/hindsight`), and public Customer Promise Page (`/promise/[token]`).
- [x] **Written Explanation & Synthetic Data Disclaimer**: `README.md` and `docs/HINDSIGHT_MEMORY_EXPLANATION.md`.
- [x] **No Secrets Committed**: `.gitignore` excludes `.env`, `.env.example` contains placeholders only.

## Manual Pre-Submission Actions Required by Team
- [ ] **Download & use Band AI Desktop**: Download from https://www.band.ai (required by hackathon rules — not currently installed in `/Applications`).
- [ ] **Configure API Keys in `.env`**: Copy `.env.example` to `.env` and add `GROQ_API_KEY` (and optionally Hindsight Cloud credentials using promo code `MEMHACK1218` at https://ui.hindsight.vectorize.io, or run `docker compose up -d hindsight` locally).
- [ ] **Sync Seeded Memories to Live Hindsight**: Once Hindsight is running at `http://localhost:8888/health` (or Cloud), open `/memories` and click **Sync to Hindsight**.
- [ ] **Deploy Live Demo & Record Video**: Deploy frontend (e.g., Vercel) + backend, rehearse `docs/DEMO_SCRIPT.md` 3 times, and record the 3-minute demo video.
- [ ] **Publish Content Deliverables**: Each team member customizes and publishes their Article, Social Media post, and Video from `docs/CONTENT_DELIVERABLES.md` per the official Hackathon Content Guide.
