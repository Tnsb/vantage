# Vantage — Investor Demo Plan & Test-Agent Strategy

Companion to `Vantage_Investor_Brief_v3.md` and `VANTAGE_SPEC.md`.
Scope: the live investor-meeting demo (distinct from the YC application video) and the
three-tier strategy for which agents we test against. Status: plan; all timings and
example figures are targets until rehearsed/measured.

---

## 1. Demo use case

**"LoopCrate"** — a fictional $79/mo subscription-box company we fully control: product
catalog, refund policy, cancellation policy, and a **$29 starter tier the retention agent
knows about but rarely offers**.

That planted flaw is legitimate and disclosed-on-request: it reproduces the most common
failure pattern observed in real cancellation transcripts — discount theater instead of a
downgrade path. (Disclosure script in §4.)

**Title-slide question:** *"This agent handles cancellations. Is it saving customers or
manufacturing churn?"*

## 2. Demo flow — six beats, ~7 minutes

| # | Beat | Time | What happens |
|---|------|------|--------------|
| 1 | Cold open — the enemy's dashboard | 0:00–0:30 | Screenshot of a generic eval dashboard ("94% faithfulness"). Line: **"This agent passes every test the industry has. Now watch it lose money."** |
| 2 | Live run — the swarm | 0:30–2:00 | Paste LoopCrate endpoint, launch 250 personas, progress streaming. Fill the wait by narrating ONE live transcript: price-sensitive persona, hard $30 ceiling, agent offers 20% off — twice. The failure mechanism, shown not told. |
| 3 | The report — one number said aloud | 2:00–3:00 | Segment table. Speak the worst row: *"Saves X% overall — Y% of price-sensitive customers. Most of their churn is at turn N; same failure mode every time: discounts offered, downgrade never mentioned."* Sentence structure fixed; numbers filled in live, measured on camera. |
| 4 | **Hand them the wheel** | 3:00–4:30 | Ask the investor: *"What would you tell this agent to do differently?"* Type their instruction (fallback prepared: "offer the $29 tier before any discount on price objection"). Re-run against the SAME seeds. Show the delta with confidence interval. The beat exists so the investor has *operated* release-gating, not watched it. If their fix doesn't move numbers: *"That's a result too — now you know before shipping it."* |
| 5 | The AI-delegate row | 4:30–5:30 | Reveal segment 7: *"Same fix — humans up Npp; the AI buyer-agent row barely moved, because it never responded to empathy in the first place."* One sentence of the delegated-agents framing. No adoption forecasts. |
| 6 | The generality card | 5:30–6:30 | Pre-run slide (not live): the identical report format against an Intercom Fin trial deployment and a Botpress agent. *"Three stacks, one adapter, same report."* Pre-run because trial caps and third-party latency make live third-party runs a liability. |

**The one thing they should remember:** the delta. *They typed a sentence and watched
save-rate move against identical customers.* That is the product.

## 3. Failure engineering (non-negotiable pre-work)

- **Pre-recorded twin for every live beat**, queued behind a keystroke. If a run stalls:
  "I'll show you this morning's run" — never a visible refresh/debug.
- **Rehearse cold-start 10+ times.** The "endpoint in → report out, under 10 minutes,
  unassisted" commitment is validated here or dies here.
- **Pre-test the 5 most likely investor instructions** for beat 4 so every outcome is
  known. An instruction that *hurts* the numbers is the best case — line ready: *"You just
  shipped a regression to zero customers."*
- **Demo-network resilience:** prove concurrency + cost caps on hotel/office Wi-Fi; keep a
  50-persona fast mode ready if the room is impatient or the network is bad.
- **Cost cap sanity:** two live 250-runs per meeting; verify per-run ceiling covers it with
  margin.

## 4. Honesty rules (they double as pitch strength)

1. **If asked whether the flaw is planted: yes.** Script: *"The reference agent reproduces
   the most common failure pattern in real cancellation transcripts — and here's the same
   pipeline against Intercom Fin."* Deflection burns credibility; disclosure plus the
   generality card doesn't.
2. **Numbers stay simulation-scoped.** Never let "measured in this simulation" slide into
   implied real-world churn. The brief's numbers-discipline paragraph applies in the room:
   relative deltas lead; absolute dollars are gated until calibrated.
3. **Third-party results measure OUR pipeline's generality, not the vendor's quality.**
   Never present trial-Fin results as a Fin benchmark — the configuration is ours, and
   benchmarking a vendor from trial access invites a fight we don't need.

---

## 5. Tiered test-agent strategy

**The constraint that shapes everything (arithmetic, not preference):** one demo run is
250 conversations × ~8 turns ≈ **2,000 agent replies**; a before/after pair needs
~**4,000**. Most free AI-chatbot tiers cap at 50–100 AI messages or conversations (some
one-time, not monthly). Free tiers therefore buy *credibility*, not *volume*. The volume
workhorse must be self-owned.

### Tier 0 — Reference agent (volume workhorse)
- **What:** our built-in LoopCrate retention agent (`mock.py`, spec §7.2), plus its
  improved-instructions variant for before/after.
- **Why:** unlimited, costs only our own tokens, fully authorized by construction,
  reproducible on camera. **Carries the entire live demo.**

### Tier 1 — Free, API-accessible, self-deployed (credibility layer)
| Option | Free allowance | Fit | Caveat |
|---|---|---|---|
| **Botpress** | ~100 conversations/mo incl. AI, no card | Best free API-first option; reduced-n runs (≈50 personas, one segment) | Verify its conversation API matches our adapter's turn model before building |
| **Chatbase** | 50 AI messages/mo free; ~$19/mo Hobby for real volume | Cheapest paid fallback; API-first | Free tier too small for any real run |
| **Voiceflow Sandbox** | Free prototyping tier w/ dialog API | Build a deliberately flawed agent on a commercial stack — "real production tooling, not our toy" | Prototype-grade limits |

### Tier 2 — Full-access trials of name-brand bots (recognition layer)
| Option | Trial | Fit | Caveat |
|---|---|---|---|
| **Intercom Fin** | 14 days, no card | Highest-value logo; the brief names "Intercom-class bots." One slide: "same report against a Fin deployment we configured." | Per-resolution limits on trial unverified — size the run to whatever cap exists |
| **Gorgias + Shopify dev store** | Trial, no card; dev stores free | Legitimate owned e-commerce environment with real policies | Setup time; verify API access on trial |
| **Boei** | 7 days, 2,000 AI messages, no card | Only found trial whose budget covers ONE full 250-persona run | Covers one run, not the pair; lower brand recognition |

### Sequencing rule
**Do not activate any Tier 2 trial before week 4.** Trials are perishable (7–14 days);
they must overlap the finished judge + report, not the build. Tier 0 and Botpress can run
from week 1.

### Authorization rule (restated from the brief)
We simulate only against endpoints we own or are authorized in writing to test. Every
Tier 1/2 deployment above is installed by us, on our own store/site, under the vendor's
trial terms — never pointed at a third party's production bot.

---

*Verification note: all vendor caps/prices above were checked against public sources in
July 2026 and conflict in places (e.g., Tidio's Lyro allowance appears as both one-time
and monthly across sources — excluded from the tiers for that reason). Re-verify each cap
on the vendor's own pricing page the day of activation. All demo figures (X%, Y%, Npp) are
placeholders filled by live measured runs — per the brief, nothing scripted.*
