"""Staging package for bakelib changes zerv needs before a bakefile release ships them.

Modules mirror bakelib's paths so moving a change upstream is a copy. The spec's
"bakelib_next to port" checklist lists what is here.
"""

from bakelib_next.spaces.node import NodeLibSpace, NpmPublisher

__all__ = ["NodeLibSpace", "NpmPublisher"]
