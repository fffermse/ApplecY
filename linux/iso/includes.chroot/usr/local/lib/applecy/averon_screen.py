"""Limit the compositor layout to the output selected at Welcome."""
import json
import subprocess
import sys
from applecy_state import load, save

STATE = "desktop-output.json"


def outputs():
    data = subprocess.run(["wlr-randr", "--json"], capture_output=True, check=True, timeout=3)
    return json.loads(data.stdout)


def limit(screens, selected):
    enabled = [s["name"] for s in screens if s["enabled"]]
    if selected not in enabled or len(enabled) < 2:
        return
    args = ["wlr-randr", "--output", selected, "--pos", "0,0"]
    for name in enabled:
        if name != selected:
            args.extend(["--output", name, "--off"])
    subprocess.run(args, check=True, timeout=4)


def choose(x, y):
    try:
        screens = outputs()
        targets = [s["name"] for s in screens if s["enabled"] and
                   s["position"] == {"x": x, "y": y}]
        if len(targets) == 1:
            limit(screens, targets[0])
            save(STATE, {"name": targets[0]})
    except (OSError, ValueError, KeyError, subprocess.SubprocessError):
        pass  # never prevent the wizard from continuing


if __name__ == "__main__":
    try:
        if sys.argv[1:] == ["--extend"]:
            args = ["wlr-randr"]
            for output in outputs():
                if not output["enabled"]:
                    args.extend(["--output", output["name"], "--on"])
            if len(args) > 1:
                subprocess.run(args, check=True, timeout=4)
            save(STATE, {})
            subprocess.Popen(["wdisplays"])
        else:
            selected = load(STATE, {}).get("name")
            if selected:
                limit(outputs(), selected)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        print(error, file=sys.stderr)
