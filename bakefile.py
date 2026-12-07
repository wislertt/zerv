from bakelib import (
    BaseLibSpace,
    MintlifySpace,
    PreCommitSpace,
    RenovateSpace,
    SecurityGitHubActionsSpace,
    ZervFlowGitHubActionsSpace,
)

from bakelib_next import BunSpace, PythonSpace, RustSpace
from scripts.mixins import (
    CodegenMixin,
    CrateMixin,
    NpmMixin,
    RootPythonLintMixin,
    WheelMixin,
    ZervFlowMixin,
    ZervTestMixin,
)


class MyBakebook(
    WheelMixin,
    ZervTestMixin,
    CodegenMixin,
    ZervFlowMixin,
    CrateMixin,
    RootPythonLintMixin,
    RustSpace,
    PythonSpace,
    NpmMixin,
    BunSpace,
    ZervFlowGitHubActionsSpace,
    SecurityGitHubActionsSpace,
    RenovateSpace,
    MintlifySpace,
    PreCommitSpace,
    BaseLibSpace,
):
    bake_manage_content = True
    rust_project_dir = "rust"
    python_project_dir = "python"
    node_project_dir = "nodejs"


bakebook = MyBakebook()
