//! Curated library API: [`version`], [`flow`], [`check`] and [`render`].
//!
//! Each function turns its options into the CLI's own arguments and runs them
//! through the same parse, config-merge and pipeline path as the `zerv`
//! binary, so the library and the CLI always agree.

use std::fmt::Display;

use clap::{
    ArgMatches,
    Command,
    CommandFactory,
    FromArgMatches,
};

use crate::cli::check::run_check_command;
use crate::cli::flow::run_flow_pipeline;
use crate::cli::parser::{
    Cli,
    Commands,
};
use crate::cli::render::run_render;
use crate::cli::version::run_version_pipeline;
use crate::config::merge;
use crate::error::ZervError;
use crate::utils::constants::{
    arg_ids,
    commands,
};

/// Options for [`version`], mirroring `zerv version`.
///
/// Every field is optional; unset fields fall back to the CLI defaults and to
/// any discovered `zerv.toml`. Always build it with `..Default::default()`,
/// since new fields may be added in minor releases.
///
/// ```no_run
/// let v = zerv::version(zerv::VersionOptions {
///     repo_path: Some("/path/to/repo".to_string()),
///     output_format: Some("pep440".to_string()),
///     ..Default::default()
/// })?;
/// # Ok::<(), zerv::ZervError>(())
/// ```
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct VersionOptions {
    /// `--source`: `git`, `stdin` or `none`.
    pub source: Option<String>,
    /// Zerv RON fed to the `stdin` source (the CLI reads it from its stdin).
    pub stdin: Option<String>,
    /// `--input-format`: `auto`, `semver` or `pep440`.
    pub input_format: Option<String>,
    /// `--directory` / `-C`: repository to read.
    pub repo_path: Option<String>,
    /// `--config-file`: explicit config file instead of `zerv.toml` discovery.
    pub config_file: Option<String>,
    /// `--output-format`: `semver`, `pep440` or `zerv`.
    pub output_format: Option<String>,
    /// `--output-template`
    pub output_template: Option<String>,
    /// `--output-prefix`
    pub output_prefix: Option<String>,
    /// `--schema`: preset name.
    pub schema: Option<String>,
    /// `--schema-ron`: custom schema in RON.
    pub schema_ron: Option<String>,
    /// `--tag-version`
    pub tag_version: Option<String>,
    /// `--fallback-tag-version`: base version used only when git finds no tag.
    pub fallback_tag_version: Option<String>,
    /// `--distance`
    pub distance: Option<u32>,
    /// `--dirty`
    pub dirty: bool,
    /// `--no-dirty`
    pub no_dirty: bool,
    /// `--clean`
    pub clean: bool,
    /// `--bumped-branch`
    pub bumped_branch: Option<String>,
    /// `--bumped-commit-hash`
    pub bumped_commit_hash: Option<String>,
    /// `--bumped-timestamp`
    pub bumped_timestamp: Option<i64>,
    /// `--major`
    pub major: Option<u32>,
    /// `--minor`
    pub minor: Option<u32>,
    /// `--patch`
    pub patch: Option<u32>,
    /// `--epoch`
    pub epoch: Option<u32>,
    /// `--post`
    pub post: Option<u32>,
    /// `--dev`
    pub dev: Option<u32>,
    /// `--pre-release-label`: `alpha`, `beta`, `rc` or `none`.
    pub pre_release_label: Option<String>,
    /// `--pre-release-num`
    pub pre_release_num: Option<u32>,
    /// `--custom`: custom variables as JSON.
    pub custom: Option<String>,
    /// `--core`: `INDEX=VALUE` entries.
    pub core: Vec<String>,
    /// `--extra-core`: `INDEX=VALUE` entries.
    pub extra_core: Vec<String>,
    /// `--build`: `INDEX=VALUE` entries.
    pub build: Vec<String>,
    /// `--bump-major`
    pub bump_major: Option<u32>,
    /// `--bump-minor`
    pub bump_minor: Option<u32>,
    /// `--bump-patch`
    pub bump_patch: Option<u32>,
    /// `--bump-post`
    pub bump_post: Option<u32>,
    /// `--bump-dev`
    pub bump_dev: Option<u32>,
    /// `--bump-pre-release-num`
    pub bump_pre_release_num: Option<u32>,
    /// `--bump-epoch`
    pub bump_epoch: Option<u32>,
    /// `--bump-pre-release-label`
    pub bump_pre_release_label: Option<String>,
    /// `--bump-core`: `INDEX[=VALUE]` entries.
    pub bump_core: Vec<String>,
    /// `--bump-extra-core`: `INDEX[=VALUE]` entries.
    pub bump_extra_core: Vec<String>,
    /// `--bump-build`: `INDEX[=VALUE]` entries.
    pub bump_build: Vec<String>,
    /// `--bump-context`
    pub bump_context: bool,
    /// `--no-bump-context`
    pub no_bump_context: bool,
}

/// Options for [`flow`], mirroring `zerv flow`.
///
/// Always build it with `..Default::default()`, since new fields may be added
/// in minor releases.
///
/// ```no_run
/// let v = zerv::flow(zerv::FlowOptions {
///     schema: Some("standard".to_string()),
///     ..Default::default()
/// })?;
/// # Ok::<(), zerv::ZervError>(())
/// ```
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct FlowOptions {
    /// `--directory` / `-C`: repository to read.
    pub repo_path: Option<String>,
    /// `--source`: `git`, `stdin` or `none`.
    pub source: Option<String>,
    /// Zerv RON fed to the `stdin` source (the CLI reads it from its stdin).
    pub stdin: Option<String>,
    /// `--config-file`: explicit config file instead of `zerv.toml` discovery.
    pub config_file: Option<String>,
    /// `--input-format`: `auto`, `semver` or `pep440`.
    pub input_format: Option<String>,
    /// `--output-format`: `semver`, `pep440` or `zerv`.
    pub output_format: Option<String>,
    /// `--output-template`
    pub output_template: Option<String>,
    /// `--output-prefix`
    pub output_prefix: Option<String>,
    /// `--pre-release-label`: `alpha`, `beta` or `rc`.
    pub pre_release_label: Option<String>,
    /// `--pre-release-num`
    pub pre_release_num: Option<u32>,
    /// `--post-mode`: `tag` or `commit`.
    pub post_mode: Option<String>,
    /// `--branch-rules`: branch rules in RON.
    pub branch_rules: Option<String>,
    /// `--tag-version`
    pub tag_version: Option<String>,
    /// `--fallback-tag-version`: base version used only when git finds no tag.
    pub fallback_tag_version: Option<String>,
    /// `--distance`
    pub distance: Option<u32>,
    /// `--dirty`
    pub dirty: bool,
    /// `--no-dirty`
    pub no_dirty: bool,
    /// `--clean`
    pub clean: bool,
    /// `--bumped-branch`
    pub bumped_branch: Option<String>,
    /// `--bumped-commit-hash`
    pub bumped_commit_hash: Option<String>,
    /// `--bumped-timestamp`
    pub bumped_timestamp: Option<i64>,
    /// `--major`
    pub major: Option<u32>,
    /// `--minor`
    pub minor: Option<u32>,
    /// `--patch`
    pub patch: Option<u32>,
    /// `--epoch`
    pub epoch: Option<u32>,
    /// `--post`
    pub post: Option<u32>,
    /// `--hash-branch-len`
    pub hash_branch_len: Option<u32>,
    /// `--schema`: preset name.
    pub schema: Option<String>,
    /// `--schema-ron`: custom schema in RON.
    pub schema_ron: Option<String>,
}

/// Options for [`check`], mirroring `zerv check <VERSION>`.
///
/// ```
/// let out = zerv::check(zerv::CheckOptions {
///     version: "1.2.3".to_string(),
///     ..Default::default()
/// })?;
/// assert!(out.contains("Valid SemVer format"));
/// # Ok::<(), zerv::ZervError>(())
/// ```
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct CheckOptions {
    /// Version string to validate.
    pub version: String,
    /// `--format`: `semver` or `pep440`; auto-detected when unset.
    pub format: Option<String>,
}

/// Options for [`render`], mirroring `zerv render <VERSION>`.
///
/// ```
/// let out = zerv::render(zerv::RenderOptions {
///     version: "1.2.3-alpha.1".to_string(),
///     output_format: Some("pep440".to_string()),
///     ..Default::default()
/// })?;
/// assert_eq!(out, "1.2.3a1");
/// # Ok::<(), zerv::ZervError>(())
/// ```
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct RenderOptions {
    /// Version string to render.
    pub version: String,
    /// `--input-format`: `auto`, `semver`, `pep440` or `zerv`.
    pub input_format: Option<String>,
    /// `--output-format`: `semver`, `pep440` or `zerv`.
    pub output_format: Option<String>,
    /// `--output-template`
    pub output_template: Option<String>,
    /// `--output-prefix`
    pub output_prefix: Option<String>,
}

/// Generate a version from VCS data, like `zerv version`.
pub fn version(options: VersionOptions) -> Result<String, ZervError> {
    let argv = Argv::new(commands::VERSION, options.config_file.as_deref())?
        .opt(arg_ids::SOURCE, options.source)?
        .opt(arg_ids::INPUT_FORMAT, options.input_format)?
        .opt(arg_ids::DIRECTORY, options.repo_path)?
        .opt(arg_ids::OUTPUT_FORMAT, options.output_format)?
        .opt(arg_ids::OUTPUT_TEMPLATE, options.output_template)?
        .opt(arg_ids::OUTPUT_PREFIX, options.output_prefix)?
        .opt(arg_ids::SCHEMA, options.schema)?
        .opt(arg_ids::SCHEMA_RON, options.schema_ron)?
        .opt(arg_ids::TAG_VERSION, options.tag_version)?
        .opt(arg_ids::FALLBACK_TAG_VERSION, options.fallback_tag_version)?
        .opt(arg_ids::DISTANCE, options.distance)?
        .flag(arg_ids::DIRTY, options.dirty)?
        .flag(arg_ids::NO_DIRTY, options.no_dirty)?
        .flag(arg_ids::CLEAN, options.clean)?
        .opt(arg_ids::BUMPED_BRANCH, options.bumped_branch)?
        .opt(arg_ids::BUMPED_COMMIT_HASH, options.bumped_commit_hash)?
        .opt(arg_ids::BUMPED_TIMESTAMP, options.bumped_timestamp)?
        .opt(arg_ids::MAJOR, options.major)?
        .opt(arg_ids::MINOR, options.minor)?
        .opt(arg_ids::PATCH, options.patch)?
        .opt(arg_ids::EPOCH, options.epoch)?
        .opt(arg_ids::POST, options.post)?
        .opt(arg_ids::DEV, options.dev)?
        .opt(arg_ids::PRE_RELEASE_LABEL, options.pre_release_label)?
        .opt(arg_ids::PRE_RELEASE_NUM, options.pre_release_num)?
        .opt(arg_ids::CUSTOM, options.custom)?
        .many(arg_ids::CORE, options.core)?
        .many(arg_ids::EXTRA_CORE, options.extra_core)?
        .many(arg_ids::BUILD, options.build)?
        .opt(arg_ids::BUMP_MAJOR, options.bump_major)?
        .opt(arg_ids::BUMP_MINOR, options.bump_minor)?
        .opt(arg_ids::BUMP_PATCH, options.bump_patch)?
        .opt(arg_ids::BUMP_POST, options.bump_post)?
        .opt(arg_ids::BUMP_DEV, options.bump_dev)?
        .opt(arg_ids::BUMP_PRE_RELEASE_NUM, options.bump_pre_release_num)?
        .opt(arg_ids::BUMP_EPOCH, options.bump_epoch)?
        .opt(
            arg_ids::BUMP_PRE_RELEASE_LABEL,
            options.bump_pre_release_label,
        )?
        .many(arg_ids::BUMP_CORE, options.bump_core)?
        .many(arg_ids::BUMP_EXTRA_CORE, options.bump_extra_core)?
        .many(arg_ids::BUMP_BUILD, options.bump_build)?
        .flag(arg_ids::BUMP_CONTEXT, options.bump_context)?
        .flag(arg_ids::NO_BUMP_CONTEXT, options.no_bump_context)?
        .finish(None);
    execute(argv, options.stdin.as_deref())
}

/// Generate a branch-aware version, like `zerv flow`.
pub fn flow(options: FlowOptions) -> Result<String, ZervError> {
    let argv = Argv::new(commands::FLOW, options.config_file.as_deref())?
        .opt(arg_ids::DIRECTORY, options.repo_path)?
        .opt(arg_ids::SOURCE, options.source)?
        .opt(arg_ids::INPUT_FORMAT, options.input_format)?
        .opt(arg_ids::OUTPUT_FORMAT, options.output_format)?
        .opt(arg_ids::OUTPUT_TEMPLATE, options.output_template)?
        .opt(arg_ids::OUTPUT_PREFIX, options.output_prefix)?
        .opt(arg_ids::PRE_RELEASE_LABEL, options.pre_release_label)?
        .opt(arg_ids::PRE_RELEASE_NUM, options.pre_release_num)?
        .opt(arg_ids::POST_MODE, options.post_mode)?
        .opt(arg_ids::BRANCH_RULES, options.branch_rules)?
        .opt(arg_ids::TAG_VERSION, options.tag_version)?
        .opt(arg_ids::FALLBACK_TAG_VERSION, options.fallback_tag_version)?
        .opt(arg_ids::DISTANCE, options.distance)?
        .flag(arg_ids::DIRTY, options.dirty)?
        .flag(arg_ids::NO_DIRTY, options.no_dirty)?
        .flag(arg_ids::CLEAN, options.clean)?
        .opt(arg_ids::BUMPED_BRANCH, options.bumped_branch)?
        .opt(arg_ids::BUMPED_COMMIT_HASH, options.bumped_commit_hash)?
        .opt(arg_ids::BUMPED_TIMESTAMP, options.bumped_timestamp)?
        .opt(arg_ids::MAJOR, options.major)?
        .opt(arg_ids::MINOR, options.minor)?
        .opt(arg_ids::PATCH, options.patch)?
        .opt(arg_ids::EPOCH, options.epoch)?
        .opt(arg_ids::POST, options.post)?
        .opt(arg_ids::HASH_BRANCH_LEN, options.hash_branch_len)?
        .opt(arg_ids::SCHEMA, options.schema)?
        .opt(arg_ids::SCHEMA_RON, options.schema_ron)?
        .finish(None);
    execute(argv, options.stdin.as_deref())
}

/// Validate a version string, like `zerv check`.
pub fn check(options: CheckOptions) -> Result<String, ZervError> {
    let argv = Argv::new(commands::CHECK, None)?
        .opt(arg_ids::FORMAT, options.format)?
        .finish(Some(options.version));
    execute(argv, None)
}

/// Parse and re-render a version string, like `zerv render`.
pub fn render(options: RenderOptions) -> Result<String, ZervError> {
    let argv = Argv::new(commands::RENDER, None)?
        .opt(arg_ids::INPUT_FORMAT, options.input_format)?
        .opt(arg_ids::OUTPUT_FORMAT, options.output_format)?
        .opt(arg_ids::OUTPUT_TEMPLATE, options.output_template)?
        .opt(arg_ids::OUTPUT_PREFIX, options.output_prefix)?
        .finish(Some(options.version));
    execute(argv, None)
}

/// Run one parsed subcommand. The CLI binary and every library function end
/// here, so both share the config merge and the pipelines.
pub(crate) fn run_command(
    command: Commands,
    matches: &ArgMatches,
    stdin: Option<&str>,
) -> Result<String, ZervError> {
    let config_file = matches
        .get_one::<String>(arg_ids::CONFIG_FILE)
        .map(String::as_str);
    let sub_matches = matches.subcommand().map(|(_, m)| m);
    match (command, sub_matches) {
        (Commands::Version(mut args), Some(sub)) => {
            if let Some(file) = &merge::load_for(sub, config_file)? {
                merge::apply_to_version(&mut args, sub, file);
            }
            run_version_pipeline(*args, stdin)
        }
        (Commands::Flow(mut args), Some(sub)) => {
            if let Some(file) = &merge::load_for(sub, config_file)? {
                merge::apply_to_flow(&mut args, sub, file)?;
            }
            run_flow_pipeline(*args, stdin)
        }
        (Commands::Check(args), _) => run_check_command(args),
        (Commands::Render(args), _) => run_render(*args),
        (command, None) => Err(ZervError::InvalidArgument(format!(
            "missing subcommand matches for {command:?}"
        ))),
    }
}

fn execute(argv: Vec<String>, stdin: Option<&str>) -> Result<String, ZervError> {
    let matches = Cli::command()
        .try_get_matches_from(&argv)
        .map_err(clap_to_zerv_error)?;
    let cli = Cli::from_arg_matches(&matches).map_err(clap_to_zerv_error)?;
    let command = cli.command.ok_or_else(|| {
        ZervError::InvalidArgument(format!("no subcommand in arguments {argv:?}"))
    })?;
    run_command(command, &matches, stdin)
}

fn clap_to_zerv_error(err: clap::Error) -> ZervError {
    ZervError::InvalidArgument(err.render().to_string().trim().to_string())
}

/// Builds CLI arguments from option fields, resolving each long flag from the
/// clap definition by arg id so the library never hard-codes flag spellings.
struct Argv {
    subcommand: Command,
    args: Vec<String>,
}

impl Argv {
    fn new(subcommand: &str, config_file: Option<&str>) -> Result<Self, ZervError> {
        let root = Cli::command();
        let mut args = vec![root.get_name().to_string()];
        if let Some(path) = config_file {
            args.push(format!(
                "{}={path}",
                long_flag(&root, arg_ids::CONFIG_FILE)?
            ));
        }
        args.push(subcommand.to_string());
        let subcommand = root.find_subcommand(subcommand).cloned().ok_or_else(|| {
            ZervError::InvalidArgument(format!("unknown subcommand {subcommand}"))
        })?;
        Ok(Self { subcommand, args })
    }

    fn opt<T: Display>(mut self, id: &str, value: Option<T>) -> Result<Self, ZervError> {
        if let Some(value) = value {
            let flag = long_flag(&self.subcommand, id)?;
            self.args.push(format!("{flag}={value}"));
        }
        Ok(self)
    }

    fn flag(mut self, id: &str, set: bool) -> Result<Self, ZervError> {
        if set {
            let flag = long_flag(&self.subcommand, id)?;
            self.args.push(flag);
        }
        Ok(self)
    }

    fn many(mut self, id: &str, values: Vec<String>) -> Result<Self, ZervError> {
        for value in values {
            self = self.opt(id, Some(value))?;
        }
        Ok(self)
    }

    fn finish(mut self, positional: Option<String>) -> Vec<String> {
        if let Some(value) = positional {
            self.args.push("--".to_string());
            self.args.push(value);
        }
        self.args
    }
}

fn long_flag(command: &Command, id: &str) -> Result<String, ZervError> {
    command
        .get_arguments()
        .find(|arg| arg.get_id() == id)
        .and_then(|arg| arg.get_long())
        .map(|long| format!("--{long}"))
        .ok_or_else(|| {
            ZervError::InvalidArgument(format!(
                "no long flag for arg id '{id}' on command '{}'",
                command.get_name()
            ))
        })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn assert_invalid_argument(result: Result<impl std::fmt::Debug, ZervError>, needle: &str) {
        match result {
            Err(ZervError::InvalidArgument(msg)) => {
                assert!(msg.contains(needle), "expected {needle:?} in {msg:?}");
            }
            other => panic!("expected InvalidArgument containing {needle:?}, got {other:?}"),
        }
    }

    #[test]
    fn test_long_flag_rejects_unknown_arg_id() {
        let root = Cli::command();
        let version = root
            .find_subcommand(commands::VERSION)
            .expect("version subcommand exists");
        assert_invalid_argument(
            long_flag(version, "no-such-arg"),
            "no long flag for arg id 'no-such-arg' on command 'version'",
        );
    }

    #[test]
    fn test_argv_rejects_unknown_subcommand() {
        assert_invalid_argument(
            Argv::new("no-such-command", None).map(|argv| argv.finish(None)),
            "unknown subcommand no-such-command",
        );
    }

    #[test]
    fn test_execute_without_subcommand_is_invalid_argument() {
        assert_invalid_argument(
            execute(vec!["zerv".to_string()], None),
            "no subcommand in arguments",
        );
    }

    #[test]
    fn test_run_command_without_subcommand_matches_is_invalid_argument() {
        let matches = Cli::command().get_matches_from(["zerv"]);
        assert_invalid_argument(
            run_command(Commands::Version(Box::default()), &matches, None),
            "missing subcommand matches",
        );
    }
}
