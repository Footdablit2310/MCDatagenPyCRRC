import json
import tempfile
import unittest
from pathlib import Path

from mc_datagen_py_crrc import (
    Action, Behaviour, Condition, DatagenProject, State, StateMachine,
    Transition, Value, RawCondition, RawStatement, RawValue, block_model, blockstate,
    item_model, register_block, set_dual_light_status, when_powered,
)

class DatagenTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.project = DatagenProject(self.temp.name, "testmod")

    def tearDown(self):
        self.temp.cleanup()

    def test_resource_paths_follow_minecraft_layout(self):
        self.assertEqual(
            blockstate(self.project, "testmod:signal", {"": {"model": "testmod:block/signal"}}),
            Path(self.temp.name) / "assets/testmod/blockstates/signal.json",
        )
        self.assertTrue(block_model(self.project, "testmod:signal", parent="minecraft:block/cube_all").exists())
        self.assertTrue(item_model(self.project, "testmod:signal", parent="testmod:block/signal").exists())

    def test_register_block_writes_startup_definition(self):
        register_block(self.project, "testmod:signal", properties={"powered": "false"})
        path = Path(self.temp.name) / "data/testmod/block_definitions/signal.json"
        data = json.loads(path.read_text())
        self.assertEqual(data["id"], "signal")
        self.assertEqual(data["properties"]["powered"], "false")

    def test_behaviour_codec_shape_and_validation(self):
        active = Condition.compare("GREATER_THAN", Value.input("redstone_power"), Value.integer(0))
        inactive = Condition.compare("EQUALS", Value.input("redstone_power"), Value.integer(0))
        program = Behaviour("testmod:signal", state_machines=[
            StateMachine("signal", "off", [
                State("off", [Transition("on", active, [
                    Action("set_boolean_property", {
                        "property": Value.string("powered"),
                        "value": Value.boolean(True),
                    })
                ])]),
                State("on", [Transition("off", inactive)])
            ])
        ])
        path = program.write(self.project)
        data = json.loads(path.read_text())
        self.assertEqual(data["state_machines"][0]["initial_state"], "off")
        self.assertEqual(data["state_machines"][0]["states"][0]["transitions"][0]["target"], "on")


    def test_simple_macros_and_raw_nodes_can_be_mixed(self):
        custom_condition = RawCondition({
            "TYPE": "EQUALS",
            "LEFT": {"TYPE": "INPUT", "ID": "cabinet_sensor"},
            "RIGHT": {"TYPE": "BOOLEAN", "VALUE": True},
        })
        custom_action = RawStatement({
            "TYPE": "ACTION",
            "ID": "write_diagnostic",
            "PARAMETERS": {"code": {"TYPE": "STRING", "VALUE": "OPEN"}},
        })
        program = Behaviour("testmod:hybrid_signal", state_machines=[
            StateMachine("signal", "off", [
                State("off", [
                    when_powered("on", [set_dual_light_status("left_light_on")]),
                    Transition("diagnostic", custom_condition, [custom_action]),
                    Transition("raw_value", Condition.compare(
                        "GREATER_THAN", RawValue({"TYPE": "INPUT", "ID": "custom_level"}),
                        Value.integer(2),
                    )),
                ]),
                State("on"),
                State("diagnostic"),
                State("raw_value"),
            ])
        ])
        data = program.to_json()
        transitions = data["state_machines"][0]["states"][0]["transitions"]
        self.assertEqual(transitions[0]["condition"]["TYPE"], "GREATER_THAN")
        self.assertEqual(transitions[0]["actions"][0]["ID"], "set_enum_property")
        self.assertEqual(transitions[1]["condition"]["LEFT"]["ID"], "cabinet_sensor")
        self.assertEqual(transitions[1]["actions"][0]["ID"], "write_diagnostic")
        self.assertEqual(transitions[2]["condition"]["LEFT"]["ID"], "custom_level")

    def test_raw_block_fields_extend_simple_definition(self):
        register_block(
            self.project,
            "testmod:advanced_signal",
            properties={"powered": "false"},
            raw_fields={"signal_source": True, "signal_above": "testmod:azd71"},
        )
        path = Path(self.temp.name) / "data/testmod/block_definitions/advanced_signal.json"
        data = json.loads(path.read_text())
        self.assertEqual(data["properties"]["powered"], "false")
        self.assertEqual(data["signal_above"], "testmod:azd71")

    def test_overwrite_is_explicit(self):
        blockstate(self.project, "testmod:signal", {"": {"model": "testmod:block/signal"}})
        with self.assertRaises(FileExistsError):
            blockstate(self.project, "testmod:signal", {"": {"model": "testmod:block/other"}})

if __name__ == "__main__":
    unittest.main()
