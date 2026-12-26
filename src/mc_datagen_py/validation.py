"""Offline validation for generated projects."""
from __future__ import annotations
import json
from pathlib import Path
from .identifiers import split_location

def validate_project(root: str | Path) -> list[str]:
    root = Path(root)
    errors: list[str] = []
    if not root.exists(): return [f"Project directory does not exist: {root}"]
    for path in sorted(root.rglob("*.json")):
        try:
            with path.open(encoding="utf-8") as stream: data = json.load(stream)
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            errors.append(f"{path}: invalid JSON: {exc}")
            continue
        try:
            relative = path.relative_to(root).as_posix()
            parts = relative.split("/")
            if len(parts) >= 4 and parts[0] == "data" and parts[2] == "block_definitions":
                namespace = parts[1]
                declared = data.get("id")
                expected = "/".join(parts[3:])[:-5]
                if declared != expected: raise ValueError(f"id must equal resource path {expected!r}")
                if not isinstance(data.get("properties"), dict): raise ValueError("properties must be an object")
                if data.get("signal_source") and not data.get("signal_above"): raise ValueError("signal_source requires signal_above")
            if len(parts) >= 4 and parts[0] == "data" and parts[2] == "crrc_behaviours":
                if not isinstance(data, dict) or not isinstance(data.get("id"), str): raise ValueError("behaviour requires string id")
                split_location(data["id"])
                _validate_behaviour(data)
        except (ValueError, TypeError, KeyError) as exc:
            errors.append(f"{path}: {exc}")
    return errors

def _validate_behaviour(root: dict):
    from .behaviour import Behaviour, State, StateMachine, Transition, Condition, Value, Action, If
    machines = []
    for m in root.get("state_machines", []):
        states = []
        for s in m["states"]:
            transitions = []
            for t in s.get("transitions", []):
                transitions.append(Transition(t["target"], _condition(t["condition"]),
                    [_statement(x) for x in t.get("actions", [])], t.get("timeout_ticks")))
            states.append(State(s["id"], transitions))
        machines.append(StateMachine(m["id"], m["initial_state"], states))
    Behaviour(root["id"], on_tick=[_statement(x) for x in root.get("on_tick", [])],
              on_neighbour_changed=[_statement(x) for x in root.get("on_neighbour_changed", [])],
              state_machines=machines)

def _value(data):
    kind = data["TYPE"]
    return Value.input(data["ID"]) if kind == "INPUT" else Value.null() if kind == "NULL" else Value(kind, data.get("VALUE"))

def _condition(data):
    kind = data["TYPE"]
    if kind in {"AND","OR","XOR","NAND","NOR","XNOR"}:
        return Condition.logical(kind, _condition(data["A"]), _condition(data["B"]))
    if kind == "NOT": return Condition.negate(_condition(data["INPUT"]))
    if kind in {"EQUALS","NOT_EQUALS","GREATER_THAN","GREATER_THAN_OR_EQUALS","LESS_THAN","LESS_THAN_OR_EQUALS"}:
        return Condition.compare(kind, _value(data["LEFT"]), _value(data["RIGHT"]))
    if kind == "IS_NULL": return Condition.is_null(_value(data["VALUE"]))
    if kind == "IS_NOT_NULL": return Condition.is_not_null(_value(data["VALUE"]))
    raise ValueError(f"Unknown condition type: {kind}")

def _statement(data):
    if data["TYPE"] == "ACTION":
        return Action(data["ID"], {k:_value(v) for k,v in data.get("PARAMETERS", {}).items()})
    if data["TYPE"] == "IF":
        return If(_condition(data["CONDITION"]), [_statement(x) for x in data["THEN"]],
                  [_statement(x) for x in data.get("ELSE", [])])
    raise ValueError(f"Unknown statement type: {data['TYPE']}")
