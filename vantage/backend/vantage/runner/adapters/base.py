"""Target-agent adapter protocol. Implements §7.2.

An adapter is how the runner talks to the customer's agent under test. `send` takes the
conversation so far (persona + agent turns) and returns the agent's next reply.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass
class Turn:
    role: str  # 'persona' | 'agent'
    content: str


@dataclass
class AgentReply:
    content: str
    input_tokens: int = 0
    output_tokens: int = 0
    model: str | None = None  # set when the adapter itself calls an LLM (mock)


class AgentAdapter(Protocol):
    async def send(self, conversation_id: str, history: list[Turn]) -> AgentReply: ...
