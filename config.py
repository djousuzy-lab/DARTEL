import json
import os

DEFAULT_CONFIG = {
    "first_run_done": False,
    "download_dir": os.path.join(os.path.expanduser("~"), "Downloads", "DARTEL"),
    "max_concurrent": 3,
    "theme": "dark",
    "language": "fr",
}


def config_path():
    base = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "DARTEL")
    os.makedirs(base, exist_ok=True)
    return os.path.join(base, "config.json")


def load_config():
    p = config_path()
    if os.path.exists(p):
        try:
            with open(p, "r", encoding="utf-8") as f:
                data = json.load(f)
            merged = dict(DEFAULT_CONFIG)
            merged.update(data)
            return merged
        except Exception:
            pass
    return dict(DEFAULT_CONFIG)


def save_config(cfg):
    p = config_path()
    with open(p, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)