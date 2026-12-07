"""Staging package for bakelib changes zerv needs before a bakefile release ships them.

Modules mirror bakelib's paths so moving a change upstream is a copy. Method bodies copied from
bakelib rather than hooked live in `bakelib_next._compat`.
"""

from bakelib_next.spaces.node import BunSpace
from bakelib_next.spaces.python import PythonSpace
from bakelib_next.spaces.rust import RustSpace

__all__ = ["BunSpace", "PythonSpace", "RustSpace"]
