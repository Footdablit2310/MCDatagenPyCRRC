"""Simple, reusable macros that expand to the standard behaviour builder nodes."""
from __future__ import annotations

from typing import Any, Iterable

from .behaviour import Action, Condition, Transition, Value


def _value(value: Any) -> Value:
    if isinstance(value, Value):
        return value
    if isinstance(value, bool):
        return Value.boolean(value)
    if isinstance(value, int):
        return Value.integer(value)
    if isinstance(value, float):
        return Value.decimal(value)
    if isinstance(value, str):
        return Value.string(value)
    if value is None:
        return Value.null()
    raise TypeError(f"Cannot convert {type(value).__name__} to a behaviour Value")


def powered(input_id: str = "redstone_power") -> Condition:
    """True when the selected redstone-power input is greater than zero."""
    return Condition.compare("GREATER_THAN", Value.input(input_id), Value.integer(0))


def unpowered(input_id: str = "redstone_power") -> Condition:
    """True when the selected redstone-power input is zero."""
    return Condition.compare("EQUALS", Value.input(input_id), Value.integer(0))


def equals(left: Value, right: Any) -> Condition:
    return Condition.compare("EQUALS", left, _value(right))


def action(action_id: str, /, **parameters: Any) -> Action:
    """Build an action while converting ordinary Python scalars to typed Values."""
    return Action(action_id, {key: _value(value) for key, value in parameters.items()})


def set_boolean_property(name: str, value: bool) -> Action:
    return action("set_boolean_property", property=name, value=value)


def set_enum_property(name: str, value: str) -> Action:
    return action("set_enum_property", property=name, value=value)


def set_integer_property(name: str, value: int) -> Action:
    return action("set_integer_property", property=name, value=value)


def set_dual_light_status(value: str, property_name: str = "dual_light_status") -> Action:
    """Set a CRRRC DualLightStatus property."""
    return set_enum_property(property_name, value)


def set_triple_light_status(value: str, property_name: str = "triple_light_status") -> Action:
    """Set a CRRRC TripleLightStatus property."""
    return set_enum_property(property_name, value)


def when_powered(
    target: str,
    actions: Iterable[Any] = (),
    *,
    input_id: str = "redstone_power",
    timeout_ticks: int | None = None,
) -> Transition:
    return Transition(target, powered(input_id), actions, timeout_ticks)


def when_unpowered(
    target: str,
    actions: Iterable[Any] = (),
    *,
    input_id: str = "redstone_power",
    timeout_ticks: int | None = None,
) -> Transition:
    return Transition(target, unpowered(input_id), actions, timeout_ticks)
