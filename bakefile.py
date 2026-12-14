from bakelib import (
    BaseFactory,
    BaseLibSpace,
    BunSpace,
    LocalMarkdownTrackerFactory,
    MintlifySpace,
    PreCommitSpace,
    PythonSpace,
    RenovateSpace,
    RustSpace,
    SecurityGitHubActionsSpace,
    ZervFlowGitHubActionsSpace,
)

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
    LocalMarkdownTrackerFactory,
    BaseFactory,
    BaseLibSpace,
):
    bake_manage_content = True
    rust_project_dir = "rust"
    python_project_dir = "python"
    node_project_dir = "nodejs"


bakebook = MyBakebook()
