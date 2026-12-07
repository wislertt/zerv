from __future__ import annotations

import json

ERROR_FORMAT_ENV = "ZERV_ERROR_FORMAT"
ERROR_FORMAT_JSON = "json"
UNKNOWN_KIND = "Unknown"


class ZervError(RuntimeError):
    """A failed zerv command.

    ``kind`` is the name of the Rust ``ZervError`` variant (such as ``"NoTagsFound"``),
    a stable contract to match on. ``message`` is the human-readable text, which may
    change between releases. ``kind`` is ``"Unknown"`` only if the binary exited
    without a JSON error line (for example, a crash).
    """

    def __init__(self, kind: str, message: str) -> None:
        super().__init__(message)
        self.kind = kind
        self.message = message


def parse_error(stderr: str) -> ZervError:
    lines = [line for line in stderr.splitlines() if line.strip()]
    if lines:
        try:
            payload = json.loads(lines[-1])
        except json.JSONDecodeError:
            payload = None
        if isinstance(payload, dict) and isinstance(payload.get("kind"), str):
            return ZervError(payload["kind"], str(payload.get("message", "")))
    return ZervError(UNKNOWN_KIND, stderr.strip())
