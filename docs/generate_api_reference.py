#!/usr/bin/env python3
"""
Regenerates the module signature listing used to build docs/API_REFERENCE.md.

Run with: python docs/generate_api_reference.py
Prints a plain-text listing of every public class/function per module,
pulled from live introspection (inspect.signature + docstrings) — not
hand-maintained, so it can't silently drift from the actual code.
"""

from __future__ import annotations

import inspect
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import finance_analytics.analytics as analytics
import finance_analytics.config as config
import finance_analytics.data_layer as data_layer
import finance_analytics.pipeline as pipeline
import finance_analytics.processing as processing
import finance_analytics.reporting as reporting


def describe_module(module) -> None:
    print(f"### {module.__name__}\n")
    for name in getattr(module, "__all__", []):
        obj = getattr(module, name)
        try:
            sig = inspect.signature(obj)
        except (TypeError, ValueError):
            sig = ""
        if inspect.isclass(obj):
            kind = "class"
        elif inspect.isfunction(obj):
            kind = "function"
        elif inspect.ismodule(obj):
            kind = "module"
        else:
            kind = "other"
        doc = (inspect.getdoc(obj) or "").split("\n")[0]
        print(f"  {kind} {name}{sig} — {doc}")
    print()


if __name__ == "__main__":
    for mod in [config, data_layer, processing, analytics, reporting, pipeline]:
        describe_module(mod)
