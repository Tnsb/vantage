# ADR-0006: Delegated AI buyer-agent persona (segment #7) + `kind` discriminator

**Status:** Accepted (persona library v1.1)

## Context
A board-member provocation ("what if in 12–18 months half your customers interact through their
own AI agents?") attacks Vantage's foundation: the moat is calibrated *human* behavioral
personas. If buyers increasingly delegate account tasks (cancellation, negotiation) to their own
AI agents, human psychological texture stops being what the customer's agent faces.

The architecture already supports the counter: a persona is "a goal + a behavioral policy talking
to your agent over a webhook." A delegated AI buyer-agent is a new persona spec, not a new
product — and simulating it is *easier* than simulating humans (a software agent executing a
mandate is more reproducible). It also yields a report line nobody else can show: "your agent
saves X% of humans but Y% of AI-delegated cancellations."

We add segment #7 (`delegated_ai_buyer_agent`) as **optionality, not a pivot**, and explicitly do
NOT treat the "50% in 12–18 months" figure as a forecast anywhere.

Three things the persona-library addition file could not see from outside the code, which this
ADR resolves:
1. The human base prompt hardcodes *"You are NOT an AI assistant… never reveal you are synthetic."*
   That contradicts a persona whose defining behavior is disclosing it is a delegate.
2. The sampler draws only 1–2 quirks per persona (human flavor variety). The delegate's 6 quirks
   are all-on core behaviors; subsampling would produce an incoherent agent.
3. The human affect trait-rules (e.g. `urgency > 0.7` → "you threaten to leave") inject emotion an
   AI agent doesn't have.

## Decision
- Add an optional `kind: human | ai_agent` field to `PersonaSpec` (default `human`; segments 1–6
  unchanged). It selects the renderer's base prompt **and** is the clean key for the report's
  human/AI split.
- Add `AI_AGENT_PROMPT_V1`, a separate base template for delegated buyer-agents (openly an
  assistant; courteous, emotionally inert, mandate-driven, programmatic).
- For `kind: ai_agent`: the sampler includes **all** quirks (no subsampling), and the renderer
  uses the delegate brief + quirks + a `mandate_ceiling(price_sensitivity, monthly_value_usd)`
  mapping — the human affect trait-rules are not applied.
- Reuse the five human dimensions with extreme/tight Beta values (per the addition file); no
  schema change to the dimension set. `frustration ≈ 0` also disables the human
  frustration-scaled rules automatically.
- Keep the segment `ai_delegate` in the default population (uniform allocation; ~36 of 250 at
  N=250, clears the n≥20 guard). Report-level separation (below) prevents topline dilution.

## Alternatives considered
- **Quirks-only, no `kind` field (as the addition file assumed).** Rejected: the human base
  prompt's "never reveal you are an AI" clause and the 1–2-quirk sampler would both fight the
  persona. The `kind` discriminator is the minimal clean fix and does double duty for reporting.
- **Exclude the delegate from the default run.** Deferred as a config choice; the aggregator's
  separate-row rule already prevents human-topline dilution, so uniform inclusion is fine and
  makes the demo show it.

## Consequences / follow-ups (week 2/3)
- **Judge (§8.2):** `csat_proxy` is ill-defined for a nonhuman counterparty. v1.1 decision: score
  it as the *principal's* likely satisfaction (mandate met = high), and say so in the rationale.
  Add one golden transcript for this segment (mandate-met save + mandate-failed cancellation),
  extending the golden set toward 13–14.
- **Aggregator (§9.1):** report `ai_delegate` in its **own row**, never blended into human
  toplines — this is what enables the "saves X% of humans, Y% of AI delegates" line (both figures
  illustrative until measured). The split keys off `kind`.
- **Roadmap:** one sentence, framed as optionality: "as customers increasingly delegate to their
  own AI agents, the same simulator tests agent-to-agent performance — synthetic buyer-agents are
  a persona spec, not a new platform."
