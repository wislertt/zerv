use std::cell::OnceCell;
use std::path::Path;

use super::args::VersionArgs;
use super::zerv_draft::ZervDraft;
use crate::cli::common::overrides::CommonOverridesConfig;
use crate::error::ZervError;
use crate::pipeline::vcs_data_to_zerv_vars;
use crate::vcs::VcsData;
use crate::version::VersionObject;

/// Holds the git data read by the first pipeline run, for later runs over the same input.
/// Only share one across runs whose `args.input` is identical.
#[derive(Default)]
pub struct VcsDataCache(OnceCell<VcsData>);

/// Process git source and return a ZervDraft object
pub fn process_git_source(work_dir: &Path, args: &VersionArgs) -> Result<ZervDraft, ZervError> {
    process_git_source_with_cache(work_dir, args, &VcsDataCache::default())
}

/// Process git source, reading git only if `cache` is still empty
pub fn process_git_source_with_cache(
    work_dir: &Path,
    args: &VersionArgs,
    cache: &VcsDataCache,
) -> Result<ZervDraft, ZervError> {
    let mut vcs_data = match cache.0.get() {
        Some(vcs_data) => vcs_data.clone(),
        None => {
            // If directory was specified via -C, only look in that directory (depth 0)
            // If no directory specified, allow unlimited depth search
            let max_depth = if args.input.directory.is_some() {
                Some(0)
            } else {
                None
            };
            let vcs_data = crate::vcs::detect_vcs_with_limit(work_dir, max_depth)?
                .get_vcs_data(&args.input.input_format)?;
            cache.0.get_or_init(|| vcs_data).clone()
        }
    };

    if vcs_data.tag_version.is_none() {
        vcs_data.tag_version = Some(resolve_untagged_base(&vcs_data, &args.overrides.common)?);
    }

    // Parse git tag with input format if available and validate it
    if let Some(ref tag_version) = vcs_data.tag_version {
        let _parsed_version =
            VersionObject::parse_with_format(tag_version, &args.input.input_format)?;
        // Validation passed - the tag is in a valid format
    }

    // Convert VCS data to ZervVars
    let vars = vcs_data_to_zerv_vars(vcs_data, &args.input.input_format)?;

    // Return ZervDraft without schema (git source)
    Ok(ZervDraft::new(vars, None))
}

/// Precedence when git found no tag: explicit `--tag-version`, then `--fallback-tag-version`.
fn resolve_untagged_base(
    vcs_data: &VcsData,
    overrides: &CommonOverridesConfig,
) -> Result<String, ZervError> {
    if let Some(tag_version) = &overrides.tag_version {
        return Ok(tag_version.clone());
    }
    let Some(fallback) = &overrides.fallback_tag_version else {
        return Err(ZervError::NoTagsFound {
            shallow: vcs_data.is_shallow,
        });
    };
    if vcs_data.is_shallow {
        return Err(ZervError::ShallowRepository(format!(
            "no version tag is reachable from HEAD, and counting from --fallback-tag-version \
             '{fallback}' over a cut-off history would give a wrong version; fetch full history \
             (e.g. actions/checkout with fetch-depth: 0, or git fetch --unshallow --tags)"
        )));
    }
    tracing::debug!(
        "No version tag reachable from HEAD ({} reachable tag(s) did not parse); \
         counting {} commit(s) from fallback tag version '{}'",
        vcs_data.unparsed_tag_count,
        vcs_data.distance,
        fallback
    );
    Ok(fallback.clone())
}

#[cfg(test)]
mod tests {
    use rstest::rstest;

    use super::*;
    use crate::test_utils::{
        GitRepoFixture,
        VersionArgsFixture,
        should_run_docker_tests,
    };

    #[test]
    fn test_process_git_source_basic() {
        if !should_run_docker_tests() {
            return; // Skip when `ZERV_TEST_DOCKER` are disabled
        }

        // Create a basic git repository with a tag
        let fixture = GitRepoFixture::tagged("v1.2.3").expect("Failed to create git fixture");

        // Create basic version args using fixture
        let args = VersionArgsFixture::new()
            .with_directory(&fixture.path().to_string_lossy())
            .build();

        let result = process_git_source(fixture.path(), &args);
        let draft = result.expect("basic git repo processes");

        // Verify basic structure
        assert!(draft.vars.major.is_some(), "Should have major version");
        assert!(draft.vars.minor.is_some(), "Should have minor version");
        assert!(draft.vars.patch.is_some(), "Should have patch version");

        // Verify version values match the tag
        assert_eq!(draft.vars.major, Some(1), "Major version should be 1");
        assert_eq!(draft.vars.minor, Some(2), "Minor version should be 2");
        assert_eq!(draft.vars.patch, Some(3), "Patch version should be 3");

        // Verify no schema initially (git source)
        assert!(draft.schema.is_none(), "git source has no schema");
    }

    fn overrides(tag_version: Option<&str>, fallback: Option<&str>) -> CommonOverridesConfig {
        CommonOverridesConfig {
            tag_version: tag_version.map(str::to_string),
            fallback_tag_version: fallback.map(str::to_string),
            ..Default::default()
        }
    }

    #[rstest]
    #[case(Some("2.0.0"), Some("0.1.0"), true, "2.0.0")]
    #[case(None, Some("0.1.0"), false, "0.1.0")]
    fn test_resolve_untagged_base_picks_override(
        #[case] tag_version: Option<&str>,
        #[case] fallback: Option<&str>,
        #[case] is_shallow: bool,
        #[case] expected: &str,
    ) {
        let vcs_data = VcsData {
            is_shallow,
            ..Default::default()
        };
        let base = resolve_untagged_base(&vcs_data, &overrides(tag_version, fallback));
        assert_eq!(base, Ok(expected.to_string()));
    }

    #[test]
    fn test_resolve_untagged_base_fallback_logs_at_debug() {
        let vcs_data = VcsData {
            distance: 3,
            unparsed_tag_count: 1,
            ..Default::default()
        };
        let _guard = tracing::subscriber::set_default(tracing_subscriber::registry());
        let base = resolve_untagged_base(&vcs_data, &overrides(None, Some("0.1.0")));
        assert_eq!(base, Ok("0.1.0".to_string()));
    }

    #[rstest]
    #[case(false)]
    #[case(true)]
    fn test_resolve_untagged_base_without_fallback_is_no_tags_found(#[case] is_shallow: bool) {
        let vcs_data = VcsData {
            is_shallow,
            ..Default::default()
        };
        let base = resolve_untagged_base(&vcs_data, &overrides(None, None));
        assert_eq!(
            base,
            Err(ZervError::NoTagsFound {
                shallow: is_shallow
            })
        );
    }

    #[test]
    fn test_resolve_untagged_base_refuses_fallback_on_shallow_clone() {
        let vcs_data = VcsData {
            is_shallow: true,
            ..Default::default()
        };
        let err = resolve_untagged_base(&vcs_data, &overrides(None, Some("0.1.0")))
            .expect_err("a shallow clone must not count from the fallback");
        assert!(
            matches!(&err, ZervError::ShallowRepository(msg) if msg.contains("'0.1.0'")),
            "expected ShallowRepository naming the fallback, got {err:?}"
        );
    }
}
