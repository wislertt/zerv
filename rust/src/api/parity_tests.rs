//! Keeps the Rust options in step with the CLI, which is also what the Python
//! and TypeScript wrappers are generated from (`zerv describe-args`).

use std::collections::BTreeSet;
use std::fmt::Display;

use rstest::rstest;

use super::{
    CheckFormat,
    CheckOptions,
    FlowOptions,
    InputFormat,
    OutputFormat,
    PostMode,
    PreReleaseLabel,
    RenderOptions,
    Schema,
    Source,
    Templated,
    VersionOptions,
    check_argv,
    flow_argv,
    render_argv,
    version_argv,
};
use crate::cli::describe_args::{
    CommandDescription,
    ValueType,
    describe_args,
};
use crate::error::ZervError;
use crate::utils::constants::{
    arg_ids,
    commands,
};

const VERSION_POSITIONAL: &str = "version";

fn command(name: &str) -> CommandDescription {
    describe_args()
        .commands
        .into_iter()
        .find(|c| c.name == name)
        .unwrap_or_else(|| panic!("describe-args has no command {name}"))
}

fn cli_long_flags(name: &str) -> BTreeSet<String> {
    command(name)
        .args
        .into_iter()
        .filter(|a| !a.positional)
        .filter_map(|a| a.long.map(|long| format!("--{long}")))
        .collect()
}

fn argv_long_flags(argv: &[String]) -> BTreeSet<String> {
    argv.iter()
        .take_while(|arg| arg.as_str() != "--")
        .filter(|arg| arg.starts_with("--"))
        .map(|arg| arg.split('=').next().unwrap_or(arg).to_string())
        .collect()
}

fn template<T>() -> Templated<T> {
    Templated::Template("{{ 1 }}".to_string())
}

fn every_version_option() -> VersionOptions {
    VersionOptions {
        source: Some(Source::None),
        stdin: Some(String::new()),
        input_format: Some(InputFormat::Auto),
        repo_path: Some(".".to_string()),
        config_file: Some("zerv.toml".to_string()),
        verbose: true,
        output_format: Some(OutputFormat::Semver),
        output_template: Some("{{ major }}".to_string()),
        output_prefix: Some("v".to_string()),
        schema: Some(Schema::Standard),
        schema_ron: Some("()".to_string()),
        tag_version: Some("1.0.0".to_string()),
        fallback_tag_version: Some("0.0.0".to_string()),
        distance: Some(1),
        dirty: true,
        no_dirty: true,
        clean: true,
        bumped_branch: Some("main".to_string()),
        bumped_commit_hash: Some("abc1234".to_string()),
        bumped_timestamp: Some(0),
        major: Some(template()),
        minor: Some(template()),
        patch: Some(template()),
        epoch: Some(template()),
        post: Some(template()),
        dev: Some(template()),
        pre_release_label: Some(template()),
        pre_release_num: Some(template()),
        custom: Some("{}".to_string()),
        core: vec!["0=1".to_string()],
        extra_core: vec!["0=1".to_string()],
        build: vec!["0=1".to_string()],
        bump_major: Some(template()),
        bump_minor: Some(template()),
        bump_patch: Some(template()),
        bump_post: Some(template()),
        bump_dev: Some(template()),
        bump_pre_release_num: Some(template()),
        bump_epoch: Some(template()),
        bump_pre_release_label: Some("rc".to_string()),
        bump_core: vec!["0".to_string()],
        bump_extra_core: vec!["0".to_string()],
        bump_build: vec!["0".to_string()],
        bump_context: true,
        no_bump_context: true,
    }
}

fn every_flow_option() -> FlowOptions {
    FlowOptions {
        repo_path: Some(".".to_string()),
        source: Some(Source::None),
        stdin: Some(String::new()),
        config_file: Some("zerv.toml".to_string()),
        verbose: true,
        input_format: Some(InputFormat::Auto),
        output_format: Some(OutputFormat::Semver),
        output_template: Some("{{ major }}".to_string()),
        output_prefix: Some("v".to_string()),
        pre_release_label: Some(PreReleaseLabel::Beta),
        pre_release_num: Some(1),
        post_mode: Some(PostMode::Tag),
        branch_rules: Some("[]".to_string()),
        tag_version: Some("1.0.0".to_string()),
        fallback_tag_version: Some("0.0.0".to_string()),
        distance: Some(1),
        dirty: true,
        no_dirty: true,
        clean: true,
        bumped_branch: Some("main".to_string()),
        bumped_commit_hash: Some("abc1234".to_string()),
        bumped_timestamp: Some(0),
        major: Some(template()),
        minor: Some(template()),
        patch: Some(template()),
        epoch: Some(template()),
        post: Some(template()),
        hash_branch_len: Some(5),
        schema: Some(Schema::Standard),
        schema_ron: Some("()".to_string()),
    }
}

fn every_check_option() -> CheckOptions {
    CheckOptions {
        format: Some(CheckFormat::Semver),
        config_file: Some("zerv.toml".to_string()),
        verbose: true,
    }
}

fn every_render_option() -> RenderOptions {
    RenderOptions {
        input_format: Some(InputFormat::Auto),
        output_format: Some(OutputFormat::Semver),
        output_template: Some("{{ major }}".to_string()),
        output_prefix: Some("v".to_string()),
        config_file: Some("zerv.toml".to_string()),
        verbose: true,
    }
}

#[rstest]
#[case::version(commands::VERSION, version_argv(every_version_option()))]
#[case::flow(commands::FLOW, flow_argv(every_flow_option()))]
#[case::check(commands::CHECK, check_argv("1.0.0", every_check_option()))]
#[case::render(commands::RENDER, render_argv("1.0.0", every_render_option()))]
fn test_options_cover_every_cli_flag(
    #[case] name: &str,
    #[case] argv: Result<Vec<String>, ZervError>,
) {
    let argv = argv.expect("argv builds from every option");
    assert_eq!(
        argv_long_flags(&argv),
        cli_long_flags(name),
        "the Rust options for {name} must set exactly the CLI's flags; add the missing field"
    );
}

#[rstest]
#[case::check(commands::CHECK, check_argv("-1.0.0", CheckOptions::default()))]
#[case::render(commands::RENDER, render_argv("-1.0.0", RenderOptions::default()))]
fn test_version_argument_is_positional(
    #[case] name: &str,
    #[case] argv: Result<Vec<String>, ZervError>,
) {
    let positional: Vec<String> = command(name)
        .args
        .into_iter()
        .filter(|a| a.positional)
        .map(|a| a.id)
        .collect();
    assert_eq!(positional, [VERSION_POSITIONAL]);
    let argv = argv.expect("argv builds");
    assert_eq!(argv[argv.len() - 2..], ["--", "-1.0.0"]);
}

fn names<T: Display>(values: &[T]) -> BTreeSet<String> {
    values.iter().map(ToString::to_string).collect()
}

#[rstest]
#[case::source(arg_ids::SOURCE, names(Source::ALL))]
#[case::input_format(arg_ids::INPUT_FORMAT, names(InputFormat::ALL))]
#[case::output_format(arg_ids::OUTPUT_FORMAT, names(OutputFormat::ALL))]
#[case::check_format(arg_ids::FORMAT, names(CheckFormat::ALL))]
#[case::pre_release_label(arg_ids::PRE_RELEASE_LABEL, names(PreReleaseLabel::ALL))]
#[case::post_mode(arg_ids::POST_MODE, names(PostMode::ALL))]
#[case::schema(arg_ids::SCHEMA, names(Schema::ALL))]
fn test_enum_lists_every_value_the_cli_accepts(
    #[case] arg_id: &str,
    #[case] enum_values: BTreeSet<String>,
) {
    let accepted: BTreeSet<String> = describe_args()
        .commands
        .into_iter()
        .flat_map(|c| c.args)
        .filter(|a| a.id == arg_id)
        .flat_map(|a| a.allowed_values.unwrap_or_default())
        .collect();
    assert_eq!(
        enum_values, accepted,
        "the Rust enum for --{arg_id} must hold the union of values the CLI accepts"
    );
}

#[test]
fn test_every_restricted_cli_flag_has_an_enum() {
    let covered = [
        arg_ids::SOURCE,
        arg_ids::INPUT_FORMAT,
        arg_ids::OUTPUT_FORMAT,
        arg_ids::FORMAT,
        arg_ids::PRE_RELEASE_LABEL,
        arg_ids::POST_MODE,
        arg_ids::SCHEMA,
    ];
    let restricted: BTreeSet<String> = describe_args()
        .commands
        .into_iter()
        .flat_map(|c| c.args)
        .filter(|a| a.allowed_values.is_some())
        .map(|a| a.id)
        .collect();
    let covered: BTreeSet<String> = covered.iter().map(ToString::to_string).collect();
    assert_eq!(
        restricted, covered,
        "a CLI flag with fixed values needs a Rust enum, like Python and TS literal types"
    );
}

#[rstest]
#[case::version(commands::VERSION, version_argv(every_version_option()))]
#[case::flow(commands::FLOW, flow_argv(every_flow_option()))]
fn test_templated_cli_flags_take_templates(
    #[case] name: &str,
    #[case] argv: Result<Vec<String>, ZervError>,
) {
    let argv = argv.expect("argv builds from every option");
    for arg in command(name).args {
        let typed = arg.value_type == ValueType::Integer || arg.allowed_values.is_some();
        let (true, true, Some(long)) = (arg.templated, typed, arg.long) else {
            continue;
        };
        let prefix = format!("--{long}=");
        let value = argv
            .iter()
            .find_map(|a| a.strip_prefix(&prefix))
            .unwrap_or_else(|| panic!("{name} argv has no {prefix}"));
        assert!(
            value.starts_with("{{"),
            "--{long} takes a template on the CLI, so its Rust field must be Templated<_>"
        );
    }
}
