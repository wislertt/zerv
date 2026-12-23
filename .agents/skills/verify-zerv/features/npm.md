# npm package

## Sub-features

- `npx zerv` runs the binary of the host's platform package.
- `import { render } from "zerv-version"` works, async and sync.
- Both return while standard input is a pipe that stays open.

## How to get to it (user POV)

`npm install zerv-version`, then `npx zerv` or an import.

## Driving it with node and npm

```bash
. "$RUN/env.sh"
js="$RUN/src/nodejs"; w="$RUN/npm"
rm -rf "$w"; mkdir -p "$w/bins" "$w/main" "$w/tgz" "$w/app"
cd "$js"
node --input-type=module -e '
import { PLATFORM_TARGETS, platformTarget, hostLibc } from "./dist/platforms.js"
import { copyFileSync, writeFileSync } from "node:fs"
const [bins, zerv, out] = process.argv.slice(1)
const asset = t => `${bins}/zerv-${t.rustTarget}${t.os === "win32" ? ".exe" : ""}`
for (const t of PLATFORM_TARGETS) writeFileSync(asset(t), "")
const host = platformTarget(process.platform, process.arch, hostLibc())
copyFileSync(zerv, asset(host))
writeFileSync(out, host.packageName.split("/")[1])
' "$w/bins" "$ZERV" "$w/host"
cp -R package.json dist "$w/main/"
node scripts/platform-packages.ts --binaries "$w/bins" --out "$w/packages" --version "$ZERV_EXPECTED" --main-package "$w/main"
npm pack --silent "$w/main" "$w/packages/$(cat "$w/host")" --pack-destination "$w/tgz"
cd "$w/app"
npm init -y >/dev/null
npm install --no-audit --no-fund "$w"/tgz/*.tgz
npx --no-install zerv --version
npx --no-install zerv flow -C "$RUN/sample"
node --input-type=module -e '
import { findZervBin, render, renderSync } from "zerv-version"
console.log(findZervBin())
console.log(await render("1.2.3-rc.1", { outputFormat: "pep440" }), renderSync("1.2.3-rc.1", { outputFormat: "pep440" }))
'
```

Pass: `zerv 99.0.0`, the version `zerv flow` prints in `cli.md`, a binary path under `$RUN/npm/app/node_modules/@wisl/`, then `1.2.3rc1` twice.

With a pipe that stays open and holds nothing:

```bash
. "$RUN/env.sh"
rm -f "$RUN/open-pipe"; mkfifo "$RUN/open-pipe"; exec 3<>"$RUN/open-pipe"
unfed() { timeout 60 "$@" <&3 || { echo "exit $?: $*" >&2; kill $$; }; }
want="$(zerv version -C "$RUN/sample")"
cd "$RUN/npm/app"
test "$(unfed npx --no-install zerv version -C "$RUN/sample")" = "$want"
test "$(unfed node --input-type=module -e '
import { version, versionSync } from "zerv-version"
const options = { repoPath: process.argv[1] }
console.log(await version(options), versionSync(options))
' "$RUN/sample")" = "$want $want"
```

Pass: exit 0. `exit 124: <command>` in the output is a hang, and the block exits 143.

## Gotchas

- Only the host's platform package holds a real binary; the others are empty files that `platform-packages.ts` requires.
