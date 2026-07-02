# Vantage — Project Summary

**A pre-deployment business-impact simulator for customer-facing AI chat agents.**

**In one sentence:** You point it at your AI support/retention agent, it runs hundreds of
realistic synthetic customers against it, and hands you a one-page report predicting what that
agent does to churn and conversion — *before* you ship it to real customers.

## The loop
1. **Personas** — a population of behavioral customer models drawn from probability
   distributions (price sensitivity, urgency, frustration, loyalty, tech literacy), rendered as
   deliberately *uncooperative* customers, not helpful test bots.
2. **Runner** — fans out ~250 parallel multi-turn conversations against the target agent
   (via webhook).
3. **Judge** — an LLM scores each conversation in business terms: retained/churned,
   escalation, CSAT, the exact turn it went wrong, and why.
4. **Report** — one screen a VP of CX reads in 90 seconds: churn-save rate by segment,
   drop-off turns, top failure modes, and a **before/after delta** when you change the agent's
   instructions.

## What makes it defensible (not just "prompt an angry customer")
The persona population is distributional and adversarial, the judge is disciplined and
consistency-checked, and the moat is calibrating those personas against real conversion data
per vertical.

## MVP boundary
Chat only. Demo runs against our own `mock.py` retention agent. Numbers shown as **relative**
before/after deltas (absolute dollars gated until calibrated). Not an observability tool, not a
trace viewer, not a generic eval platform.

## Buyer
The revenue owner (VP CX / Head of Growth) — not engineering. That's the whole point: existing
tools tell engineers "is it correct?"; Vantage tells the P&L owner "does it make or lose money?"

## Expansion optionality (not the plan)
As customers increasingly delegate account tasks to their own AI agents, the same simulator tests
**agent-to-agent** performance — a synthetic buyer-agent is a persona spec (`kind: ai_agent`), not
a new platform. A first prospective segment (`delegated_ai_buyer_agent`) already ships in the v1.1
library, and the report separates human vs. AI-delegated outcomes ("saves X% of humans, Y% of
AI-delegated cancellations"). Presented as optionality the architecture supports — not a forecast.

---
*See `docs/VANTAGE_SPEC.md` for the authoritative build spec and `docs/VANTAGE_SPEC_CHANGES.md`
for the review-pass changes and rationale.*
