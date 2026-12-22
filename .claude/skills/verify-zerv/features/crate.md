# Rust crate

## Sub-features

- The files `cargo package` ships build as a library dependency, and `version`, `flow`, `check` and `render` work from it.

## How to get to it (user POV)

`cargo add zerv`, then call `zerv::render(...)`.

## Driving it with cargo

```bash
. "$RUN/env.sh"
cd "$RUN/src"
cargo package --quiet --allow-dirty --no-verify -p zerv
rm -rf "$RUN/crate"; mkdir -p "$RUN/crate/app/src"
tar -xzf target/package/zerv-0.0.0.crate -C "$RUN/crate"
cat >"$RUN/crate/app/Cargo.toml" <<TOML
[package]
name = "zerv-consumer"
version = "0.1.0"
edition = "2024"

[dependencies]
zerv = { path = "../zerv-0.0.0" }

[workspace]
TOML
cat >"$RUN/crate/app/src/main.rs" <<'RS'
fn main() -> Result<(), zerv::ZervError> {
    let repo = std::env::args().nth(1);
    let pep440 = zerv::render(zerv::RenderOptions {
        version: "1.2.3-rc.1".to_string(),
        output_format: Some("pep440".to_string()),
        ..Default::default()
    })?;
    assert_eq!(pep440, "1.2.3rc1");
    println!("{}", zerv::version(zerv::VersionOptions { directory: repo.clone(), ..Default::default() })?);
    println!("{}", zerv::flow(zerv::FlowOptions { directory: repo, ..Default::default() })?);
    println!("{}", zerv::check(zerv::CheckOptions { version: "1.2.3".to_string(), ..Default::default() })?);
    Ok(())
}
RS
cd "$RUN/crate/app"
cargo run --quiet -- "$RUN/sample"
```

Pass: the first two lines equal `zerv version` and `zerv flow` in `cli.md`, and the third is the output of `zerv check 1.2.3`.

## Gotchas

- `bake build` restores version `0.0.0` in the source tree when it ends, so the packed crate is `0.0.0`.
