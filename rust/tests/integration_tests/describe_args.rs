use std::collections::BTreeSet;

use rstest::rstest;
use serde_json::Value;

use crate::util::TestCommand;

fn describe() -> Value {
    let stdout = TestCommand::run("describe-args");
    serde_json::from_str(&stdout).expect("describe-args must print valid JSON")
}

fn command<'a>(doc: &'a Value, name: &str) -> &'a Value {
    doc["commands"]
        .as_array()
        .expect("commands must be an array")
        .iter()
        .find(|c| c["name"] == name)
        .unwrap_or_else(|| panic!("command {name} missing from describe-args"))
}

fn arg<'a>(doc: &'a Value, cmd: &str, id: &str) -> &'a Value {
    command(doc, cmd)["args"]
        .as_array()
        .expect("args must be an array")
        .iter()
        .find(|a| a["id"] == id)
        .unwrap_or_else(|| panic!("arg {id} missing from {cmd}"))
}

fn help_long_flags(cmd: &str) -> BTreeSet<String> {
    let help = TestCommand::run(&format!("{cmd} --help"));
    help.split(|c: char| c.is_whitespace() || c == ',' || c == '[' || c == ']')
        .filter_map(|token| token.strip_prefix("--"))
        .map(|flag| flag.split(['=', '<']).next().unwrap_or(flag).to_string())
        .filter(|flag| !flag.is_empty() && flag != "help")
        .filter(|flag| flag.chars().all(|c| c.is_ascii_lowercase() || c == '-'))
        .collect()
}

#[test]
fn test_describe_args_is_hidden_from_help() {
    let help = TestCommand::run("--help");
    assert!(
        !help.contains("describe-args"),
        "describe-args must not be listed in --help: {help}"
    );
}

#[test]
fn test_describe_args_lists_commands_in_cli_order() {
    let doc = describe();
    let names: Vec<&str> = doc["commands"]
        .as_array()
        .expect("commands must be an array")
        .iter()
        .map(|c| c["name"].as_str().expect("name must be a string"))
        .collect();
    assert_eq!(names, ["version", "flow", "check", "render"]);
}

#[rstest]
#[case("version")]
#[case("flow")]
#[case("check")]
#[case("render")]
fn test_describe_args_covers_every_long_flag_in_help(#[case] cmd: &str) {
    let doc = describe();
    let described: BTreeSet<String> = command(&doc, cmd)["args"]
        .as_array()
        .expect("args must be an array")
        .iter()
        .filter_map(|a| a["long"].as_str().map(str::to_string))
        .collect();
    let in_help = help_long_flags(cmd);
    let missing: Vec<&String> = in_help.difference(&described).collect();
    assert!(
        missing.is_empty(),
        "{cmd}: flags in --help but not in describe-args: {missing:?}"
    );
}

#[test]
fn test_describe_args_value_flag_shape() {
    let doc = describe();
    assert_eq!(
        arg(&doc, "version", "source"),
        &serde_json::json!({
            "id": "source",
            "long": "source",
            "short": "s",
            "positional": false,
            "required": false,
            "global": false,
            "value_type": "string",
            "templated": false,
            "takes_value": true,
            "optional_value": false,
            "repeatable": false,
            "allowed_values": ["git", "stdin", "none"],
            "help": "Input source: 'git' (default, extract from repository), 'stdin' (read Zerv RON format from piped input, \
                     which is ignored otherwise), or 'none' (no source, use overrides only)",
        })
    );
}

#[test]
fn test_describe_args_boolean_flag() {
    let doc = describe();
    let dirty = arg(&doc, "flow", "dirty");
    assert_eq!(dirty["value_type"], "boolean");
    assert_eq!(dirty["takes_value"], false);
}

#[test]
fn test_describe_args_short_flag_for_directory() {
    let doc = describe();
    let directory = arg(&doc, "flow", "directory");
    assert_eq!(directory["long"], "directory");
    assert_eq!(directory["short"], "C");
}

#[test]
fn test_describe_args_repeatable_templated_string() {
    let doc = describe();
    let core = arg(&doc, "version", "core");
    assert_eq!(core["repeatable"], true);
    assert_eq!(core["value_type"], "string");
    assert_eq!(core["templated"], true);
}

#[test]
fn test_describe_args_optional_value_integer() {
    let doc = describe();
    let bump_major = arg(&doc, "version", "bump_major");
    assert_eq!(bump_major["value_type"], "integer");
    assert_eq!(bump_major["optional_value"], true);
    assert_eq!(bump_major["templated"], true);
}

#[test]
fn test_describe_args_plain_integer() {
    let doc = describe();
    let distance = arg(&doc, "version", "distance");
    assert_eq!(distance["value_type"], "integer");
    assert_eq!(distance["templated"], false);
}

#[rstest]
#[case("version")]
#[case("flow")]
#[case("check")]
#[case("render")]
fn test_describe_args_includes_global_args(#[case] cmd: &str) {
    let doc = describe();
    let config_file = arg(&doc, cmd, "config_file");
    assert_eq!(config_file["global"], true);
    assert_eq!(config_file["long"], "config-file");
    assert_eq!(arg(&doc, cmd, "verbose")["value_type"], "boolean");
}

#[rstest]
#[case("check")]
#[case("render")]
fn test_describe_args_positional_version(#[case] cmd: &str) {
    let doc = describe();
    let version = arg(&doc, cmd, "version");
    assert_eq!(version["positional"], true);
    assert_eq!(version["required"], true);
    assert_eq!(version["long"], Value::Null);
}

#[rstest]
#[case("flow", "schema", &["standard", "standard-no-context", "standard-base"])]
#[case("version", "schema", &["standard", "calver", "calver-context"])]
#[case("check", "format", &["semver", "pep440"])]
#[case("version", "pre_release_label", &["alpha", "beta", "rc", "none"])]
#[case("version", "bump_pre_release_label", &["alpha", "beta", "rc", "none"])]
#[case("flow", "post_mode", &["tag", "commit"])]
#[case("render", "input_format", &["auto", "semver", "pep440", "zerv"])]
fn test_describe_args_allowed_values_include(
    #[case] cmd: &str,
    #[case] id: &str,
    #[case] expected: &[&str],
) {
    let doc = describe();
    let allowed: Vec<&str> = arg(&doc, cmd, id)["allowed_values"]
        .as_array()
        .unwrap_or_else(|| panic!("{cmd}.{id} must list allowed values"))
        .iter()
        .map(|v| v.as_str().expect("allowed value must be a string"))
        .collect();
    for value in expected {
        assert!(
            allowed.contains(value),
            "{cmd}.{id} allowed values {allowed:?} must contain {value}"
        );
    }
}

#[test]
fn test_describe_args_flow_schema_excludes_calver() {
    let doc = describe();
    let allowed = arg(&doc, "flow", "schema")["allowed_values"]
        .as_array()
        .expect("flow schema must list allowed values");
    assert!(
        allowed
            .iter()
            .all(|v| !v.as_str().unwrap_or("").starts_with("calver")),
        "flow only supports standard schemas: {allowed:?}"
    );
}
