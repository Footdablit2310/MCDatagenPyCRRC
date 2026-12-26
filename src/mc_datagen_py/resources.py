"""Convenience generators for common Minecraft JSON resources."""
from __future__ import annotations
from typing import Any
from .identifiers import split_location
from .project import DatagenProject

def blockstate(project: DatagenProject, block_id: str, variants: dict[str, Any], *, overwrite=False):
    if not isinstance(variants, dict) or not variants: raise ValueError("variants must be a non-empty mapping")
    return project.write_asset("blockstates", block_id, {"variants": variants}, overwrite=overwrite)

def block_model(project: DatagenProject, model_id: str, *, parent: str | None = None,
                textures: dict[str, str] | None = None, elements: list[dict] | None = None, overwrite=False):
    result = {}
    if parent is not None: result["parent"] = parent
    if textures is not None: result["textures"] = textures
    if elements is not None: result["elements"] = elements
    return project.write_asset("models/block", model_id, result, overwrite=overwrite)

def item_model(project: DatagenProject, item_id: str, *, parent: str, textures: dict[str, str] | None = None, overwrite=False):
    if not parent: raise ValueError("item model parent is required")
    result = {"parent": parent}
    if textures: result["textures"] = textures
    return project.write_asset("models/item", item_id, result, overwrite=overwrite)

def recipe(project: DatagenProject, recipe_id: str, definition: dict, *, overwrite=False):
    return project.write_data("recipe", recipe_id, definition, overwrite=overwrite)

def loot_table(project: DatagenProject, table_id: str, definition: dict, *, overwrite=False):
    return project.write_data("loot_table", table_id, definition, overwrite=overwrite)

def tag(project: DatagenProject, registry: str, tag_id: str, values: list[str], *, replace=False, overwrite=False):
    if not registry or "/" in registry: raise ValueError("registry must be a single path segment")
    return project.write_data(f"tags/{registry}", tag_id, {"replace":replace, "values":values}, overwrite=overwrite)
