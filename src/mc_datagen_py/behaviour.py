"""Typed builder for CRRRC's NeoForge 1.21.1 behaviour CODECs."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Iterable
from .identifiers import split_location
from .advanced import RawCondition, RawStatement, RawValue
from .project import DatagenProject

MAX_DEPTH = 32
MAX_STATEMENTS = 512
BINARY = {"AND", "OR", "XOR", "NAND", "NOR", "XNOR"}
COMPARE = {"EQUALS", "NOT_EQUALS", "GREATER_THAN", "GREATER_THAN_OR_EQUALS", "LESS_THAN", "LESS_THAN_OR_EQUALS"}

@dataclass(frozen=True)
class Value:
    type: str
    value: Any = None
    @staticmethod
    def boolean(value: bool): return Value("BOOLEAN", value)
    @staticmethod
    def integer(value: int): return Value("INTEGER", value)
    @staticmethod
    def decimal(value: float): return Value("DECIMAL", value)
    @staticmethod
    def string(value: str): return Value("STRING", value)
    @staticmethod
    def null(): return Value("NULL")
    @staticmethod
    def input(identifier: str):
        if not isinstance(identifier, str) or not identifier: raise ValueError("Input ID must be non-empty")
        return Value("INPUT", identifier)
    def json(self) -> dict:
        if self.type == "NULL": return {"TYPE": "NULL"}
        if self.type == "INPUT": return {"TYPE": "INPUT", "ID": self.value}
        if self.type == "BOOLEAN" and not isinstance(self.value, bool): raise TypeError("BOOLEAN value must be bool")
        if self.type == "INTEGER" and (not isinstance(self.value, int) or isinstance(self.value, bool)): raise TypeError("INTEGER value must be int")
        if self.type == "DECIMAL" and (not isinstance(self.value, (int, float)) or isinstance(self.value, bool) or not __import__("math").isfinite(self.value)): raise ValueError("DECIMAL value must be finite")
        if self.type == "STRING" and not isinstance(self.value, str): raise TypeError("STRING value must be str")
        if self.type not in {"BOOLEAN", "INTEGER", "DECIMAL", "STRING"}: raise ValueError(f"Unknown value type: {self.type}")
        return {"TYPE": self.type, "VALUE": self.value}

@dataclass(frozen=True)
class Condition:
    type: str
    fields: dict[str, Any]
    @staticmethod
    def logical(kind: str, a: "Condition", b: "Condition"):
        if kind not in BINARY: raise ValueError(f"Unsupported binary condition: {kind}")
        return Condition(kind, {"A": a, "B": b})
    @staticmethod
    def negate(value: "Condition"): return Condition("NOT", {"INPUT": value})
    @staticmethod
    def compare(kind: str, left: Value | RawValue, right: Value | RawValue):
        if kind not in COMPARE: raise ValueError(f"Unsupported comparison: {kind}")
        return Condition(kind, {"LEFT": left, "RIGHT": right})
    @staticmethod
    def is_null(value: Value | RawValue): return Condition("IS_NULL", {"VALUE": value})
    @staticmethod
    def is_not_null(value: Value | RawValue): return Condition("IS_NOT_NULL", {"VALUE": value})
    def json(self) -> dict:
        return {"TYPE": self.type, **{k: _json_node(v) for k, v in self.fields.items()}}

@dataclass(frozen=True)
class Action:
    id: str
    parameters: dict[str, Value] = field(default_factory=dict)
    def json(self):
        result = {"TYPE": "ACTION", "ID": self.id}
        if self.parameters: result["PARAMETERS"] = {k:_json_node(v) for k,v in self.parameters.items()}
        return result

@dataclass(frozen=True)
class If:
    condition: Condition
    then: tuple[Any, ...]
    otherwise: tuple[Any, ...] = ()
    def __init__(self, condition: Condition, then: Iterable[Any], otherwise: Iterable[Any] = ()):
        object.__setattr__(self, "condition", condition)
        object.__setattr__(self, "then", tuple(then))
        object.__setattr__(self, "otherwise", tuple(otherwise))
    def json(self):
        result = {"TYPE":"IF", "CONDITION":self.condition.json(),
                  "THEN":[statement_json(x) for x in self.then]}
        if self.otherwise: result["ELSE"] = [statement_json(x) for x in self.otherwise]
        return result

def _json_node(value: Any) -> Any:
    if hasattr(value, "json") and callable(value.json):
        return value.json()
    if isinstance(value, dict):
        return {key: _json_node(child) for key, child in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_node(child) for child in value]
    return value


def statement_json(statement: Any) -> dict:
    if not isinstance(statement, (Action, If, RawStatement)):
        raise TypeError(f"Unsupported statement: {statement!r}")
    return statement.json()

@dataclass(frozen=True)
class Transition:
    target: str
    condition: Condition
    actions: tuple[Any, ...] = ()
    timeout_ticks: int | None = None
    def __init__(self, target: str, condition: Condition, actions: Iterable[Any] = (), timeout_ticks: int | None = None):
        if not target: raise ValueError("Transition target cannot be blank")
        if timeout_ticks is not None and timeout_ticks < 0: raise ValueError("timeout_ticks cannot be negative")
        object.__setattr__(self, "target", target)
        object.__setattr__(self, "condition", condition)
        object.__setattr__(self, "actions", tuple(actions))
        object.__setattr__(self, "timeout_ticks", timeout_ticks)
    def json(self):
        result = {"target":self.target, "condition":self.condition.json()}
        if self.actions: result["actions"] = [statement_json(x) for x in self.actions]
        if self.timeout_ticks is not None: result["timeout_ticks"] = self.timeout_ticks
        return result

@dataclass(frozen=True)
class State:
    id: str
    transitions: tuple[Transition, ...] = ()
    def __init__(self, id: str, transitions: Iterable[Transition] = ()):
        object.__setattr__(self, "id", id)
        object.__setattr__(self, "transitions", tuple(transitions))
    def json(self): return {"id":self.id, "transitions":[x.json() for x in self.transitions]}

@dataclass(frozen=True)
class StateMachine:
    id: str
    initial_state: str
    states: tuple[State, ...]
    def __init__(self, id: str, initial_state: str, states: Iterable[State]):
        states = tuple(states)
        ids = [s.id for s in states]
        if not id or not initial_state: raise ValueError("Machine ID and initial state are required")
        if not states or len(states) > 128: raise ValueError("A state machine must contain 1..128 states")
        if len(ids) != len(set(ids)): raise ValueError(f"Duplicate state in machine {id}")
        if initial_state not in ids: raise ValueError(f"Initial state {initial_state!r} is not declared")
        if any(len(state.transitions) > 128 for state in states):
            raise ValueError("A state may contain at most 128 transitions")
        known = set(ids)
        for state in states:
            for transition in state.transitions:
                if transition.target not in known:
                    raise ValueError(f"State {state.id!r} targets missing state {transition.target!r}")
        object.__setattr__(self, "id", id)
        object.__setattr__(self, "initial_state", initial_state)
        object.__setattr__(self, "states", states)
    def json(self): return {"id":self.id, "initial_state":self.initial_state, "states":[s.json() for s in self.states]}

@dataclass(frozen=True)
class Behaviour:
    id: str
    on_tick: tuple[Any, ...] = ()
    on_neighbour_changed: tuple[Any, ...] = ()
    state_machines: tuple[StateMachine, ...] = ()
    def __init__(self, id: str, *, on_tick: Iterable[Any] = (), on_neighbour_changed: Iterable[Any] = (),
                 state_machines: Iterable[StateMachine] = ()):
        split_location(id)
        object.__setattr__(self, "id", id)
        object.__setattr__(self, "on_tick", tuple(on_tick))
        object.__setattr__(self, "on_neighbour_changed", tuple(on_neighbour_changed))
        object.__setattr__(self, "state_machines", tuple(state_machines))
        self.validate()
    def to_json(self):
        result = {"id":self.id}
        if self.on_tick: result["on_tick"] = [statement_json(x) for x in self.on_tick]
        if self.on_neighbour_changed: result["on_neighbour_changed"] = [statement_json(x) for x in self.on_neighbour_changed]
        if self.state_machines: result["state_machines"] = [m.json() for m in self.state_machines]
        return result
    def validate(self, *, known_inputs: set[str] | None = None, known_actions: set[str] | None = None):
        machines = self.state_machines
        if len(machines) > 32: raise ValueError("A behaviour may contain at most 32 state machines")
        if len({m.id for m in machines}) != len(machines): raise ValueError("Duplicate state-machine ID")
        for statements in (self.on_tick, self.on_neighbour_changed):
            if len(statements) > MAX_STATEMENTS: raise ValueError(f"A statement list may contain at most {MAX_STATEMENTS} entries")
            counter = [0]
            for statement in statements: _validate_statement(statement, 1, counter)
        for machine in machines:
            for state in machine.states:
                for transition in state.transitions:
                    _validate_condition(transition.condition, 1)
                    if len(transition.actions) > MAX_STATEMENTS: raise ValueError("Too many transition actions")
                    counter = [0]
                    for action in transition.actions: _validate_statement(action, 1, counter)
        if known_inputs is not None or known_actions is not None:
            for input_id in _input_references(self.to_json()):
                if known_inputs is not None and not (input_id in known_inputs or input_id.startswith(("variable:", "timer_remaining:"))):
                    raise ValueError(f"Unknown behaviour input: {input_id}")
            for action_id in _action_references(self.to_json()):
                if known_actions is not None and action_id not in known_actions:
                    raise ValueError(f"Unknown behaviour action: {action_id}")
        return self

    def write(self, project: DatagenProject, *, overwrite: bool = False):
        return project.write_data("crrc_behaviours", self.id, self.to_json(), overwrite=overwrite)

def _validate_condition(condition: Condition | RawCondition, depth: int):
    if depth > MAX_DEPTH: raise ValueError(f"Condition nesting exceeds {MAX_DEPTH}")
    if isinstance(condition, RawCondition):
        condition.json()
        return
    if not isinstance(condition, Condition):
        raise TypeError(f"Invalid condition: {condition!r}")
    if condition.type in BINARY:
        _validate_condition(condition.fields["A"], depth+1); _validate_condition(condition.fields["B"], depth+1)
    elif condition.type == "NOT": _validate_condition(condition.fields["INPUT"], depth+1)
    elif condition.type in COMPARE or condition.type in {"IS_NULL","IS_NOT_NULL"}:
        for value in condition.fields.values():
            _json_node(value)
    else: raise ValueError(f"Unknown condition type: {condition.type}")

def _validate_statement(statement: Any, depth: int, counter: list[int]):
    if depth > MAX_DEPTH: raise ValueError(f"Statement nesting exceeds {MAX_DEPTH}")
    counter[0] += 1
    if counter[0] > MAX_STATEMENTS: raise ValueError(f"Statement tree exceeds {MAX_STATEMENTS} nodes")
    if isinstance(statement, If):
        _validate_condition(statement.condition, depth+1)
        for child in (*statement.then, *statement.otherwise): _validate_statement(child, depth+1, counter)
    elif isinstance(statement, RawStatement):
        statement.json()
    elif isinstance(statement, Action):
        if not statement.id: raise ValueError("Action ID cannot be blank")
        for name, value in statement.parameters.items():
            if not name: raise ValueError("Action parameter name cannot be blank")
            _json_node(value)
    else: raise TypeError(f"Invalid statement: {statement!r}")

def _input_references(value: Any):
    if isinstance(value, dict):
        if value.get("TYPE") == "INPUT": yield value["ID"]
        for child in value.values(): yield from _input_references(child)
    elif isinstance(value, list):
        for child in value: yield from _input_references(child)

def _action_references(value: Any):
    if isinstance(value, dict):
        if value.get("TYPE") == "ACTION": yield value["ID"]
        for child in value.values(): yield from _action_references(child)
    elif isinstance(value, list):
        for child in value: yield from _action_references(child)
