"""High-level run orchestration: seed persona samples + conversations, then execute.

Ties the persona engine (§6), DB (§5), and runner (§7) together. Used by scripts/demo.sh
and the API. Persona sampling is reproducible: seeds are derived deterministically from the
run so a run is repeatable at the *sample* level (§5).
"""
from __future__ import annotations

from pathlib import Path

from .db import repo
from .db.models import Conversation, Persona
from .personas.library import PersonaSet, load_persona_set
from .personas.sampler import allocate, sample_persona
from .runner.adapters.mock import MockRetentionAgent
from .runner.orchestrator import RunOutcome, run


async def seed_run(
    *,
    persona_set_file: str,
    n: int,
    agent_name: str,
    adapter: str = "mock",
    endpoint_url: str | None = None,
    baseline_run_id: str | None = None,
    base_seed: int = 0,
) -> tuple[str, PersonaSet]:
    """Create the agent, persona set, sampled personas, and queued conversations for a run.
    Returns (run_id, persona_set)."""
    persona_set = load_persona_set(persona_set_file)
    yaml_path = Path(__file__).parent / "personas" / "library" / persona_set_file
    yaml_source = yaml_path.read_text()

    agent = await repo.create_agent(
        name=agent_name,
        adapter=adapter,
        endpoint_url=endpoint_url,
        headers_json={},
        instructions_note="own mock agent (demo)" if adapter == "mock" else None,
    )
    pset_row = await repo.create_persona_set(
        name=persona_set.name,
        version=persona_set.version,
        yaml_source=yaml_source,
        dims_json=persona_set.dims_json,
    )
    run_row = await repo.create_run(
        agent_id=agent.id,
        persona_set_id=pset_row.id,
        n_conversations=n,
        status="queued",
        baseline_run_id=baseline_run_id,
    )

    # Allocate N conversations across specs by weight (§6.4), then sample each persona.
    specs = allocate(persona_set, n)
    personas: list[Persona] = []
    conversations: list[Conversation] = []
    for i, spec in enumerate(specs):
        seed = base_seed + i
        sample = sample_persona(spec, seed)
        persona = Persona(
            persona_set_id=pset_row.id,
            label=spec.label,
            sample_json=sample.model_dump(),
            seed=seed,
        )
        personas.append(persona)
    await repo.add_personas(personas)
    for persona in personas:
        conversations.append(Conversation(run_id=run_row.id, persona_id=persona.id))
    await repo.create_queued_conversations(conversations)
    return run_row.id, persona_set


async def execute_run(
    *,
    run_id: str,
    persona_set: PersonaSet,
    adapter_variant: str = "before",
    cost_cap_usd: float | None = None,
    on_event=None,
) -> RunOutcome:
    """Execute a seeded run against the mock agent (week 1). For webhook agents, swap the
    adapter here."""
    adapter = MockRetentionAgent(variant=adapter_variant)
    return await run(
        run_id=run_id,
        persona_set=persona_set,
        adapter=adapter,
        cost_cap_usd=cost_cap_usd,
        on_event=on_event,
    )
