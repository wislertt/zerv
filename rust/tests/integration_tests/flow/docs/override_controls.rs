// Tests for Override Controls documentation examples
// Ensures that the override controls examples shown in README.md work as documented

use zerv::cli::flow::test_utils::expect_branch_hash;
use zerv::test_utils::{
    GitRepoFixture,
    assert_version_expectation,
    should_run_docker_tests,
};

use crate::integration_tests::flow::docs::test_utils::TestScenario;
use crate::integration_tests::util::command::TestCommand;

// real git: the stdin fixture picks its schema before flow, so its output differs
#[test]
fn test_override_controls_documentation_examples() {
    if !should_run_docker_tests() {
        return;
    }
    let assert_flow = |repo: &GitRepoFixture, cases: &[(&str, &str)]| {
        for (args, expected) in cases {
            let args = shlex::split(&format!("flow {args}")).expect("Failed to split arguments");
            let args: Vec<&str> = args.iter().map(String::as_str).collect();
            assert_version_expectation(expected, &TestCommand::run_in(repo.path(), &args));
        }
    };
    let hash = expect_branch_hash("feature/test", 5, "60124");
    let candidate_hash = expect_branch_hash("release/candidate", 5, "71808");
    let alpha = format!("1.0.1-alpha.{hash}.post.1");
    let context = "+feature.test.1.g{hex:7}";

    // main, at tag v1.0.0, clean
    let repo = GitRepoFixture::tagged("v1.0.0").expect("Failed to create tagged git fixture");
    assert_flow(
        &repo,
        &[
            ("--tag-version v2.1.0-beta.1", "2.1.0-beta.1"),
            ("--major 2", "2.0.0"),
            ("--minor 5", "1.5.0"),
            ("--patch 3", "1.0.3"),
            ("--epoch 1", "1.0.0-epoch.1"),
            ("--major 2 --minor 5 --patch 3", "2.5.3"),
        ],
    );

    // feature/test, one commit after the tag, clean
    repo.execute_git(&["checkout", "-b", "feature/test"])
        .unwrap_or_else(|e| panic!("{e}"));
    assert_flow(
        &repo,
        &[(
            "--dirty",
            &format!("1.0.1-alpha.{hash}.post.0.dev.{{timestamp:now}}+feature.test.0.g{{hex:7}}"),
        )],
    );
    let repo = repo.commit("first");
    assert_flow(
        &repo,
        &[
            (
                "--distance 42",
                &format!("1.0.1-alpha.{hash}.post.42+feature.test.42.g{{hex:7}}"),
            ),
            (
                "--dirty",
                &format!("{alpha}.dev.{{timestamp:now}}{context}"),
            ),
            (
                "--bumped-branch release/42",
                "1.0.1-rc.42.post.1.dev.{timestamp:now}+release.42.1.g{hex:7}",
            ),
            (
                "--bumped-commit-hash a1b2c3d",
                &format!("{alpha}+feature.test.1.a1b2c3d"),
            ),
            ("--post 7", &format!("1.0.1-alpha.{hash}.post.8{context}")),
            (
                "--pre-release-label rc",
                &format!("1.0.1-rc.{hash}.post.1{context}"),
            ),
            (
                "--pre-release-num 3",
                &format!("1.0.1-alpha.3.post.1{context}"),
            ),
            ("--post-mode commit", &format!("{alpha}{context}")),
            (
                "--bumped-branch release/42 --bumped-commit-hash ga1b2c3d",
                "1.0.1-rc.42.post.1.dev.{timestamp:now}+release.42.1.ga1b2c3d",
            ),
            (
                "--tag-version v2.0.0 --distance 5 --bumped-branch release/candidate",
                &format!(
                    "2.0.1-rc.{candidate_hash}.post.1.dev.{{timestamp:now}}+release.candidate.5.g{{hex:7}}"
                ),
            ),
            (
                "--distance 3 --major 2 --minor 1",
                &format!("2.1.1-alpha.{hash}.post.3+feature.test.3.g{{hex:7}}"),
            ),
            (
                "--tag-version v1.5.0-rc.1 --bumped-commit-hash f4a8b9c --major 1 --minor 6",
                &format!("1.6.0-alpha.{hash}.post.1+feature.test.1.f4a8b9c"),
            ),
        ],
    );

    // the same branch with an uncommitted file
    repo.make_dirty().unwrap_or_else(|e| panic!("{e}"));
    assert_flow(
        &repo,
        &[
            ("--no-dirty", &format!("{alpha}{context}")),
            ("--clean", "1.0.0"),
            (
                "--bumped-timestamp 1729924622",
                &format!("{alpha}.dev.{{timestamp:now}}{context}"),
            ),
            ("--clean --major 2 --minor 0 --patch 0", "2.0.0"),
        ],
    );
}

#[test]
fn test_override_controls_stdin_combinations() {
    // Test version component override
    let mut version_component_scenario = TestScenario::new()
        .expect("Failed to create test scenario")
        .create_tag("v1.0.0")
        .create_branch("main")
        .checkout("main");

    version_component_scenario = version_component_scenario
        .assert_command("flow --source stdin --major 1 --patch 42", "1.0.42");

    // Test dirty state control for nightly builds
    let mut nightly_build_scenario = TestScenario::new()
        .expect("Failed to create test scenario")
        .create_tag("v1.0.0")
        .create_branch("feature/nightly")
        .checkout("feature/nightly")
        .commit()
        .commit()
        .commit()
        .make_dirty();

    nightly_build_scenario = nightly_build_scenario.assert_command(
        "flow --source stdin --pre-release-label beta --pre-release-num 1",
        "1.0.1-beta.1.post.3.dev.{timestamp:now}+feature.nightly.3.g{hex:7}",
    );

    // Test template-based version component override
    let mut template_override_scenario = TestScenario::new()
        .expect("Failed to create test scenario")
        .create_tag("v1.0.0")
        .create_branch("template-test")
        .checkout("template-test");

    template_override_scenario = template_override_scenario
        .assert_command("flow --source stdin --major 2 --minor 123", "2.123.0");

    // Test the comprehensive example from the breakdown
    let mut breakdown_scenario = TestScenario::new()
        .expect("Failed to create test scenario")
        .create_tag("v1.0.0")
        .create_branch("actual-branch")
        .checkout("actual-branch")
        .commit()
        .commit()
        .commit()
        .commit()
        .commit()
        .commit()
        .commit();

    breakdown_scenario = breakdown_scenario.assert_command(
        "flow --source stdin --tag-version \"v2.1.0-beta.1\" --distance 7 --no-dirty --bumped-branch \"release/2\" --major 2 --minor 2 --post 0",
        "2.2.0-rc.2.post.1+release.2.7.g{hex:7}",
    );

    _ = version_component_scenario;
    _ = nightly_build_scenario;
    _ = template_override_scenario;
    _ = breakdown_scenario;
}
