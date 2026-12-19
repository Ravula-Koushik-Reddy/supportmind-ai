# SupportMind AI — Master Plan (Phase 0, Updated)

> **Verified Against Official Documents**  
> This plan has been updated after reading both official documents placed in the project folder in full:
> 1. `HackwithHyderabad 4.0 Problem Statament.docx`
> 2. `Hackathon Content Guide.docx`
>
> **Important Public-Content Rule (applies to all future phases):**  
> Never put the word `"hackathon"` anywhere in `README.md`, UI text, code comments, article title/body, social post, or hashtags. Both the Content Guide (disqualification rule!) and our project branding require the repo and app to read like a standalone engineering product. We will keep internal planning notes strictly in `docs/PLAN.md` and run a text check across the codebase before Phase 8.

---

## 1. Feasibility Assessment & Competitive Edge

**Verdict: Highly feasible and closely aligned with the judging rubric.**  
With your Python and Java background, a small FastAPI backend, a clean React + Tailwind dashboard, Hindsight Cloud (free credits), and Groq's fast free-tier LLM API, we can ship a genuinely impressive SaaS-style product in small, tested phases.

### Strengths
- **Direct fit with the problem statement:** Among the listed real-business workflows, *Customer Support Agent* is explicitly recommended (*"Nothing angers a customer more than repeating their story"*).
- **Rubric alignment:**
  - *Innovation (30%):* Live **Memory OFF vs. Memory ON** comparison, visible **learning curve (Interaction 1 → 5 → 20+)**, and a live **Memory Activity Panel** showing `retain`/`recall` happening in real time.
  - *Use of Hindsight Memory (25%):* Hindsight is the core engine — isolated per-customer banks, `retain`, `recall`, `reflect`, `list_memories`, and `delete_bank`, plus an optional two-layer anonymized playbook proposal (Section 5F).
  - *Technical Implementation (20%):* Real persistent cross-session memory, PII scrubbing before storage, graceful Groq tool-call error handling (retry + JSON recovery + model fallback), and automated tests.
  - *UX (15%):* Intercom/Linear-style support dashboard with readable Hindsight activity logs built for easy screenshots and 1080p screen recording.
  - *Real-world Impact (10%):* Solves a real \$50+/month business pain point (repeat explanations, wasted troubleshooting cycles, failed fixes repeated).

### Weaknesses & Risks
- **Low Hindsight Cloud credits:** The promo code `MEMHACK1218` listed in the problem statement is **expired**, so we are working strictly on **free credits**. *Mitigation:* concise retention payloads, idempotent seeding, `budget="low"` during tests, on-demand `reflect` only, and mocked unit tests for routine checks (detailed in Section 5E).
- **Background extraction timing:** Hindsight extracts facts/observations asynchronously or via LLM calls, so a `recall` 1 second after `retain` may not yet reflect newly extracted observations. *Mitigation:* handle timing cleanly and show real status in the Memory Activity Panel.
- **Groq tool-calling quirks:** `openai/gpt-oss-120b` consumes reasoning tokens before issuing a tool call (needs higher `max_completion_tokens`, e.g. `2000+`), and `qwen/qwen3-32b` can occasionally emit JSON as plain text instead of a structured `tool_call`. *Mitigation:* dedicated retry + JSON fallback + model fallback wrapper.
- **Band AI Desktop requirement:** The problem statement says *"Participants must also download and use Band AI desktop: https://www.band.ai"*, and **how it must be used is not specified** in either document. We plan it strictly as a **development / coding-agent coordination tool** (not part of the runtime app).

---

## 2. MVP Scope vs. Postponed Features

### MVP Scope (Must Build)
- Customer switcher & profile header (proves strict per-customer bank isolation).
- Ticket / conversation list + persistent chat view backed by SQLite.
- Real **Hindsight Cloud** integration:
  - Isolated memory bank per customer (`bank_id = f"cust_{customer_id}"`).
  - `retain` (with PII redaction first, idempotent/deduped to save credits).
  - `recall` (graceful error banner if unreachable — **never fake memory**).
  - `reflect` (button-triggered only, never auto-run on load, to save credits).
  - `list_memories` (Memory Inspection Panel & chronological timeline).
  - `delete_bank` (privacy / "Forget Customer Memories" button).
- **Live Memory Activity Panel (for demo & screenshots):** readable real-time log of every `retain` and `recall` call — bank ID, operation, latency (ms), query/summary preview, item count, and status (`ok` / `error`).
- **Groq LLM** (`openai/gpt-oss-120b` primary, `qwen/qwen3-32b` fallback) with **graceful tool-call error handling**.
- **Memory Mode Toggle:** `ON (Memory Enabled)` vs. `OFF (Stateless Baseline)`.
- **20+ Interaction Learning Curve Dataset:** realistic customers, real-looking error logs, invoice/order numbers, showing **Interaction 1 (generic) → Interaction 5 (personalized) → Interaction 20+ (deeply familiar)**.
- Cross-session proof (restart backend or open a new ticket → memory still works).

### Postponed Features (Only After MVP Works)
- **Two-layer memory** (private customer bank + shared anonymized playbook bank) — proposed in Section 5F for your approval; **not implemented yet**.
- Multi-user login / RBAC authentication.
- Real payment gateway / email / Slack webhooks (simulated read-only diagnostic tools only, clearly labeled).
- Voice support or heavy analytics charts.

---

## 3. Tech Stack & Simple Justifications

| Layer | Choice | Why (in plain English) |
|---|---|---|
| **Backend** | **FastAPI (Python)** | Matches your Python background, auto-generates `/docs`, supports async Hindsight calls natively. |
| **Frontend** | **React + Vite + Tailwind CSS** | Crisp SaaS support console with fast iteration and screenshot-ready panels. |
| **LLM** | **Groq API** (`openai/gpt-oss-120b` primary, `qwen/qwen3-32b` fallback) | Recommended by the problem statement; very fast; OpenAI-compatible SDK. |
| **Memory** | **Hindsight Cloud** (`hindsight-client` Python SDK) | Required memory engine; zero Docker setup; persists across restarts. |
| **App Database** | **SQLite** | Zero setup (single local file), stores exact relational app records cleanly. |
| **Dev Coordination Tool** | **Band AI Desktop** (https://www.band.ai) | Development-only coding-agent coordination tool (NOT embedded in the runtime app). Exact required usage: **not specified** in the official documents. |
| **Optional Coding Agents** | Code.in / Jules / OpenCode *(optional)* | Listed as optional free alternatives in the problem statement; note **Content Guide requires tagging `Code.in` on LinkedIn and Articles**. |

### What Lives in Hindsight vs. SQLite? (And Why!)

Think of **SQLite** as the **filing cabinet** and **Hindsight** as the **agent's memory**.

| **SQLite** (exact structured records) | **Hindsight** (long-term AI memory) |
|---|---|
| Customer accounts (`id`, `name`, `email`, `plan`, `created_at`) | Distilled complaints & recurring patterns |
| Tickets (`id`, `customer_id`, `subject`, `status`, `interaction_number`) | Technical environment & error codes (`Safari 18.2`, `ERR_3DS_TIMEOUT`) |
| Exact chat transcripts (`messages` table) | Attempted troubleshooting steps |
| Saved `memory_activity_logs` (for UI replay & screenshots without extra API calls) | What **worked** vs. what **failed** |
| Tool-call retry/error audit logs | Communication & workflow preferences |
| `retained_flag` (prevents paying credits twice for the same turn) | Consolidated `observations` & evolving truths |

---

## 4. Architecture

```mermaid
flowchart LR
    UI["React + Tailwind Dashboard<br/>(Chat + Memory Activity Panel)"] -->|HTTP / JSON| API["FastAPI Backend"]
    API --> DB["SQLite<br/>(customers, tickets, messages, activity_logs)"]
    API --> PII["PII Redactor<br/>(cards, passwords, OTPs, keys)"]
    PII --> HS["Hindsight Cloud<br/>(1 isolated bank per customer)"]
    API --> LLM["Groq LLM<br/>(gpt-oss-120b + qwen3-32b fallback)"]
    LLM -->|Optional Tool Calls| TOOLS["Read-Only Support Tools<br/>(simulated order/gateway lookup)"]
    TOOLS --> API
```

### Runtime Separation of Concerns
- **Development-time only:** Band AI Desktop (coding-agent coordination). Never called by FastAPI or React.
- **Runtime error handling:**
  - *Hindsight unreachable / 401 / timeout / quota exhausted:* Log to `memory_activity_logs` with `status="error"`, return clear HTTP `503` (or explicit UI error banner). **Never fake memory.**
  - *Groq tool-call error (`tool_use_failed`, malformed JSON, empty reasoning-budget reply):* (1) Set `max_completion_tokens >= 2000` for `gpt-oss-120b`; (2) Retry once with corrective prompt; (3) If plain-text JSON was emitted (known `qwen3-32b` quirk), parse & validate against schema; (4) Fall back to `qwen/qwen3-32b` or text-only reply with visible warning badge.
  - *Invalid requests:* Clean `400`/`404` JSON responses.

---

## 5. Memory Design (Core Product)

### Full Memory Lifecycle

```mermaid
flowchart TD
    A["1. Customer message arrives"] --> B["2. Validate customer -> bank_id = cust_<id>"]
    B --> C{"Memory Mode ON?"}
    C -->|OFF - Baseline| F["Send only current message to Groq"]
    C -->|ON| D["3. RECALL from Hindsight (log query, ms, count)"]
    D --> E["4. Build prompt: recalled facts + failed-fix guardrails + recency rule"]
    E --> G["5. Call Groq LLM (with safe tool-call wrapper)"]
    G --> H["6. Save reply + recalled trace + activity log in SQLite"]
    H --> I["7. Run PII Redactor"]
    I --> J{"High-signal update?"}
    J -->|Yes| K["8. RETAIN concise note to Hindsight (log status & ms)"]
    J -->|Small talk / duplicate| L["Skip retain (saves cloud credits)"]
    K --> M["9. Return reply + recalled chips + live activity event"]
    L --> M
```

### A. Customer Identity & Strict Isolation
- Hard isolation via **one Hindsight bank per customer**: `bank_id = f"cust_{customer_id}"`.
- Derived strictly server-side from validated `customers.id`, never from user input.
- Official Hindsight multi-tenant guidance explicitly warns **never** to rely on tags inside a single shared bank as a tenant security boundary (because default `tags_match="any"` includes untagged memories). Separate banks guarantee zero cross-customer leaks.

### B. What to Remember vs. What NOT to Remember

| **Remember (concise, high signal)** | **Never Remember (redacted/dropped)** |
|---|---|
| Complaint & error code (`ERR_3DS_TIMEOUT`, `HTTP 502`, `INV-4821`) | Card numbers, CVVs, expiry dates |
| Environment (OS, browser, SDK/runtime, VPN status) | Passwords, OTPs, PINs, API keys, auth tokens |
| Attempted troubleshooting steps | Government IDs (Aadhaar, PAN, SSN, passport) |
| Outcome: **WORKED** vs. **FAILED** | Full street addresses or raw unnecessary PII |
| Preferences (concise bullets, email summary, IST hours, technical depth) | Small talk (`"thanks"`, `"hi"`, `"okay"`) |
| ISO 8601 timestamp + ticket number | Giant raw logs or HTML dumps (store summarized error line only) |

### C. Contradictions & Outdated Information
- Always attach an ISO 8601 timestamp when retaining facts (exact Python parameter name verified in Phase 2).
- Hindsight's background consolidation preserves temporal evolution in `observations`.
- System prompt rule for Groq: *"When two recalled facts conflict (e.g., old stack vs. new stack, old VPN vs. new office network), prefer the more recent timestamp and briefly acknowledge the change."*
- Memory Timeline UI renders events oldest → newest with timestamps so the learning curve and updates are visually obvious.

### D. Privacy & Deletion
- **"Inspect Memories"** tab shows every fact in the customer's bank.
- **"Delete All Memories"** button calls `DELETE /v1/default/banks/{bank_id}` (verified SDK call in Phase 2) and writes a deletion audit log in SQLite (without storing deleted content).

### E. Low-Credit Hindsight Cloud Budget Plan (Expired Promo Code)
Because we only have free credits, we keep usage intentionally tight:
1. **Concise retain payloads:** retain crisp 2–4 line structured summaries (~40–70 words), never giant multi-turn dumps.
2. **Skip low-value retains:** never call `retain` for greetings, `"thanks"`, or duplicate retries (`retained_flag = 1` check).
3. **20+ interactions without wasting 20+ retain calls:** keep all 22+ realistic conversation messages in SQLite for the full learning curve story, and **retain only milestone/issue-resolution notes** (~8–10 compact calls for the hero customer during a single idempotent seed run, plus 1–3 live calls during video recording!).
4. **Search budget control:** default to `budget="low"` during development/testing and `budget="mid"` (small `max_tokens`, e.g., `1024`–`1536`) during live demo recording.
5. **On-demand `reflect()` only:** never auto-trigger `reflect()` when opening a customer profile.
6. **Idempotent seed script:** `seed_demo.py` checks existing SQLite + Hindsight state first so re-running never re-uploads duplicates.
7. **Mocked unit tests for routine CI:** reserve live Hindsight Cloud integration tests for a single short smoke script run manually at Phase 2 and Phase 7.

### F. Proposal for Approval (NOT Implemented Yet): Two-Layer Memory
**Goal:** Combine private customer personalization with collective team troubleshooting wisdom — *without leaking any customer's private data*.

**Verified against official Hindsight docs (`hindsight.vectorize.io` / `hindsight.ai`):**
- Hindsight treats **banks** (`bank_id`) as hard isolation boundaries and warns against using tags inside one bank for tenant isolation.
- Hindsight also supports bank-level `retain_mission` directives to steer what gets extracted during `retain` (e.g., ignore personal details; keep only technical root causes and resolutions) — exact Python SDK method to be verified in Phase 2.
- Hindsight supports `tags_match` modes (`any`, `all`, `any_strict`, `all_strict`) for slicing *within* a single bank (e.g., filtering the playbook bank by `["category:billing"]` with `any_strict`).

**Proposed Design (2 Separate Banks):**
| Layer | Bank ID | What Goes In | Read Scope | Delete Scope |
|---|---|---|---|---|
| **Layer 1: Private Customer** | `cust_{customer_id}` | Customer complaints, environment, preferences, failed/worked fixes, ticket refs | Only that customer | Wiped on customer GDPR delete |
| **Layer 2: Shared Anonymized Playbook** | `shared_support_playbook` | **Anonymized only** (after PII + name/email/ticket-ID scrubber): error code, environment class, failed fix, verified fix, count/confidence | Available to all customers when enabled | Separate admin reset; never contains PII |

**Trade-off for your approval:**
- **Option A (Recommended for MVP first):** Ship **Layer 1 only** first (`cust_{customer_id}`), keep credit usage low, prove everything rock-solid. Add **Layer 2** behind `ENABLE_SHARED_PLAYBOOK=true` only if credits allow after Phase 6.
- **Option B:** Build both Layer 1 and Layer 2 together in Phase 5 (stronger innovation story — e.g., Customer B benefits from Customer A's anonymized fix — at ~2x retain/recall credit cost).

---

## 6. Database Schema (SQLite)

```sql
CREATE TABLE customers (
    id                TEXT PRIMARY KEY,          -- e.g. "cust_meera"
    name              TEXT NOT NULL,
    company           TEXT NOT NULL,
    email             TEXT NOT NULL UNIQUE,
    plan_tier         TEXT NOT NULL DEFAULT 'Pro',
    hindsight_bank_id TEXT NOT NULL UNIQUE,    -- e.g. "cust_meera"
    created_at        TEXT NOT NULL
);

CREATE TABLE tickets (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id         TEXT NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
    interaction_number  INTEGER NOT NULL,        -- 1..22 for visible learning curve
    subject             TEXT NOT NULL,
    category            TEXT NOT NULL DEFAULT 'general',
    status              TEXT NOT NULL DEFAULT 'open',  -- open, resolved, escalated
    created_at          TEXT NOT NULL,
    updated_at          TEXT NOT NULL
);

CREATE TABLE messages (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    ticket_id        INTEGER NOT NULL REFERENCES tickets(id) ON DELETE CASCADE,
    role             TEXT NOT NULL CHECK (role IN ('customer', 'agent', 'system')),
    content          TEXT NOT NULL,
    memory_mode      TEXT NOT NULL DEFAULT 'on', -- 'on' | 'off'
    model_used       TEXT,
    recalled_json    TEXT,                       -- exact Hindsight recall snippets used
    retained_flag    INTEGER NOT NULL DEFAULT 0, -- prevents duplicate paid retains
    redacted_flag    INTEGER NOT NULL DEFAULT 0,
    tool_calls_json  TEXT,                       -- tool calls, retries, fallbacks
    created_at       TEXT NOT NULL
);

CREATE TABLE memory_activity_logs (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id      TEXT NOT NULL,
    ticket_id        INTEGER,
    bank_id          TEXT NOT NULL,
    operation        TEXT NOT NULL CHECK (operation IN ('retain', 'recall', 'reflect', 'list', 'delete')),
    status           TEXT NOT NULL CHECK (status IN ('ok', 'error', 'skipped')),
    latency_ms       INTEGER,
    item_count       INTEGER,
    payload_preview  TEXT,                       -- redacted query or short summary
    error_message    TEXT,
    created_at       TEXT NOT NULL
);
```

---

## 7. API Endpoint Plan (FastAPI)

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/health` | Status of backend, SQLite, Groq config, Hindsight reachability (no secrets). |
| `GET` | `/api/customers` | List customers with interaction counts & latest milestone label. |
| `POST` | `/api/customers` | Create customer (auto-assigns `hindsight_bank_id`). |
| `GET` | `/api/customers/{customer_id}` | Customer profile + ticket history. |
| `POST` | `/api/customers/{customer_id}/tickets` | Start a new session/ticket (auto-increments `interaction_number`). |
| `GET` | `/api/tickets/{ticket_id}/messages` | Full chat history with recalled trace & redaction flags. |
| `POST` | `/api/tickets/{ticket_id}/chat` | Runs `recall → Groq (+safe tools) → optional retain`, returns reply + recalled items + live activity log entries. |
| `POST` | `/api/tickets/{ticket_id}/resolve` | Mark resolved / failed fix and retain compact milestone summary. |
| `GET` | `/api/customers/{customer_id}/memories` | Read stored memories (`list_memories`) for inspector & timeline. |
| `POST` | `/api/customers/{customer_id}/memories/search` | Live semantic `recall` tester (`{ query }`). |
| `POST` | `/api/customers/{customer_id}/memories/reflect` | On-demand Hindsight `reflect` Customer Brief (button-triggered only). |
| `GET` | `/api/customers/{customer_id}/memory-activity` | Readable retain/recall/reflect/delete log stream for UI & screenshots. |
| `DELETE` | `/api/customers/{customer_id}/memories` | Delete customer's Hindsight bank (`delete_bank`). |

---

## 8. Folder Structure

```text
SupportMind-AI/
├── docs/
│   ├── PLAN.md                      # Internal planning doc (not public copy)
│   └── DEMO_SCRIPT.md               # Phase 8: 2-5 min 1080p video script + cues
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI entry point & CORS
│   │   ├── config.py                # Reads .env safely (no secrets in code)
│   │   ├── db.py                    # SQLite connection & schema setup
│   │   ├── models.py                # Pydantic request/response models
│   │   ├── routers/                 # customers.py, tickets.py, chat.py, memories.py
│   │   └── services/
│   │       ├── hindsight_service.py # Verified SDK wrapper + activity logger
│   │       ├── llm_service.py       # Groq + retry + JSON recovery + fallback
│   │       ├── agent_service.py     # recall -> respond -> retain orchestration
│   │       ├── pii_redactor.py      # Scrubs cards, passwords, OTPs, secrets
│   │       └── tools.py             # Simulated read-only order/gateway checks
│   ├── scripts/
│   │   ├── smoke_hindsight.py       # Phase 2 minimal retain/recall verification
│   │   └── seed_demo.py             # Phase 7 idempotent 20+ interaction dataset
│   ├── tests/                       # Pytest suite (mocked unit + opt-in live test)
│   ├── requirements.txt
│   └── .env.example                 # Template only — user fills .env personally
├── frontend/
│   ├── src/
│   │   ├── api/client.js
│   │   ├── components/              # Sidebar, ChatWindow, MemoryPanel, ActivityLog, LearningCurveBar
│   │   ├── pages/                   # Dashboard.jsx
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── package.json
│   └── .env.example
├── .gitignore                       # Ignores .env, *.db, node_modules, .venv, *.docx
└── README.md                        # Public-facing (zero mention of event names)
```

*(Note: we'll add `*.docx` or keep the official instruction docx files untracked in Git so the public repo stays clean.)*

---

## 9. UI/UX Plan (Screenshot & 1080p Recording Ready)

A clean 3-column SaaS support console + bottom/drawer **Live Memory Activity Feed**:

1. **Top Status Bar:**
   - Brand (`SupportMind AI` — *no event words*), **Hindsight Cloud status pill**, **Groq model pill**, and **Memory Mode Toggle (`ON` | `OFF - Stateless`)**.
2. **Left Sidebar (Customers & Learning Curve Progress):**
   - Customer selector with company, plan tier, and **interaction count badge** (e.g., `22 interactions`, `7 interactions`, `1 interaction`).
   - Ticket history list showing milestone tags (`#1 Generic`, `#5 Personalized`, `#20 Deep Context`).
   - **`+ New Session`** button for instant cross-session proof.
3. **Center Pane (Conversation + Visual Badges):**
   - Customer profile header + `bank_id` pill (`bank: cust_meera`).
   - Every agent message shows:
     - **`Recalled (N)`** expandable chip listing exact facts used (with type badges: `world`, `experience`, `observation`).
     - **`Skipped Failed Fix`** amber chip when avoiding a previously failed step.
     - **`Retained`** green chip / **`Skipped (Low Signal)`** gray chip / **`PII Scrubbed`** shield chip.
     - **`Tool Fallback`** or **`Hindsight Error`** banner if any failure occurred (transparent, never faked).
4. **Right Sidebar (Memory Inspector + Live Activity Log):**
   - **Tab 1 — Activity Log (Default for Video Recording!):** Live, high-contrast, screenshot-friendly table/feed of `RECALL`, `RETAIN`, `REFLECT`, `DELETE` calls with `bank_id`, `status`, `latency_ms`, `items`, and redacted query/summary preview.
   - **Tab 2 — Used in Reply:** Exact Hindsight snippets fed into the prompt for the selected message.
   - **Tab 3 — All Memories & Timeline:** Chronological Day 1 → Day 30+ view from `list_memories`, manual `recall` search input, and button-triggered **`Generate Brief (reflect)`**.
   - **Footer:** Red outlined **`Forget Customer Memories`** button with confirmation dialog.

---

## 10. Sample Dataset & 20+ Interaction Learning Curve

Designed for realism (realistic names, companies, invoice numbers, error logs) while keeping Hindsight Cloud credits low (24 total SQLite interactions across 4 customers; **~10–12 compact milestone `retain` calls** seeded once idempotently).

| Customer | Company & Plan | Total Interactions | Learning Curve Story & Realistic Data |
|---|---|---|---|
| **Meera Kulkarni** *(Hero)* | FinEdge Payments (`Enterprise`) | **22** (Days 1–42) | Shows the full arc:<br>• **#1 (Day 1):** *"Checkout failed with `ERR_3DS_TIMEOUT` on `INV-2026-4410` (₹48,500)."* Generic response, asks her env.<br>• **#2–#4 (Days 2–7):** Learns she uses **Safari 18.2 / macOS 15.1** behind **Zscaler corporate VPN**; **clearing cookies FAILED**; **mobile hotspot WORKED**. Preference learned: *short numbered steps, no fluff, follow-up to `meera@finedge.in`*.<br>• **#5 (Day 10):** Webhook `POST /v1/webhooks/razorpay` returns **`HTTP 502 Bad Gateway`** (`req_9f2a8c1d`). Agent already uses concise bullets and knows her macOS/VPN setup!<br>• **#6–#19 (Days 12–36):** Recurring billing retries, **`JWT_EXPIRED_CLOCK_SKEW` (+47s)** resolved via NTP sync, team expanded from Python 3.11 → **FastAPI 0.115** (contradicts older Flask note!), dislikes phone calls, prefers IST 10am–1pm windows, monthly GST invoice PDF format (`GSTIN-27AABCF...`).<br>• **#20–#22 (Day 42, Live Demo):** *"Hey, `INV-2026-5018` just got stuck at checkout again and our staging webhook threw a 502."* Agent immediately skips clearing cookies, checks Zscaler VPN / hotspot, references FastAPI (not old Flask), suggests checking webhook secret rotation from `#5`, formats in short numbered bullets, and mentions emailing `meera@finedge.in` before 1pm IST! |
| **Karthik Reddy** | Deccan Logistics (`Pro`) | **5** (Days 1–14) | Isolation & mid-curve check. Uses **Chrome 131 / Windows 11**, bulk CSV upload error `CSV_ENCODING_BOM_ERR` (`batch_8831.csv`, 14,200 rows), **increasing timeout FAILED**, **UTF-8 without BOM WORKED**. |
| **Aisha Siddiqui** | CloudKite SaaS (`Starter`) | **2** (Days 1–3) | Early-stage customer with API rate limit (`HTTP 429`, `Retry-After: 18s`) on `GET /api/orders`. Shows clean personalized recall even after just 2 interactions. |
| **Devika Menon** | BrightCart Retail (`Starter`) | **1** (Fresh) | Zero prior history — proves the agent stays generic (no hallucinated memories) and lets you record a brand-new **Interaction #1 `retain` → Interaction #2 `recall`** live in front of judges! |

**Total across dataset:** 30 realistic interactions (`22 + 5 + 2 + 1`) — rich enough to prove the *1 → 5 → 20+* arc, light enough to seed on Hindsight Cloud free credits with ~10–12 short milestone `retain` calls.

---

## 11. Demo Video Plan (2–5 Minutes, 1080p Screen Recording)

Formatted directly for the Content Guide video rules (Public YouTube, 1080p minimum, screen recording + voiceover, 16:9 thumbnail):

- **0:00 – 0:30 | Quick Intro:** Who you are, what SupportMind AI does, one sentence on why customer support shouldn't suffer from amnesia.
- **0:30 – 1:00 | The Problem (Without Memory):** Switch to *Meera Kulkarni*, toggle **`Memory: OFF`**, send *"INV-2026-5018 is stuck at checkout again and our staging webhook threw a 502."* Show the generic reply asking her to repeat her browser, error codes, and suggesting clearing cookies (which already failed!).
- **1:00 – 2:30 | The Live Learning Curve & Retain/Recall Proof:**
  - Open **Learning Curve strip** showing Meera's progression: **#1 (generic)** → **#5 (concise bullets, knows VPN/Safari)** → **#20+ (knows FastAPI migration, failed fixes, IST email preference)**.
  - Open **Activity Log** tab and point at live `RECALL` rows (`bank_id`, latency ms, items retrieved).
  - Toggle **`Memory: ON`**, click **`+ New Session`**, send the **exact same message** (or run against *Devika Menon* / a fresh ticket to show live **`RETAIN`** happening in real time, then open a new ticket / mention backend restart and watch live **`RECALL`** pull it straight back!).
  - Expand the **`Recalled`** chip so viewers see the exact Hindsight memories and the **`Skipped Failed Fix`** badge.
  - Flash *Karthik Reddy* for 10 seconds to prove strict bank isolation (`cust_karthik` sees zero facts from `cust_meera`).
- **2:30 – 3:00 | Wrap Up & Key Takeaway:** Share one honest engineering lesson (e.g., PII scrubbing before retain, why low-signal filtering saves credits/noise, or handling Groq reasoning/tool-call errors).

---

## 12. Phased Roadmap (Small, Verifiable Steps)

- **Phase 0 (Now):** Updated `docs/PLAN.md` verified against both official documents → wait for approval.
- **Phase 1:** Project skeleton, `.gitignore`, Python `.venv`, `.env.example` (you fill `.env` yourself — never paste keys into chat), install minimal packages (1-sentence explanation each).
- **Phase 2:** Standalone `smoke_hindsight.py` — inspect installed `hindsight-client` signatures (`retain`/`aretain`, `recall`/`arecall`, `reflect`/`areflect`, `list_memories`, `delete_bank`, `timestamp` param, `retain_mission`), retain 1 short fact, recall it, clean up.
- **Phase 3:** SQLite schema + FastAPI CRUD (`health`, `customers`, `tickets`, `messages`, `memory-activity`).
- **Phase 4:** `llm_service.py` (Groq `openai/gpt-oss-120b` + `qwen/qwen3-32b` fallback) + 2 simulated read-only tools + retry/JSON recovery tests.
- **Phase 5:** `pii_redactor.py` + `hindsight_service.py` (with credit-saving skip rules + activity logger) + `agent_service.py` (`recall → respond → retain`) + cross-session restart test.
- **Phase 6:** React + Tailwind 3-column dashboard, Live Activity Log panel, Learning Curve strip, Memory Inspector, and Timeline.
- **Phase 7:** Idempotent `seed_demo.py` (30 realistic interactions across 4 customers), automated pytest suite (mostly mocked to protect credits + 1 opt-in live test), UI polish.
- **Phase 8:** Public-safe `README.md`, deployment configs, `docs/DEMO_SCRIPT.md`, full text scan confirming **zero mentions of `"hackathon"`** in `README.md`, UI text, and code comments.
- **Phase 9 (Late Phase — Content Deliverables, NOT Written Now):** Per the Content Guide, generate titles, technical article (each member), LinkedIn/X post + GitHub/Hindsight links + `Code.in` tag (each member), Reddit link post, YouTube 1080p public video + 16:9 thumbnail (team).

---

## 13. Testing Strategy

1. **Unit tests (0 Hindsight credits):** PII redactor (cards, CVVs, passwords, OTPs, API keys), low-signal retain skip logic, SQLite schema/CRUD, invalid IDs (`404`/`400`), Groq malformed tool-call JSON recovery, reasoning token budget config, fallback from `gpt-oss-120b` → `qwen3-32b`, Hindsight-down `503` handling (no fake memory).
2. **Targeted live integration checks (minimal credits):**
   - `smoke_hindsight.py`: `retain` → `recall` → `list_memories` → `delete_bank` on one temporary bank.
   - Restart persistence: retain 1 fact on Ticket A → stop & restart FastAPI → recall on Ticket B.
   - Bank isolation: verify `cust_karthik` never recalls `cust_meera`'s facts.
   - Contradiction check: verify newer `FastAPI` note supersedes older `Flask` note.
   - Failed-fix guardrail: verify agent does not suggest clearing cookies for Meera's `ERR_3DS_TIMEOUT`.

---

## 14. Submission Requirements

### Project & Judging Submission (from Problem Statement)
- [ ] **GitHub Repository** with clean, documented code (no secrets, no `.env`, no event-name references)
- [ ] **Demo Video** showing the agent in action (2–5 min, 1080p, public YouTube video showing live `retain`/`recall`)
- [ ] **Live Project Demo** to judges (include backend restart / new session proof + Interaction 1 → 5 → 20+ curve)
- [ ] **Explanation of how Hindsight memory is used** (architecture, bank isolation, lifecycle, PII redaction, error handling, credit-conscious design)
- [ ] **Band AI desktop downloaded & used** (https://www.band.ai) — development/coding-agent coordination tool only (exact required usage: **not specified** in the official documents)
- [ ] **Code.in tagged** on LinkedIn and Articles (per Content Guide)

### Content Deliverables — Late Phase (Phase 9, NOT Written Now)
- [ ] **Article (1 per team member):**
  - Technical write-up, **800–1,500 words** (note: Prompt 2 inside the Content Guide says 1,200–2,000 words — aim for ~1,300–1,500 words to satisfy both!).
  - Published publicly on Medium, Dev.to, Hashnode, Substack, or LinkedIn Articles (**not** Google Drive).
  - Must include links to: `https://github.com/vectorize-io/hindsight`, `https://hindsight.vectorize.io/`, `https://vectorize.io/what-is-agent-memory`.
  - Must include real code snippets, before/after example, honest lesson/limitation, screenshots, and architecture diagram.
  - Share as a Link post on one subreddit: `r/llmdevs`, `r/sideproject`, `r/aiagents`, or `r/aimemory`.
  - **Zero mention of "hackathon"** in title, body, or hashtags (disqualification rule!).
- [ ] **Social Post (1 per team member):**
  - LinkedIn post (or X) promoting the article, under 800 characters, no hashtags/links in first 2 lines, 3–5 hashtags on last line only (`#AIAgents`, `#AI`, `#Hindsight`, `#AgentMemory`, `#AIMemory`, `#LLM` — no `#Hackathon` or student tags).
  - Include your project **GitHub repo link** in the main post; add **article URL** and **Hindsight GitHub repo** (`https://github.com/vectorize-io/hindsight`) in comments; tag **`Code.in`**.
- [ ] **Video (1 per team):**
  - **2–5 minutes**, **1080p minimum**, screen recording + voiceover (talking head optional).
  - Uploaded as a **public YouTube video** (**not** Google Drive) with a **16:9 thumbnail**.
  - Covers: Intro (30s) → Problem without memory (30s) → Live demo with retain/recall (2–3 min) → Key takeaway (30s).

---

## 15. Hindsight Verification Log

Sources checked via web search against `https://hindsight.vectorize.io/`, `https://hindsight.ai/`, and `https://github.com/vectorize-io/hindsight`. Exact Python signatures for the installed `hindsight-client` version will be verified directly via `inspect.signature` in Phase 2 before writing backend code.

| Operation | Planned Call / Endpoint | Verification Status |
|---|---|---|
| Install SDK | `pip install hindsight-client -U` | Confirmed (official docs / PyPI). |
| Client init | `Hindsight(base_url="https://api.hindsight.vectorize.io", api_key=..., timeout=300.0)` | Confirmed (official docs & GitHub client). |
| Retain | `await client.aretain(bank_id=..., content=..., context=..., metadata=..., tags=..., ...)` | Confirmed core method; verify exact `timestamp` keyword arg in Phase 2. |
| Recall | `await client.arecall(bank_id=..., query=..., budget=..., max_tokens=..., types=..., tags=..., tags_match=...)` | Confirmed (`tags_match` modes: `any`, `all`, `any_strict`, `all_strict` confirmed in official docs/GitHub). Verify exact result object fields in Phase 2. |
| Reflect | `await client.areflect(bank_id=..., query=...)` | Confirmed (returns `.text`). |
| List memories | `client.list_memories(bank_id=..., limit=..., offset=...)` | Confirmed (returns `.items`); verify async `alist_memories` in Phase 2. |
| Delete bank | `DELETE /v1/default/banks/{bank_id}` | REST endpoint confirmed; verify exact SDK helper (`delete_bank` vs `banks.delete`) in Phase 2. |
| Multi-tenant isolation | Separate `bank_id` per customer (do NOT use tags alone for tenant isolation) | Confirmed in official multi-tenant Hindsight docs. |
| Bank `retain_mission` | Directives guiding what gets extracted during `retain` (used if Layer 2 playbook is approved) | Confirmed concept in official docs; verify exact SDK method in Phase 2. |
| Auto-create bank | Created automatically on first `retain` | Confirmed (PyPI / official docs). |

---

## 16. Decisions Needing Your Approval Before Phase 1

1. **Two-Layer Memory Proposal (Section 5F):**
   - **Option A (Recommended):** Build **Layer 1 only** first (`cust_{customer_id}`) to protect your free Hindsight Cloud credits; keep Layer 2 (`shared_support_playbook`) as a documented optional extension flag (`ENABLE_SHARED_PLAYBOOK=false`).
   - **Option B:** Build both Layer 1 and Layer 2 together in Phase 5 (~2x Hindsight Cloud credit usage).
2. **Dataset Size / Credit Balance:**
   - Approve the **30 SQLite interactions across 4 customers** with **~10–12 compact milestone `retain` calls** seeded once idempotently?
3. **Simulated Support Tools:**
   - Approve 2 small read-only simulated tools (`lookup_order_status`, `check_payment_gateway_status`), clearly labeled `"Simulated"` in the UI?
4. **Tech Stack & Folder:**
   - Confirm **FastAPI + React/Vite/Tailwind + SQLite + Hindsight Cloud + Groq** inside `c:\Users\nihar\SupportMind-AI\SupportMind-AI\`, with no login screen (customer switcher for demo clarity).
5. **Your Manual Step:**
   - Keep Band AI Desktop installed for coding-agent coordination during development. (You will put your API keys into `.env` yourself in Phase 1 — never paste them here.)

Reply **`approved`** (and pick Option A or B for two-layer memory) when you're ready for **Phase 1: Project skeleton + environment**.
