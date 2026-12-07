use rstest::rstest;
use zerv::CheckOptions;
use zerv::utils::constants::formats;

use crate::util::TestCommand;

#[rstest]
#[case::auto_detect("1.2.3", None)]
#[case::semver("1.2.3-alpha.1", Some(formats::SEMVER))]
#[case::pep440_normalized("1.2.3alpha1", Some(formats::PEP440))]
fn check_matches_cli(#[case] version: &str, #[case] format: Option<&str>) {
    let cli_args = match format {
        Some(f) => format!("check {version} --format {f}"),
        None => format!("check {version}"),
    };
    let expected = TestCommand::run(&cli_args);

    let actual = zerv::check(CheckOptions {
        version: version.to_string(),
        format: format.map(str::to_string),
    })
    .expect("library check must succeed where the CLI does");

    assert_eq!(actual, expected);
}

#[rstest]
#[case::invalid_version("not-a-version", None)]
#[case::unknown_format("1.2.3", Some("bogus"))]
fn check_error_matches_cli(#[case] version: &str, #[case] format: Option<&str>) {
    let cli_args = match format {
        Some(f) => format!("check {version} --format {f}"),
        None => format!("check {version}"),
    };
    let cli_stderr = TestCommand::run_expect_fail(&cli_args);

    let err = zerv::check(CheckOptions {
        version: version.to_string(),
        format: format.map(str::to_string),
    })
    .expect_err("library check must fail where the CLI does");

    assert_eq!(format!("Error: {err}"), cli_stderr);
}
