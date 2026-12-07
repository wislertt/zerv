from bakelib import (
    BaseLibSpace,
    MintlifySpace,
    PreCommitSpace,
    PythonSpace,
    RenovateSpace,
    SecurityGitHubActionsSpace,
    ZervFlowGitHubActionsSpace,
)

from bakelib_next import RustSpace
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
    NpmMixin,
    CodegenMixin,
    ZervFlowMixin,
    CrateMixin,
    RustSpace,
    PythonSpace,
    ZervFlowGitHubActionsSpace,
    SecurityGitHubActionsSpace,
    RenovateSpace,
    MintlifySpace,
    PreCommitSpace,
    BaseLibSpace,
):
    bake_manage_content = True
    rust_project_dir = "rust"


bakebook = MyBakebook()
