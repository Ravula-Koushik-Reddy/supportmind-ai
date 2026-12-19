# SupportMind AI Recording Script

Target length: about three minutes. Record at 1080p or higher, with the browser zoomed so chat text and the activity panel are readable.

## Before recording

1. Start the backend and frontend, then refresh the dashboard.
2. Confirm the top status pill says **Hindsight: Ready**.
3. Run the demo seed once and select **Meera Kulkarni**.
4. Keep the Activity Log visible on the right. Do not show local environment files, credentials, or unrelated browser tabs.

## 0:00–0:20 — Opening

**Show:** The full dashboard with Meera selected.

**Say:** “SupportMind AI is a customer-support agent with persistent, customer-specific memory. It uses SQLite for exact tickets and Hindsight Cloud for the support facts that matter across sessions.”

## 0:20–0:45 — Early interaction

**Show:** Meera's session **#1** and the Learning Curve bar.

**Say:** “At interaction one, the agent is appropriately generic. It knows only the current timeout report, so it asks for the browser, operating system, and network details instead of inventing history.”

## 0:45–1:15 — Personalized interaction

**Show:** Session **#5**. Click the agent reply's **Recalled** chip, then point to the Activity Log.

**Say:** “By interaction five, the agent remembers Meera's Safari and VPN environment, that clearing cookies failed, and that a mobile hotspot worked. The Recalled chip shows the exact Hindsight facts used in the reply. The activity feed makes each memory operation visible.”

## 1:15–1:50 — Deep context

**Show:** Session **#20** and its agent reply. Expand **Recalled**.

**Say:** “At interaction twenty, SupportMind avoids the known failed fix, suggests the working VPN comparison, uses the current FastAPI service instead of an old stack note, and follows Meera's concise email preference. This is long-term context, not a copied chat transcript.”

## 1:50–2:20 — Isolation and inspection

**Show:** Click **Karthik Reddy**, session **#5**, then the Memory panel's **Memories** tab.

**Say:** “Karthik has a separate memory bank. His recall contains only CSV-upload facts, not Meera's billing history. The Memories tab supports an on-demand search and timeline inspection.”

## 2:20–2:55 — Memory ON versus OFF

**Show:** Return to Meera, create a new session, leave Memory ON, and send: “INV-2026-5018 is stuck at checkout again and staging returned HTTP 502. What should we check first?” Point to the Recalled chip and the new Activity Log entries.

**Say:** “With Memory ON, the agent recalls the earlier environment, failed fix, and working workaround before answering.”

**Show:** Create another new session, switch to Memory OFF, and send the same message.

**Say:** “With Memory OFF, this is the stateless baseline. No Hindsight recall is made, so the response must work only from the current message.”

## 2:55–3:10 — Closing

**Show:** The top status pill, Learning Curve, and Activity Log together.

**Say:** “SupportMind makes persistent support context useful, inspectable, and customer-isolated, while redacting sensitive data before it reaches long-term memory.”
