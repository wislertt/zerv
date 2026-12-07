from __future__ import annotations

import errno
import json

ERROR_FORMAT_ENV = "ZERV_ERROR_FORMAT"
ERROR_FORMAT_JSON = "json"
UNKNOWN_KIND = "Unknown"
BINARY_NOT_FOUND_KIND = "BinaryNotFound"


class ZervError(RuntimeError):
    """A failed zerv command.

    ``kind`` is the name of the Rust ``ZervError`` variant (such as ``"NoTagsFound"``),
    a stable contract to match on. ``message`` is the human-readable text, which may
    change between releases. Two kinds come from the wrapper itself: ``"BinaryNotFound"``
    when no zerv binary can be located, and ``"Unknown"`` when the binary exited without
    a JSON error line (for example, a crash).
    """

    def __init__(self, kind: str, message: str) -> None:
        super().__init__(message)
        self.kind = kind
        self.message = message


class BinaryNotFoundError(ZervError, FileNotFoundError):
    """No zerv binary was found. Also a ``FileNotFoundError``, which callers caught before."""

    def __init__(self, message: str, filename: str) -> None:
        super().__init__(BINARY_NOT_FOUND_KIND, message)
        self.errno = errno.ENOENT
        self.strerror = message
        self.filename = filename

    def __str__(self) -> str:
        return self.message


def _error_payload(line: str) -> dict[str, object] | None:
    try:
        payload = json.loads(line)
    except json.JSONDecodeError:
        return None
    if isinstance(payload, dict) and isinstance(payload.get("kind"), str):
        return payload
    return None


def _last_line(stderr: str) -> str | None:
    lines = [line for line in stderr.splitlines() if line.strip()]
    return lines[-1] if lines else None


def parse_error(stderr: str) -> ZervError:
    last = _last_line(stderr)
    payload = _error_payload(last) if last is not None else None
    if payload is not None:
        return ZervError(str(payload["kind"]), str(payload.get("message", "")))
    return ZervError(UNKNOWN_KIND, stderr.strip())


def strip_error_line(stderr: str) -> str:
    """Return the binary's log output without its trailing JSON error line."""
    last = _last_line(stderr)
    if last is None or _error_payload(last) is None:
        return stderr
    return stderr[: stderr.rindex(last)]
