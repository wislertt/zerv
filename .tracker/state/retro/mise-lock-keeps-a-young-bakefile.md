# `mise lock --bump` keeps the old bakefile inside the release-age cutoff

- **Repeated work**: `mise lock --bump` leaves `pipx:bakefile` in `mise.lock` at the old version while the new release is younger than mise's release-age cutoff. `MISE_MINIMUM_RELEASE_AGE=0 mise lock --bump npm:oxfmt pipx:bakefile` moved it, with its uv dependency graph in `.mise/locks/`.

Seen: 2026-12-23
