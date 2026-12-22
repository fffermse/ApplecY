"""Switch the standard Live USB persistence overlay without formatting the disk."""
from dataclasses import dataclass
import os
from pathlib import Path
import re
import tempfile
from uuid import uuid4

PREFIXES = (Path("/run/live/persistence"), Path("/lib/live/mount/persistence"))
SOURCE = re.compile(r"applecy-reset-[a-f0-9]{32}")
ENTRY = re.compile(r"/\s+union(?:,source=(\.|applecy-reset-[a-f0-9]{32}))?")


@dataclass(frozen=True)
class Persistence:
    config: Path
    active: str
    selected: str

    @property
    def pending(self):
        return self.active != self.selected


def unescape(value):
    return re.sub(r"\\([0-7]{3})", lambda match: chr(int(match[1], 8)), value)


def locate(mountinfo="/proc/self/mountinfo"):
    """Match the current root upper and work directories to one persistence mount."""
    mounts = {}
    overlay = {}
    with open(mountinfo, encoding="utf-8") as file:
        for line in file:
            metadata, separator, filesystem = line.partition(" - ")
            fields, details = metadata.split(), filesystem.split()
            if not separator or len(fields) < 6 or len(details) < 3:
                continue
            path = Path(unescape(fields[4]))
            mounts[path] = fields
            if path == Path("/") and details[0] == "overlay":
                overlay = dict(part.split("=", 1) for part in details[2].split(",") if "=" in part)
    if "upperdir" not in overlay or "workdir" not in overlay:
        return None
    upper, work = (Path(unescape(overlay[name])) for name in ("upperdir", "workdir"))
    if upper.name != "rw" or work != upper.with_name("work"):
        return None
    for prefix in PREFIXES:
        if not upper.is_relative_to(prefix):
            continue
        parts = upper.relative_to(prefix).parts
        if len(parts) not in (2, 3):
            continue
        backing = prefix / parts[0]
        if backing not in mounts or "rw" not in mounts[backing][5].split(","):
            continue
        active = parts[1] if len(parts) == 3 else "."
        if active != "." and not SOURCE.fullmatch(active):
            continue
        config = backing / "persistence.conf"
        if config.is_symlink() or not config.is_file():
            continue
        lines = [text for raw in config.read_text().splitlines() if (text := raw.partition("#")[0].strip())]
        match = ENTRY.fullmatch(lines[0]) if len(lines) == 1 else None
        if match:
            return Persistence(config, active, match[1] or ".")
    return None


def select(state, source):
    backing = state.config.parent
    data = f"/ union,source={source}\n" if source != "." else "/ union\n"
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=backing, delete=False) as file:
            temporary = Path(file.name)
            os.fchmod(file.fileno(), state.config.stat().st_mode & 0o777)
            file.write(data)
            file.flush()
            os.fsync(file.fileno())
        temporary.replace(state.config)
        fd = os.open(backing, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def switch(cancel):
    state = locate()
    if state is None:
        raise ValueError("Unsupported persistence layout")
    if cancel:
        if state.pending:
            select(state, state.active)
        return
    if not state.pending:
        source = "applecy-reset-" + uuid4().hex
        (state.config.parent / source).mkdir(mode=0o755)
        select(state, source)
