"""Minecraft resource identifier validation."""
from __future__ import annotations
import re

_NAMESPACE = re.compile(r"^[a-z0-9_.-]+$")
_PATH = re.compile(r"^[a-z0-9/._-]+$")

def resource_location(value: str, *, default_namespace: str | None = None) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError("Resource location must be a non-empty string")
    if ":" in value:
        namespace, path = value.split(":", 1)
    else:
        if default_namespace is None:
            raise ValueError(f"Resource location {value!r} has no namespace")
        namespace, path = default_namespace, value
    if not _NAMESPACE.fullmatch(namespace) or not _PATH.fullmatch(path):
        raise ValueError(f"Invalid Minecraft resource location: {value!r}")
    if path.startswith("/") or path.endswith("/") or "//" in path or ".." in path.split("/"):
        raise ValueError(f"Invalid resource path: {path!r}")
    return f"{namespace}:{path}"

def split_location(value: str, *, default_namespace: str | None = None) -> tuple[str, str]:
    namespace, path = resource_location(value, default_namespace=default_namespace).split(":", 1)
    return namespace, path
