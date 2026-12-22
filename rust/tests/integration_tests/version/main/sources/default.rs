//! Without `--source` or a config file source, zerv reads git.
//! `stdin_only_when_asked.rs` covers piped input.

use crate::util::TestCommand;

#[test]
fn test_default_source_in_git_repo() {
    let template = r#"--output-template "{{ major }}.{{ minor }}.{{ patch }}""#;

    let output = TestCommand::run(&format!("version {template}"));

    assert_eq!(
        output,
        TestCommand::run(&format!("version --source git {template}"))
    );
}

#[test]
fn test_none_source_uses_only_overrides() {
    let output =
        TestCommand::run("version --source none --tag-version 5.6.7 --output-format semver");

    assert_eq!(output, "5.6.7");
}
