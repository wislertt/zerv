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
from scripts.mixins import CodegenMixin, NpmMixin, WheelMixin, ZervFlowMixin, ZervTestMixin


class MyBakebook(
    WheelMixin,
    ZervTestMixin,
    NpmMixin,
    CodegenMixin,
    ZervFlowMixin,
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


bakebook = MyBakebook()
