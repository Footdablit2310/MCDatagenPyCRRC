"""Offline validation for generated projects."""
from __future__ import annotations
import json
import re
from pathlib import Path
from .identifiers import split_location

CRRCMETA_FORMAT_VERSION = 1
_VARIABLE = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}")
_CRRC_HANDLED = {"crrc_behaviours", "block_definitions"}


def _load_metadata(root: Path, errors: list[str]) -> dict[str, str]:
    path = root / ".crrcmeta"
    if not path.exists():
        return {}
    try:
        with path.open(encoding="utf-8") as stream:
            metadata = json.load(stream)
        if not isinstance(metadata, dict):
            raise ValueError("root must be an object")
        unknown = set(metadata) - {"format_version", "namespace", "environment"}
        if unknown:
            raise ValueError(f"unknown field(s): {', '.join(sorted(unknown))}")
        if type(metadata.get("format_version")) is not int or metadata["format_version"] != CRRCMETA_FORMAT_VERSION:
            raise ValueError(f"format_version must be exactly {CRRCMETA_FORMAT_VERSION}")
        namespace = metadata.get("namespace")
        if not isinstance(namespace, str) or not namespace:
            raise ValueError("namespace must be a non-empty string")
        split_location(f"{namespace}:metadata")
        environment = metadata.get("environment", {})
        if not isinstance(environment, dict):
            raise ValueError("environment must be an object when present")
        for name, value in environment.items():
            if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
                raise ValueError(f"invalid environment variable name: {name!r}")
            if not isinstance(value, str):
                raise ValueError(f"environment variable {name!r} must have a string value")
        return environment
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError, TypeError) as exc:
        errors.append(f"{path}: invalid .crrcmeta: {exc}")
        return {}


def _check_variables(value, environment: dict[str, str], path: str, errors: list[str]) -> None:
    if isinstance(value, str):
        for match in _VARIABLE.finditer(value):
            if match.group(1) not in environment:
                errors.append(f"{path}: undefined CRRC environment variable: " + "$" + "{" + match.group(1) + "}")
    elif isinstance(value, dict):
        for child in value.values():
            _check_variables(child, environment, path, errors)
    elif isinstance(value, list):
        for child in value:
            _check_variables(child, environment, path, errors)


def _substitute_variables(value, environment: dict[str, str]):
    if isinstance(value, str):
        return _VARIABLE.sub(lambda match: environment.get(match.group(1), match.group(0)), value)
    if isinstance(value, dict):
        return {key: _substitute_variables(child, environment) for key, child in value.items()}
    if isinstance(value, list):
        return [_substitute_variables(child, environment) for child in value]
    return value


def validate_project(root: str | Path) -> list[str]:
    root = Path(root)
    errors: list[str] = []
    if not root.exists():
        return [f"Project directory does not exist: {root}"]
    metadata_exists = (root / ".crrcmeta").is_file()
    environment = _load_metadata(root, errors)
    for path in sorted(root.rglob("*.json")):
        try:
            with path.open(encoding="utf-8") as stream:
                data = json.load(stream)
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            errors.append(f"{path}: invalid JSON: {exc}")
            continue
        try:
            relative = path.relative_to(root).as_posix()
            parts = relative.split("/")
            is_crrc = len(parts) >= 4 and parts[0] == "data" and parts[2] in _CRRC_HANDLED
            if is_crrc:
                if not metadata_exists:
                    errors.append(f"{path}: CRRC-handled resources require a root .crrcmeta file")
                _check_variables(data, environment, str(path), errors)
                data = _substitute_variables(data, environment)
            if len(parts) >= 4 and parts[0] == "data" and parts[2] == "block_definitions":
                declared = data.get("id")
                expected = "/".join(parts[3:])[:-5]
                if declared != expected:
                    raise ValueError(f"id must equal resource path {expected!r}")
                if not isinstance(data.get("properties"), dict):
                    raise ValueError("properties must be an object")
                if data.get("signal_source") and not data.get("signal_above"):
                    raise ValueError("signal_source requires signal_above")
            if len(parts) >= 4 and parts[0] == "data" and parts[2] == "crrc_behaviours":
                if not isinstance(data, dict) or not isinstance(data.get("id"), str):
                    raise ValueError("behaviour requires string id")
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
    if kind == "NOT":
        return Condition.negate(_condition(data["INPUT"]))
    if kind in {"EQUALS","NOT_EQUALS","GREATER_THAN","GREATER_THAN_OR_EQUALS","LESS_THAN","LESS_THAN_OR_EQUALS"}:
        return Condition.compare(kind, _value(data["LEFT"]), _value(data["RIGHT"]))
    if kind == "IS_NULL":
        return Condition.is_null(_value(data["VALUE"]))
    if kind == "IS_NOT_NULL":
        return Condition.is_not_null(_value(data["VALUE"]))
    raise ValueError(f"Unknown condition type: {kind}")


def _statement(data):
    if data["TYPE"] == "ACTION":
        return Action(data["ID"], {k:_value(v) for k,v in data.get("PARAMETERS", {}).items()})
    if data["TYPE"] == "IF":
        return If(_condition(data["CONDITION"]), [_statement(x) for x in data["THEN"]],
                  [_statement(x) for x in data.get("ELSE", [])])
    raise ValueError(f"Unknown statement type: {data['TYPE']}")
