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
pub use values::{
    CheckFormat,
    InputFormat,
    OutputFormat,
    PostMode,
    PreReleaseLabel,
    Schema,
    Source,
    Templated,
};

use crate::cli::check::run_check_command;
use crate::cli::common::args::InputConfig;
use crate::cli::flow::run_flow_pipeline;
use crate::cli::parser::{
    Cli,
    Commands,
};
use crate::cli::render::run_render;
use crate::cli::version::run_version_pipeline;
use crate::config::merge;
use crate::error::ZervError;
use crate::logging::with_scoped_logging;
use crate::utils::constants::{
    arg_ids,
    commands,
    sources,
};

#[cfg(test)]
mod parity_tests;
mod values;

/// Options for [`version`], mirroring `zerv version`.
///
/// Every field is optional; unset fields fall back to the CLI defaults and to
/// any discovered `zerv.toml`. Always build it with `..Default::default()`,
/// since new fields may be added in minor releases.
///
/// ```no_run
/// use zerv::{OutputFormat, VersionOptions};
///
/// let v = zerv::version(VersionOptions {
///     repo_path: Some("/path/to/repo".to_string()),
///     output_format: Some(OutputFormat::Pep440),
///     ..Default::default()
/// })?;
/// # Ok::<(), zerv::ZervError>(())
/// ```
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct VersionOptions {
    /// `--source`
    pub source: Option<Source>,
    /// Zerv RON for the `stdin` source, which is the default when this is set.
    pub stdin: Option<String>,
    /// `--input-format`: [`InputFormat::Zerv`] is rejected here.
    pub input_format: Option<InputFormat>,
    /// `--directory` / `-C`: repository to read.
    pub repo_path: Option<String>,
    /// `--config-file`: explicit config file instead of `zerv.toml` discovery.
    pub config_file: Option<String>,
    /// `--verbose`: debug logs to stderr for this call.
    pub verbose: bool,
    /// `--output-format`
    pub output_format: Option<OutputFormat>,
    /// `--output-template`
    pub output_template: Option<String>,
    /// `--output-prefix`
    pub output_prefix: Option<String>,
    /// `--schema`
    pub schema: Option<Schema>,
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
    pub major: Option<Templated<u32>>,
    /// `--minor`
    pub minor: Option<Templated<u32>>,
    /// `--patch`
    pub patch: Option<Templated<u32>>,
    /// `--epoch`
    pub epoch: Option<Templated<u32>>,
    /// `--post`
    pub post: Option<Templated<u32>>,
    /// `--dev`
    pub dev: Option<Templated<u32>>,
    /// `--pre-release-label`
    pub pre_release_label: Option<Templated<PreReleaseLabel>>,
    /// `--pre-release-num`
    pub pre_release_num: Option<Templated<u32>>,
    /// `--custom`: custom variables as JSON.
    pub custom: Option<String>,
    /// `--core`: `INDEX=VALUE` entries.
    pub core: Vec<String>,
    /// `--extra-core`: `INDEX=VALUE` entries.
    pub extra_core: Vec<String>,
    /// `--build`: `INDEX=VALUE` entries.
    pub build: Vec<String>,
    /// `--bump-major`: `Some(1.into())` is the bare flag.
    pub bump_major: Option<Templated<u32>>,
    /// `--bump-minor`: `Some(1.into())` is the bare flag.
    pub bump_minor: Option<Templated<u32>>,
    /// `--bump-patch`: `Some(1.into())` is the bare flag.
    pub bump_patch: Option<Templated<u32>>,
    /// `--bump-post`: `Some(1.into())` is the bare flag.
    pub bump_post: Option<Templated<u32>>,
    /// `--bump-dev`: `Some(1.into())` is the bare flag.
    pub bump_dev: Option<Templated<u32>>,
    /// `--bump-pre-release-num`: `Some(1.into())` is the bare flag.
    pub bump_pre_release_num: Option<Templated<u32>>,
    /// `--bump-epoch`: `Some(1.into())` is the bare flag.
    pub bump_epoch: Option<Templated<u32>>,
    /// `--bump-pre-release-label`: also resets the pre-release number to 0.
    pub bump_pre_release_label: Option<Templated<PreReleaseLabel>>,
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
/// use zerv::{FlowOptions, Schema};
///
/// let v = zerv::flow(FlowOptions {
///     schema: Some(Schema::Standard),
///     ..Default::default()
/// })?;
/// # Ok::<(), zerv::ZervError>(())
/// ```
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct FlowOptions {
    /// `--directory` / `-C`: repository to read.
    pub repo_path: Option<String>,
    /// `--source`
    pub source: Option<Source>,
    /// Zerv RON for the `stdin` source, which is the default when this is set.
    pub stdin: Option<String>,
    /// `--config-file`: explicit config file instead of `zerv.toml` discovery.
    pub config_file: Option<String>,
    /// `--verbose`: debug logs to stderr for this call.
    pub verbose: bool,
    /// `--input-format`: [`InputFormat::Zerv`] is rejected here.
    pub input_format: Option<InputFormat>,
    /// `--output-format`
    pub output_format: Option<OutputFormat>,
    /// `--output-template`
    pub output_template: Option<String>,
    /// `--output-prefix`
    pub output_prefix: Option<String>,
    /// `--pre-release-label`: [`PreReleaseLabel::None`] is rejected here.
    pub pre_release_label: Option<PreReleaseLabel>,
    /// `--pre-release-num`
    pub pre_release_num: Option<u32>,
    /// `--post-mode`
    pub post_mode: Option<PostMode>,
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
    pub major: Option<Templated<u32>>,
    /// `--minor`
    pub minor: Option<Templated<u32>>,
    /// `--patch`
    pub patch: Option<Templated<u32>>,
    /// `--epoch`
    pub epoch: Option<Templated<u32>>,
    /// `--post`
    pub post: Option<Templated<u32>>,
    /// `--hash-branch-len`
    pub hash_branch_len: Option<u32>,
    /// `--schema`: the `Calver*` presets are rejected here.
    pub schema: Option<Schema>,
    /// `--schema-ron`: custom schema in RON.
    pub schema_ron: Option<String>,
}

/// Options for [`check`], mirroring `zerv check <VERSION>`.
///
/// ```
/// let out = zerv::check("1.2.3", zerv::CheckOptions::default())?;
/// assert!(out.contains("Valid SemVer format"));
/// # Ok::<(), zerv::ZervError>(())
/// ```
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct CheckOptions {
    /// `--format`: auto-detected when unset.
    pub format: Option<CheckFormat>,
    /// `--config-file`: accepted for parity with the CLI; `check` reads no config.
    pub config_file: Option<String>,
    /// `--verbose`: debug logs to stderr for this call.
    pub verbose: bool,
}

/// Options for [`render`], mirroring `zerv render <VERSION>`.
///
/// ```
/// use zerv::{OutputFormat, RenderOptions};
///
/// let out = zerv::render("1.2.3-alpha.1", RenderOptions {
///     output_format: Some(OutputFormat::Pep440),
///     ..Default::default()
/// })?;
/// assert_eq!(out, "1.2.3a1");
/// # Ok::<(), zerv::ZervError>(())
/// ```
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct RenderOptions {
    /// `--input-format`
    pub input_format: Option<InputFormat>,
    /// `--output-format`
    pub output_format: Option<OutputFormat>,
    /// `--output-template`
    pub output_template: Option<String>,
    /// `--output-prefix`
    pub output_prefix: Option<String>,
    /// `--config-file`: accepted for parity with the CLI; `render` reads no config.
    pub config_file: Option<String>,
    /// `--verbose`: debug logs to stderr for this call.
    pub verbose: bool,
}

/// Generate a version from VCS data, like `zerv version`.
pub fn version(options: VersionOptions) -> Result<String, ZervError> {
    let verbose = options.verbose;
    let stdin = options.stdin.clone();
    let argv = version_argv(options)?;
    with_scoped_logging(verbose, || execute(argv, stdin))
}

/// Generate a branch-aware version, like `zerv flow`.
pub fn flow(options: FlowOptions) -> Result<String, ZervError> {
    let verbose = options.verbose;
    let stdin = options.stdin.clone();
    let argv = flow_argv(options)?;
    with_scoped_logging(verbose, || execute(argv, stdin))
}

/// Validate a version string, like `zerv check`.
pub fn check(version: &str, options: CheckOptions) -> Result<String, ZervError> {
    let verbose = options.verbose;
    let argv = check_argv(version, options)?;
    with_scoped_logging(verbose, || execute(argv, None))
}

/// Parse and re-render a version string, like `zerv render`.
pub fn render(version: &str, options: RenderOptions) -> Result<String, ZervError> {
    let verbose = options.verbose;
    let argv = render_argv(version, options)?;
    with_scoped_logging(verbose, || execute(argv, None))
}

fn version_argv(options: VersionOptions) -> Result<Vec<String>, ZervError> {
    Ok(Argv::new(commands::VERSION)?
        .global_opt(arg_ids::CONFIG_FILE, options.config_file)?
        .global_flag(arg_ids::VERBOSE, options.verbose)?
        .opt(
            arg_ids::SOURCE,
            source_or_stdin(options.source, options.stdin.as_deref()),
        )?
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
        .finish(None))
}

fn flow_argv(options: FlowOptions) -> Result<Vec<String>, ZervError> {
    Ok(Argv::new(commands::FLOW)?
        .global_opt(arg_ids::CONFIG_FILE, options.config_file)?
        .global_flag(arg_ids::VERBOSE, options.verbose)?
        .opt(arg_ids::DIRECTORY, options.repo_path)?
        .opt(
            arg_ids::SOURCE,
            source_or_stdin(options.source, options.stdin.as_deref()),
        )?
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
        .finish(None))
}

fn check_argv(version: &str, options: CheckOptions) -> Result<Vec<String>, ZervError> {
    Ok(Argv::new(commands::CHECK)?
        .global_opt(arg_ids::CONFIG_FILE, options.config_file)?
        .global_flag(arg_ids::VERBOSE, options.verbose)?
        .opt(arg_ids::FORMAT, options.format)?
        .finish(Some(version)))
}

fn render_argv(version: &str, options: RenderOptions) -> Result<Vec<String>, ZervError> {
    Ok(Argv::new(commands::RENDER)?
        .global_opt(arg_ids::CONFIG_FILE, options.config_file)?
        .global_flag(arg_ids::VERBOSE, options.verbose)?
        .opt(arg_ids::INPUT_FORMAT, options.input_format)?
        .opt(arg_ids::OUTPUT_FORMAT, options.output_format)?
        .opt(arg_ids::OUTPUT_TEMPLATE, options.output_template)?
        .opt(arg_ids::OUTPUT_PREFIX, options.output_prefix)?
        .finish(Some(version)))
}

fn source_or_stdin(source: Option<Source>, stdin: Option<&str>) -> Option<Source> {
    source.or(stdin.map(|_| Source::Stdin))
}

/// Run one parsed subcommand. The CLI binary and every library function end
/// here, so both share the config merge and the pipelines. `read_stdin` runs
/// only when the merged source is `stdin`.
pub(crate) fn run_command(
    command: Commands,
    matches: &ArgMatches,
    read_stdin: impl FnOnce() -> Result<Option<String>, ZervError>,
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
            let stdin = stdin_for(&args.input, read_stdin)?;
            run_version_pipeline(*args, stdin.as_deref())
        }
        (Commands::Flow(mut args), Some(sub)) => {
            if let Some(file) = &merge::load_for(sub, config_file)? {
                merge::apply_to_flow(&mut args, sub, file)?;
            }
            let stdin = stdin_for(&args.input, read_stdin)?;
            run_flow_pipeline(*args, stdin.as_deref())
        }
        (Commands::Check(args), _) => run_check_command(args),
        (Commands::Render(args), _) => run_render(*args),
        (command, None) => Err(ZervError::InvalidArgument(format!(
            "missing subcommand matches for {command:?}"
        ))),
    }
}

fn stdin_for(
    input: &InputConfig,
    read_stdin: impl FnOnce() -> Result<Option<String>, ZervError>,
) -> Result<Option<String>, ZervError> {
    if input.source.as_deref() != Some(sources::STDIN) {
        return Ok(None);
    }
    Ok(read_stdin()?.filter(|content| !content.trim().is_empty()))
}

fn execute(argv: Vec<String>, stdin: Option<String>) -> Result<String, ZervError> {
    let matches = Cli::command()
        .try_get_matches_from(&argv)
        .map_err(clap_to_zerv_error)?;
    let cli = Cli::from_arg_matches(&matches).map_err(clap_to_zerv_error)?;
    let command = cli.command.ok_or_else(|| {
        ZervError::InvalidArgument(format!("no subcommand in arguments {argv:?}"))
    })?;
    run_command(command, &matches, || Ok(stdin))
}

fn clap_to_zerv_error(err: clap::Error) -> ZervError {
    ZervError::InvalidArgument(err.render().to_string().trim().to_string())
}

/// Builds CLI arguments from option fields, resolving each long flag from the
/// clap definition by arg id so the library never hard-codes flag spellings.
/// Global flags go before the subcommand, as clap documents them.
struct Argv {
    root: Command,
    subcommand: Command,
    globals: Vec<String>,
    args: Vec<String>,
}

impl Argv {
    fn new(subcommand: &str) -> Result<Self, ZervError> {
        let root = Cli::command();
        let subcommand = root.find_subcommand(subcommand).cloned().ok_or_else(|| {
            ZervError::InvalidArgument(format!("unknown subcommand {subcommand}"))
        })?;
        Ok(Self {
            root,
            subcommand,
            globals: Vec::new(),
            args: Vec::new(),
        })
    }

    fn global_opt<T: Display>(mut self, id: &str, value: Option<T>) -> Result<Self, ZervError> {
        if let Some(value) = value {
            let flag = long_flag(&self.root, id)?;
            self.globals.push(format!("{flag}={value}"));
        }
        Ok(self)
    }

    fn global_flag(mut self, id: &str, set: bool) -> Result<Self, ZervError> {
        if set {
            let flag = long_flag(&self.root, id)?;
            self.globals.push(flag);
        }
        Ok(self)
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

    fn finish(self, positional: Option<&str>) -> Vec<String> {
        let mut argv = vec![self.root.get_name().to_string()];
        argv.extend(self.globals);
        argv.push(self.subcommand.get_name().to_string());
        argv.extend(self.args);
        if let Some(value) = positional {
            argv.push("--".to_string());
            argv.push(value.to_string());
        }
        argv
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
        let ok = matches!(&result, Err(ZervError::InvalidArgument(msg)) if msg.contains(needle));
        assert!(ok, "{result:?} is not InvalidArgument with {needle:?}");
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
            Argv::new("no-such-command").map(|argv| argv.finish(None)),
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
            run_command(Commands::Version(Box::default()), &matches, || Ok(None)),
            "missing subcommand matches",
        );
    }
}
