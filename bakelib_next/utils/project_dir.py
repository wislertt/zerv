from pathlib import Path

ROOT_PROJECT_DIRS = ("", ".")


def in_project_dir(project_dir: str, name: str) -> str:
    if project_dir in ROOT_PROJECT_DIRS:
        return name
    return (Path(project_dir) / name).as_posix()


def project_cwd(project_dir: str) -> str | None:
    return None if project_dir in ROOT_PROJECT_DIRS else project_dir


def find_up(project_dir: str, name: str) -> str:
    # a workspace keeps its lockfile, target/ and .venv at the workspace root, above the member
    directory = Path(project_dir or ".")
    for candidate in (directory, *directory.parents):
        if (candidate / name).exists():
            return in_project_dir(candidate.as_posix(), name)
    return in_project_dir(project_dir, name)
