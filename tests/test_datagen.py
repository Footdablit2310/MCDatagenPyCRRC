import json
import tempfile
import unittest
from pathlib import Path

from mc_datagen_py import (
    Action, Behaviour, Condition, DatagenProject, State, StateMachine,
    Transition, Value, block_model, blockstate, item_model, register_block,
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

    def test_overwrite_is_explicit(self):
        blockstate(self.project, "testmod:signal", {"": {"model": "testmod:block/signal"}})
        with self.assertRaises(FileExistsError):
            blockstate(self.project, "testmod:signal", {"": {"model": "testmod:block/other"}})

if __name__ == "__main__":
    unittest.main()
