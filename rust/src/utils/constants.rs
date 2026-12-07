// Template variable names (for output templates)
pub mod template_vars {
    // Re-export shared constants
    pub use super::shared_constants::*;

    // Template-specific VCS context fields
    pub const BUMPED_BRANCH: &str = "bumped_branch";
    pub const BUMPED_COMMIT_HASH: &str = "bumped_commit_hash";
    pub const BUMPED_COMMIT_HASH_SHORT: &str = "bumped_commit_hash_short";
    pub const BUMPED_TIMESTAMP: &str = "bumped_timestamp";
}

// Pre-release label constants
pub mod pre_release_labels {
    pub const ALPHA: &str = "alpha";
    pub const BETA: &str = "beta";
    pub const RC: &str = "rc";
    pub const NONE: &str = "none";

    pub const VALID_LABELS: &[&str] = &[ALPHA, BETA, RC];
    /// Non-template labels for `version --pre-release-label` and `--bump-pre-release-label`
    pub const OVERRIDE_LABELS: &[&str] = &[ALPHA, BETA, RC, NONE];
}

// Shared field names (same for both RON and template) - renamed from shared_fields
pub mod shared_constants {
    // Core version fields
    pub const MAJOR: &str = "major";
    pub const MINOR: &str = "minor";
    pub const PATCH: &str = "patch";
    pub const EPOCH: &str = "epoch";

    // Pre-release fields
    pub const PRE_RELEASE: &str = "pre_release";

    // Post-release fields
    pub const POST: &str = "post";
    pub const DEV: &str = "dev";

    // VCS state fields
    pub const DISTANCE: &str = "distance";
    pub const DIRTY: &str = "dirty";

    // Last version fields
    pub const LAST_BRANCH: &str = "last_branch";
    pub const LAST_COMMIT_HASH: &str = "last_commit_hash";
    pub const LAST_TIMESTAMP: &str = "last_timestamp";

    // Custom fields
    pub const CUSTOM: &str = "custom";
}

// Bump type field constants - defined from shared_constants
pub mod bump_types {
    use super::shared_constants;

    pub const EPOCH: &str = shared_constants::EPOCH;
    pub const MAJOR: &str = shared_constants::MAJOR;
    pub const MINOR: &str = shared_constants::MINOR;
    pub const PATCH: &str = shared_constants::PATCH;
    pub const PRE_RELEASE_LABEL: &str = "pre_release_label";
    pub const PRE_RELEASE_NUM: &str = "pre_release_num";
    pub const POST: &str = shared_constants::POST;
    pub const DEV: &str = shared_constants::DEV;
}

// Timestamp patterns
pub mod timestamp_patterns {
    pub const COMPACT_DATE: &str = "compact_date";
    pub const COMPACT_DATETIME: &str = "compact_datetime";

    // Single component patterns
    pub const YYYY: &str = "YYYY";
    pub const YY: &str = "YY";
    pub const MM: &str = "MM";
    pub const ZERO_M: &str = "0M";
    pub const DD: &str = "DD";
    pub const ZERO_D: &str = "0D";
    pub const HH: &str = "HH";
    pub const ZERO_H: &str = "0H";
    pub const MM_MINUTE: &str = "mm";
    pub const ZERO_M_MINUTE: &str = "0m";
    pub const SS: &str = "SS";
    pub const ZERO_S: &str = "0S";
    pub const WW: &str = "WW";
    pub const ZERO_W: &str = "0W";

    pub fn get_valid_timestamp_patterns() -> Vec<&'static str> {
        vec![
            // Preset patterns
            COMPACT_DATE,
            COMPACT_DATETIME,
            // Single component patterns
            YYYY,
            YY,
            MM,
            ZERO_M,
            DD,
            ZERO_D,
            HH,
            ZERO_H,
            MM_MINUTE,
            ZERO_M_MINUTE,
            SS,
            ZERO_S,
            WW,
            ZERO_W,
        ]
    }
}

// Source types
pub mod sources {
    pub const GIT: &str = "git";
    pub const STDIN: &str = "stdin";
    pub const NONE: &str = "none";
}

// Post distance calculation modes
pub mod post_modes {
    pub const TAG: &str = "tag";
    pub const COMMIT: &str = "commit";

    /// Used for validation of post-mode argument
    pub const VALID_MODES: &[&str] = &[TAG, COMMIT];
}

// Format names
pub mod formats {
    pub const AUTO: &str = "auto";
    pub const SEMVER: &str = "semver";
    pub const PEP440: &str = "pep440";
    pub const ZERV: &str = "zerv";

    /// Format arrays for CLI validation
    pub const SUPPORTED_FORMATS_ARRAY: [&str; 3] = [SEMVER, PEP440, ZERV];
    pub const SUPPORTED_FORMATS: &[&str] = &SUPPORTED_FORMATS_ARRAY;
    pub const CHECK_FORMATS: &[&str] = &[SEMVER, PEP440];
}

// Values of the ZERV_ERROR_FORMAT environment variable
pub mod error_formats {
    pub const JSON: &str = "json";
}

// Format display names
pub mod format_names {
    pub const PEP440: &str = "PEP440";
    pub const SEMVER: &str = "SemVer";
    pub const ZERV: &str = "Zerv";
}

// Format display name arrays for CLI validation
pub const SUPPORTED_FORMAT_NAMES: &[&str] = &[
    format_names::PEP440,
    format_names::SEMVER,
    format_names::ZERV,
];

// Repo config file names (zerv.toml discovery)
pub mod config_files {
    /// Primary repo config filename — visible, ecosystem convention (Cargo.toml / rustfmt.toml).
    pub const PRIMARY: &str = "zerv.toml";
    /// Hidden fallback filename — rustfmt/mise accept-both pattern.
    pub const FALLBACK: &str = ".zerv.toml";
}

// VCS repository-boundary markers (used by config discovery)
pub mod vcs_markers {
    /// Git repo marker — a directory (clone) or file (submodule gitfile /
    /// worktree); discovery stops at the nearest ancestor holding it.
    pub const GIT: &str = ".git";
}

pub mod hidden_commands {
    /// Prints a JSON description of every subcommand's arguments for wrapper codegen
    pub const DESCRIBE_ARGS: &str = "describe-args";
}

// Clap arg IDs = the snake_case field name, NOT the kebab `--long`. The merge
// layer reads these via `ArgMatches::value_source` for provenance.
pub mod arg_ids {
    pub const SOURCE: &str = "source";
    pub const INPUT_FORMAT: &str = "input_format";
    pub const DIRECTORY: &str = "directory";
    pub const CONFIG_FILE: &str = "config_file";
    pub const VERBOSE: &str = "verbose";
    pub const OUTPUT_FORMAT: &str = "output_format";
    pub const OUTPUT_TEMPLATE: &str = "output_template";
    pub const OUTPUT_PREFIX: &str = "output_prefix";
    pub const SCHEMA: &str = "schema";
    pub const SCHEMA_RON: &str = "schema_ron";
    pub const POST_MODE: &str = "post_mode";
    pub const PRE_RELEASE_LABEL: &str = "pre_release_label";
    pub const HASH_BRANCH_LEN: &str = "hash_branch_len";
    pub const BRANCH_RULES: &str = "branch_rules";
    pub const FORMAT: &str = "format";
    pub const TAG_VERSION: &str = "tag_version";
    pub const FALLBACK_TAG_VERSION: &str = "fallback_tag_version";
    pub const DISTANCE: &str = "distance";
    pub const DIRTY: &str = "dirty";
    pub const NO_DIRTY: &str = "no_dirty";
    pub const CLEAN: &str = "clean";
    pub const BUMPED_BRANCH: &str = "bumped_branch";
    pub const BUMPED_COMMIT_HASH: &str = "bumped_commit_hash";
    pub const BUMPED_TIMESTAMP: &str = "bumped_timestamp";
    pub const MAJOR: &str = "major";
    pub const MINOR: &str = "minor";
    pub const PATCH: &str = "patch";
    pub const EPOCH: &str = "epoch";
    pub const POST: &str = "post";
    pub const DEV: &str = "dev";
    pub const PRE_RELEASE_NUM: &str = "pre_release_num";
    pub const CUSTOM: &str = "custom";
    pub const CORE: &str = "core";
    pub const EXTRA_CORE: &str = "extra_core";
    pub const BUILD: &str = "build";
    pub const BUMP_MAJOR: &str = "bump_major";
    pub const BUMP_MINOR: &str = "bump_minor";
    pub const BUMP_PATCH: &str = "bump_patch";
    pub const BUMP_POST: &str = "bump_post";
    pub const BUMP_DEV: &str = "bump_dev";
    pub const BUMP_PRE_RELEASE_NUM: &str = "bump_pre_release_num";
    pub const BUMP_EPOCH: &str = "bump_epoch";
    pub const BUMP_PRE_RELEASE_LABEL: &str = "bump_pre_release_label";
    pub const BUMP_CORE: &str = "bump_core";
    pub const BUMP_EXTRA_CORE: &str = "bump_extra_core";
    pub const BUMP_BUILD: &str = "bump_build";
    pub const BUMP_CONTEXT: &str = "bump_context";
    pub const NO_BUMP_CONTEXT: &str = "no_bump_context";
}

/// CLI subcommand names (clap derives them from the `Commands` variants).
pub mod commands {
    pub const VERSION: &str = "version";
    pub const FLOW: &str = "flow";
    pub const CHECK: &str = "check";
    pub const RENDER: &str = "render";
}
