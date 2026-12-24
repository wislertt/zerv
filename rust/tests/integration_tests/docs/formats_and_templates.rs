use chrono::Utc;
use zerv::test_utils::{
    GitRepoFixture,
    assert_version_expectation,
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

// real git: the stdin fixture's tests match any 4-hex hash, so the page drifted
#[test]
fn test_formats_and_templates_template_examples() {
    if !should_run_docker_tests() {
        return;
    }
    let repo = GitRepoFixture::tagged("v1.0.0").expect("Failed to create tagged git fixture");
    repo.execute_git(&["checkout", "-b", "branch-name"])
        .unwrap_or_else(|e| panic!("{e}"));
    let repo = repo.commit("first");
    repo.make_dirty().unwrap_or_else(|e| panic!("{e}"));

    let commits_since = format!("1 commits since {}", Utc::now().format("%Y-%m-%d"));
    for (template, expected) in [
        ("app:{{ major }}.{{ minor }}.{{ patch }}", "app:1.0.1"),
        (
            "{{ semver_obj.docker }}",
            "1.0.1-alpha.10192.post.1.dev.{timestamp:now}-branch.name.1.g{hex:7}",
        ),
        (
            "Version: {{ semver_obj.docker }}, Branch: {{ bumped_branch | upper }}, Clean: {% if dirty %}No{% else %}Yes{% endif %}",
            "Version: 1.0.1-alpha.10192.post.1.dev.{timestamp:now}-branch.name.1.g{hex:7}, Branch: BRANCH-NAME, Clean: No",
        ),
        (
            "Release: v{{ major }}.{{ minor }}.{{ patch }}, Pre: {{ pre_release.label_code | default(value='release') }}, Hash: {{ bumped_commit_hash_short }}",
            "Release: v1.0.1, Pre: a, Hash: g{hex:7}",
        ),
        (
            "{{ semver_obj.base_part }}++{{ semver_obj.pre_release_part }}++{{ semver_obj.build_part }}",
            "1.0.1++alpha.10192.post.1.dev.{timestamp:now}++branch.name.1.g{hex:7}",
        ),
        (
            "Build: {{ major }}.{{ minor }}.{{ patch }}-{{ pre_release.label | default(value='release') }}{% if pre_release.number %}{{ pre_release.number }}{% endif %} ({{ bumped_branch }}@{{ bumped_commit_hash_short }})",
            "Build: 1.0.1-alpha10192 (branch-name@g{hex:7})",
        ),
        (
            "{% if distance %}{{ distance }} commits since {% if last_timestamp %}{{ format_timestamp(value=last_timestamp, format='%Y-%m-%d') }}{% else %}beginning{% endif %}{% else %}Exact tag{% endif %}",
            &commits_since,
        ),
        (
            "App-{{ major }}{{ minor }}{{ patch }}{% if pre_release %}-{{ pre_release.label }}{% endif %}{% if dirty %}-SNAPSHOT{% endif %}-{{ hash(value=bumped_branch, length=4) }}",
            "App-101-alpha-SNAPSHOT-8d72",
        ),
        (
            "PEP440: {{ pep440 }}",
            "PEP440: 1.0.1a10192.post1.dev{timestamp:now}+branch.name.1.g{hex:7}",
        ),
    ] {
        assert_version_expectation(
            expected,
            &TestCommand::run_in(repo.path(), &["flow", "--output-template", template]),
        );
    }
}
