use zerv::cli::flow::test_utils::expect_branch_hash;
use zerv::test_utils::{
    GitRepoFixture,
    assert_version_expectation,
    should_run_docker_tests,
};

use crate::integration_tests::flow::docs::test_utils::TestScenario;
use crate::integration_tests::util::command::TestCommand;

#[test]
fn test_branch_rules_documentation_examples() {
    let mut feature_branch_scenario = TestScenario::new()
        .expect("Failed to create test scenario")
        .create_tag("v1.0.0")
        .create_branch("branch-name")
        .checkout("branch-name")
        .commit();

    let mut develop_branch_scenario = TestScenario::new()
        .expect("Failed to create test scenario")
        .create_tag("v1.0.0")
        .create_branch("develop")
        .checkout("develop")
        .commit();

    // Test case 2
    develop_branch_scenario = develop_branch_scenario.assert_command(
        "flow --source stdin",
        "1.0.1-beta.1.post.1+develop.1.g{hex:7}",
    );

    // Test case 3
    let branch_name_hash = expect_branch_hash("branch-name", 5, "10192");
    feature_branch_scenario = feature_branch_scenario.assert_command(
        "flow --source stdin",
        &format!(
            "1.0.1-alpha.{}.post.1+branch.name.1.g{{hex:7}}",
            branch_name_hash
        ),
    );

    _ = develop_branch_scenario;
    _ = feature_branch_scenario;
}

// real git: the stdin fixture picks its schema before flow, so it drops `.dev`
#[test]
fn test_branch_rules_release_documentation_examples() {
    if !should_run_docker_tests() {
        return;
    }
    let release_hash = expect_branch_hash("release/do-something", 5, "48993");
    for (branch, expected) in [
        (
            "release/1/do-something",
            "1.0.1-rc.1.post.1.dev.{timestamp:now}+release.1.do.something.1.g{hex:7}".to_string(),
        ),
        (
            "release/do-something",
            format!(
                "1.0.1-rc.{release_hash}.post.1.dev.{{timestamp:now}}+release.do.something.1.g{{hex:7}}"
            ),
        ),
    ] {
        let repo = GitRepoFixture::tagged("v1.0.0").expect("Failed to create tagged git fixture");
        repo.execute_git(&["checkout", "-b", branch])
            .unwrap_or_else(|e| panic!("{e}"));
        let repo = repo.commit("first");
        assert_version_expectation(&expected, &TestCommand::run_in(repo.path(), &["flow"]));
    }
}

#[test]
fn test_beta_wildcard_default_branch_rules() {
    // Test beta/3 branch with default rules — should extract 3 as pre_release_num
    let mut beta_scenario = TestScenario::new()
        .expect("Failed to create test scenario")
        .create_tag("v1.0.0")
        .create_branch("beta/3")
        .checkout("beta/3")
        .commit();

    beta_scenario = beta_scenario.assert_command(
        "flow --source stdin",
        "1.0.1-beta.3.post.1+beta.3.1.g{hex:7}",
    );

    // Test beta/99 branch with default rules
    let mut beta_99_scenario = TestScenario::new()
        .expect("Failed to create test scenario")
        .create_tag("v1.0.0")
        .create_branch("beta/99")
        .checkout("beta/99")
        .commit();

    beta_99_scenario = beta_99_scenario.assert_command(
        "flow --source stdin",
        "1.0.1-beta.99.post.1+beta.99.1.g{hex:7}",
    );

    // Test beta/no-number branch — should get beta label but no pre_release_num
    let mut beta_no_num_scenario = TestScenario::new()
        .expect("Failed to create test scenario")
        .create_tag("v1.0.0")
        .create_branch("beta/feature-x")
        .checkout("beta/feature-x")
        .commit();

    let beta_feature_hash = expect_branch_hash("beta/feature-x", 5, "33535");
    beta_no_num_scenario = beta_no_num_scenario.assert_command(
        "flow --source stdin",
        &format!(
            "1.0.1-beta.{}.post.1+beta.feature.x.1.g{{hex:7}}",
            beta_feature_hash
        ),
    );

    _ = beta_scenario;
    _ = beta_99_scenario;
    _ = beta_no_num_scenario;
}

#[test]
fn test_branch_rules_custom_rules() {
    // --branch-rules replaces the list: the defaults plus `staging`, placed before `*`
    let custom_rules = r#"[
        (pattern: "develop", pre_release_label: beta, pre_release_num: 1, post_mode: commit),
        (pattern: "beta/*", pre_release_label: beta, post_mode: commit),
        (pattern: "release/*", pre_release_label: rc, post_mode: tag),
        (pattern: "staging", pre_release_label: rc, pre_release_num: 1, post_mode: commit),
        (pattern: "*", pre_release_label: alpha, post_mode: commit)
    ]"#;
    let feature_hash = expect_branch_hash("feature/new-feature", 5, "20460");

    for (branch, expected) in [
        (
            "staging",
            "1.0.1-rc.1.post.1+staging.1.g{hex:7}".to_string(),
        ),
        (
            "develop",
            "1.0.1-beta.1.post.1+develop.1.g{hex:7}".to_string(),
        ),
        (
            "feature/new-feature",
            format!("1.0.1-alpha.{feature_hash}.post.1+feature.new.feature.1.g{{hex:7}}"),
        ),
    ] {
        TestScenario::new()
            .expect("Failed to create test scenario")
            .create_tag("v1.0.0")
            .create_branch(branch)
            .checkout(branch)
            .commit()
            .assert_command(
                &format!("flow --source stdin --branch-rules '{}'", custom_rules),
                &expected,
            );
    }
}
