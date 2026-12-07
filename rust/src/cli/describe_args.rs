use std::any::TypeId;

use clap::{
    Arg,
    ArgAction,
    Command,
    CommandFactory,
};
use serde::Serialize;

use crate::cli::parser::Cli;
use crate::cli::utils::template::Template;
use crate::schema::schema_preset_names::{
    CALVER_PRESETS,
    STANDARD_PRESETS,
};
use crate::utils::constants::pre_release_labels::OVERRIDE_LABELS;
use crate::utils::constants::{
    arg_ids,
    commands,
    formats,
};

#[derive(Debug, Serialize, PartialEq, Eq)]
pub struct ArgsDescription {
    pub commands: Vec<CommandDescription>,
}

#[derive(Debug, Serialize, PartialEq, Eq)]
pub struct CommandDescription {
    pub name: String,
    pub about: Option<String>,
    pub args: Vec<ArgDescription>,
}

#[derive(Debug, Serialize, PartialEq, Eq, Clone, Copy)]
#[serde(rename_all = "lowercase")]
pub enum ValueType {
    Boolean,
    Integer,
    String,
}

#[derive(Debug, Serialize, PartialEq, Eq)]
pub struct ArgDescription {
    pub id: String,
    pub long: Option<String>,
    pub short: Option<String>,
    pub positional: bool,
    pub required: bool,
    pub global: bool,
    pub value_type: ValueType,
    /// Accepts a template string in place of a literal value
    pub templated: bool,
    pub takes_value: bool,
    /// The flag may be given with or without a value (`--bump-major [N]`)
    pub optional_value: bool,
    pub repeatable: bool,
    pub allowed_values: Option<Vec<String>>,
    pub help: Option<String>,
}

pub fn describe_args() -> ArgsDescription {
    let mut cli = Cli::command().disable_help_subcommand(true);
    cli.build();
    ArgsDescription {
        commands: cli
            .get_subcommands()
            .filter(|sub| !sub.is_hide_set())
            .map(describe_command)
            .collect(),
    }
}

pub fn describe_args_json() -> Result<String, serde_json::Error> {
    serde_json::to_string_pretty(&describe_args())
}

fn describe_command(cmd: &Command) -> CommandDescription {
    let mut args: Vec<&Arg> = cmd
        .get_arguments()
        .filter(|arg| !arg.is_hide_set() && !is_builtin(arg))
        .collect();
    args.sort_by_key(|arg| !arg.is_positional());
    CommandDescription {
        name: cmd.get_name().to_string(),
        about: cmd.get_about().map(ToString::to_string),
        args: args
            .into_iter()
            .map(|arg| describe_arg(cmd.get_name(), arg))
            .collect(),
    }
}

fn is_builtin(arg: &Arg) -> bool {
    matches!(
        arg.get_action(),
        ArgAction::Help | ArgAction::HelpShort | ArgAction::HelpLong | ArgAction::Version
    )
}

fn describe_arg(cmd_name: &str, arg: &Arg) -> ArgDescription {
    let id = arg.get_id().as_str();
    let takes_value = arg.get_action().takes_values();
    let (value_type, templated) = value_type(arg);
    ArgDescription {
        id: id.to_string(),
        long: arg.get_long().map(str::to_string),
        short: arg.get_short().map(String::from),
        positional: arg.is_positional(),
        required: arg.is_required_set(),
        global: arg.is_global_set(),
        value_type,
        templated,
        takes_value,
        optional_value: takes_value
            && arg
                .get_num_args()
                .is_some_and(|range| range.min_values() == 0),
        repeatable: matches!(arg.get_action(), ArgAction::Append),
        allowed_values: allowed_values(cmd_name, arg),
        help: arg.get_help().map(ToString::to_string),
    }
}

fn value_type(arg: &Arg) -> (ValueType, bool) {
    if !arg.get_action().takes_values() {
        return (ValueType::Boolean, false);
    }
    let parsed = arg.get_value_parser().type_id();
    let integers = [
        TypeId::of::<u8>(),
        TypeId::of::<u16>(),
        TypeId::of::<u32>(),
        TypeId::of::<u64>(),
        TypeId::of::<i32>(),
        TypeId::of::<i64>(),
    ];
    if integers.iter().any(|id| parsed == *id) {
        (ValueType::Integer, false)
    } else if parsed == TypeId::of::<Template<u32>>() {
        (ValueType::Integer, true)
    } else if parsed == TypeId::of::<Template<String>>() {
        (ValueType::String, true)
    } else {
        (ValueType::String, false)
    }
}

fn allowed_values(cmd_name: &str, arg: &Arg) -> Option<Vec<String>> {
    if !arg.get_action().takes_values() {
        return None;
    }
    let from_clap: Vec<String> = arg
        .get_possible_values()
        .iter()
        .filter(|value| !value.is_hide_set())
        .map(|value| value.get_name().to_string())
        .collect();
    if !from_clap.is_empty() {
        return Some(from_clap);
    }
    validated_values(cmd_name, arg.get_id().as_str())
        .map(|values| values.iter().map(ToString::to_string).collect())
}

/// Values checked by zerv's own validation rather than by clap
fn validated_values(cmd_name: &str, arg_id: &str) -> Option<Vec<&'static str>> {
    match (cmd_name, arg_id) {
        (commands::VERSION, arg_ids::SCHEMA) => Some([STANDARD_PRESETS, CALVER_PRESETS].concat()),
        (commands::FLOW, arg_ids::SCHEMA) => Some(STANDARD_PRESETS.to_vec()),
        (commands::VERSION, arg_ids::PRE_RELEASE_LABEL | arg_ids::BUMP_PRE_RELEASE_LABEL) => {
            Some(OVERRIDE_LABELS.to_vec())
        }
        (commands::CHECK, arg_ids::FORMAT) => Some(formats::CHECK_FORMATS.to_vec()),
        _ => None,
    }
}
