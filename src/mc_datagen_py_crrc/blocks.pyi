"""Startup block-definition generation."""
from typing import Any, Mapping
from .project import DatagenProject

BUILTIN_PROPERTIES: set[str]

class BlockDefinition:
    id: str
    properties: Mapping[str, str]
    destroy_time: float
    explosion_resistance: float
    no_occlusion: bool
    signal_source: bool
    signal_above: tuple[str, ...]
    raw_fields: Mapping[str, Any]
    def __init__(self, id: str, properties: Mapping[str, str], destroy_time: float = ..., explosion_resistance: float = ..., no_occlusion: bool = ..., signal_source: bool = ..., signal_above: tuple[str, ...] = ..., raw_fields: Mapping[str, Any] = ...) -> None: ...
    def __post_init__(self) -> None: ...
    def to_json(self) -> dict[str, Any]: ...

def register_block(project: DatagenProject, block_id: str, *, properties: Mapping[str, str], destroy_time: float = ..., explosion_resistance: float = ..., no_occlusion: bool = ..., signal_source: bool = ..., signal_above: tuple[str, ...] | list[str] = ..., raw_fields: Mapping[str, Any] | None = ..., overwrite: bool = ...) -> BlockDefinition: ...
