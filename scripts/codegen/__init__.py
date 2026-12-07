"""Wrapper codegen: `zerv describe-args` JSON in, generated wrapper sources out.

Run through `bake codegen`. Each emitter turns the shared model into one language's files.
"""

from __future__ import annotations

from pathlib import Path

from scripts.codegen.model import load_model
from scripts.codegen.python_emitter import emit_python
from scripts.codegen.ts_emitter import emit_ts

PYTHON_MODULE = Path("python/zerv/_generated.py")
TS_MODULE = Path("npm/zerv-version/src/generated.ts")


def generate(describe_args_json: str) -> dict[Path, str]:
    model = load_model(describe_args_json)
    return {PYTHON_MODULE: emit_python(model), TS_MODULE: emit_ts(model)}
