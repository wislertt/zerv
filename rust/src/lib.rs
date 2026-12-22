//! Zerv: dynamic versions from git and other VCS data.
//!
//! The library API is four functions, each mirroring a CLI subcommand and
//! returning exactly the string the CLI prints:
//!
//! - [`version()`] for `zerv version`
//! - [`flow()`] for `zerv flow`
//! - [`check()`] for `zerv check`
//! - [`render()`] for `zerv render`
//!
//! Build options with `..Default::default()` so new fields do not break you.
//!
//! ```
//! let options = zerv::RenderOptions {
//!     output_format: Some(zerv::OutputFormat::Pep440),
//!     ..Default::default()
//! };
//! let pep440 = zerv::render("1.2.3-rc.1", options)?;
//! assert_eq!(pep440, "1.2.3rc1");
//! # Ok::<(), zerv::ZervError>(())
//! ```

mod api;

#[doc(hidden)]
pub mod cli;
#[doc(hidden)]
pub mod config;
#[doc(hidden)]
pub mod error;
#[doc(hidden)]
pub mod logging;
#[doc(hidden)]
pub mod pipeline;
#[doc(hidden)]
pub mod schema;
#[cfg(any(test, feature = "test-utils"))]
#[doc(hidden)]
pub mod test_utils;
#[doc(hidden)]
pub mod utils;
#[doc(hidden)]
pub mod vcs;
#[doc(hidden)]
pub mod version;

pub use api::{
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
    check,
    flow,
    render,
    version,
};
pub use error::ZervError;

#[cfg(test)]
mod test_setup {

    #[ctor::ctor(unsafe)]
    fn init_test_logging() {
        let _ = dotenvy::dotenv().ok();
        crate::logging::init_logging(false);
    }
}
