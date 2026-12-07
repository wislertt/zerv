use rstest::rstest;
use zerv::utils::constants::formats;
use zerv::{
    RenderOptions,
    ZervError,
};

use crate::util::TestCommand;

#[rstest]
#[case::semver_to_pep440(
    "render 1.2.3-alpha.1 --output-format pep440",
    RenderOptions {
        version: "1.2.3-alpha.1".to_string(),
        output_format: Some(formats::PEP440.to_string()),
        ..Default::default()
    }
)]
#[case::template(
    "render 1.2.3 --output-template v{{major}}.{{minor}}",
    RenderOptions {
        version: "1.2.3".to_string(),
        output_template: Some("v{{major}}.{{minor}}".to_string()),
        ..Default::default()
    }
)]
#[case::prefix_with_explicit_input(
    "render 1.2.3a1 --input-format pep440 --output-prefix release-",
    RenderOptions {
        version: "1.2.3a1".to_string(),
        input_format: Some(formats::PEP440.to_string()),
        output_prefix: Some("release-".to_string()),
        ..Default::default()
    }
)]
fn render_matches_cli(#[case] cli_args: &str, #[case] options: RenderOptions) {
    let expected = TestCommand::run(cli_args);
    let actual = zerv::render(options).expect("library render must succeed where the CLI does");
    assert_eq!(actual, expected);
}

#[test]
fn render_error_matches_cli() {
    let cli_stderr =
        TestCommand::run_expect_fail("render 1.2.3 --output-template v{{major}} --output-prefix x");

    let err = zerv::render(RenderOptions {
        version: "1.2.3".to_string(),
        output_template: Some("v{{major}}".to_string()),
        output_prefix: Some("x".to_string()),
        ..Default::default()
    })
    .expect_err("template plus prefix must conflict");

    assert_eq!(format!("Error: {err}"), cli_stderr);
}

#[test]
fn render_rejects_value_the_cli_rejects() {
    let cli_stderr = TestCommand::run_expect_fail("render 1.2.3 --output-format bogus");

    let err = zerv::render(RenderOptions {
        version: "1.2.3".to_string(),
        output_format: Some("bogus".to_string()),
        ..Default::default()
    })
    .expect_err("an invalid output format must fail");

    let ZervError::InvalidArgument(message) = &err else {
        panic!("expected InvalidArgument, got {err:?}");
    };
    let first_line = cli_stderr.lines().next().unwrap_or_default();
    assert!(
        message.starts_with(first_line),
        "library message {message:?} must start with CLI line {first_line:?}"
    );
}
