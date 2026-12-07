//! Backs the `--fallback-tag-version` examples on `cli/version.mdx`, `cli/flow.mdx` and
//! `concepts/config-file.mdx`. Docker-gated: each example runs on a real untagged repo.

use zerv::test_utils::{
    GitRepoFixture,
    should_run_docker_tests,
};
use zerv::utils::constants::config_files::PRIMARY;

use crate::util::TestCommand;

#[test]
fn test_fallback_tag_version_cli_examples() {
    if !should_run_docker_tests() {
        return;
    }
    let repo = GitRepoFixture::untagged().expect("Failed to create untagged git fixture");
    assert_eq!(
        TestCommand::run_in(
            repo.path(),
            &[
                "version",
                "--fallback-tag-version",
                "0.0.0",
                "--output-template",
                "{{major}}.{{minor}}.{{patch}}+{{distance}}",
            ]
        ),
        "0.0.0+3"
    );
    assert_eq!(
        TestCommand::run_in(
            repo.path(),
            &[
                "flow",
                "--fallback-tag-version",
                "1.0.0",
                "--schema",
                "standard-base-prerelease-post",
            ]
        ),
        "1.0.1-alpha.14467.post.3"
    );
}

#[test]
fn test_fallback_tag_version_config_file_example() {
    if !should_run_docker_tests() {
        return;
    }
    let repo = GitRepoFixture::untagged().expect("Failed to create untagged git fixture");
    std::fs::write(
        repo.path().join(PRIMARY),
        "fallback_tag_version = \"0.5.0\"\n",
    )
    .expect("plant zerv.toml at repo root");
    assert_eq!(
        TestCommand::run_in(
            repo.path(),
            &[
                "version",
                "--output-template",
                "{{major}}.{{minor}}.{{patch}}+{{distance}}",
            ]
        ),
        "0.5.0+3"
    );
}
