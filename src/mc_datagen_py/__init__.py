"""MCDatagenPy: zero-runtime-dependency Minecraft resource generation."""
from .project import DatagenProject
from .blocks import BlockDefinition, register_block
from .behaviour import (
    Action, Behaviour, Condition, If, State, StateMachine, Transition, Value,
)
from .resources import block_model, blockstate, item_model, loot_table, recipe, tag
from .validation import validate_project

__all__ = [
    "Action", "Behaviour", "BlockDefinition", "Condition", "DatagenProject",
    "If", "State", "StateMachine", "Transition", "Value",
    "block_model", "blockstate", "item_model", "loot_table", "recipe",
    "register_block", "tag", "validate_project",
]
__version__ = "0.1.0"
