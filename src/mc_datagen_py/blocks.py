"""Startup block-definition generation for CRRRC-compatible loaders."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Mapping
from .identifiers import split_location
from .project import DatagenProject

BUILTIN_PROPERTIES = {
    "facing", "horizontal_facing", "powered", "has_barrier",
    "dual_light_status", "triple_light_status"
}

@dataclass(frozen=True)
class BlockDefinition:
    id: str
    properties: Mapping[str, str]
    destroy_time: float = 3.0
    explosion_resistance: float = 5.0
    no_occlusion: bool = True
    signal_source: bool = False
    signal_above: tuple[str, ...] = ()
    raw_fields: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        namespace, path = split_location(self.id)
        object.__setattr__(self, "id", f"{namespace}:{path}")
        if self.destroy_time < 0 or self.explosion_resistance < 0:
            raise ValueError("destroy_time and explosion_resistance must be non-negative")
        if self.signal_source and not self.signal_above:
            raise ValueError("signal_source requires at least one signal_above block ID")
        for key, value in self.properties.items():
            if not key or not isinstance(value, str):
                raise ValueError("Property names and default values must be non-empty strings")
        for block_id in self.signal_above:
            split_location(block_id, default_namespace=namespace)

    def to_json(self) -> dict:
        namespace, path = self.id.split(":",  1)
        result = {
            "id": path,
            "destroy_time": self.destroy_time,
            "explosion_resistance": self.explosion_resistance,
            "no_occlusion": self.no_occlusion,
            "properties": dict(self.properties),
        }
        if self.signal_source:
            result["signal_source"] = True
            result["signal_above"] = ",".join(
                f"{ns}:{p}" for ns, p in (split_location(v, default_namespace=namespace) for v in self.signal_above)
            )
        for key, value in self.raw_fields.items():
            if key in {"id", "properties"}:
                raise ValueError(f"raw_fields cannot replace reserved block field {key!r}")
            result[key] = value
        return result

def register_block(project: DatagenProject, block_id: str, *,
                   properties: Mapping[str, str], destroy_time: float = 3.0,
                   explosion_resistance: float = 5.0, no_occlusion: bool = True,
                   signal_source: bool = False, signal_above: tuple[str, ...] | list[str] = (),
                   raw_fields: Mapping[str, Any] | None = None,
                   overwrite: bool = False) -> BlockDefinition:
    """Declare a block for the Java startup registry and write its immutable definition.

    This writes JSON only. The NeoForge mod must register the Java Block, BlockItem,
    BlockEntity and renderer implementations before registry freeze.
    """
    namespace, path = split_location(block_id, default_namespace=project.namespace)
    full_id = f"{namespace}:{path}"
    if full_id in project._registered_blocks:
        raise ValueError(f"Block already registered in this project: {full_id}")
    definition = BlockDefinition(full_id, dict(properties), destroy_time, explosion_resistance,
                                 no_occlusion, signal_source, tuple(signal_above), dict(raw_fields or {}))
    project.write_data("block_definitions", full_id, definition.to_json(), overwrite=overwrite)
    project._registered_blocks.add(full_id)
    return definition
