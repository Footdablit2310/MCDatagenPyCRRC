"""MCDatagenPyCRRC: layered Minecraft resource generation."""
from .project import DatagenProject
from .blocks import BlockDefinition, register_block
from .behaviour import (
    Action, Behaviour, Condition, If, State, StateMachine, Transition, Value,
)
from .advanced import RawCondition, RawStatement, RawValue, raw_condition, raw_statement, raw_value
from .macros import (
    action, equals, powered, set_boolean_property, set_dual_light_status,
    set_enum_property, set_integer_property, set_triple_light_status,
    unpowered, when_powered, when_unpowered,
)
from .resources import block_model, blockstate, item_model, loot_table, recipe, tag
from .validation import validate_project

__all__ = [
    "Action", "Behaviour", "BlockDefinition", "Condition", "DatagenProject",
    "If", "RawCondition", "RawStatement", "RawValue", "State", "StateMachine",
    "Transition", "Value", "action", "block_model", "blockstate", "equals",
    "item_model", "loot_table", "powered", "raw_condition", "raw_statement",
    "raw_value", "recipe", "register_block", "set_boolean_property",
    "set_dual_light_status", "set_enum_property", "set_integer_property",
    "set_triple_light_status", "tag", "unpowered", "validate_project",
    "when_powered", "when_unpowered",
]
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
import tomllib

try:
    __version__ = version("mc_datagen_py_crrc")
except PackageNotFoundError:
    # Support importing directly from a source checkout.
    _pyproject = Path(__file__).resolve().parents[2] / "pyproject.toml"
    with _pyproject.open("rb") as _file:
        __version__ = tomllib.load(_file)["project"]["version"]
