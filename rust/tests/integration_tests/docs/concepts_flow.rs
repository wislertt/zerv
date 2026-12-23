use zerv::cli::flow::test_utils::expect_branch_hash;
use zerv::test_utils::{
    GitRepoFixture,
    assert_version_expectation,
    should_run_docker_tests,
};

use crate::util::TestCommand;

fn on_new_branch(repo: GitRepoFixture, branch: &str) -> GitRepoFixture {
    repo.execute_git(&["checkout", "-B", branch])
        .unwrap_or_else(|e| panic!("{e}"));
    repo
}

fn flow(repo: &GitRepoFixture) -> String {
    TestCommand::run_in(repo.path(), &["flow"])
}

#[test]
fn test_concepts_flow_no_branch_is_special() {
    if !should_run_docker_tests() {
        return;
    }
    let repo = on_new_branch(
        GitRepoFixture::tagged("v1.0.0").expect("Failed to create tagged git fixture"),
        "main",
    );
    assert_eq!(flow(&repo), "1.0.0", "tagged commit, clean tree");

    let repo = repo.commit("second");
    assert_version_expectation(
        r"1.0.1-alpha.{regex:\d+}.post.1+main.1.g{hex:7}",
        &flow(&repo),
    );
}

#[test]
fn test_concepts_flow_version_variations() {
    if !should_run_docker_tests() {
        return;
    }
    for tag in ["v1.0.1", "v2.0.1-rc.1.post.2"] {
        let repo = on_new_branch(
            GitRepoFixture::tagged(tag).expect("Failed to create tagged git fixture"),
            "main",
        );
        assert_eq!(flow(&repo), tag.trim_start_matches('v'), "on the tag");
    }

    let repo = on_new_branch(
        GitRepoFixture::tagged("v1.0.0").expect("Failed to create tagged git fixture"),
        "feature/login",
    )
    .commit("first");
    assert_version_expectation(
        "1.0.1-alpha.15096.post.1+feature.login.1.g{hex:7}",
        &flow(&repo),
    );

    let repo = on_new_branch(
        GitRepoFixture::tagged("v2.0.1-rc.1.post.2").expect("Failed to create tagged git fixture"),
        "fix/auth-bug",
    )
    .commit("first");
    assert_version_expectation(
        "2.0.1-alpha.18350.post.3+fix.auth.bug.1.g{hex:7}",
        &flow(&repo),
    );

    let repo = repo.with_dirty();
    assert_version_expectation(
        "2.0.1-alpha.18350.post.3.dev.{timestamp:now}+fix.auth.bug.1.g{hex:7}",
        &flow(&repo),
    );
}

#[test]
fn test_concepts_flow_commit_post_mode() {
    if !should_run_docker_tests() {
        return;
    }
    let mut repo = on_new_branch(
        GitRepoFixture::tagged("v1.0.0").expect("Failed to create tagged git fixture"),
        "develop",
    );
    for distance in 1..=7 {
        repo = repo.commit(&format!("commit {distance}"));
        if [1, 6, 7].contains(&distance) {
            assert_version_expectation(
                &format!("1.0.1-beta.1.post.{distance}+develop.{distance}.g{{hex:7}}"),
                &flow(&repo),
            );
        }
    }
}

#[test]
fn test_concepts_flow_tag_post_mode() {
    if !should_run_docker_tests() {
        return;
    }
    let repo = on_new_branch(
        GitRepoFixture::tagged("v1.0.0").expect("Failed to create tagged git fixture"),
        "release/1",
    )
    .create_tag("v1.0.1-rc.1.post.1");
    assert_eq!(flow(&repo), "1.0.1-rc.1.post.1");

    let repo = repo.commit("first");
    assert_version_expectation(
        "1.0.1-rc.1.post.2.dev.{timestamp:now}+release.1.1.g{hex:7}",
        &flow(&repo),
    );
    let repo = repo.commit("second");
    assert_version_expectation(
        "1.0.1-rc.1.post.2.dev.{timestamp:now}+release.1.2.g{hex:7}",
        &flow(&repo),
    );

    let repo = repo.create_tag("v1.0.1-rc.1.post.2");
    assert_eq!(flow(&repo), "1.0.1-rc.1.post.2");

    let repo = repo.commit("third");
    assert_version_expectation(
        "1.0.1-rc.1.post.3.dev.{timestamp:now}+release.1.1.g{hex:7}",
        &flow(&repo),
    );
}

#[test]
fn test_concepts_flow_build_context() {
    if !should_run_docker_tests() {
        return;
    }
    let repo = on_new_branch(
        GitRepoFixture::tagged("v1.0.0").expect("Failed to create tagged git fixture"),
        "feature/user-auth",
    )
    .commit("first")
    .commit("second")
    .commit("third");
    let hash = expect_branch_hash("feature/user-auth", 5, "63187");
    assert_version_expectation(
        &format!("1.0.1-alpha.{hash}.post.3+feature.user.auth.3.g{{hex:7}}"),
        &flow(&repo),
    );

    // the full example: feature/auth, three commits and an uncommitted file
    let repo = on_new_branch(
        GitRepoFixture::tagged("v1.0.0").expect("Failed to create tagged git fixture"),
        "feature/auth",
    )
    .commit("first")
    .commit("second")
    .commit("third");
    repo.make_dirty().unwrap_or_else(|e| panic!("{e}"));
    let hash = expect_branch_hash("feature/auth", 5, "92409");
    assert_version_expectation(
        &format!("1.0.1-alpha.{hash}.post.3.dev.{{timestamp:now}}+feature.auth.3.g{{hex:7}}"),
        &flow(&repo),
    );
}
