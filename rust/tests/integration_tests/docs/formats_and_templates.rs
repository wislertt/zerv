use zerv::test_utils::{
    GitRepoFixture,
    should_run_docker_tests,
};

use crate::util::TestCommand;

#[test]
fn test_formats_and_templates_docker_tag_limit() {
    if !should_run_docker_tests() {
        return;
    }
    let repo = GitRepoFixture::tagged("v1.0.0").expect("Failed to create tagged git fixture");
    let branch = format!("feature/{}x", "very-long-branch-name-".repeat(5));
    repo.execute_git(&["checkout", "-B", &branch])
        .unwrap_or_else(|e| panic!("{e}"));
    let repo = repo.commit("first");

    let render =
        |template: &str| TestCommand::run_in(repo.path(), &["flow", "--output-template", template]);
    let full = render("{{ semver_obj.docker }}");
    assert!(full.len() > 128, "{full}");
    let cut = render(r#"{{ semver_obj.docker | truncate(length=128, end="") }}"#);
    assert_eq!(
        cut,
        "1.0.1-alpha.77376.post.1-feature.very.long.branch.name.very.long.branch.name.very.long.branch.name.very.long.branch.name.very.lo"
    );
}
