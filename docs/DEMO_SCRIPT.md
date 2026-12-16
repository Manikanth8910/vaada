# Vaada — 3-Minute Demo & Video Script

**Target Duration:** ~3 minutes  
**Core Story:** *"Here is a real business pain — a boutique repeating the same late promises. Watch Vaada turn past failures into persistent memory, shop rules, and measurable improvement."*

---

## 0:00 – 0:25 | Hook (The Real Business Pain)
- **Visual:** Start on **Chat Intake** (`http://localhost:3000`).
- **Narration:** "Lakshmi runs a 3-tailor boutique in Guntur. Every week, customers message on WhatsApp: *'Meena wants a heavy-embroidery silk blouse by Friday.'* Lakshmi says yes to keep the customer happy — and delivers next Wednesday. For the third time. Existing tailoring apps record orders and measurements, but they forget *why* promises fail. Vaada is the promise-keeping intelligence layer powered by Hindsight."

## 0:25 – 0:55 | Before Memory (Stateless Chatbot)
- **Action:** Toggle **"Demo: Simulate Memory OFF"** ON, click the sample chip **"Meena heavy blouse (EN)"**.
- **Visual:** Show the amber Memory OFF simulation card blindly accepting Friday.
- **Narration:** "Without memory, an AI assistant acts like a stateless chatbot: *'Sure! Noted Meena Devi's blouse for Friday.'* It doesn't know Kaveri Embroidery Works takes 4 extra days, and it forgets Meena returned her last blouse because Ravi cut the sleeves too tight."

## 0:55 – 1:45 | With Hindsight Memory (Flow A: Calibrated Promise + Citations)
- **Action:** Uncheck **"Demo: Simulate Memory OFF"**, click **"Meena heavy blouse (EN)"** (or test voice input in Hindi/Telugu and click Confirm).
- **Visual:** Show the red **HIGH RISK** card, deterministic evidence chips (`comparable orders`, median/P80 turnaround), active shop rule, and the **"Vaada Remembers"** citations panel.
- **Narration:** "Now watch Vaada with Hindsight memory ON. Groq extracts the order in English, Hinglish, or Tenglish and invokes read-only calibration and Hindsight `recall` tools. Vaada flags **HIGH RISK** — citing exact comparable orders, suggesting the safe working-day date, flagging the ambiguous `'Friday'`, and surfacing Meena's recalled sleeve preference: *'full sleeves with 1 inch extra ease.'* Click **Accept Safe Date** to confirm and generate a read-only Customer Promise link."

## 1:45 – 2:15 | Learning from Outcomes & Reflect → Rules
- **Action:** Open **Orders Board** (`/dashboard`) briefly to show **Record Outcome** (where late/returned causes are retained via Hindsight `retain`), then open **Shop Rules** (`/rules`) and click **"Learn from this week"** (`POST /reflect`).
- **Visual:** Show Proposed Rules synthesized from Hindsight memories -> click **Approve Rule**.
- **Narration:** "When outcomes come back, Hindsight `retain` stores what happened and why. Clicking **Learn from this week** calls Hindsight `reflect` to surface candidate shop rules — like adding +3 days for heavy embroidery — which only activate once the shop owner approves them."

## 2:15 – 2:45 | Watch It Learn: Time Machine (Interaction 1 → 5 → 20)
- **Action:** Open **Time Machine** (`/time-machine`), show the **Interaction 1 → 5 → 20+** milestone cards and scrub the **Week 1 → Week 4 slider** + rolling miss-rate chart.
- **Narration:** "To prove learning objectively, our **Memory Time Machine** replays the same 40-order synthetic month twice from a hidden ground-truth delay model and fixed seed. At Interaction 1, Memory ON starts cold like everyone else. By Interaction 5 and 20+, retained delays and fit preferences drop the promise miss rate from **82.5% (Memory OFF)** to **17.5% (Memory ON)**." *(Explicitly state on camera that Time Machine uses a synthetic simulation.)*

## 2:45 – 3:05 | Trust, Privacy & Bank Isolation
- **Action:** Open **Memory Inspector** (`/memories`) -> edit/delete a memory; open **How Hindsight Works** (`/hindsight`) or switch shop from `Lakshmi Boutique` to `Ananya Tailors`.
- **Narration:** "Every shop gets its own isolated Hindsight memory bank (`shop_lakshmi_boutique` vs `shop_ananya_tailors`), and owners can inspect, edit, or delete any memory anytime. Existing apps record orders; Vaada learns from outcomes."
