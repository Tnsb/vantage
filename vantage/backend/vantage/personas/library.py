"""Loads versioned YAML persona-set definitions. Implements part of §6.4.

A persona set is a named, versioned list of PersonaSpecs. The YAML file name encodes the
version. Allocation weights on each spec control how N conversations apportion across specs.
"""
from __future__ import annotations

from pathlib import Path

import yaml

from .schema import PersonaSpec

LIBRARY_DIR = Path(__file__).parent / "library"


class PersonaSet:
    def __init__(self, name: str, version: str, specs: list[PersonaSpec]) -> None:
        self.name = name
        self.version = version
        self.specs = specs

    @property
    def dims_json(self) -> dict[str, object]:
        """Summary of the dimensions/segments in this set, stored on persona_sets (§5)."""
        return {
            "segments": sorted({s.segment for s in self.specs}),
            "specs": [s.label for s in self.specs],
        }


def load_persona_set(filename: str) -> PersonaSet:
    """Load a persona set from `personas/library/<filename>` (e.g.
    'subscription_ecom_cancellation_v1.yaml').

    The library files describe the set via `vertical` + `workflow` (with an optional explicit
    `name`); the persona-set name is derived from those when `name` is absent.
    """
    path = LIBRARY_DIR / filename
    data = yaml.safe_load(path.read_text())
    name = data.get("name") or "_".join(
        part for part in (data.get("vertical"), data.get("workflow")) if part
    ) or path.stem
    specs = [PersonaSpec(**spec) for spec in data["specs"]]
    return PersonaSet(name=name, version=data["version"], specs=specs)
