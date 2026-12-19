"""Install local desktop-entry overrides, keeping package launchers intact."""
from pathlib import Path
import re

apps = Path("/usr/share/applications")
local = Path("/usr/local/share/applications")
icons = Path("/usr/share/applecy/icons")
for source in apps.glob("*.desktop"):
    target = local / source.name
    if target.exists() or "discord" in source.stem.lower() or "chatgpt" in source.stem.lower():
        continue
    for part, icon in (
        ("libreoffice-startcenter","office"), ("libreoffice-writer","writer"),
        ("libreoffice-calc","calc"), ("libreoffice-impress","impress"), ("libreoffice-draw","draw"),
        ("fileroller","archive"), ("mousepad","notes"), ("wdisplays","displays"),
        ("neverball","neverball"), ("lbreakout","breakout"), ("freedoom","freedoom"),
        ("dsda-doom","freedoom"), ("mpv","mpv"), ("pavucontrol","voice"), ("screenshot","camera"),
    ):
        if part in source.stem.lower():
            art = icons / (icon + ".png")
            assert art.is_file()
            content = source.read_text(encoding="utf-8")
            content, changed = re.subn(r"(?m)^Icon=.*$", "Icon=" + str(art), content, count=1)
            if changed:
                target.write_text(content, encoding="utf-8")
            break
