"""Project writer and deterministic JSON output."""
from __future__ import annotations
import json
import os
import tempfile
from pathlib import Path
from typing import Any
from .identifiers import split_location

CRRCMETA_FORMAT_VERSION = 1
CRRC_HANDLED_DATA_FOLDERS = {"crrc_behaviours", "block_definitions"}


class DatagenProject:
    def __init__(self, root: str | Path, namespace: str, *, environment: dict[str, str] | None = None):
        self.root = Path(root).expanduser().resolve()
        if not namespace or any(c not in "abcdefghijklmnopqrstuvwxyz0123456789_.-" for c in namespace):
            raise ValueError(f"Invalid namespace: {namespace!r}")
        self.namespace = namespace
        self.environment = dict(environment or {})
        self._validate_environment()
        self._registered_blocks: set[str] = set()

    def _validate_environment(self) -> None:
        for name, value in self.environment.items():
            if not isinstance(name, str) or not name or not (name[0].isascii() and (name[0].isalpha() or name[0] == "_")) or not all(c.isascii() and (c.isalnum() or c == "_") for c in name):
                raise ValueError(f"Invalid environment variable name: {name!r}")
            if not isinstance(value, str):
                raise TypeError(f"Environment variable {name!r} must have a string value")

    def metadata_json(self) -> dict[str, Any]:
        metadata: dict[str, Any] = {
            "format_version": CRRCMETA_FORMAT_VERSION,
            "namespace": self.namespace,
        }
        if self.environment:
            metadata["environment"] = dict(sorted(self.environment.items()))
        return metadata

    def write_metadata(self, *, overwrite: bool = False) -> Path:
        target = self.root / ".crrcmeta"
        payload = json.dumps(self.metadata_json(), ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        if target.exists() and not overwrite:
            existing = target.read_text(encoding="utf-8")
            if existing == payload:
                return target
            raise FileExistsError(f"Refusing to overwrite {target}; pass overwrite=True")
        self.root.mkdir(parents=True, exist_ok=True)
        self._atomic_write(target, payload)
        return target

    @staticmethod
    def _atomic_write(target: Path, payload: str) -> None:
        target.parent.mkdir(parents=True, exist_ok=True)
        fd, temporary = tempfile.mkstemp(prefix=f".{target.name}.", dir=target.parent, text=True)
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, target)
        except BaseException:
            try:
                os.unlink(temporary)
            except FileNotFoundError:
                pass
            raise

    def resource_path(self, folder: str, location: str, extension: str = ".json") -> Path:
        namespace, path = split_location(location, default_namespace=self.namespace)
        if not folder or folder.startswith("/") or ".." in Path(folder).parts:
            raise ValueError(f"Unsafe resource folder: {folder!r}")
        parts = Path(folder).parts
        if not parts or parts[0] not in {"assets", "data"}:
            raise ValueError("Resource folder must start with 'assets' or 'data'")
        if any(part in {"", ".", ".."} for part in parts):
            raise ValueError(f"Unsafe resource folder: {folder!r}")
        return self.root / parts[0] / namespace / Path(*parts[1:]) / (path + extension)

    def write_json(self, folder: str, location: str, data: Any, *, overwrite: bool = False) -> Path:
        parts = Path(folder).parts
        if len(parts) == 2 and parts[0] == "data" and parts[1] in CRRC_HANDLED_DATA_FOLDERS:
            self.write_metadata()
        target = self.resource_path(folder, location)
        if target.exists() and not overwrite:
            raise FileExistsError(f"Refusing to overwrite {target}; pass overwrite=True")
        payload = json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        self._atomic_write(target, payload)
        return target

    def write_asset(self, folder: str, location: str, data: Any, *, overwrite: bool = False) -> Path:
        return self.write_json(f"assets/{folder}", location, data, overwrite=overwrite)

    def write_data(self, folder: str, location: str, data: Any, *, overwrite: bool = False) -> Path:
        return self.write_json(f"data/{folder}", location, data, overwrite=overwrite)

    def validate(self) -> list[str]:
        from .validation import validate_project
        return validate_project(self.root)
