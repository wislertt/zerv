# Pipeline Architecture

## High-Level Flow

```
Input → VCS Detection → Version Parsing → Transformation → Format Output
```

## Detailed CLI Pipeline

```
Input → Version Object → Zerv Object → Transform → Output Version Object → Display
```

## State-Based Versioning Tiers

The presets `standard` and `calver` pick their parts from the repository state (`rust/src/schema/presets.rs`). For `standard`:

- **Tier 1** (on a tag, clean): `1.2.3`, or `1.2.3-rc.1` on a prerelease tag.
- **Tier 2** (commits after the tag, clean): adds a slot for the post part, and the build context `+<branch>.<distance>.g<hash>`, as in `1.2.3+feature.login.5.gabcdef1`.
- **Tier 3** (dirty): also adds a slot for the dev part. With `--post 5 --dev 99` it gives `1.2.3-post.5.dev.99+feature.login.5.gabcdef1`.

An empty slot is left out. The tag, `--post` and `--dev` (or `--bump-post` and `--bump-dev`), or `zerv flow` fill the slots. Distance and a dirty tree do not, so plain `zerv version` after a `1.2.3` tag adds only the build context, clean or dirty. The `-no-context` presets drop the build context, and the `-base` ones fix the parts whatever the state.

## Test Infrastructure

- **Environment-aware Git testing**: Uses `DockerGit` locally, `NativeGit` in CI
- **`GitOperations` trait**: Unified interface for both implementations
- **`GitRepoFixture`**: Creates isolated test repositories with specific states
- **`TestDir`**: Temporary directory management with automatic cleanup

## Performance Standards

- Parse 1000+ versions in <100ms
- Minimal VCS command calls (batch when possible)
- Use compiled regex patterns for speed
- Zero-copy string operations where possible
