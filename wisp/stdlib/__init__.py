"""The Wisp standard library. Add a module name to MODULES to plug it in."""
import importlib

from wisp.stdlib.registry import REGISTRY

MODULES = ["core", "results", "lists", "strings", "maps", "mathlib", "io", "jsonlib", "timelib"]


def load():
    """Import every library module and return {name: Builtin}."""
    for m in MODULES:
        importlib.import_module("wisp.stdlib." + m)
    return dict(REGISTRY)
