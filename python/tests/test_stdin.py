from __future__ import annotations

import subprocess
import sys

import pytest
from zerv import ZervError, flow, version

SAMPLE_ZERV_INPUT = """(
    schema: (
        core: [
            var(Major),
            var(Minor),
            var(Patch),
        ],
        extra_core: [],
        build: [
            var(BumpedBranch),
            var(Distance),
            var(BumpedCommitHashShort),
        ],
        precedence_order: [
            Major,
            Minor,
            Patch,
            Build,
        ],
    ),
    vars: (
        major: Some(1),
        minor: Some(2),
        patch: Some(3),
        epoch: None,
        pre_release: None,
        post: None,
        dev: None,
        distance: Some(5),
        dirty: Some(true),
        bumped_branch: Some("feature/test"),
        bumped_commit_hash: Some("abc123def"),
        bumped_timestamp: Some(1234567890),
        last_branch: None,
        last_commit_hash: Some("abc123def456"),
        last_timestamp: Some(1234567890),
        last_tag_version: Some("v1.2.3"),
        custom: (),
    ),
)"""


def test_version_with_stdin_basic():
    result = version(
        source="stdin",
        stdin=SAMPLE_ZERV_INPUT,
    )
    assert result
    assert "1.2.3" in result


def test_version_with_stdin_and_output_format():
    result = version(
        source="stdin",
        stdin=SAMPLE_ZERV_INPUT,
        output_format="pep440",
    )
    assert result
    assert "1.2.3" in result


def test_version_with_stdin_and_schema():
    result = version(
        source="stdin",
        stdin=SAMPLE_ZERV_INPUT,
        schema="calver",
    )
    assert result


def test_version_pipe_between_commands():
    # First call: get version in zerv format
    zerv_output = version(tag_version="v1.2.3", clean=True, output_format="zerv")

    # Second call: use that output as stdin
    result = version(source="stdin", stdin=zerv_output, schema="standard")
    assert result
    assert "1.2.3" in result


def test_flow_with_stdin_basic():
    result = flow(source="stdin", stdin=SAMPLE_ZERV_INPUT)
    assert result


def test_flow_with_stdin_and_output_format():
    result = flow(source="stdin", stdin=SAMPLE_ZERV_INPUT, output_format="pep440")
    assert result


@pytest.mark.parametrize("command", [version, flow])
def test_stdin_without_source_is_read(command):
    assert command(stdin=SAMPLE_ZERV_INPUT) == command(source="stdin", stdin=SAMPLE_ZERV_INPUT)


@pytest.mark.parametrize("command", [version, flow])
def test_stdin_with_another_source_keeps_that_source(command):
    result = command(source="none", stdin=SAMPLE_ZERV_INPUT, tag_version="7.8.9")
    assert result == "7.8.9"


@pytest.mark.parametrize("command", [version, flow])
def test_empty_stdin_without_source_fails(command):
    with pytest.raises(ZervError) as exc_info:
        command(stdin="")
    assert exc_info.value.kind == "StdinError"


@pytest.mark.parametrize(
    "call",
    [
        'version(source="none", tag_version="1.2.3")',
        'flow(source="none", tag_version="1.2.3")',
        'check("1.2.3")',
        'render("1.2.3")',
    ],
)
def test_api_returns_when_inherited_stdin_never_closes(call):
    script = f"from zerv import check, flow, render, version; print({call})"
    with subprocess.Popen(
        [sys.executable, "-c", script],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    ) as proc:
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
            pytest.fail(f"{call} hung waiting on the inherited stdin")
        stdout, stderr = proc.communicate()
    assert proc.returncode == 0, stderr
    assert stdout.strip()
