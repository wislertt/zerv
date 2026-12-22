from __future__ import annotations

import errno
from importlib.metadata import PackageNotFoundError

import pytest
import zerv
from zerv import ZervError, check, flow, render, version
from zerv._errors import BinaryNotFoundError, parse_error, strip_error_line

from tests.utils import git_repo_without_tags


def test_zerv_error_is_exported():
    assert "ZervError" in zerv.__all__
    assert issubclass(ZervError, RuntimeError)


def test_vcs_not_found(tmp_path):
    with pytest.raises(ZervError) as exc_info:
        version(source="git", repo_path=str(tmp_path))
    err = exc_info.value
    assert err.kind == "VcsNotFound"
    assert err.message == (
        "VCS not found: Not in a git repository (--source git). "
        "Use --source stdin to read piped Zerv RON."
    )
    assert isinstance(err, RuntimeError)


def test_no_tags_found(tmp_path):
    repo = git_repo_without_tags(tmp_path)
    with pytest.raises(ZervError) as exc_info:
        flow(source="git", repo_path=repo)
    assert exc_info.value.kind == "NoTagsFound"
    assert exc_info.value.message == "No version tags are reachable from HEAD"


@pytest.mark.parametrize(
    ("call", "kind"),
    [
        (
            lambda: flow(source="none", tag_version="1.0.0", hash_branch_len=0),
            "InvalidArgument",
        ),
        (lambda: render("not-a-version"), "InvalidVersion"),
        (lambda: check("not-a-version"), "InvalidVersion"),
        (lambda: version(source="stdin", stdin="not ron"), "StdinError"),
    ],
)
def test_kind(call, kind):
    with pytest.raises(ZervError) as exc_info:
        call()
    assert exc_info.value.kind == kind


def test_caught_as_runtime_error(tmp_path):
    with pytest.raises(RuntimeError, match="Not in a git repository"):
        version(source="git", repo_path=str(tmp_path))


def test_str_is_message(tmp_path):
    with pytest.raises(ZervError) as exc_info:
        version(source="git", repo_path=str(tmp_path))
    assert str(exc_info.value) == exc_info.value.message


@pytest.mark.parametrize(
    ("stderr", "kind", "message"),
    [
        ('{"kind": "NoTagsFound", "message": "no tags"}\n', "NoTagsFound", "no tags"),
        ("thread 'main' panicked\n", "Unknown", "thread 'main' panicked"),
        ('{"message": "no kind"}\n', "Unknown", '{"message": "no kind"}'),
        ("", "Unknown", ""),
    ],
)
def test_parse_error(stderr, kind, message):
    err = parse_error(stderr)
    assert (err.kind, err.message) == (kind, message)


def test_binary_not_found_error():
    err = BinaryNotFoundError("no zerv", "/bin/zerv")
    assert (err.kind, err.message, str(err)) == ("BinaryNotFound", "no zerv", "no zerv")
    assert (err.errno, err.filename) == (errno.ENOENT, "/bin/zerv")
    assert isinstance(err, ZervError)
    assert isinstance(err, FileNotFoundError)


def test_binary_not_found_error_caught_as_file_not_found():
    with pytest.raises(FileNotFoundError):
        raise BinaryNotFoundError("no zerv", "/bin/zerv")


def test_binary_not_found_error_is_exported():
    assert zerv.BinaryNotFoundError is BinaryNotFoundError
    assert "BinaryNotFoundError" in zerv.__all__


@pytest.mark.parametrize(
    ("stderr", "expected"),
    [
        (
            'DEBUG one\nDEBUG two\n{"kind": "NoTagsFound", "message": "no tags"}\n',
            "DEBUG one\nDEBUG two\n",
        ),
        ('{"kind": "NoTagsFound", "message": "no tags"}', ""),
        ("DEBUG one\nDEBUG two\n", "DEBUG one\nDEBUG two\n"),
        ('DEBUG one\n{"message": "no kind"}\n', 'DEBUG one\n{"message": "no kind"}\n'),
        ("", ""),
    ],
)
def test_strip_error_line(stderr, expected):
    assert strip_error_line(stderr) == expected


def test_version_without_installed_metadata(monkeypatch):
    def missing(name):
        raise PackageNotFoundError(name)

    monkeypatch.setattr(zerv, "_version", missing)
    assert zerv._get_version() == "0.0.0"


def test_errors_documentation_example():
    with pytest.raises(zerv.ZervError) as exc_info:
        zerv.check("invalid", format="semver")
    assert exc_info.value.kind == "InvalidVersion"
    assert exc_info.value.message == "Invalid version: invalid - Invalid SemVer format"
