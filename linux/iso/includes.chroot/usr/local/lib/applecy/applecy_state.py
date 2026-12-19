"""Small per-user desktop state files."""
import json
from pathlib import Path
import tempfile

from gi.repository import GLib


def load(name, default):
    path = Path(GLib.get_user_config_dir(), "applecy", name)
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        return value if type(value) is type(default) else default
    except (OSError, ValueError):
        return default


def save(name, value):
    path = Path(GLib.get_user_config_dir(), "applecy", name)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as file:
            temporary = Path(file.name)
            try:
                json.dump(value, file, ensure_ascii=False)
                file.flush()
                temporary.replace(path)
            finally:
                temporary.unlink(missing_ok=True)
        return True
    except OSError:
        return False
