//! Typed values for the library options. Each enum lists the values the CLI
//! accepts for one kind of flag, spelled exactly as on the command line.

use std::fmt::{
    self,
    Display,
};

use crate::schema::schema_preset_names as presets;
use crate::utils::constants::{
    formats,
    post_modes,
    pre_release_labels,
    sources,
};

macro_rules! value_enum {
    (
        $(#[$meta:meta])*
        $name:ident { $($(#[$variant_meta:meta])* $variant:ident => $value:expr),+ $(,)? }
    ) => {
        $(#[$meta])*
        #[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
        #[non_exhaustive]
        pub enum $name {
            $($(#[$variant_meta])* $variant),+
        }

        impl $name {
            /// Every variant, in CLI order.
            pub const ALL: &'static [Self] = &[$(Self::$variant),+];

            /// The value as written on the command line.
            pub fn as_str(self) -> &'static str {
                match self {
                    $(Self::$variant => $value),+
                }
            }
        }

        impl Display for $name {
            fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
                f.write_str(self.as_str())
            }
        }
    };
}

value_enum! {
    /// `--source`: where version data comes from.
    Source {
        Git => sources::GIT,
        Stdin => sources::STDIN,
        None => sources::NONE,
    }
}

value_enum! {
    /// `--input-format`. `Zerv` is accepted by `render` only.
    InputFormat {
        Auto => formats::AUTO,
        Semver => formats::SEMVER,
        Pep440 => formats::PEP440,
        Zerv => formats::ZERV,
    }
}

value_enum! {
    /// `--output-format`.
    OutputFormat {
        Semver => formats::SEMVER,
        Pep440 => formats::PEP440,
        Zerv => formats::ZERV,
    }
}

value_enum! {
    /// `--format` of `check`.
    CheckFormat {
        Semver => formats::SEMVER,
        Pep440 => formats::PEP440,
    }
}

value_enum! {
    /// `--pre-release-label`. `None` is accepted by `version` only.
    PreReleaseLabel {
        Alpha => pre_release_labels::ALPHA,
        Beta => pre_release_labels::BETA,
        Rc => pre_release_labels::RC,
        None => pre_release_labels::NONE,
    }
}

value_enum! {
    /// `--post-mode` of `flow`.
    PostMode {
        Tag => post_modes::TAG,
        Commit => post_modes::COMMIT,
    }
}

value_enum! {
    /// `--schema` preset. The `Calver*` presets are accepted by `version` only.
    Schema {
        Standard => presets::STANDARD,
        StandardNoContext => presets::STANDARD_NO_CONTEXT,
        StandardBase => presets::STANDARD_BASE,
        StandardBasePrerelease => presets::STANDARD_BASE_PRERELEASE,
        StandardBasePrereleasePost => presets::STANDARD_BASE_PRERELEASE_POST,
        StandardBasePrereleasePostDev => presets::STANDARD_BASE_PRERELEASE_POST_DEV,
        StandardBaseContext => presets::STANDARD_BASE_CONTEXT,
        StandardBasePrereleaseContext => presets::STANDARD_BASE_PRERELEASE_CONTEXT,
        StandardBasePrereleasePostContext => presets::STANDARD_BASE_PRERELEASE_POST_CONTEXT,
        StandardBasePrereleasePostDevContext => presets::STANDARD_BASE_PRERELEASE_POST_DEV_CONTEXT,
        StandardContext => presets::STANDARD_CONTEXT,
        Calver => presets::CALVER,
        CalverNoContext => presets::CALVER_NO_CONTEXT,
        CalverBase => presets::CALVER_BASE,
        CalverBasePrerelease => presets::CALVER_BASE_PRERELEASE,
        CalverBasePrereleasePost => presets::CALVER_BASE_PRERELEASE_POST,
        CalverBasePrereleasePostDev => presets::CALVER_BASE_PRERELEASE_POST_DEV,
        CalverBaseContext => presets::CALVER_BASE_CONTEXT,
        CalverBasePrereleaseContext => presets::CALVER_BASE_PRERELEASE_CONTEXT,
        CalverBasePrereleasePostContext => presets::CALVER_BASE_PRERELEASE_POST_CONTEXT,
        CalverBasePrereleasePostDevContext => presets::CALVER_BASE_PRERELEASE_POST_DEV_CONTEXT,
        CalverContext => presets::CALVER_CONTEXT,
    }
}

/// A value for a flag that also accepts a Tera template, such as `--major`.
///
/// Plain values convert with `.into()`: `Some(2.into())`. Templates are
/// rendered by zerv against the version being built:
/// `Some(Templated::Template("{{ major + 1 }}".to_string()))`.
#[derive(Debug, Clone, PartialEq, Eq)]
#[non_exhaustive]
pub enum Templated<T> {
    /// A literal value.
    Value(T),
    /// A Tera template rendered by zerv.
    Template(String),
}

impl<T> From<T> for Templated<T> {
    fn from(value: T) -> Self {
        Self::Value(value)
    }
}

impl<T: Display> Display for Templated<T> {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Value(value) => value.fmt(f),
            Self::Template(template) => f.write_str(template),
        }
    }
}

#[cfg(test)]
mod tests {
    use std::collections::HashSet;
    use std::fmt::Debug;
    use std::hash::Hash;

    use rstest::rstest;

    use super::*;

    #[allow(clippy::clone_on_copy)]
    fn assert_derived_traits<T: Debug + Clone + Copy + Eq + Hash>(all: &[T]) {
        let unique: HashSet<T> = all.iter().map(Clone::clone).collect();
        assert_eq!(unique.len(), all.len(), "{all:?} must hold distinct values");
        for value in all {
            assert_eq!(value.clone(), *value);
            assert!(!format!("{value:?}").is_empty());
        }
    }

    #[test]
    fn test_value_enums_derive_hash_debug_and_clone() {
        assert_derived_traits(Source::ALL);
        assert_derived_traits(InputFormat::ALL);
        assert_derived_traits(OutputFormat::ALL);
        assert_derived_traits(CheckFormat::ALL);
        assert_derived_traits(PreReleaseLabel::ALL);
        assert_derived_traits(PostMode::ALL);
        assert_derived_traits(Schema::ALL);
    }

    #[rstest]
    #[case(Templated::Value(3u32), "3")]
    #[case(Templated::Template("{{ major + 1 }}".to_string()), "{{ major + 1 }}")]
    fn test_templated_displays_value_or_template(
        #[case] value: Templated<u32>,
        #[case] expected: &str,
    ) {
        assert_eq!(value.to_string(), expected);
    }

    #[test]
    fn test_templated_from_value() {
        assert_eq!(
            Templated::from(PreReleaseLabel::Beta).to_string(),
            pre_release_labels::BETA
        );
    }
}
