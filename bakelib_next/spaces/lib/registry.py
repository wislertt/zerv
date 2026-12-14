import urllib.parse

from bakelib.spaces.lib.registry import RegistryRelease, _get_json
from bakelib.spaces.lib.registry import lookup_release as _bakelib_lookup_release

from ..node.npm import NPM

NPM_REGISTRY = "https://registry.npmjs.org/"
NPM_VERSION = NPM_REGISTRY + "{package}/{version}"


def lookup_release(registry: str, package: str, version: str) -> RegistryRelease | None:
    if registry == NPM:
        # a scoped name keeps its @ and sends its / encoded, as the npm CLI does
        quoted = urllib.parse.quote(package, safe="@")
        data = _get_json(NPM_VERSION.format(package=quoted, version=version))
        return None if data is None else RegistryRelease(files=None)
    return _bakelib_lookup_release(registry, package, version)


__all__ = ["NPM_REGISTRY", "lookup_release"]
