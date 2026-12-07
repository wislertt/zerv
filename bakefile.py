from bakelib import (
    BaseLibSpace,
    MintlifySpace,
    PreCommitSpace,
    PythonSpace,
    RenovateSpace,
    SecurityGitHubActionsSpace,
    ZervFlowGitHubActionsSpace,
)

from bakelib_next import BunSpace, RustSpace
from scripts.mixins import (
    CodegenMixin,
    CrateMixin,
    NpmMixin,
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
    node_project_dir = "nodejs"


bakebook = MyBakebook()
