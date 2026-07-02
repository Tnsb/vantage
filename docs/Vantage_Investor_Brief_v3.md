# VANTAGE

**Pre-deployment business-impact simulator for customer-facing AI agents.**

Investor Brief — YC Fall 2026 · v3 (July 2026) · *Supersedes v2. Updates: week-1 build shipped,
agent-to-agent expansion (segment #7), demo-integrity corrections.*

> **Build status (this revision):** Week 1 of the 4-week sprint is **delivered** — a working
> persona engine, async simulation runner, and built-in reference agent, with 27 automated tests
> green and delegated-AI-buyer personas rendering correctly. Weeks 2–4 (business-outcome judge,
> one-page segment report + before/after diff, demo hardening) are next. Details in the build plan
> below.

---

## Problem statement

Companies are shipping AI agents directly into the revenue path — support, retention, and sales
conversations — with no forecast of how those agents will perform against real customers until
real customers are already being lost. Failures surface as support-ticket spikes, churn, and
refund escalations, after the damage is done.

The existing eval stack (LangSmith, Arize, Maxim, Coval, Galileo) was built by engineers for
engineers. It answers **"Is the agent technically correct?"** — faithfulness, hallucination rate,
tool-call accuracy. Nobody answers the question the P&L owner has: **"If I ship this agent — or
this prompt change — what happens to conversion and churn, by customer segment, and why?"** Today
every prompt edit, model swap, and policy change to a live agent is an untested experiment run on
paying customers.

## What we're solving for

- **Zero pre-launch visibility into business outcomes.** The VP of CX / Head of Growth deploying an
  agent gets LLM quality scores they can't act on — no segment-level forecast of conversion,
  churn-save, or escalation.
- **Unmeasured change risk.** Teams running agents in production have no equivalent of a staging
  environment for business impact — no way to gate a release on "does this hurt our price-sensitive
  segment?"

## The solution

Vantage runs a company's AI agent against a **parametric population of behavioral customer
personas** — probabilistic models with distributions over price sensitivity, urgency, brand
loyalty, tech literacy, and emotional state, not hand-written prompt descriptions — across hundreds
of full multi-turn conversations before anything ships.

The output is not a trace log or a faithfulness score. It is a **one-page business outcome report**
a VP of CX reads in 90 seconds: predicted conversion and churn-save rate by segment, escalation
rate, the exact turn where each segment is lost, and revenue-at-risk — plus before/after deltas for
any agent change. Positioning: a **market-research and release-gating product, not another
observability dashboard.**

*Numbers discipline: in v1 the report leads with **relative** before/after deltas and a relative
revenue-at-risk index; absolute dollar figures are gated until calibrated against real conversion
data. A delta between two runs of the same persona population is defensible even pre-calibration —
the population bias cancels.*

*Roadmap (v2): failure annotations captured as structured reasoning (rule → exception → principle)
compound into a per-customer judgment graph that generates improved agent instructions — the
retention and expansion layer once the simulator is proven.*

## Key capabilities

- **Parametric persona engine.** Distributional behavioral models — the same persona produces
  variable, realistic behavior across runs, yielding statistical insight instead of single
  anecdotes. Cooperative-tester bias is engineered out: personas are confused, impatient,
  distracted, and adversarial, like real customers. *(Shipped: distributional Beta sampling with
  seeded reproducibility, anti-cooperative rendering, a 7-segment v1.1 library with documented
  priors.)*
- **Async multi-turn simulation runner.** Hundreds of parallel conversations against any agent
  endpoint (generic webhook; Intercom/Gorgias-class bots); crash-safe and resumable, with a hard
  per-run cost ceiling. *(Shipped.)*
- **Business-outcome judge.** LLM judge scoring five metrics in business language — conversion,
  churn signal, escalation, CSAT proxy, task completion — with judge-consistency checks (same
  transcript, stable score) built in. *(Week 2.)*
- **Executive segment report.** The actual product. One page, decision-ready, looks nothing like a
  trace viewer. *(Week 3.)*

## Points of differentiation

- **Different question, different buyer.** Coval, Maxim, LangSmith, and Arize sell QA/reliability to
  engineering. Vantage sells predicted business impact to the **revenue owner** — a budget-holder
  with money at stake and no tooling. Same commodity substrate (personas + judge + runner);
  different product, deliverable, and buyer.
- **vs. Cresta Synthetic Customers (May 2026).** The closest analog — but a feature inside Cresta's
  enterprise CX suite, grounded in the customer's own conversation history. Vantage is standalone
  and pre-deployment: it works against any agent from day one, including agents with no production
  history, with zero procurement friction.
- **Why chat first, deliberately.** Voice testing is the most crowded corner of the eval market
  (Coval — $28M Series A, Hamming, Roark, Cekura, +7 others) and all of it sells engineering QA. Our
  outcome layer reads conversations, so voice is a **judge extension, not a rebuild** — we enter
  voice by scoring real historical calls, where prosody-to-revenue mapping is unclaimed, rather than
  by faking audio simulation.
- **vs. synthetic user-research tools (Synthetic Users, Minds, Delve).** Those simulate audiences to
  test content and concepts. Vantage tests a deployed conversational agent's *performance* — a
  different object under test.
- **The agent-to-agent frontier (new — and unowned).** As customers increasingly delegate account
  tasks to their own AI assistants, the counterparty your support agent faces is *itself* becoming
  an AI. Nobody in the eval landscape tests "how does your support agent perform against a
  customer's AI buyer-agent?" Vantage already can: our persona engine produces "a goal + a
  behavioral policy over a webhook," so a synthetic buyer-agent is a **persona spec, not a new
  product**. See *Expansion optionality* below.
- **Where the moat forms.** Calibrated persona distributions per vertical. Anyone can prompt an
  "angry customer"; a persona population whose outputs are validated against real conversion data is
  the asset competitors can't copy from a screenshot. Calibration is therefore the core of our build
  plan, not an afterthought.

## Business impact

- **For customers.** Catch segment-level revenue leaks before launch — e.g., discovering that a
  starter tier is never surfaced to price-sensitive customers, the difference between converting and
  losing an entire segment. One prevented churn cohort pays for years of the product.
- **Pricing.** Priced on the decision, not the compute: per-agent monthly subscription for
  continuous release-gating (every agent change runs through Vantage, CI/CD-style), with per-run
  entry pricing to land without procurement. Software margins; expansion scales with number of
  agents and release frequency.
- **Timing.** Agents are moving into the revenue path at scale in 2026; the engineering layer of the
  eval stack is crowded and commoditizing, while the business-outcome layer is unowned.

## Expansion optionality (not the plan)

As customers increasingly delegate account tasks to their own AI agents, the same simulator tests
**agent-to-agent** performance — a synthetic buyer-agent is a persona spec (`kind: ai_agent`), not a
new platform. A first **prospective** segment already ships in the v1.1 library: a *delegated AI
buyer-agent* executing a cancellation mandate — polite, emotionally inert, programmatic, and immune
to empathy language and discount theater. Retention playbooks built on rapport score near zero
against it, and the report separates human vs. AI-delegated outcomes:

> *"Your agent saves 38% of humans but 4% of AI-delegated cancellations"* — a line no competitor can
> show. (Figures illustrative until measured.)

**Today we simulate your human customers; the customers of tomorrow include their AI agents — and
we're the only pre-deployment layer positioned to simulate both sides of that conversation.**
Presented as optionality the architecture genuinely supports — *not* a forecast. We deliberately do
not put any specific adoption rate or timeline in this brief; the point is that the architecture is
ready if the shift comes.

## Why now, why us

> **[TEAM — 2–3 lines, TO COMPLETE before submission]** Founder background, specific unfair advantage
> (CX operating experience, ML/eval background, distribution into subscription e-commerce), and
> evidence of build velocity. This section is weighted heavily by YC — do not submit without it.

We are pre-traction by design: the sprint is a pure build to a working product and a live demo. What
we commit to demonstrating by application time:

- **Working end-to-end product** — endpoint in → simulation → segment report out, in under 10
  minutes, unassisted.
- **Live demo, real measured numbers** — the demo runs against a realistic, controlled reference
  agent (our built-in retention agent), plus any customer endpoint we are authorized in writing to
  test. Whatever the numbers come out to be, measured on camera — not scripted. *(We simulate only
  against endpoints we own or are authorized to test; we do not point the runner at third-party
  production bots.)*
- **Calibration groundwork** — judge-consistency benchmarks plus a documented backtest protocol (how
  a pilot customer's historical conversations validate our predictions), ready to execute with the
  first design partner post-application.

## Demo use case & flow

**Scenario:** a subscription e-commerce company's AI support agent handles cancellation and refund
requests. Question: will it save customers or accelerate churn?

1. **Connect (0:00–0:15).** Drop the agent's endpoint into Vantage. Hook: *"Your eval dashboard says
   90% faithfulness. It doesn't tell you whether this agent is losing you money."*
2. **Simulate (0:15–0:30).** Run 250 synthetic customers spanning price sensitivity, frustration,
   loyalty, and urgency — parallel conversations streaming on screen.
3. **Reveal (0:30–1:00).** The segment report, live: overall churn-save rate vs. the worst-performing
   segment, and the exact turn where that segment is lost (e.g., the agent repeats discount language
   without acknowledging budget anxiety). All figures measured in the run, on camera.
4. **Fix and re-simulate (1:00–1:30).** Apply a targeted instruction change, re-run against the same
   personas, show the measured **before/after delta**. Optional flourish: reveal the *AI-delegate*
   row — the same fix that lifts humans barely moves the AI buyer-agent, because it never responded
   to empathy in the first place.

The pitch in one line: **we tell you whether a change makes or loses you money, by segment, before
your customers do.**

## 4-week build plan

- **Wk 1 — Persona engine + runner + reference agent.** *(Delivered: seeded distributional sampling,
  anti-cooperative rendering, 7-segment v1.1 library incl. the delegated AI buyer-agent, async
  cost-capped resumable runner, 27 tests green.)*
- **Wk 2 — Business-outcome judge + consistency benchmarks + golden set.**
- **Wk 3 — One-page segment report + before/after diffing + frontend.**
- **Wk 4 — Demo hardening, backtest protocol written, YC application filmed and submitted.**

---

*Stack: FastAPI · Claude Haiku (personas) / Claude Sonnet (judge) · Postgres (Supabase) · React.
**Honest status:** simulated outcomes are directional until backtested against real conversation
data — calibration with design partners is the first post-application milestone and the basis of
the moat. The delegated-AI-buyer segment is prospective (design-sourced, not yet transcript-fitted)
and its figures are illustrative until measured.*
