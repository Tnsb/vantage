# ADR-0001: Chat-only scope for the MVP

**Status:** Accepted (MVP v0.1)

## Context
Customer-facing AI agents span chat and voice. Voice adds prosody, ASR/TTS, and turn-taking
complexity that the 4-week build cannot absorb, and the judge's input type differs.

## Decision
v1 simulates **chat agents only**. Voice is out of scope; prosody-aware judging of historical
call recordings is roadmap v2 (§14), reusing the same report layer with a new judge input type.

## Alternatives considered
- **Chat + voice from day one.** Rejected: doubles the runner/judge surface and blows the
  4-week budget.

## Consequences
- The runner, adapters, and judge all assume text turns.
- The report layer is designed to be input-type-agnostic so v2 voice can plug in without a
  redesign.
