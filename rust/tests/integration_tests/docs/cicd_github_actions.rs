use zerv::test_utils::{
    GitRepoFixture,
    assert_version_expectation,
    should_run_docker_tests,
};

use crate::util::TestCommand;

#[test]
fn test_github_actions_own_step_on_detached_head() {
    if !should_run_docker_tests() {
        return;
    }
    let repo = GitRepoFixture::tagged("v1.0.0")
        .expect("Failed to create tagged git fixture")
        .commit("first");
    repo.execute_git(&["checkout", "--detach"])
        .unwrap_or_else(|e| panic!("{e}"));

    assert_version_expectation(
        "1.0.1-alpha.34769.post.1+1.g{hex:7}",
        &TestCommand::run_in(repo.path(), &["flow"]),
    );
    assert_version_expectation(
        "1.0.1-beta.1.post.1+develop.1.g{hex:7}",
        &TestCommand::run_in(repo.path(), &["flow", "--bumped-branch", "develop"]),
    );
}
