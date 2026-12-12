import tomllib
from dnd_ingest.paths import REPO_ROOT

CONFIG_FILE = REPO_ROOT / "config.toml"

def load_config():
    if not CONFIG_FILE.is_file():
        raise FileNotFoundError(f"config.toml not found: {CONFIG_FILE}")
    
    with open(CONFIG_FILE, "rb") as f:
        return tomllib.load(f)

CONFIG = load_config()