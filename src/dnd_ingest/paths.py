from pathlib import Path

def get_repo_root() -> Path:
    current_path = Path(__file__).resolve()
    for parent in current_path.parents:
        if (parent / ".git").exists():
            return parent
    raise FileNotFoundError("Repository root (.git) not found.")

REPO_ROOT = get_repo_root()
DM_DIR = REPO_ROOT / "dm"