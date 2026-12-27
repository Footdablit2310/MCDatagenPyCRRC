# MCDatagenPy

A zero-runtime-dependency Python library for generating Minecraft JSON resources and CRRRC behaviour definitions. It supports two compatible authoring layers:

- **Simple API:** built-in macros and typed helpers for common operations.
- **Advanced API:** raw CODEC-shaped nodes and raw resource fields for exact control.
- **Mixed projects:** use either layer in the same behaviour, block definition, or resource pack.

Targets Minecraft 1.21.1 conventions. Python 3.13+ is supported. Runtime library code uses only the Python standard library.

## Install

MCDatagenPy is currently distributed from this repository; PyPI publishing is not configured yet.

Install the project directly from a local checkout:

```bash
python -m pip install .
```

To install a locally built wheel:

```bash
python -m pip install dist/mc_datagen_py_crrc-${version}-py3-none-any.whl
```

After the package is published to PyPI, installation will be:

```bash
python -m pip install mc_datagen_py_crrc
```

## CRRC datapack metadata

A project that writes CRRRC-handled data automatically creates a `.crrcmeta` file at the project/datapack root. It is JSON despite its custom extension.

```python
from mc_datagen_py_crrc import DatagenProject

project = DatagenProject(
    "src/main/resources",
    "my_railway",
    environment={
        "MOD_ID": "my_railway",
        "SIGNAL_VERSION": "2",
    },
)
```

The resulting root-level metadata is:

```json
{
  "format_version": 1,
  "namespace": "my_railway",
  "environment": {
    "MOD_ID": "my_railway",
    "SIGNAL_VERSION": "2"
  }
}
```

The `environment` field is optional. When no variables are supplied, it is omitted:

```json
{
  "format_version": 1,
  "namespace": "my_railway"
}
```

The Java reader's supported metadata format version is currently exactly `1`. CRRC-handled JSON string values can reference variables using `${MOD_ID}`. Vanilla-handled resource files are not interpolated. MCDatagenPy validation reports references to undefined variables in CRRC behaviour and block-definition JSON.

You can explicitly write metadata with `project.write_metadata(overwrite=True)` if you need to update an existing root file.

## The two layers

### Simple: macros for common patterns

Macros expand into the same typed nodes used by the normal behaviour builder.

```python
from mc_datagen_py_crrc import (
    Action, Behaviour, DatagenProject, State, StateMachine,
    set_dual_light_status, when_powered, when_unpowered,
)

project = DatagenProject("src/main/resources", "my_railway")

program = Behaviour(
    "my_railway:warning_signal",
    state_machines=[
        StateMachine("signal", "off", [
            State("off", [
                when_powered("left_on", [
                    set_dual_light_status("left_light_on"),
                ]),
            ]),
            State("left_on", [
                when_unpowered("off", [
                    set_dual_light_status("both_off"),
                ]),
            ]),
        ]),
    ],
)
program.write(project)
```

Available macros include:

- `powered()` / `unpowered()`: redstone-power conditions.
- `when_powered()` / `when_unpowered()`: common transitions.
- `action()`: build an action while converting Python scalar parameters to typed values.
- `set_boolean_property()`, `set_enum_property()`, `set_integer_property()`.
- `set_dual_light_status()` / `set_triple_light_status()`: shared CRRRC status-property helpers.

Macros do not add new runtime behaviour. They expand to ordinary condition, transition, and action nodes.

### Advanced: raw CODEC-shaped nodes

Use raw nodes when a runtime feature is not covered by a typed helper, or when you need to express an exact custom schema.

```python
from mc_datagen_py_crrc import (
    Behaviour, DatagenProject, RawCondition, RawStatement, RawValue,
    State, StateMachine, Transition,
)

project = DatagenProject("src/main/resources", "my_railway")

custom_input = RawValue({
    "TYPE": "INPUT",
    "ID": "my_custom_sensor",
})
custom_condition = RawCondition({
    "TYPE": "GREATER_THAN",
    "LEFT": custom_input.json(),
    "RIGHT": {"TYPE": "INTEGER", "VALUE": 4},
})
custom_action = RawStatement({
    "TYPE": "ACTION",
    "ID": "my_registered_action",
    "PARAMETERS": {
        "mode": {"TYPE": "STRING", "VALUE": "caution"},
        "strength": {"TYPE": "DECIMAL", "VALUE": 0.75},
    },
})

Behaviour(
    "my_railway:custom_signal",
    state_machines=[
        StateMachine("signal", "idle", [
            State("idle", [
                Transition("caution", custom_condition, [custom_action]),
            ]),
            State("caution"),
        ]),
    ],
).write(project)
```

Raw nodes are passed through as JSON. MCDatagenPy checks that they are JSON-compatible and contain a non-empty `TYPE`, but it cannot prove that a custom node matches your Java CODEC or that its action/input ID is registered. The mod remains responsible for runtime validation.

### Mix simple and advanced in the same behaviour

A state machine can combine macro-generated transitions/actions with raw conditions or statements. Both layers serialize into the same JSON format.

```python
from mc_datagen_py_crrc import (
    Behaviour, DatagenProject, RawCondition, RawStatement,
    State, StateMachine, Transition, when_unpowered,
    set_dual_light_status,
)

project = DatagenProject("src/main/resources", "my_railway")

custom_sensor = RawCondition({
    "TYPE": "EQUALS",
    "LEFT": {"TYPE": "INPUT", "ID": "cabinet_sensor"},
    "RIGHT": {"TYPE": "BOOLEAN", "VALUE": True},
})
custom_action = RawStatement({
    "TYPE": "ACTION",
    "ID": "write_diagnostic",
    "PARAMETERS": {"code": {"TYPE": "STRING", "VALUE": "CABINET_OPEN"}},
})

Behaviour(
    "my_railway:hybrid_signal",
    state_machines=[
        StateMachine("signal", "active", [
            State("active", [
                when_unpowered("off", [set_dual_light_status("both_off")]),
                Transition("diagnostic", custom_sensor, [custom_action]),
            ]),
            State("diagnostic"),
            State("off"),
        ]),
    ],
).write(project)
```

## Block registration boundary

`register_block()` writes `data/<namespace>/block_definitions/<path>.json`. It declares the block for a CRRRC-style startup definition loader; it does **not** create a Java class or register a Minecraft object itself.

Simple fields can be passed as normal arguments. Advanced fields can be mixed in with `raw_fields`:

```python
from mc_datagen_py_crrc import DatagenProject, register_block

project = DatagenProject("src/main/resources", "my_railway")
register_block(
    project,
    "my_railway:warning_signal",
    properties={"facing": "north", "powered": "false"},
    raw_fields={
        "signal_source": True,
        "signal_above": "my_railway:azd71",
        "custom_render_group": "signals",
    },
)
```

The raw fields cannot replace the generated `id` or `properties`. The NeoForge mod must register Java Block, BlockItem, BlockEntity, renderer, property types and creative-tab entries before registry freeze.

Block definitions are immutable startup configuration. The CRRRC loader discovers them before `RegisterEvent`; changing them requires restarting the game. Do not apply them from a datapack reload listener.

## Resource generation

Convenience helpers cover common files:

- `blockstate(project, id, variants)`
- `block_model(project, id, parent=..., textures=..., elements=...)`
- `item_model(project, id, parent=...)`
- `recipe(project, id, definition)`
- `loot_table(project, id, definition)`
- `tag(project, registry, id, values, replace=False)`

Recipe, loot-table, tag, model-element, and variant payloads accept raw JSON-compatible Python data. This keeps the library usable with vanilla and modded schemas without pretending to validate every Minecraft extension.

All writers refuse to overwrite existing files unless `overwrite=True`. JSON writes are UTF-8, deterministic, and atomic.

## Validation

```bash
mc-datagen-py-crrc validate src/main/resources
# or
python -m mc_datagen_py_crrc.cli validate src/main/resources
```

Validation parses every JSON file, checks `.crrcmeta` when present, validates variable references in CRRRC-handled files, checks block-definition resource IDs and required fields, and validates the typed CRRRC behaviour structure. Raw advanced nodes are checked for JSON compatibility and basic shape only; their schema must be validated by the target mod.

## Generated layout

- `.crrcmeta` (datapack root)
- `assets/<namespace>/blockstates/<path>.json`
- `assets/<namespace>/models/block/<path>.json`
- `assets/<namespace>/models/item/<path>.json`
- `data/<namespace>/block_definitions/<path>.json`
- `data/<namespace>/crrc_behaviours/<path>.json`
- `data/<namespace>/recipe/<path>.json`
- `data/<namespace>/loot_table/<path>.json`
- `data/<namespace>/tags/<registry>/<path>.json`
