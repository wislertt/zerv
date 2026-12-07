from __future__ import annotations

import inspect
from pathlib import Path

import pytest
import zerv
from zerv import check, flow, render, version

KEYWORDS_BEFORE_CODEGEN = {
    "version": [
        "source",
        "stdin",
        "input_format",
        "repo_path",
        "output_format",
        "output_template",
        "output_prefix",
        "schema",
        "schema_ron",
        "tag_version",
        "distance",
        "dirty",
        "no_dirty",
        "clean",
        "bumped_branch",
        "bumped_commit_hash",
        "bumped_timestamp",
        "major",
        "minor",
        "patch",
        "epoch",
        "post",
        "dev",
        "pre_release_label",
        "pre_release_num",
        "custom",
        "core",
        "extra_core",
        "build",
        "bump_major",
        "bump_minor",
        "bump_patch",
        "bump_post",
        "bump_dev",
        "bump_pre_release_num",
        "bump_epoch",
        "bump_pre_release_label",
        "bump_core",
        "bump_extra_core",
        "bump_build",
        "bump_context",
        "no_bump_context",
    ],
    "flow": [
        "repo_path",
        "source",
        "stdin",
        "verbose",
        "input_format",
        "output_format",
        "output_template",
        "output_prefix",
        "pre_release_label",
        "pre_release_num",
        "post_mode",
        "branch_rules",
        "tag_version",
        "distance",
        "dirty",
        "no_dirty",
        "clean",
        "bumped_branch",
        "bumped_commit_hash",
        "bumped_timestamp",
        "major",
        "minor",
        "patch",
        "epoch",
        "post",
        "hash_branch_len",
        "schema",
        "schema_ron",
    ],
    "check": ["version", "format", "verbose"],
    "render": ["version", "input_format", "output_format", "output_template", "output_prefix"],
}


@pytest.mark.parametrize("name", sorted(KEYWORDS_BEFORE_CODEGEN))
def test_every_existing_keyword_is_still_accepted(name):
    params = inspect.signature(getattr(zerv, name)).parameters
    missing = [kw for kw in KEYWORDS_BEFORE_CODEGEN[name] if kw not in params]
    assert missing == []


@pytest.mark.parametrize("name", sorted(KEYWORDS_BEFORE_CODEGEN))
def test_every_command_accepts_config_file(name):
    assert "config_file" in inspect.signature(getattr(zerv, name)).parameters


def test_version_source_none():
    assert version(source="none", tag_version="v1.2.3") == "1.2.3"


def test_flow_source_none():
    result = flow(source="none", tag_version="v1.2.3", distance=2, bumped_branch="feature/x")
    assert result == "1.2.4-alpha.14209.post.2+feature.x.2"


def test_config_file_applies(tmp_path: Path):
    config = tmp_path / "zerv.toml"
    config.write_text('output_template = "v{{major}}"\n')
    assert version(source="none", tag_version="1.2.3", config_file=str(config)) == "v1"


def test_repeatable_option_accepts_a_list():
    assert version(source="none", tag_version="1.2.3", core=["0=5", "1=6"]) == "5.6.3"


def test_repeatable_option_accepts_a_single_string():
    assert version(source="none", tag_version="1.2.3", core="0=5") == "5.2.3"


def test_optional_value_option_as_bare_flag():
    assert version(source="none", tag_version="1.2.3", bump_major=True) == "2.0.0"


def test_templated_integer_option_accepts_a_template():
    assert version(source="none", tag_version="1.2.3", major="{{ minor }}") == "2.2.3"


def test_render_accepts_verbose():
    assert render("1.2.3", verbose=True) == "1.2.3"


def test_check_positional_version():
    assert check("1.2.3", format="semver")


def test_unknown_keyword_raises_type_error():
    with pytest.raises(TypeError):
        version(not_a_flag=True)  # ty: ignore[unknown-argument]
