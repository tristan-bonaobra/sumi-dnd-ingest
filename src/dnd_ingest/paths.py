import sys
from pathlib import Path

def get_repo_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent

    current_path = Path(__file__).resolve()
    for parent in current_path.parents:
        if (parent / ".git").exists():
            return parent
    raise FileNotFoundError("Repository root (.git) not found.")

REPO_ROOT = get_repo_root()
BUNDLE_DIR = Path(getattr(sys, "_MEIPASS", REPO_ROOT))
DM_DIR = BUNDLE_DIR / "dm"