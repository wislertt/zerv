use rstest::rstest;
use zerv::FlowOptions;
use zerv::schema::schema_preset_names;
use zerv::test_utils::{
    GitRepoFixture,
    should_run_docker_tests,
};
use zerv::utils::constants::{
    formats,
    post_modes,
    pre_release_labels,
    sources,
};

use crate::util::TestCommand;

#[rstest]
#[case::feature_branch(
    "flow --source none --tag-version 1.0.0 --distance 2 --bumped-branch feature/login \
     --bumped-commit-hash abc1234 --schema standard-base-prerelease-post",
    FlowOptions {
        source: Some(sources::NONE.to_string()),
        tag_version: Some("1.0.0".to_string()),
        distance: Some(2),
        bumped_branch: Some("feature/login".to_string()),
        bumped_commit_hash: Some("abc1234".to_string()),
        schema: Some(schema_preset_names::STANDARD_BASE_PRERELEASE_POST.to_string()),
        ..Default::default()
    }
)]
#[case::explicit_label_and_post_mode(
    "flow --source none --tag-version 1.0.0 --distance 3 --bumped-branch develop \
     --pre-release-label beta --pre-release-num 2 --post-mode commit --output-format pep440",
    FlowOptions {
        source: Some(sources::NONE.to_string()),
        tag_version: Some("1.0.0".to_string()),
        distance: Some(3),
        bumped_branch: Some("develop".to_string()),
        pre_release_label: Some(pre_release_labels::BETA.to_string()),
        pre_release_num: Some(2),
        post_mode: Some(post_modes::COMMIT.to_string()),
        output_format: Some(formats::PEP440.to_string()),
        ..Default::default()
    }
)]
#[case::hash_branch_len(
    "flow --source none --tag-version 2.1.0 --distance 1 --bumped-branch feature/x \
     --hash-branch-len 3 --schema standard-base-prerelease",
    FlowOptions {
        source: Some(sources::NONE.to_string()),
        tag_version: Some("2.1.0".to_string()),
        distance: Some(1),
        bumped_branch: Some("feature/x".to_string()),
        hash_branch_len: Some(3),
        schema: Some(schema_preset_names::STANDARD_BASE_PRERELEASE.to_string()),
        ..Default::default()
    }
)]
fn flow_matches_cli(#[case] cli_args: &str, #[case] options: FlowOptions) {
    let expected = TestCommand::run(cli_args);
    let actual = zerv::flow(options).expect("library flow must succeed where the CLI does");
    assert_eq!(actual, expected);
}

#[test]
fn flow_stdin_matches_cli() {
    let ron = TestCommand::run(
        "version --source none --tag-version 1.4.0 --distance 2 --bumped-branch main \
         --output-format zerv",
    );
    let expected =
        TestCommand::run_with_stdin("flow --source stdin --schema standard-base", ron.clone());

    let actual = zerv::flow(FlowOptions {
        source: Some(sources::STDIN.to_string()),
        stdin: Some(ron),
        schema: Some(schema_preset_names::STANDARD_BASE.to_string()),
        ..Default::default()
    })
    .expect("library flow must read the stdin option");

    assert_eq!(actual, expected);
}

#[test]
fn flow_error_matches_cli() {
    let cli_stderr = TestCommand::run_expect_fail(
        "flow --source none --tag-version 1.0.0 --schema standard --schema-ron (core:[])",
    );

    let err = zerv::flow(FlowOptions {
        source: Some(sources::NONE.to_string()),
        tag_version: Some("1.0.0".to_string()),
        schema: Some(schema_preset_names::STANDARD.to_string()),
        schema_ron: Some("(core:[])".to_string()),
        ..Default::default()
    })
    .expect_err("schema and schema_ron must conflict");

    assert_eq!(format!("Error: {err}"), cli_stderr);
}

mod git {
    use super::*;

    #[test]
    fn flow_git_branch_matches_cli() {
        if !should_run_docker_tests() {
            return;
        }
        let repo = GitRepoFixture::with_distance("v1.2.3", 1)
            .expect("create git fixture")
            .with_branch("feature/api")
            .with_checkout("feature/api");
        let dir = repo.path().to_string_lossy().to_string();

        let expected =
            TestCommand::run(&format!("flow -C {dir} --schema standard-base-prerelease"));
        let actual = zerv::flow(FlowOptions {
            repo_path: Some(dir),
            schema: Some(schema_preset_names::STANDARD_BASE_PRERELEASE.to_string()),
            ..Default::default()
        })
        .expect("library flow must read the git repo");

        assert_eq!(actual, expected);
    }

    #[test]
    fn flow_fallback_tag_version_matches_cli() {
        if !should_run_docker_tests() {
            return;
        }
        let repo = GitRepoFixture::empty()
            .expect("create untagged git fixture")
            .commit("second");
        let dir = repo.path().to_string_lossy().to_string();

        let expected = TestCommand::run(&format!(
            "flow -C {dir} --fallback-tag-version 0.0.0 --schema standard-base-prerelease-post"
        ));
        let actual = zerv::flow(FlowOptions {
            repo_path: Some(dir),
            fallback_tag_version: Some("0.0.0".to_string()),
            schema: Some(schema_preset_names::STANDARD_BASE_PRERELEASE_POST.to_string()),
            ..Default::default()
        })
        .expect("library flow must count from the fallback in an untagged repo");

        assert_eq!(actual, expected);
    }
}
