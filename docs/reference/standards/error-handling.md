# Error Handling Standards

## Rules

1. **ALWAYS use `zerv::error::ZervError`** for custom errors
2. **Use `io::Error::other()`** instead of `io::Error::new(io::ErrorKind::Other, ...)`
3. **Include context** in error messages (what failed, where, why)
4. **NEVER use `unwrap()` or `expect()`** in production code (only in tests)

## Examples

```rust
// ✅ GOOD
let file = fs::read_to_string(&path)
    .map_err(|e| ZervError::Io(io::Error::other(
        format!("Failed to read config file at {}: {}", path.display(), e)
    )))?;

// ✅ GOOD - Test code with context
let fixture = GitRepoFixture::tagged("v1.0.0")
    .expect("Failed to create tagged repo - check Docker availability");

// ❌ BAD - Generic error
let file = fs::read_to_string(&path)?;

// ❌ BAD - Old pattern
return Err(ZervError::Io(io::Error::new(io::ErrorKind::Other, "failed")));
```

## Error kinds are a public contract

Each `ZervError` variant name is its `kind` (`ZervError::kind()`, derived by strum through `ZervErrorKind`, so new variants are covered automatically). With `ZERV_ERROR_FORMAT=json` the CLI writes `{"kind": ..., "message": ...}` to stderr, and the Python wrapper raises `zerv.ZervError` with that `kind`.

- `docs/adr/0001-cli-is-the-binding-contract.md` says why variant names are a contract.
- `ZervError` and `Templated` are `#[non_exhaustive]`, so they can grow. The options structs in `rust/src/api/mod.rs` are not: the attribute would forbid callers the documented `..Default::default()` literal.
- Adding a variant needs a row in the `## Error kinds` table of `docs/site/cli/zerv.mdx`. `rust/tests/integration_tests/error_format.rs:test_every_kind_is_documented` fails until it is there.
- Clap usage errors are reported as `InvalidArgument`. Any other non-`ZervError` reaching the CLI exit path (stdout IO) is reported as `Io`.
