import re
from collections.abc import Iterable
from dataclasses import replace

from bakelib import ZervFlowGitHubActionsSpace
from bakelib.managed_content import ManagedContentError
from bakelib.spaces.github_actions import (
    ZERV_CD_VERSIONING,
    ZERV_CI_VERSIONING,
    ZervFlowJob,
    ZervFlowJobs,
    ZervFlowSection,
    ZervFlowWorkflow,
)
from bakelib.spaces.github_actions.shared_ci import BUILD

SELF_REPO_USES = re.compile(
    r"""^(?P<head>\s*(?:- +)?uses: )["']?wislertt/zerv/(?P<path>[^@\s"']+)@[^\s"']+["']?"""
    r"""(?:[ \t]+#.*)?$""",
    re.MULTILINE,
)

DEPLOY_NPM = ".github/workflows/deploy-npm.yml"
LOCAL_NPM_JOB = "deploy-local-npm"
PERMISSIONS = re.compile(r"^permissions:\n(?:    .+\n)+", re.MULTILINE)
GH_TOKEN_ENV = re.compile(r"^ +env:\n +GH_TOKEN: .+\n", re.MULTILINE)


def _call_self_repo(jobs: Iterable[ZervFlowJob]) -> tuple[ZervFlowJob, ...]:
    # zerv tests its shared workflows at the commit under test, not at a released pin
    return tuple(
        replace(job, text=SELF_REPO_USES.sub(r"\g<head>$/\g<path>", job.text)) for job in jobs
    )


def _read_only(job: ZervFlowJob) -> ZervFlowJob:
    text, granted = PERMISSIONS.subn("permissions:\n    contents: read\n", job.text)
    text, tokens = GH_TOKEN_ENV.subn("", text)
    if (granted, tokens) != (1, 1):
        raise ManagedContentError(
            f"{job.name}: expected one permissions key and one GH_TOKEN env to drop, found "
            f"{granted} and {tokens}; see if bakelib still grants the job a write token"
        )
    return replace(job, text=text)


class ZervFlowMixin(ZervFlowGitHubActionsSpace):
    # every pull request builds all targets once; its deploys still wait for the label
    ci_build = "always"
    zerv_flow = ZervFlowJobs(
        ci=ZervFlowWorkflow(
            versioning=_call_self_repo(ZERV_CI_VERSIONING),
            checks=ZervFlowSection(shown=True),
            deploy_without_env=ZervFlowSection(shown=True),
        ),
        cd=ZervFlowWorkflow(
            versioning=_call_self_repo(ZERV_CD_VERSIONING),
            checks=ZervFlowSection(shown=True),
            deploy_without_env=ZervFlowSection(shown=True),
        ),
        # build.yml alone: zerv keeps its own test.yml, so not ZERV_PYTHON_LIB_WORKFLOWS
        workflows={BUILD.path: BUILD.template},
    )

    def _get_zerv_flow_jobs(self) -> ZervFlowJobs:
        jobs = super()._get_zerv_flow_jobs()
        # WAITING(2027-02-01): drop this once bakelib can turn event recording off per registry
        for workflow in (jobs.ci, jobs.cd):
            section = workflow.deploy_without_env
            index = section.index(LOCAL_NPM_JOB)
            section.jobs[index] = _read_only(section.jobs[index])
        # a deploy may wait NPM_RETRY_LIMIT_SECONDS twice: between phases, then after the last
        jobs.workflows[DEPLOY_NPM] = jobs.workflows[DEPLOY_NPM].set_default(
            "deploy_npm_timeout", "30"
        )
        return jobs
