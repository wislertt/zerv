//! Environment-sourced runtime behavior: env-var name constants and the
//! runtime config parsed from them (test backends, log forcing).

use std::env;

/// Centralized environment variable names used throughout Zerv.
/// Following uv's pattern for maintainability and documentation.
pub struct EnvVars;

impl EnvVars {
    /// Control logging verbosity (standard Rust ecosystem convention).
    ///
    /// Examples:
    /// * `RUST_LOG=zerv=debug` - Debug logs for Zerv
    /// * `RUST_LOG=trace` - Trace-level logging
    /// * `RUST_LOG=zerv::vcs=debug` - Module-specific logging
    ///
    /// See [tracing documentation](https://docs.rs/tracing-subscriber/latest/tracing_subscriber/filter/struct.EnvFilter.html)
    pub const RUST_LOG: &'static str = "RUST_LOG";

    /// Force logging off for CI environments (Ubuntu CI).
    ///
    /// When set to any value, all logging is disabled regardless of RUST_LOG setting.
    /// Used specifically to prevent debug log spam in Ubuntu CI.
    pub const ZERV_FORCE_RUST_LOG_OFF: &'static str = "ZERV_FORCE_RUST_LOG_OFF";

    /// Use native Git instead of Docker Git for tests (default: false).
    ///
    /// Set to `true` or `1` to enable native Git in test environments.
    pub const ZERV_TEST_NATIVE_GIT: &'static str = "ZERV_TEST_NATIVE_GIT";

    /// Enable Docker-dependent tests (default: true).
    ///
    /// Set to `false` or `0` to skip Docker tests on systems without Docker.
    pub const ZERV_TEST_DOCKER: &'static str = "ZERV_TEST_DOCKER";

    /// Preferred pager program for displaying manual pages.
    ///
    /// Examples:
    /// * `PAGER=less` - Use less pager
    /// * `PAGER=more` - Use more pager
    /// * `PAGER=most` - Use most pager
    ///
    /// If not set, Zerv will fall back to searching for common pagers (less, more, most).
    pub const PAGER: &'static str = "PAGER";

    /// Error output format on stderr.
    ///
    /// When set to `json`, a failing command writes one line
    /// `{"kind": "<ZervError variant>", "message": "<Display text>"}` instead of
    /// `Error: <message>`. Any other value, or unset, keeps the plain output.
    /// The Python and JS wrappers always set it.
    pub const ZERV_ERROR_FORMAT: &'static str = "ZERV_ERROR_FORMAT";
}

#[derive(Debug, Clone, Default)]
pub struct ZervRuntimeConfig {
    pub test_native_git: bool,
    pub test_docker: bool,
    pub force_rust_log_off: bool,
}

impl ZervRuntimeConfig {
    pub fn load() -> Result<Self, Box<dyn std::error::Error>> {
        let test_native_git = Self::parse_bool_env(EnvVars::ZERV_TEST_NATIVE_GIT, false)?;
        let test_docker = Self::parse_bool_env(EnvVars::ZERV_TEST_DOCKER, true)?;
        let force_rust_log_off = Self::parse_bool_env(EnvVars::ZERV_FORCE_RUST_LOG_OFF, false)?;

        Ok(ZervRuntimeConfig {
            test_native_git,
            test_docker,
            force_rust_log_off,
        })
    }

    pub fn parse_bool_env(
        var_name: &str,
        default: bool,
    ) -> Result<bool, Box<dyn std::error::Error>> {
        match env::var(var_name) {
            Ok(val) => Ok(val == "true" || val == "1"),
            Err(_) => Ok(default),
        }
    }

    pub fn should_use_native_git(&self) -> bool {
        self.test_native_git
    }

    pub fn should_run_docker_tests(&self) -> bool {
        self.test_docker
    }

    pub fn should_force_rust_log_off(&self) -> bool {
        self.force_rust_log_off
    }
}

#[cfg(test)]
mod tests {
    use std::env;

    use serial_test::serial;

    use super::*;

    struct EnvGuard {
        vars: Vec<(String, Option<String>)>,
    }

    impl EnvGuard {
        fn new(var_names: &[&str]) -> Self {
            let vars = var_names
                .iter()
                .map(|&name| (name.to_string(), env::var(name).ok()))
                .collect();
            Self { vars }
        }
    }

    impl Drop for EnvGuard {
        fn drop(&mut self) {
            for (name, value) in &self.vars {
                unsafe {
                    match value {
                        Some(val) => env::set_var(name, val),
                        None => env::remove_var(name),
                    }
                }
            }
        }
    }

    #[test]
    #[serial]
    fn test_default_config() {
        let _guard = EnvGuard::new(&[
            EnvVars::ZERV_TEST_NATIVE_GIT,
            EnvVars::ZERV_TEST_DOCKER,
            EnvVars::ZERV_FORCE_RUST_LOG_OFF,
        ]);
        unsafe {
            env::remove_var(EnvVars::ZERV_TEST_NATIVE_GIT);
            env::remove_var(EnvVars::ZERV_TEST_DOCKER);
            env::remove_var(EnvVars::ZERV_FORCE_RUST_LOG_OFF);
        }

        let config = ZervRuntimeConfig::load().expect("Failed to load default config");
        assert!(!config.should_use_native_git());
        assert!(config.should_run_docker_tests());
        assert!(!config.should_force_rust_log_off());
    }

    #[test]
    #[serial]
    fn test_native_git_env_var() {
        let _guard = EnvGuard::new(&[
            EnvVars::ZERV_TEST_NATIVE_GIT,
            EnvVars::ZERV_TEST_DOCKER,
            EnvVars::ZERV_FORCE_RUST_LOG_OFF,
        ]);
        unsafe {
            env::remove_var(EnvVars::ZERV_TEST_DOCKER);
            env::remove_var(EnvVars::ZERV_FORCE_RUST_LOG_OFF);
            env::set_var(EnvVars::ZERV_TEST_NATIVE_GIT, "true");
        }

        let config =
            ZervRuntimeConfig::load().expect("Failed to load config with native git enabled");
        assert!(config.should_use_native_git());
        assert!(config.should_run_docker_tests());
        assert!(!config.should_force_rust_log_off());
    }

    #[test]
    #[serial]
    fn test_docker_tests_env_var() {
        let _guard = EnvGuard::new(&[
            EnvVars::ZERV_TEST_NATIVE_GIT,
            EnvVars::ZERV_TEST_DOCKER,
            EnvVars::ZERV_FORCE_RUST_LOG_OFF,
        ]);
        unsafe {
            env::remove_var(EnvVars::ZERV_TEST_NATIVE_GIT);
            env::remove_var(EnvVars::ZERV_FORCE_RUST_LOG_OFF);
            env::set_var(EnvVars::ZERV_TEST_DOCKER, "true");
        }

        let config =
            ZervRuntimeConfig::load().expect("Failed to load config with docker tests enabled");
        assert!(!config.should_use_native_git());
        assert!(config.should_run_docker_tests());
        assert!(!config.should_force_rust_log_off());
    }

    #[test]
    #[serial]
    fn test_both_env_vars() {
        let _guard = EnvGuard::new(&[
            EnvVars::ZERV_TEST_NATIVE_GIT,
            EnvVars::ZERV_TEST_DOCKER,
            EnvVars::ZERV_FORCE_RUST_LOG_OFF,
        ]);
        unsafe {
            env::set_var(EnvVars::ZERV_TEST_NATIVE_GIT, "true");
            env::set_var(EnvVars::ZERV_TEST_DOCKER, "true");
            env::remove_var(EnvVars::ZERV_FORCE_RUST_LOG_OFF);
        }

        let config =
            ZervRuntimeConfig::load().expect("Failed to load config with both env vars set");
        assert!(config.should_use_native_git());
        assert!(config.should_run_docker_tests());
        assert!(!config.should_force_rust_log_off());
    }

    #[test]
    #[serial]
    fn test_false_values() {
        let _guard = EnvGuard::new(&[
            EnvVars::ZERV_TEST_NATIVE_GIT,
            EnvVars::ZERV_TEST_DOCKER,
            EnvVars::ZERV_FORCE_RUST_LOG_OFF,
        ]);
        unsafe {
            env::set_var(EnvVars::ZERV_TEST_NATIVE_GIT, "false");
            env::set_var(EnvVars::ZERV_TEST_DOCKER, "false");
            env::set_var(EnvVars::ZERV_FORCE_RUST_LOG_OFF, "false");
        }

        let config = ZervRuntimeConfig::load().expect("Failed to load config with false values");
        assert!(!config.should_use_native_git());
        assert!(!config.should_run_docker_tests());
        assert!(!config.should_force_rust_log_off());
    }

    #[test]
    #[serial]
    fn test_force_rust_log_off_env_var() {
        let _guard = EnvGuard::new(&[
            EnvVars::ZERV_TEST_NATIVE_GIT,
            EnvVars::ZERV_TEST_DOCKER,
            EnvVars::ZERV_FORCE_RUST_LOG_OFF,
        ]);
        unsafe {
            env::remove_var(EnvVars::ZERV_TEST_NATIVE_GIT);
            env::remove_var(EnvVars::ZERV_TEST_DOCKER);
            env::set_var(EnvVars::ZERV_FORCE_RUST_LOG_OFF, "true");
        }

        let config = ZervRuntimeConfig::load()
            .expect("Failed to load config with force rust log off enabled");
        assert!(!config.should_use_native_git());
        assert!(config.should_run_docker_tests());
        assert!(config.should_force_rust_log_off());
    }
}
