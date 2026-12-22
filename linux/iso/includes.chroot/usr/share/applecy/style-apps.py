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
        ("libreoffice-startcenter","office-hub"), ("libreoffice-writer","writer"),
        ("libreoffice-calc","calc"), ("libreoffice-impress","impress"), ("libreoffice-draw","draw"),
        ("fileroller","archive"), ("mousepad","notes"), ("wdisplays","displays"),
        ("neverball","neverball"), ("lbreakout","breakout"), ("freedoom","freedoom"),
        ("dsda-doom","doom-engine"), ("mpv","mpv"), ("pavucontrol","voice"), ("screenshot","camera"),
    ):
        if part in source.stem.lower():
            if part == "freedoom" and "phase2" in source.stem.lower():
                icon = "phase-two"
            art = icons / (icon + ".png")
            assert art.is_file()
            content = source.read_text(encoding="utf-8")
            content, changed = re.subn(r"(?m)^Icon=.*$", "Icon=" + str(art), content, count=1)
            game = next((name for pattern, name in (("phase1","freedoom1"), ("phase2","freedoom2"),
                         ("neverball","neverball"), ("lbreakout","lbreakouthd"))
                         if pattern in source.stem.lower() and icon in ("freedoom","phase-two","neverball","breakout")), None)
            if game:
                content = re.sub(r"(?m)^Exec=.*$", "Exec=/usr/bin/python3 /usr/local/lib/applecy/averon_games.py " + game,
                                 content, count=1)
            if changed:
                target.write_text(content, encoding="utf-8")
            break
