import json
import tempfile
import unittest
from pathlib import Path

from mc_datagen_py_crrc import DatagenProject
from mc_datagen_py_crrc.validation import validate_project


class CrrcMetadataTests(unittest.TestCase):
    def test_metadata_omits_empty_environment(self):
        with tempfile.TemporaryDirectory() as temporary:
            project = DatagenProject(temporary, "example_mod")
            metadata_path = project.write_metadata()
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            self.assertEqual(metadata, {
                "format_version": 1,
                "namespace": "example_mod",
            })

    def test_crrc_writer_creates_root_metadata(self):
        with tempfile.TemporaryDirectory() as temporary:
            project = DatagenProject(temporary, "example_mod")
            project.write_data("crrc_behaviours", "test", {"id": "example_mod:test"})
            self.assertTrue((Path(temporary) / ".crrcmeta").is_file())
            self.assertEqual(validate_project(temporary), [])

    def test_environment_is_written_and_variable_is_validated(self):
        with tempfile.TemporaryDirectory() as temporary:
            project = DatagenProject(
                temporary, "example_mod", environment={"MOD_ID": "example_mod"}
            )
            project.write_data(
                "crrc_behaviours",
                "test",
                {"id": "${MOD_ID}:test"},
            )
            self.assertEqual(validate_project(temporary), [])

    def test_undefined_variable_is_reported(self):
        with tempfile.TemporaryDirectory() as temporary:
            project = DatagenProject(temporary, "example_mod")
            project.write_data(
                "crrc_behaviours",
                "test",
                {"id": "${MISSING}:test"},
            )
            errors = validate_project(temporary)
            self.assertTrue(any("undefined CRRC environment variable" in error for error in errors))

    def test_unsupported_format_version_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            project = DatagenProject(temporary, "example_mod")
            metadata_path = project.write_metadata()
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            metadata["format_version"] = 2
            metadata_path.write_text(json.dumps(metadata), encoding="utf-8")
            errors = validate_project(temporary)
            self.assertTrue(any("format_version must be exactly 1" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
