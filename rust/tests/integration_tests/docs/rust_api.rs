use zerv::test_utils::{
    GitRepoFixture,
    should_run_docker_tests,
};
use zerv::{
    CheckFormat,
    CheckOptions,
    FlowOptions,
    OutputFormat,
    RenderOptions,
    Schema,
    Source,
    Templated,
    VersionOptions,
    ZervError,
};

#[test]
fn test_rust_api_page_version_from_repo_example() {
    if !should_run_docker_tests() {
        return;
    }
    let fixture = GitRepoFixture::tagged("v1.0.0").expect("Failed to create tagged git fixture");

    let v = zerv::version(VersionOptions {
        repo_path: Some(fixture.path().to_string_lossy().into_owned()),
        ..Default::default()
    })
    .expect("version must succeed on a tagged repo");
    assert_eq!(v, "1.0.0");
}

#[test]
fn test_rust_api_page_version_without_git_example() {
    let v = zerv::version(VersionOptions {
        source: Some(Source::None),
        tag_version: Some("v1.2.3".to_string()),
        distance: Some(3),
        bumped_branch: Some("main".to_string()),
        bumped_commit_hash: Some("abc1234".to_string()),
        ..Default::default()
    })
    .expect("version must succeed with source none");
    assert_eq!(v, "1.2.3+main.3.abc1234");
}

#[test]
fn test_rust_api_page_flow_example() {
    let v = zerv::flow(FlowOptions {
        source: Some(Source::None),
        tag_version: Some("1.0.0".to_string()),
        distance: Some(2),
        bumped_branch: Some("feature/login".to_string()),
        bumped_commit_hash: Some("abc1234".to_string()),
        schema: Some(Schema::StandardBasePrereleasePost),
        ..Default::default()
    })
    .expect("flow must succeed with source none");
    assert_eq!(v, "1.0.1-alpha.15096.post.2");
}

#[test]
fn test_rust_api_page_check_example() {
    let report = zerv::check("1.2.3-rc.2", CheckOptions::default())
        .expect("check must accept a valid version");
    assert_eq!(
        report,
        "Version: 1.2.3-rc.2\n\
         ✓ Valid PEP440 format (normalized: 1.2.3rc2)\n\
         ✓ Valid SemVer format"
    );
}

#[test]
fn test_rust_api_page_render_example() {
    let v = zerv::render(
        "1.2.3-alpha.1",
        RenderOptions {
            output_format: Some(OutputFormat::Pep440),
            ..Default::default()
        },
    )
    .expect("render must convert a valid version");
    assert_eq!(v, "1.2.3a1");
}

#[test]
fn test_rust_api_page_error_example() {
    let err = zerv::check(
        "invalid",
        CheckOptions {
            format: Some(CheckFormat::Semver),
            ..Default::default()
        },
    )
    .expect_err("check must reject an invalid version");
    assert!(matches!(err, ZervError::InvalidVersion(_)));
    assert_eq!(err.kind(), "InvalidVersion");
    assert_eq!(
        err.to_string(),
        "Invalid version: invalid - Invalid SemVer format"
    );
}

#[test]
fn test_rust_api_page_templated_example() {
    let v = zerv::version(VersionOptions {
        source: Some(Source::None),
        tag_version: Some("1.2.3".to_string()),
        major: Some(Templated::Template("{{ major + 1 }}".to_string())),
        bump_minor: Some(1.into()),
        schema: Some(Schema::StandardBase),
        ..Default::default()
    })
    .expect("templated and plain overrides must apply");
    assert_eq!(v, "2.3.0");
}
