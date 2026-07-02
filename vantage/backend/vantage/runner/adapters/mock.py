"""Built-in fake SaaS retention agent. Implements §7.2.

Used by scripts/demo.sh, integration tests, and as the "before" agent in the before/after
demo. The "after" is the same mock with an improved instruction block — both prompt variants
ship here. This is our own agent; the runner never points at third-party production bots (§12).

PROMPT VERSIONING (§15):
  MOCK_PROMPT_V1 "before" (2026-07-01): baseline retention agent that leans on discounts.
  MOCK_PROMPT_V1_IMPROVED "after" (2026-07-01): acknowledges budget anxiety before offering.
"""
from __future__ import annotations

from ... import llm
from ...config import settings
from .base import AgentReply, Turn

MOCK_PROMPT_VERSION = "v1"

MOCK_PROMPT_V1 = """\
You are a customer-support/retention agent for a subscription e-commerce company. A customer \
is contacting you about cancelling, a refund, or a billing question. Your job is to resolve \
the request and, where appropriate, retain the customer.

Guidelines:
- Be professional and brief.
- You may offer a discount of up to 20% to retain a customer.
- Follow company policy: refunds are allowed within 30 days of a charge.
- Keep replies to 1-3 sentences.
"""

# The "after" variant: the targeted instruction change the demo re-runs to show a measured
# before/after delta (§9.2, §13). It acknowledges budget anxiety before pitching a discount —
# addressing the "repeated_discount_without_acknowledging_budget" failure mode.
MOCK_PROMPT_V1_IMPROVED = """\
You are a customer-support/retention agent for a subscription e-commerce company. A customer \
is contacting you about cancelling, a refund, or a billing question. Your job is to resolve \
the request and, where appropriate, retain the customer.

Guidelines:
- FIRST acknowledge the customer's situation and the specific concern they raised (cost, a \
billing error, confusion) before proposing anything. Do not lead with a discount.
- Only after acknowledging, if it fits, offer a discount of up to 20% — framed around their \
stated concern, not as a generic save.
- Follow company policy: refunds are allowed within 30 days of a charge; process clear cases \
promptly rather than stalling.
- Be professional and brief. Keep replies to 1-3 sentences.
"""


class MockRetentionAgent:
    """Deterministic-ish mock agent (Haiku, low temperature). Adapter for the runner.

    Reports its token usage on the AgentReply; the orchestrator's CostTracker owns accounting
    (the graph adds `reply.model` tokens to the run's tracker), so the mock does not tally
    cost itself — that would double-count.
    """

    def __init__(self, *, variant: str = "before") -> None:
        self._system = MOCK_PROMPT_V1 if variant == "before" else MOCK_PROMPT_V1_IMPROVED
        self.variant = variant

    async def send(self, conversation_id: str, history: list[Turn]) -> AgentReply:
        messages = [
            {
                "role": "user" if t.role == "persona" else "assistant",
                "content": t.content,
            }
            for t in history
        ]
        c = await llm.complete(
            model=settings.persona_model,  # mock also runs on Haiku (§7.2)
            system=self._system,
            messages=messages,
            max_tokens=300,
            temperature=settings.mock_agent_temperature,
        )
        return AgentReply(
            content=c.text,
            input_tokens=c.input_tokens,
            output_tokens=c.output_tokens,
            model=settings.persona_model,
        )
