pub mod schema_preset_names {
    pub const STANDARD: &str = "standard";
    pub const STANDARD_NO_CONTEXT: &str = "standard-no-context";
    pub const STANDARD_BASE: &str = "standard-base";
    pub const STANDARD_BASE_PRERELEASE: &str = "standard-base-prerelease";
    pub const STANDARD_BASE_PRERELEASE_POST: &str = "standard-base-prerelease-post";
    pub const STANDARD_BASE_PRERELEASE_POST_DEV: &str = "standard-base-prerelease-post-dev";
    pub const STANDARD_BASE_CONTEXT: &str = "standard-base-context";
    pub const STANDARD_BASE_PRERELEASE_CONTEXT: &str = "standard-base-prerelease-context";
    pub const STANDARD_BASE_PRERELEASE_POST_CONTEXT: &str = "standard-base-prerelease-post-context";
    pub const STANDARD_BASE_PRERELEASE_POST_DEV_CONTEXT: &str =
        "standard-base-prerelease-post-dev-context";
    pub const STANDARD_CONTEXT: &str = "standard-context";

    pub const CALVER: &str = "calver";
    pub const CALVER_NO_CONTEXT: &str = "calver-no-context";
    pub const CALVER_BASE: &str = "calver-base";
    pub const CALVER_BASE_PRERELEASE: &str = "calver-base-prerelease";
    pub const CALVER_BASE_PRERELEASE_POST: &str = "calver-base-prerelease-post";
    pub const CALVER_BASE_PRERELEASE_POST_DEV: &str = "calver-base-prerelease-post-dev";
    pub const CALVER_BASE_CONTEXT: &str = "calver-base-context";
    pub const CALVER_BASE_PRERELEASE_CONTEXT: &str = "calver-base-prerelease-context";
    pub const CALVER_BASE_PRERELEASE_POST_CONTEXT: &str = "calver-base-prerelease-post-context";
    pub const CALVER_BASE_PRERELEASE_POST_DEV_CONTEXT: &str =
        "calver-base-prerelease-post-dev-context";
    pub const CALVER_CONTEXT: &str = "calver-context";

    pub const STANDARD_PRESETS: &[&str] = &[
        STANDARD,
        STANDARD_NO_CONTEXT,
        STANDARD_BASE,
        STANDARD_BASE_PRERELEASE,
        STANDARD_BASE_PRERELEASE_POST,
        STANDARD_BASE_PRERELEASE_POST_DEV,
        STANDARD_BASE_CONTEXT,
        STANDARD_BASE_PRERELEASE_CONTEXT,
        STANDARD_BASE_PRERELEASE_POST_CONTEXT,
        STANDARD_BASE_PRERELEASE_POST_DEV_CONTEXT,
        STANDARD_CONTEXT,
    ];

    pub const CALVER_PRESETS: &[&str] = &[
        CALVER,
        CALVER_NO_CONTEXT,
        CALVER_BASE,
        CALVER_BASE_PRERELEASE,
        CALVER_BASE_PRERELEASE_POST,
        CALVER_BASE_PRERELEASE_POST_DEV,
        CALVER_BASE_CONTEXT,
        CALVER_BASE_PRERELEASE_CONTEXT,
        CALVER_BASE_PRERELEASE_POST_CONTEXT,
        CALVER_BASE_PRERELEASE_POST_DEV_CONTEXT,
        CALVER_CONTEXT,
    ];
}
