"""Project writer and deterministic JSON output."""
from __future__ import annotations
import json
import os
import tempfile
from pathlib import Path
from typing import Any
from .identifiers import split_location

class DatagenProject:
    def __init__(self, root: str | Path, namespace: str):
        self.root = Path(root).expanduser().resolve()
        if not namespace or any(c not in "abcdefghijklmnopqrstuvwxyz0123456789_.-" for c in namespace):
            raise ValueError(f"Invalid namespace: {namespace!r}")
        self.namespace = namespace
        self._registered_blocks: set[str] = set()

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
        target = self.resource_path(folder, location)
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists() and not overwrite:
            raise FileExistsError(f"Refusing to overwrite {target}; pass overwrite=True")
        payload = json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        fd, temporary = tempfile.mkstemp(prefix=f".{target.name}.", dir=target.parent, text=True)
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, target)
        except BaseException:
            try: os.unlink(temporary)
            except FileNotFoundError: pass
            raise
        return target

    def write_asset(self, folder: str, location: str, data: Any, *, overwrite: bool = False) -> Path:
        return self.write_json(f"assets/{folder}", location, data, overwrite=overwrite)

    def write_data(self, folder: str, location: str, data: Any, *, overwrite: bool = False) -> Path:
        return self.write_json(f"data/{folder}", location, data, overwrite=overwrite)

    def validate(self) -> list[str]:
        errors: list[str] = []
        for path in sorted(self.root.rglob("*.json")):
            try:
                with path.open(encoding="utf-8") as stream:
                    json.load(stream)
            except (OSError, UnicodeError, json.JSONDecodeError) as exc:
                errors.append(f"{path}: {exc}")
        return errors
