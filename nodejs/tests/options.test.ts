import assert from "node:assert/strict"
import { mkdtempSync, writeFileSync } from "node:fs"
import { tmpdir } from "node:os"
import { join } from "node:path"
import { describe, test } from "node:test"

import {
    check,
    type CheckOptions,
    checkSync,
    flow,
    type FlowOptions,
    flowSync,
    render,
    type RenderOptions,
    renderSync,
    version,
    type VersionOptions,
    versionSync,
} from "zerv-version"

import { forms } from "./helpers.ts"

// The Python keywords before codegen, in camelCase, plus configFile on every command.
const VERSION_KEYS = [
    "source",
    "stdin",
    "inputFormat",
    "repoPath",
    "outputFormat",
    "outputTemplate",
    "outputPrefix",
    "schema",
    "schemaRon",
    "tagVersion",
    "distance",
    "dirty",
    "noDirty",
    "clean",
    "bumpedBranch",
    "bumpedCommitHash",
    "bumpedTimestamp",
    "major",
    "minor",
    "patch",
    "epoch",
    "post",
    "dev",
    "preReleaseLabel",
    "preReleaseNum",
    "custom",
    "core",
    "extraCore",
    "build",
    "bumpMajor",
    "bumpMinor",
    "bumpPatch",
    "bumpPost",
    "bumpDev",
    "bumpPreReleaseNum",
    "bumpEpoch",
    "bumpPreReleaseLabel",
    "bumpCore",
    "bumpExtraCore",
    "bumpBuild",
    "bumpContext",
    "noBumpContext",
    "configFile",
] as const satisfies readonly (keyof VersionOptions)[]

const FLOW_KEYS = [
    "repoPath",
    "source",
    "stdin",
    "verbose",
    "inputFormat",
    "outputFormat",
    "outputTemplate",
    "outputPrefix",
    "preReleaseLabel",
    "preReleaseNum",
    "postMode",
    "branchRules",
    "tagVersion",
    "distance",
    "dirty",
    "noDirty",
    "clean",
    "bumpedBranch",
    "bumpedCommitHash",
    "bumpedTimestamp",
    "major",
    "minor",
    "patch",
    "epoch",
    "post",
    "hashBranchLen",
    "schema",
    "schemaRon",
    "configFile",
] as const satisfies readonly (keyof FlowOptions)[]

const CHECK_KEYS = ["format", "verbose", "configFile"] as const satisfies readonly (keyof CheckOptions)[]

const RENDER_KEYS = [
    "inputFormat",
    "outputFormat",
    "outputTemplate",
    "outputPrefix",
    "configFile",
] as const satisfies readonly (keyof RenderOptions)[]

function unset(keys: readonly string[]): Record<string, undefined> {
    return Object.fromEntries(keys.map((key) => [key, undefined]))
}

function configFile(content: string): string {
    const path = join(mkdtempSync(join(tmpdir(), "zerv-js-")), "zerv.toml")
    writeFileSync(path, content)
    return path
}

describe("every existing option name is accepted", () => {
    test("version", () => {
        assert.equal(
            versionSync({ ...unset(VERSION_KEYS), source: "none", tagVersion: "1.2.3" }),
            "1.2.3"
        )
    })

    test("flow", () => {
        const result = flowSync({ ...unset(FLOW_KEYS), source: "none", tagVersion: "1.2.3" })
        assert.equal(result, "1.2.3")
    })

    test("check", () => {
        assert.ok(checkSync("1.2.3", unset(CHECK_KEYS)))
    })

    test("render", () => {
        assert.equal(renderSync("1.2.3", unset(RENDER_KEYS)), "1.2.3")
    })
})

for (const [form, callVersion] of forms(version, versionSync)) {
    describe(`version options (${form})`, () => {
        test("source none", async () => {
            assert.equal(await callVersion({ source: "none", tagVersion: "v1.2.3" }), "1.2.3")
        })

        test("configFile applies", async () => {
            const path = configFile('output_template = "v{{major}}"\n')
            assert.equal(
                await callVersion({ source: "none", tagVersion: "1.2.3", configFile: path }),
                "v1"
            )
        })

        test("repeatable option accepts an array", async () => {
            const result = await callVersion({
                source: "none",
                tagVersion: "1.2.3",
                core: ["0=5", "1=6"],
            })
            assert.equal(result, "5.6.3")
        })

        test("repeatable option accepts a single string", async () => {
            assert.equal(
                await callVersion({ source: "none", tagVersion: "1.2.3", core: "0=5" }),
                "5.2.3"
            )
        })

        test("optional-value option as a bare flag", async () => {
            assert.equal(
                await callVersion({ source: "none", tagVersion: "1.2.3", bumpMajor: true }),
                "2.0.0"
            )
        })

        test("templated integer option accepts a template", async () => {
            const result = await callVersion({
                source: "none",
                tagVersion: "1.2.3",
                major: "{{ minor }}",
            })
            assert.equal(result, "2.2.3")
        })

        test("unknown option throws TypeError", async () => {
            const options = { notAFlag: true } as unknown as VersionOptions
            await assert.rejects(callVersion(options), TypeError)
        })

        test("snake_case option name throws TypeError", async () => {
            const options = { tag_version: "1.2.3" } as unknown as VersionOptions
            await assert.rejects(callVersion(options), TypeError)
        })
    })
}

for (const [form, callFlow] of forms(flow, flowSync)) {
    test(`flow source none (${form})`, async () => {
        const result = await callFlow({
            source: "none",
            tagVersion: "v1.2.3",
            distance: 2,
            bumpedBranch: "feature/x",
        })
        assert.equal(result, "1.2.4-alpha.14209.post.2+feature.x.2")
    })
}

for (const [form, callRender] of forms(render, renderSync)) {
    test(`render accepts verbose (${form})`, async () => {
        assert.equal(await callRender("1.2.3", { verbose: true }), "1.2.3")
    })
}

for (const [form, callCheck] of forms(check, checkSync)) {
    test(`check positional version (${form})`, async () => {
        assert.ok(await callCheck("1.2.3", { format: "semver" }))
    })
}
