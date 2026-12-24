use zerv::cli::flow::test_utils::expect_branch_hash;
use zerv::test_utils::{
    GitRepoFixture,
    assert_version_expectation,
    should_run_docker_tests,
};

use crate::util::TestCommand;

#[test]
fn test_semantic_release_pull_request_head() {
    if !should_run_docker_tests() {
        return;
    }
    let repo = GitRepoFixture::tagged("v1.2.0").expect("Failed to create tagged git fixture");
    repo.execute_git(&["checkout", "-b", "feature/auth"])
        .unwrap_or_else(|e| panic!("{e}"));
    let repo = repo.commit("first");

    let hash = expect_branch_hash("feature/auth", 5, "92409");
    assert_version_expectation(
        &format!("1.2.1-alpha.{hash}.post.1+feature.auth.1.g{{hex:7}}"),
        &TestCommand::run_in(repo.path(), &["flow"]),
    );
}
