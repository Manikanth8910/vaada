# Hackathon Content Deliverables (Editable Drafts)

Per the Hackathon Content Guide, each team member submits an **Article**, a **Social Media post**, and a **Video**. Use and personalize the drafts below with your own name, screenshots, and video link.

---

## 1. Article Draft (LinkedIn / Medium / Dev.to)

**Title:** Why Small Shops Forget Why Promises Fail — And How Agent Memory Fixes It

Every made-to-order business runs on promises: *"Your wedding blouse will be ready by Friday."*  
When that blouse arrives Wednesday next week, the shop loses trust, eats rework costs, and burns goodwill.

Existing software for Indian boutiques and tailors acts like a digital ledger — it records measurements, invoices, and due dates. Next week, when the same heavy embroidery order arrives for the same customer, the shop makes the exact same optimistic promise and hits the exact same sleeve-fit complaint.

For the **AI Agents That Learn Using Hindsight** hackathon, we built **Vaada** (*The business that never forgets*).

### Why Stateless Chatbots Fail Here
If you wrap an LLM around a chat box without persistent memory, it is polite and wrong:
- Interaction 1: *"Sure, Friday works!"*
- Interaction 20: Still *"Sure, Friday works!"*

### Separating Facts, Math, and Experience Memory
Instead of letting an LLM hallucinate dates or stuff everything into one prompt, Vaada splits responsibility across four clean layers:
1. **PostgreSQL** stores exact operational facts (dates, statuses, customers, orders).
2. **Deterministic Calibration** computes median, P80 turnaround, and confidence labels (`n < 3` suppresses percentages instead of fabricating statistics).
3. **Hindsight (`retain`, `recall`, `reflect`)** acts as the shop's isolated experience memory bank (`shop_lakshmi_boutique`), storing *why* orders ran late, customer fit preferences, and owner-approved shop rules.
4. **Groq (`openai/gpt-oss-120b`, `qwen/qwen3-32b`, `whisper-large-v3-turbo`)** handles fast English/Hinglish/Tenglish extraction, Hindi/Telugu voice transcription with owner confirmation, and tool calling with graceful recovery for malformed tool calls.

### Proving Learning with the Memory Time Machine
In our synthetic **Memory Time Machine** benchmark (fixed seed `42`, 40 chronological orders, hidden ground-truth delay model), replaying the exact same month without vs. with memory cut promise misses from **82.5% to 17.5%** as the agent accumulated vendor delay and fitting memories from Interaction 1 through Interaction 20+.

*Check out the repo and 3-minute walkthrough:* `[INSERT GITHUB REPO URL]` & `[INSERT DEMO VIDEO URL]`

---

## 2. Social Media Post Drafts (LinkedIn & X)

### LinkedIn Post
Most small business AI tools just summarize today's chat. They don't learn from last month's mistakes.

For the **AI Agents That Learn Using Hindsight** hackathon, we built **Vaada** — promise-keeping intelligence for small Indian boutiques and tailors.

What changed when we gave the agent persistent memory with Hindsight (`retain` / `recall` / `reflect`) + Groq:
- **Before (Memory OFF):** Blindly says *"Sure, Friday!"* on a heavy-embroidery silk blouse (82.5% miss rate in our 40-order synthetic Time Machine replay).
- **After (Memory ON):** Flags high risk with deterministic P80 stats, cites Meena's past tight-sleeve return (`"prefers +1 inch ease"`), surfaces owner-approved rules from `reflect`, and drops the simulated miss rate to **17.5%**.
- Includes Hindi/Telugu voice intake (with confirmation), Morning Briefing, Customer Promise links, and a Memory Inspector where owners can edit or delete any memory.

Repo: `[INSERT LINK]`  
Demo clip: `[ATTACH 30s TIME MACHINE SLIDER CLIP]`

#AIAgents #Hindsight #Groq #BuildInPublic #SmallBusinessAI

### X / Twitter Short Thread
1/3 Most chatbots forget everything the moment an order closes. For the Hindsight AI Agents hackathon, we built **Vaada** — an assistant for small Indian boutiques that learns *why* promises fail. 🧵

2/3 Instead of letting an LLM guess dates:
- Postgres = exact facts
- Stats engine = median & P80 turnaround
- Hindsight = `retain` delays/preferences, `recall` citations before quoting, `reflect` to propose shop rules
- Groq (`gpt-oss-120b` + `whisper-large-v3-turbo`) = EN/Hinglish/Tenglish chat & voice

3/3 In our synthetic **Memory Time Machine** (40 identical orders, fixed seed), Memory ON cut promise misses from **82.5% → 17.5%** between Interaction 1 and Interaction 20+. Watch the learning curve 👇 `[ATTACH VIDEO CLIP]`

---

## 3. Video Storyboard (Individual Teammate Video)
- Use `docs/DEMO_SCRIPT.md` for the 3-minute full product walkthrough, OR record a focused 60–90 second clip covering:
  1. The real boutique problem (0:00–0:20)
  2. Memory OFF vs Memory ON in Chat Intake (0:20–0:45)
  3. Time Machine Week 1–4 slider + Interaction 1→5→20 cards (0:45–1:15)
  4. Memory Inspector delete for owner trust (1:15–1:30)
