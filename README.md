# MCDatagenPyCRRC

A zero-runtime-dependency Python library for generating Minecraft JSON resources and CRRRC behaviour definitions. It supports two compatible authoring layers:

- **Simple API:** built-in macros and typed helpers for common operations.
- **Advanced API:** raw CODEC-shaped nodes and raw resource fields for exact control.
- **Mixed projects:** use either layer in the same behaviour, block definition, or resource pack.

Targets Minecraft 1.21.1 conventions. Python 3.13+ is supported. Runtime library code uses only the Python standard library.

## Install

Install from a local checkout:

```bash
python -m pip install .
```

To build and install a wheel:

```bash
python -m pip install build
python -m build
python -m pip install dist/*.whl
```

A manual GitHub Actions workflow is configured for PyPI trusted publishing. Until the first successful PyPI publication, install from the repository or a locally built wheel.

## CRRC datapack metadata

A project that writes CRRC-handled data automatically creates a `.crrcmeta` file at the project/datapack root. It is JSON despite its custom extension.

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

The generated root metadata is:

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

Both `format_version` and `namespace` are required. The Java reader validates `namespace`; actual resource namespaces still come from the `data/<namespace>/` directory and are not rewritten by metadata. The `environment` object is optional and is omitted when empty:

```json
{
  "format_version": 1,
  "namespace": "my_railway"
}
```

The Java reader currently supports exactly `format_version: 1`. Environment names must match `[A-Za-z_][A-Za-z0-9_]*`, and every value must be a string.

Use `${NAME}` inside JSON string values in CRRC-handled resources. The current CRRC-handled folders are:

- `data/<namespace>/block_definitions/`
- `data/<namespace>/crrc_behaviours/`

Substitution is recursive through objects and arrays. It changes string values only; JSON object keys and numbers, booleans, and null values are untouched. A reference to an undefined variable is an error. Vanilla-handled resources (recipes, loot tables, tags, models, blockstates, textures, and language files) are not interpolated.

The library creates metadata automatically when `write_data()`, `Behaviour.write()`, or `register_block()` writes a CRRC-handled resource. You can also call `project.write_metadata(overwrite=True)` explicitly. See the Java mod's [CRRC metadata reference](https://github.com/Footdablit2310/CreateRealistcRRCS-feature-experimental/blob/main/docs/crrcmeta.md) for the reader-side format contract.

## The two authoring layers

### Simple API: macros for common patterns

Macros expand into the same typed nodes used by the normal behaviour builder.

```python
from mc_datagen_py_crrc import (
    Behaviour, DatagenProject, State, StateMachine,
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

Available macros:

- `powered(input_id="redstone_power")` / `unpowered(input_id="redstone_power")`.
- `when_powered(target, actions=..., input_id="redstone_power", timeout_ticks=None)` and `when_unpowered(...)`.
- `equals(left, right)` for equality conditions.
- `action(action_id, **parameters)` to build an action while converting Python scalar parameters to typed values.
- `set_boolean_property()`, `set_enum_property()`, and `set_integer_property()`.
- `set_dual_light_status()` and `set_triple_light_status()`.

These are authoring conveniences, not additional Java runtime features. The referenced input and action IDs must exist in the target mod. In particular, the current CRRC Java runtime registers `set_boolean_property` and `set_enum_property`, but does not currently register `set_integer_property`; that helper requires a target mod that implements the matching action.

### Advanced API: raw CODEC-shaped nodes

Use raw nodes when you need an input, condition, action, or value shape not covered by a typed helper.

```python
from mc_datagen_py_crrc import (
    Behaviour, DatagenProject, RawCondition, RawStatement, RawValue,
    State, StateMachine, Transition,
)

project = DatagenProject("src/main/resources", "my_railway")

custom_input = RawValue({"TYPE": "INPUT", "ID": "my_custom_sensor"})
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

Raw nodes preserve the supplied JSON structure. MCDatagenPyCRRC checks JSON compatibility and a non-empty `TYPE` field, but cannot prove that a raw node matches the Java CODEC or that its input/action ID is registered. The target mod performs runtime validation.

### Mix simple and advanced nodes

Both layers serialize into the same JSON format and can be combined in one behaviour. For example, a state machine can use `when_unpowered()` for a standard transition and a `RawCondition` for a custom sensor.

## Block definitions

`register_block()` writes `data/<namespace>/block_definitions/<path>.json`. It creates a startup block definition for the CRRC loader; it does **not** create a Java class or register a Minecraft object itself.

```python
from mc_datagen_py_crrc import DatagenProject, register_block

project = DatagenProject("src/main/resources", "my_railway")
register_block(
    project,
    "my_railway:warning_signal",
    properties={"facing": "north", "powered": "false"},
    signal_source=True,
    signal_above=["my_railway:azd71"],
)
```

The block definition schema currently supports `id`, `destroy_time`, `explosion_resistance`, `no_occlusion`, `properties`, `signal_source`, and `signal_above`. Block-state property names and defaults must be supported by the Java mod. The Java mod must register the Block, BlockItem, BlockEntity, renderer, property types, and creative-tab entries before registry freeze.

Block definitions are immutable startup configuration. The CRRC loader discovers them before NeoForge's block registration events; changing them requires restarting the game. A datapack `/reload` does not register new blocks.

Use `raw_fields` for additional fields only when the target Java implementation accepts them. The current Java block-definition reader rejects unknown fields, so arbitrary custom fields are not accepted by the current CRRC implementation.

## Vanilla resource generation

Convenience helpers cover common resource files:

- `blockstate(project, id, variants)`
- `block_model(project, id, parent=..., textures=..., elements=...)`
- `item_model(project, id, parent=...)`
- `recipe(project, id, definition)`
- `loot_table(project, id, definition)`
- `tag(project, registry, id, values, replace=False)`

Recipe, loot-table, tag, model-element, and variant payloads accept raw JSON-compatible Python data. The library does not attempt to validate every vanilla or modded extension schema.

Writers refuse to overwrite existing files unless `overwrite=True`. JSON writes are UTF-8, deterministic, and atomic.

## Validation

```bash
mc-datagen-py-crrc validate src/main/resources
# or
python -m mc_datagen_py_crrc.cli validate src/main/resources
```

Validation parses JSON files, validates `.crrcmeta` when present, checks variable references in CRRC-handled files, checks block-definition resource paths and required fields, and validates the typed CRRC behaviour structure.

The validator is an offline Python-side structural check. It does not know which custom inputs/actions are registered by a particular Java mod, and raw advanced nodes receive only basic shape checks. Always test generated data with the target mod.

## Generated layout

```text
datapack-root/
├── .crrcmeta
├── assets/
│   └── <namespace>/
│       ├── blockstates/<path>.json
│       └── models/
│           ├── block/<path>.json
│           └── item/<path>.json
└── data/
    └── <namespace>/
        ├── block_definitions/<path>.json
        ├── crrc_behaviours/<path>.json
        ├── recipe/<path>.json
        ├── loot_table/<path>.json
        └── tags/<registry>/<path>.json
```
