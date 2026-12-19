# SupportMind AI

SupportMind AI is a customer-support workspace that remembers useful, privacy-safe context across sessions. It stores tickets and chat history in SQLite, keeps long-term customer-specific memory in Hindsight Cloud, and uses Groq to draft fast support replies.

The result is a support agent that can remember a customer's environment, earlier failed fixes, successful workarounds, and communication preferences without mixing one customer's information with another's.

## What it does

- Keeps one isolated Hindsight memory bank per customer.
- Recalls relevant facts before producing a memory-enabled reply.
- Redacts cards, passwords, tokens, OTPs, and government IDs before persistent storage.
- Shows every retain, recall, reflect, list, and delete action in a readable activity feed.
- Supports a Memory ON versus Memory OFF comparison.
- Lets customers' memories be inspected or deleted from the UI.

## Architecture

```text
React dashboard
      |
      v
FastAPI service ----> SQLite (customers, sessions, transcripts, activity logs)
      |
      +-----------> Hindsight Cloud (private long-term memory per customer)
      |
      +-----------> Groq (support response generation)
```

SQLite is the exact local record. Hindsight is the durable, semantic memory used when a new support session needs earlier context.

## Run locally

Requirements: Python 3.12+ and Node.js 20+.

1. Create `backend/.env` by copying `backend/.env.example`, then add your Hindsight and Groq values locally. Keep that file private.
2. In one PowerShell window, start the API:

   ```powershell
   cd backend
   py -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
   ```

3. In a second PowerShell window, start the dashboard:

   ```powershell
   cd frontend
   npm install
   npm run dev
   ```

4. Open `http://localhost:5173`. The status pill should show **Hindsight: Ready** once the backend can read its configured settings.

## Demo data

The demo seed creates 30 realistic support interactions across four customers. It uses only 11 compact Hindsight memory writes and four low-budget recalls. It records completed writes locally, so repeat runs do not duplicate local records or make extra Cloud calls.

```powershell
cd backend
.\.venv\Scripts\python.exe scripts\seed_demo.py

# Verify local counts without calling Hindsight Cloud
.\.venv\Scripts\python.exe scripts\seed_demo.py --verify-only
```

Choose Meera Kulkarni in the left sidebar, then compare sessions #1, #5, and #20 to see the learning curve. Create a new session to perform a live Memory ON versus Memory OFF comparison.

## Test

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -q
```

The routine tests use fakes for Hindsight and Groq, so they do not consume Cloud credits. The standalone smoke script is the optional live Hindsight retain, recall, list, and delete check.

```powershell
.\.venv\Scripts\python.exe scripts\smoke_hindsight.py
```

## Run with containers

Before starting containers, ensure `backend/.env` exists and contains your local service settings. The container build excludes that file, and Docker Compose loads it only at runtime.

```powershell
docker compose up --build
```

Open `http://localhost:5173`. The frontend container proxies `/api` requests to the backend container, while the SQLite database lives in the named `supportmind_data` volume.

To stop the stack:

```powershell
docker compose down
```

To stop it and also remove the local container database volume:

```powershell
docker compose down --volumes
```

## Privacy and operational notes

- Do not paste secrets, payment-card details, passwords, or one-time codes into a support message. The backend applies redaction before storing memory, but prevention is still best.
- A customer bank is derived server-side from the validated customer record. Customer A's memory is never used for Customer B.
- The **Forget Customer Memories** action deletes that customer's Hindsight bank. It is intentionally destructive.
- The activity feed records concise, redacted previews and operation outcomes; it never exposes configured credentials.

## Project layout

```text
backend/     FastAPI, SQLite schema, memory and language-model services
frontend/    React and Vite support console
docs/        Internal plan and recording script
```
