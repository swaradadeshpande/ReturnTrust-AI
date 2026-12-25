# Demo Script (3–5 minutes)

Target audience: Razorpay AI Buildathon judges, Track 2 (AI Risk Manager).

---

**[0:00–0:20] Executive Overview**

Open the dashboard's Home page. "This is a Return Risk & Trust Management
Platform — not just a fraud model. It started as a single XGBoost
classifier; what you're looking at now is that same model, with the same
safety guarantees, wrapped in a full risk-operations platform." Point at
the official held-out metrics table: "Every number here is measured on a
held-out test set the model never touched during tuning."

**[0:20–0:50] Score incoming returns**

Go to Return Queue → "Score new requests" tab. Score a batch of 10-15.
"Each of these just went through the full pipeline: feature engineering,
XGBoost scoring, SHAP explanation, and a deterministic policy decision."
Switch to "Recent queue" tab, point at the risk tags.

**[0:50–1:40] Open a high-risk case — the investigation view**

Case Investigation → pick a DISABLE_COD or REJECT_RETURN case. Walk through,
top to bottom:
- Risk Score Decomposition: "Not just one number — behavioral, transaction,
  network, and product risk, each traced back to real SHAP contributions."
- Why this return: "Plain English, and note the explicit 'what should NOT
  happen' — this system never auto-rejects on score alone."
- Customer Timeline: "This isn't their first return — here's how their risk
  changed over time."
- Related Accounts (if the case has any): "If this customer shares a
  device with others, we surface it — as evidence to review, never as
  proof."
- Pattern Detection: point at any flagged behavioral pattern.

**[1:40–2:10] Human review**

Go to Human Review, select the same case. "Every high-impact action stops
here. A human — not the model — makes the final call." Submit a decision
live.

**[2:10–2:40] What-If Simulator — the live-demo showpiece**

Go to What-If Simulator. Drag account age down, return ratio up, device
count up. "Watch the risk score and recommended intervention update in
real time — nothing here is persisted, it's pure exploration."

**[2:40–3:20] Policy Simulator — quantified business impact**

Go to Policy Simulator. Move the threshold slider. "This is the same held-
out test set from training — we're not re-fitting the model, just asking
'what would our numbers look like at a different threshold.'" Point at Net
Margin Saved changing live, and the clear "SIMULATED" label.

**[3:20–3:50] Model Monitoring — the honest ML story**

Go to Model Monitoring. Show the calibration curve and Brier score: "We
checked whether a 0.70 score actually means 70% — here's the real answer,
not an assumed one." Show the drift panel, including its caveat if the
live sample is still small: "We say plainly when a number isn't
statistically meaningful yet, instead of dressing it up."

**[3:50–4:10] Audit Logs**

Quick scroll through Audit Logs. "Every score, every case, every reviewer
decision — logged, in order, forever queryable."

**[4:10–4:30] Close**

"This is what we mean by risk intelligence over risk theater: every number
is either measured, or clearly labeled as simulated. Every high-impact
action needs a human. And the model can't be talked out of its decision by
anything a customer types into a text field — we tested that, not just
claimed it."

---

## Demo checklist before recording

- [ ] Backend running: `cd backend && uvicorn app.main:app --reload --port 8000`
- [ ] Dashboard running: `backend: `uvicorn app.main:app` + frontend: `npm run dev` (see README), signed in as the Analyst and Reviewer in two browser windows`
- [ ] Delete `backend/storage/risk_platform.db` beforehand for a clean session
- [ ] Score at least 15-20 requests before recording so Trust Profiles,
      Network Intelligence, and Model Monitoring have something to show
- [ ] Have `backend/models_artifacts/eval_report.md` open in a tab as backup
      if asked for the official numbers
- [ ] If demoing with a real `ANTHROPIC_API_KEY`, score one request live to
      show `explanation_source: "llm"` instead of `"fallback_template"`
- [ ] Pre-check Network Intelligence has at least one cluster — if not,
      score two requests with the same `device_id` beforehand (see
      `backend/tests/test_api.py` or the AppTest smoke test for exact payloads)
