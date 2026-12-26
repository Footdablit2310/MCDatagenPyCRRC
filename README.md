# MCDatagenPy

A zero-runtime-dependency Python library for generating and validating Minecraft JSON resources. It targets Minecraft 1.21.1 conventions and includes a typed builder for the CRRRC behaviour CODECs.

Python 3.13+ is supported. The library itself uses only the standard library.

## Install

```bash
python -m pip install .
```

## Quick start

```python
from mc_datagen_py import DatagenProject, register_block, block_model, item_model, blockstate

project = DatagenProject("src/main/resources", "my_railway")
register_block(
    project, "my_railway:warning_signal",
    properties={"facing": "north", "powered": "false", "dual_light_status": "both_off"},
)
block_model(project, "my_railway:warning_signal", parent="minecraft:block/cube_all",
            textures={"all": "my_railway:block/warning_signal"})
item_model(project, "my_railway:warning_signal", parent="my_railway:block/warning_signal")
blockstate(project, "my_railway:warning_signal", {
    "facing=north": {"model": "my_railway:block/warning_signal"},
})
```

## Block registration boundary

`register_block()` writes `data/<namespace>/block_definitions/<path>.json`. It declares the block for the CRRRC-style startup definition loader; it does **not** create a Java class or register a Minecraft object itself. The NeoForge mod must register its generic/specialized Java Block, BlockItem, BlockEntity, renderer, property types and creative-tab entries before registry freeze.

Block definitions are immutable startup configuration. The CRRRC loader discovers them before `RegisterEvent`; changing them requires restarting the game. Do not apply them from a datapack reload listener.

## Behaviour builder

The generated shape matches CRRRC's `BehaviourDefinition`, `StateMachineDefinition`, `Statement`, `Condition` and `ConditionValue` CODECs. Actions and inputs are identifiers implemented and registered by Java; JSON cannot provide executable code.

```python
from mc_datagen_py import *

powered = Condition.compare("GREATER_THAN", Value.input("redstone_power"), Value.integer(0))
unpowered = Condition.compare("EQUALS", Value.input("redstone_power"), Value.integer(0))

program = Behaviour(
    "my_railway:warning_signal",
    state_machines=[
        StateMachine("signal", "off", [
            State("off", [Transition("left_on", powered, [
                Action("set_enum_property", {
                    "property": Value.string("dual_light_status"),
                    "value": Value.string("left_light_on"),
                }),
            ])]),
            State("left_on", [Transition("off", unpowered, [
                Action("set_enum_property", {
                    "property": Value.string("dual_light_status"),
                    "value": Value.string("both_off"),
                }),
            ])]),
        ]),
    ],
)
program.write(project)
```

The first matching transition wins. A transition with `timeout_ticks` is time-triggered by the runtime; its condition is still serialized because that is the current runtime contract.

## Resource helpers

- `blockstate(project, id, variants)`
- `block_model(project, id, parent=..., textures=..., elements=...)`
- `item_model(project, id, parent=...)`
- `recipe(project, id, definition)`
- `loot_table(project, id, definition)`
- `tag(project, registry, id, values, replace=False)`

Recipe, loot-table and tag payloads are passed through as JSON data so callers can use vanilla or modded schemas without the library imposing an incomplete schema.

All writers refuse to overwrite existing files unless `overwrite=True`. JSON writes are UTF-8, deterministic, and atomic.

## Validation

```bash
mc-datagen-py validate src/main/resources
# or
python -m mc_datagen_py.cli validate src/main/resources
```

Validation parses every JSON file, checks block-definition resource IDs and required fields, and validates CRRRC behaviour structure, initial states, transition targets, and supported condition/statement types. It cannot verify Java-registered action/input IDs or mod-specific property names unless the caller supplies those registries to `Behaviour.validate()`.

## Layout

Generated paths follow Minecraft conventions:

- `assets/<namespace>/blockstates/<path>.json`
- `assets/<namespace>/models/block/<path>.json`
- `assets/<namespace>/models/item/<path>.json`
- `data/<namespace>/block_definitions/<path>.json`
- `data/<namespace>/crrc_behaviours/<path>.json`
- `data/<namespace>/recipe/<path>.json`
- `data/<namespace>/loot_table/<path>.json`
- `data/<namespace>/tags/<registry>/<path>.json`
