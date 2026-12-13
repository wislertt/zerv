from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Literal, NamedTuple, get_args

from bakelib.managed_content import ManagedContentError, ManagedFile
from bakelib.spaces.base.steps import DeployWhen, DeployWorkflow, TokenAccess, TokenPermission
from bakelib.spaces.github_actions import ZervFlowJob, ZervFlowJobs
from bakelib.spaces.github_actions._deploy_jobs import (
    ALLOW_FAIL,
    BUILD_JOB,
    PRE_RELEASE_JOB,
    STEPS_ANCHOR,
    VERSIONING_JOB,
    WHEN_CONDITIONS,
    _if,
    _needs,
)
from bakelib.spaces.github_actions._job_text import indent, pin_blocks
from bakelib.spaces.github_actions.shared_ci import BUILD, install_step
from bakelib.spaces.github_actions.zerv_flow import _sections_of

Access = TokenAccess
Permission = TokenPermission
Dist = Literal["merged", "by-target"]
VersionFormat = Literal["semver", "pep440"]
CiBuild = Literal["always", "with-deploys"]
WORKFLOWS: tuple[DeployWorkflow, ...] = get_args(DeployWorkflow)
ARTIFACTS_DIR = "artifacts"
WORKFLOWS_DIR = ".github/workflows"
STEPS_BLOCK = "deploy_steps"
SETUP_STEPS = """\
- name: checkout
  uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1

- name: setup-mise
  uses: jdx/mise-action@138657d3802327733c2c415677eb495ff96a46ca # v5.6.0
  with:
      cache: false # a publishing job restores no cache

{install}- name: setup-path
  run: echo "$GITHUB_WORKSPACE/.venv/bin" >> "$GITHUB_PATH"

"""
DOWNLOAD_DIST = """\
- name: download-dist
  uses: actions/download-artifact@9000827ccba6bdab643e8b6fd33ac0654aef8333 # v8.0.2
  with:
      pattern: dist-*
      path: {path}/
{merge}
"""
DOWNLOADS: dict[Dist, str] = {
    "merged": DOWNLOAD_DIST.format(path="dist", merge="      merge-multiple: true\n"),
    "by-target": DOWNLOAD_DIST.format(path=ARTIFACTS_DIR, merge=""),
}
JOB_HEAD = """\
name: {job}
{gates}runs-on: {{% editable {block}_runs_on %}}ubuntu-latest{{% endeditable %}}
timeout-minutes: {{% editable {block}_timeout %}}15{{% endeditable %}}
permissions:
{permissions}env:
{env}defaults:
    run:
        shell: bash
"""
WORKFLOW_HEAD = """\
# the caller grants the permissions: asking for more here fails a dry-run caller that grants less
# jactionlint ignore=excessive-permissions
name: {job}

on:
    workflow_call:
        inputs:
{version_input}            dry_run:
                required: false
                type: boolean
                default: false
                description: "Check the deploy and upload nothing"

defaults:
    run:
        shell: bash

jobs:
    {job}:
        name: {job}
        runs-on: {{% editable runs_on %}}ubuntu-latest{{% endeditable %}}
        timeout-minutes: {{% editable timeout %}}15{{% endeditable %}}
        env:
{env}        steps:
"""
VERSION_INPUT = """\
            version:
                required: true
                type: string
                description: "{version} version to deploy"
"""
SKIP_IN_DRY_RUN = "  if: ${{ !inputs.dry_run }}\n"


@dataclass(frozen=True)
class RegistryJob:
    permissions: Mapping[str, Permission]
    dist: Dist | None = "merged"
    version: VersionFormat | None = None
    auth: str = ""
    token: str | None = None
    env: Mapping[str, str] = field(default_factory=dict)
    # its own workflow file, called from ci and cd, so both run one copy of the steps
    reusable: bool = False


class DeployJob(NamedTuple):
    workflow: DeployWorkflow
    registry: str
    allow_fail: bool = False
    when: DeployWhen | None = None
    after: tuple[str, ...] = ()
    dry_run: bool = False


def _lines(mapping: Mapping[str, str], margin: str) -> str:
    return "".join(f"{margin}{key}: {value}\n" for key, value in mapping.items())


def _reject_invalid_deploy_jobs(
    workflow: DeployWorkflow,
    deploys: Sequence[DeployJob],
    registry_jobs: Mapping[str, RegistryJob],
    declared: Collection[str],
) -> None:
    earlier: list[str] = []
    for deploy in deploys:
        where = f"_get_deploy_jobs(): {deploy}"
        if deploy.registry not in registry_jobs:
            raise ManagedContentError(
                f"{where}: registry {deploy.registry!r} has no RegistryJob; give one of "
                f"{sorted(registry_jobs)} or add it in `_get_registry_jobs()`"
            )
        if deploy.registry in earlier:
            raise ManagedContentError(
                f"{where}: {workflow} deploys to {deploy.registry!r} twice; list each Registry "
                f"once per workflow"
            )
        for name in deploy.after:
            if name not in earlier:
                raise ManagedContentError(
                    f"{where}: after names {name!r}, which {workflow} does not deploy before "
                    f"it; list the deploy to {name!r} earlier in {workflow}, or drop it"
                )
        if deploy.allow_fail and registry_jobs[deploy.registry].reusable:
            raise ManagedContentError(
                f"{where}: a job that calls a reusable workflow takes no continue-on-error; drop "
                f"allow_fail or make the RegistryJob not reusable"
            )
        earlier.append(deploy.registry)
        if deploy.when is None:
            continue
        if deploy.when not in WHEN_CONDITIONS:
            raise ManagedContentError(
                f"{where}: when is {deploy.when!r}; give one of {list(WHEN_CONDITIONS)} or None"
            )
        if workflow != "ci" or PRE_RELEASE_JOB not in declared:
            raise ManagedContentError(
                f"{where}: a deploy job with a `when` reads the outputs of job "
                f"{PRE_RELEASE_JOB!r}, which ci declares with ZERV_CI_VERSIONING; drop `when` or "
                f"move the job to ci"
            )


def _build_job(
    workflow: DeployWorkflow,
    deploys: Sequence[DeployJob],
    registry_jobs: Mapping[str, RegistryJob],
    ci_build: CiBuild,
) -> str | None:
    always = workflow == "ci" and ci_build == "always"
    users = [deploy for deploy in deploys if registry_jobs[deploy.registry].dist]
    if not (always or users):
        return None
    whens = [deploy.when for deploy in users]
    needs, gate = [VERSIONING_JOB], ""
    # a build no deploy job of the run uses is skipped with them
    if not always and all(whens):
        needs.append(PRE_RELEASE_JOB)
        gate = _if(dict.fromkeys(when for when in whens if when))
    return (
        f"{_needs(needs)}{gate}uses: $/{BUILD.path}\nwith:\n"
        f"    version: ${{{{ fromJson(needs.{VERSIONING_JOB}.outputs.versions).pep440 }}}}\n"
    )


def _steps(deploy: DeployJob, registry_job: RegistryJob, install: str) -> str:
    env = dict(registry_job.env)
    if registry_job.token and not deploy.dry_run:
        env["BAKE_PUBLISH_TOKEN"] = registry_job.token
    run = 'bake deploy --registry "$REGISTRY"'
    run += ' --version "$VERSION"' if registry_job.version else ""
    run += " --dry-run" if deploy.dry_run else ""
    return (
        SETUP_STEPS.format(install=install)
        + (DOWNLOADS[registry_job.dist] if registry_job.dist else "")
        + ("" if deploy.dry_run else registry_job.auth)
        + "- name: deploy\n"
        + (f"  env:\n{_lines(env, '      ')}" if env else "")
        + f"  run: {run}\n"
    )


def workflow_path(registry: str) -> str:
    return f"{WORKFLOWS_DIR}/deploy-{registry}.yml"


def _gates(deploy: DeployJob, registry_job: RegistryJob) -> str:
    needs = [BUILD_JOB] if registry_job.dist else []
    needs += [VERSIONING_JOB] if registry_job.version else []
    needs += [PRE_RELEASE_JOB] if deploy.when else []
    needs += [f"deploy-{registry}" for registry in deploy.after]
    gates = _needs(needs) if needs else ""
    gates += _if([deploy.when]) if deploy.when else ""
    gates += ALLOW_FAIL if deploy.allow_fail else ""
    return gates


def _permissions(deploy: DeployJob, registry_job: RegistryJob) -> str:
    # a dry run uploads nothing, so it gets no write grant
    granted = {
        scope: permission
        for scope, permission in registry_job.permissions.items()
        if not (deploy.dry_run and permission.access == "write")
    }
    permissions = "" if "contents" in granted else "    contents: read\n"
    return permissions + "".join(
        f"    {scope}: {permission.access} # {permission.why}\n"
        for scope, permission in granted.items()
    )


def _version(registry_job: RegistryJob) -> str:
    return f"${{{{ fromJson(needs.{VERSIONING_JOB}.outputs.versions).{registry_job.version} }}}}"


def _head(deploy: DeployJob, registry_job: RegistryJob, job: str) -> str:
    env = {"REGISTRY": deploy.registry}
    if registry_job.version:
        env["VERSION"] = _version(registry_job)
    return JOB_HEAD.format(
        job=job,
        gates=_gates(deploy, registry_job),
        block=job.replace("-", "_"),
        permissions=_permissions(deploy, registry_job),
        env=_lines(env, "    "),
    )


def _caller(deploy: DeployJob, registry_job: RegistryJob, job: str) -> str:
    inputs = {"version": _version(registry_job)} if registry_job.version else {}
    inputs |= {"dry_run": "true"} if deploy.dry_run else {}
    return (
        f"name: {job}\n{_gates(deploy, registry_job)}"
        f"permissions:\n{_permissions(deploy, registry_job)}"
        f"uses: $/{workflow_path(deploy.registry)}\n"
        + (f"with:\n{_lines(inputs, '    ')}" if inputs else "")
    )


def deploy_workflow(
    registry: str, registry_job: RegistryJob, install_commands: list[str]
) -> ManagedFile:
    job = f"deploy-{registry}"
    env = {"REGISTRY": registry}
    env |= {"VERSION": "${{ inputs.version }}"} if registry_job.version else {}
    env["DRY_RUN"] = "${{ inputs.dry_run && '--dry-run' || '' }}"
    auth = registry_job.auth
    if auth:
        first, _, rest = auth.partition("\n")
        auth = f"{first}\n{SKIP_IN_DRY_RUN}{rest}"
    step_env = dict(registry_job.env)
    if registry_job.token:
        step_env["BAKE_PUBLISH_TOKEN"] = registry_job.token
    run = 'bake deploy --registry "$REGISTRY"'
    run += ' --version "$VERSION"' if registry_job.version else ""
    run += ' ${DRY_RUN:+"$DRY_RUN"}'
    steps = (
        SETUP_STEPS.format(install=install_step(install_commands))
        + (DOWNLOADS[registry_job.dist] if registry_job.dist else "")
        + auth
        + "- name: deploy\n"
        + (f"  env:\n{_lines(step_env, '      ')}" if step_env else "")
        + f"  run: {run}\n"
        + f"{{% editable {STEPS_BLOCK} %}}\n{{% endeditable %}}\n"
    )
    version_input = (
        VERSION_INPUT.format(version=registry_job.version) if registry_job.version else ""
    )
    head = WORKFLOW_HEAD.format(job=job, version_input=version_input, env=_lines(env, " " * 12))
    text = head + indent(indent(indent(steps)))
    text = "".join(line for line, _ in pin_blocks("deploy", text, set()))
    return ManagedFile.from_text(text, package=__package__, name=f"deploy-{registry}.yml")


def deploy_jobs(
    workflow: DeployWorkflow,
    deploys: Sequence[DeployJob],
    registry_jobs: Mapping[str, RegistryJob],
    declared: Collection[str],
    install_commands: list[str],
    ci_build: CiBuild = "with-deploys",
) -> list[tuple[str, str]]:
    _reject_invalid_deploy_jobs(workflow, deploys, registry_jobs, declared)
    build = _build_job(workflow, deploys, registry_jobs, ci_build)
    needs_versioning = build is not None or any(
        registry_jobs[deploy.registry].version for deploy in deploys
    )
    if needs_versioning and VERSIONING_JOB not in declared:
        raise ManagedContentError(
            f"_get_deploy_jobs(): {workflow} builds or deploys a version but declares no job "
            f"{VERSIONING_JOB!r}, whose outputs give it"
        )
    jobs = [] if build is None else [(BUILD_JOB, build)]
    install = install_step(install_commands)
    steps = [
        ""
        if registry_jobs[deploy.registry].reusable
        else _steps(deploy, registry_jobs[deploy.registry], install)
        for deploy in deploys
    ]
    # jobs with the same steps alias the first one's, for one pin block each
    shared = [text for text in dict.fromkeys(steps) if text and steps.count(text) > 1]
    anchors = {text: STEPS_ANCHOR + (f"-{n + 1}" if n else "") for n, text in enumerate(shared)}
    written: set[str] = set()
    taken: set[str] = set()
    for deploy, body in zip(deploys, steps, strict=True):
        job = f"deploy-{deploy.registry}"
        if not body:
            jobs.append((job, _caller(deploy, registry_jobs[deploy.registry], job)))
            continue
        text = _head(deploy, registry_jobs[deploy.registry], job)
        if body in written:
            text += f"steps: *{anchors[body]}\n"
        else:
            block = STEPS_BLOCK + (f"_{len(written) + 1}" if written else "")
            written.add(body)
            anchor = f" &{anchors[body]}" if body in anchors else ""
            body += f"{{% editable {block} %}}\n{{% endeditable %}}\n"
            text += f"steps:{anchor}\n{indent(body)}"
            text = "".join(line for line, _ in pin_blocks("deploy", text, taken))
        jobs.append((job, text))
    return jobs


def add_deploy_jobs(
    jobs: ZervFlowJobs,
    deploys: Sequence[DeployJob],
    registry_jobs: Mapping[str, RegistryJob],
    install_commands: list[str],
    ci_build: CiBuild,
) -> None:
    for deploy in deploys:
        if deploy.workflow not in WORKFLOWS:
            raise ManagedContentError(
                f"_get_deploy_jobs(): {deploy}: workflow {deploy.workflow!r} is not ci or cd"
            )
    for workflow in WORKFLOWS:
        flow = getattr(jobs, workflow)
        declared = {job.name for section in _sections_of(flow) for job in section.jobs}
        listed = [deploy for deploy in deploys if deploy.workflow == workflow]
        for registry in dict.fromkeys(deploy.registry for deploy in listed):
            if registry_jobs[registry].reusable:
                jobs.workflows[workflow_path(registry)] = deploy_workflow(
                    registry, registry_jobs[registry], install_commands
                )
        flow.deploy_without_env.jobs += [
            ZervFlowJob(name, text)
            for name, text in deploy_jobs(
                workflow, listed, registry_jobs, declared, install_commands, ci_build
            )
        ]
