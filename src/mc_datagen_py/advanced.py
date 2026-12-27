"""Advanced raw-data nodes for custom or not-yet-wrapped Minecraft/CRRRC schemas.

Raw nodes preserve the supplied JSON structure. They are intentionally explicit:
the caller owns schema correctness, while normal project validation still checks
that the result is valid JSON.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Mapping


def _object(data: Mapping[str, Any], label: str) -> dict[str, Any]:
    if not isinstance(data, Mapping):
        raise TypeError(f"{label} must be a mapping")
    result = dict(data)
    if not isinstance(result.get("TYPE"), str) or not result["TYPE"]:
        raise ValueError(f"{label} requires a non-empty TYPE field")
    try:
        json.dumps(result, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{label} must contain JSON-compatible data: {exc}") from exc
    return result


@dataclass(frozen=True)
class RawValue:
    """An explicit raw value node, e.g. {"TYPE": "INPUT", "ID": "my_input"}."""
    data: Mapping[str, Any]

    def __post_init__(self):
        object.__setattr__(self, "data", _object(self.data, "RawValue"))

    def json(self) -> dict[str, Any]:
        return dict(self.data)


@dataclass(frozen=True)
class RawCondition:
    """An explicit condition node using the target runtime's CODEC shape."""
    data: Mapping[str, Any]

    def __post_init__(self):
        object.__setattr__(self, "data", _object(self.data, "RawCondition"))

    def json(self) -> dict[str, Any]:
        return dict(self.data)


@dataclass(frozen=True)
class RawStatement:
    """An explicit ACTION, IF, or custom statement node."""
    data: Mapping[str, Any]

    def __post_init__(self):
        object.__setattr__(self, "data", _object(self.data, "RawStatement"))

    def json(self) -> dict[str, Any]:
        return dict(self.data)


def raw_value(kind: str, **fields: Any) -> RawValue:
    return RawValue({"TYPE": kind, **fields})


def raw_condition(kind: str, **fields: Any) -> RawCondition:
    return RawCondition({"TYPE": kind, **fields})


def raw_statement(kind: str, **fields: Any) -> RawStatement:
    return RawStatement({"TYPE": kind, **fields})
