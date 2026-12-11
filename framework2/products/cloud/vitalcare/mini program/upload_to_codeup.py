from __future__ import annotations

import argparse
import shutil
import subprocess
from pathlib import Path


REMOTE_URL = "git@codeup.aliyun.com:61fd515f9d9cd9dd5cd934c3/Automated_testing/vs.git"
TARGET_RELATIVE_DIR = "framework2/products/cloud/vitalcare/mini program"
DEFAULT_WORK_DIR = Path("D:/tmp/api_codeup_upload")
DEFAULT_BRANCH = "master"

EXCLUDE_DIRS = {
    ".git",
    ".history",
    ".pytest_cache",
    "__pycache__",
    "_rollback_backup",
    "build",
    "dist",
    "outputs",
    "reports",
}

EXCLUDE_FILES = {
    "API_智能服装小程序_20260617.zip",
    "API_智能服装小程序_20260617.spec",
    "API_智能服装小程序_20260731.zip",
    "API_智能服装小程序_20260731.spec",
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Upload current API project to Codeup target directory.")
    parser.add_argument("--remote", default=REMOTE_URL, help="Codeup git remote URL")
    parser.add_argument("--branch", default=DEFAULT_BRANCH, help="Remote branch")
    parser.add_argument("--work-dir", default=str(DEFAULT_WORK_DIR), help="Temporary clone directory")
    parser.add_argument("--message", default="Replace vitalcare mini program API automation project", help="Commit message")
    parser.add_argument("--no-push", action="store_true", help="Only commit locally, do not push")
    args = parser.parse_args()

    project_dir = Path(__file__).resolve().parent
    work_dir = Path(args.work_dir).resolve()

    ensure_repo(work_dir, args.remote, args.branch)
    target_dir = work_dir / TARGET_RELATIVE_DIR
    replace_target(project_dir, target_dir, work_dir)

    run(["git", "add", "--", TARGET_RELATIVE_DIR], cwd=work_dir)
    if not has_staged_changes(work_dir):
        print("没有需要提交的变更。")
        return 0

    run(["git", "commit", "-m", args.message], cwd=work_dir)
    run(["git", "pull", "--rebase", "origin", args.branch], cwd=work_dir)

    if args.no_push:
        print("已提交到本地临时仓库，按 --no-push 要求未推送。")
        return 0

    run(["git", "push", "origin", f"HEAD:{args.branch}"], cwd=work_dir)
    run(["git", "status", "--short", "--", TARGET_RELATIVE_DIR], cwd=work_dir)
    print("推送完成。")
    return 0


def ensure_repo(work_dir: Path, remote: str, branch: str) -> None:
    if (work_dir / ".git").exists():
        print(f"更新临时仓库：{work_dir}")
        run(["git", "fetch", "origin"], cwd=work_dir)
        run(["git", "checkout", branch], cwd=work_dir)
        run(["git", "reset", "--hard", f"origin/{branch}"], cwd=work_dir)
        return

    if work_dir.exists():
        clear_path(work_dir)
    work_dir.parent.mkdir(parents=True, exist_ok=True)
    print(f"克隆仓库：{remote}")
    run(["git", "clone", "--branch", branch, remote, str(work_dir)], cwd=work_dir.parent)


def replace_target(project_dir: Path, target_dir: Path, repo_dir: Path) -> None:
    repo_resolved = repo_dir.resolve()
    target_dir.parent.mkdir(parents=True, exist_ok=True)
    target_dir.mkdir(parents=True, exist_ok=True)
    target_resolved = target_dir.resolve()
    if not str(target_resolved).lower().startswith(str(repo_resolved).lower()):
        raise RuntimeError(f"Target path is outside repository: {target_resolved}")

    print(f"清空目标目录：{target_dir}")
    clear_children(target_dir)

    print(f"复制当前项目：{project_dir}")
    for item in project_dir.iterdir():
        if item.is_dir():
            if item.name in EXCLUDE_DIRS:
                continue
            shutil.copytree(item, target_dir / item.name)
        else:
            if item.name in EXCLUDE_FILES:
                continue
            shutil.copy2(item, target_dir / item.name)

    # Keep runtime directories in git without old report/output files.
    for runtime_dir in ("reports", "outputs"):
        folder = target_dir / runtime_dir
        folder.mkdir(parents=True, exist_ok=True)
        (folder / ".gitkeep").write_text("", encoding="utf-8")


def clear_children(path: Path) -> None:
    if not path.exists():
        return
    for item in path.rglob("*"):
        make_writable(item)
    for child in path.iterdir():
        clear_path(child)


def clear_path(path: Path) -> None:
    if not path.exists():
        return
    if path.is_dir():
        for item in path.rglob("*"):
            make_writable(item)
        shutil.rmtree(path)
    else:
        make_writable(path)
        path.unlink()


def make_writable(path: Path) -> None:
    try:
        path.chmod(0o666 if path.is_file() else 0o777)
    except OSError:
        pass


def has_staged_changes(cwd: Path) -> bool:
    result = run(["git", "diff", "--cached", "--quiet"], cwd=cwd, check=False)
    return result.returncode == 1


def run(command: list[str], cwd: Path, check: bool = True) -> subprocess.CompletedProcess:
    print(">", " ".join(command))
    result = subprocess.run(command, cwd=cwd, check=False)
    if check and result.returncode != 0:
        raise SystemExit(result.returncode)
    return result


if __name__ == "__main__":
    raise SystemExit(main())
