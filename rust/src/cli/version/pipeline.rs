use std::env::current_dir;

use super::args::VersionArgs;
use super::git_pipeline::VcsDataCache;
use crate::cli::utils::output_formatter::OutputFormatter;
use crate::error::ZervError;
use crate::utils::constants::sources;

pub fn run_version_pipeline(
    args: VersionArgs,
    stdin_content: Option<&str>,
) -> Result<String, ZervError> {
    run_version_pipeline_with_cache(args, stdin_content, &VcsDataCache::default())
}

pub fn run_version_pipeline_with_cache(
    mut args: VersionArgs,
    stdin_content: Option<&str>,
    vcs_cache: &VcsDataCache,
) -> Result<String, ZervError> {
    // 0. Early validation - fail fast on conflicting options
    args.validate(stdin_content)?;

    // 1. Determine working directory
    let work_dir = match args.input.directory.as_deref() {
        Some(dir) => std::path::PathBuf::from(dir),
        None => current_dir()?,
    };

    // 2. Get ZervDraft from source (no schema applied yet)
    let zerv_draft = match args.input.source.as_deref() {
        Some(sources::GIT) => {
            super::git_pipeline::process_git_source_with_cache(&work_dir, &args, vcs_cache)?
        }
        Some(sources::STDIN) => {
            super::stdin_pipeline::process_cached_stdin_source(&args, stdin_content)?
        }
        Some(sources::NONE) => super::none_pipeline::process_none_source()?,
        Some(source) => return Err(ZervError::UnknownSource(source.to_string())),
        None => {
            return Err(ZervError::UnknownSource("none (not set)".to_string()));
        }
    };

    // 3. Convert to Zerv (applies overrides internally)
    let zerv_object = zerv_draft.to_zerv(&args)?;

    // 4. Apply output formatting with template resolution
    let output = OutputFormatter::format_output(
        &zerv_object,
        &args.output.output_format,
        args.output.output_prefix.as_deref(),
        &args.output.output_template,
    )?;

    Ok(output)
}

#[cfg(test)]
mod tests {
    use clap::Parser;

    use super::*;
    use crate::cli::version::VersionArgs;
    use crate::error::ZervError;

    #[test]
    fn run_version_pipeline_rejects_unknown_source() {
        // Flip source past clap's value_parser so the UnknownSource dispatch arm is reached.
        let mut args = VersionArgs::try_parse_from(["version"]).expect("parse version args");
        args.input.source = Some("bogus-source".to_string());
        let err = run_version_pipeline(args, None).unwrap_err();
        assert!(matches!(err, ZervError::UnknownSource(_)), "got {err:?}");
        assert!(err.to_string().contains("bogus-source"));
    }
}
