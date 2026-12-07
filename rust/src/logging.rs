use tracing_subscriber::{
    EnvFilter,
    fmt,
};

use crate::config::EnvVars;

/// Initialize logging based on --verbose flag and RUST_LOG environment variable
///
/// Verbosity levels (simple and practical):
/// - false (default): error only
/// - true (-v / --verbose): debug (sufficient for all debugging)
///
/// Priority order:
/// 1. RUST_LOG environment variable (if set) - full control
/// 2. --verbose flag - enables debug level
/// 3. Default - error level only (Rust standard)
pub fn init_logging(verbose: bool) {
    let _result = subscriber_builder(verbose).try_init();
}

/// Run `f` with zerv's stderr logging active for this thread only, as the
/// library's `verbose` option. Unlike [`init_logging`], it leaves the global
/// subscriber alone, so it never clashes with the caller's own `tracing` setup.
pub fn with_scoped_logging<T>(verbose: bool, f: impl FnOnce() -> T) -> T {
    if !verbose {
        return f();
    }
    tracing::subscriber::with_default(subscriber_builder(verbose).finish(), f)
}

fn subscriber_builder(
    verbose: bool,
) -> fmt::SubscriberBuilder<
    fmt::format::DefaultFields,
    fmt::format::Format<fmt::format::Compact>,
    EnvFilter,
    fn() -> std::io::Stderr,
> {
    fmt()
        .with_writer(std::io::stderr as fn() -> std::io::Stderr)
        .with_env_filter(log_filter(verbose))
        .with_target(false)
        .compact()
}

fn log_filter(verbose: bool) -> EnvFilter {
    let config = crate::config::ZervRuntimeConfig::load().unwrap_or_default();
    if config.should_force_rust_log_off() {
        // ZERV_FORCE_RUST_LOG_OFF is set to true/1 - force logging off for CI
        EnvFilter::new("off")
    } else if let Ok(rust_log) = std::env::var(EnvVars::RUST_LOG) {
        EnvFilter::new(rust_log)
    } else if verbose {
        EnvFilter::new("zerv=debug")
    } else {
        EnvFilter::new("error")
    }
}

#[cfg(test)]
mod tests {
    use std::io;
    use std::sync::{
        Arc,
        Mutex,
    };

    use rstest::rstest;
    use tracing_subscriber::fmt::MakeWriter;

    use super::*;

    #[derive(Clone, Default)]
    struct Captured(Arc<Mutex<Vec<u8>>>);

    impl Captured {
        fn text(&self) -> String {
            let bytes = self.0.lock().map(|b| b.clone()).unwrap_or_default();
            String::from_utf8_lossy(&bytes).into_owned()
        }
    }

    impl io::Write for Captured {
        fn write(&mut self, buf: &[u8]) -> io::Result<usize> {
            self.0
                .lock()
                .map_err(|e| io::Error::other(e.to_string()))?
                .extend_from_slice(buf);
            Ok(buf.len())
        }

        fn flush(&mut self) -> io::Result<()> {
            Ok(())
        }
    }

    impl<'a> MakeWriter<'a> for Captured {
        type Writer = Captured;

        fn make_writer(&'a self) -> Self::Writer {
            self.clone()
        }
    }

    #[rstest]
    #[case::verbose_takes_over(true, false)]
    #[case::quiet_leaves_caller_subscriber(false, true)]
    fn test_with_scoped_logging_restores_caller_subscriber(
        #[case] verbose: bool,
        #[case] caller_sees_inner_event: bool,
    ) {
        let captured = Captured::default();
        let caller = fmt().with_writer(captured.clone()).finish();

        let returned = tracing::subscriber::with_default(caller, || {
            let returned = with_scoped_logging(verbose, || {
                tracing::error!("inside scoped call");
                7
            });
            tracing::error!("after scoped call");
            returned
        });

        let text = captured.text();
        assert_eq!(returned, 7);
        assert_eq!(
            text.contains("inside scoped call"),
            caller_sees_inner_event,
            "caller subscriber output: {text}"
        );
        assert!(
            text.contains("after scoped call"),
            "caller subscriber must be back after the call: {text}"
        );
    }

    #[test]
    fn test_init_logging_does_not_panic() {
        let result = std::panic::catch_unwind(|| {
            init_logging(false);
        });
        assert!(
            result.is_ok(),
            "init_logging should not panic with verbose=false"
        );
    }

    #[test]
    fn test_init_logging_with_verbose_flag() {
        let result = std::panic::catch_unwind(|| {
            init_logging(true);
        });
        assert!(
            result.is_ok(),
            "init_logging should not panic with verbose=true"
        );
    }

    #[test]
    fn test_init_logging_with_rust_log_env() {
        unsafe {
            std::env::set_var(EnvVars::RUST_LOG, "debug");
        }
        let result = std::panic::catch_unwind(|| {
            init_logging(false);
        });
        unsafe {
            std::env::remove_var(EnvVars::RUST_LOG);
        }
        assert!(
            result.is_ok(),
            "init_logging should not panic with RUST_LOG set"
        );
    }

    #[test]
    fn test_init_logging_with_force_rust_log_off() {
        unsafe {
            std::env::set_var(EnvVars::ZERV_FORCE_RUST_LOG_OFF, "true");
        }
        let result = std::panic::catch_unwind(|| {
            init_logging(false);
        });
        unsafe {
            std::env::remove_var(EnvVars::ZERV_FORCE_RUST_LOG_OFF);
        }
        assert!(
            result.is_ok(),
            "init_logging should not panic with ZERV_FORCE_RUST_LOG_OFF set"
        );
    }
}
