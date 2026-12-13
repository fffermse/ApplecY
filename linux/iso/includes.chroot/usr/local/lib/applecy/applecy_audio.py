"""One volume control for the current PipeWire output."""
import fcntl
import os
from pathlib import Path
import re
import subprocess
import time

from applecy_state import load, save
from gi.repository import GLib

DEFAULT = 150
STATE = "audio.json"


def pactl(*args):
    return subprocess.check_output(("/usr/bin/pactl", *args), text=True,
                                   timeout=2, stderr=subprocess.DEVNULL,
                                   env={**os.environ, "LC_ALL": "C"}).strip()


def output():
    sink = pactl("get-default-sink")
    if not sink or sink == "auto_null":
        raise RuntimeError("no audio output")
    return sink


def read_volume(sink=None):
    sink = sink or output()
    levels = re.findall(r"(\d+)%", pactl("get-sink-volume", sink))
    muted = pactl("get-sink-mute", sink) == "Mute: yes"
    if not levels:
        raise RuntimeError("no volume")
    return 0 if muted else min(DEFAULT, max(map(int, levels)))


def sink_running(sink):
    return any(len(fields) >= 3 and fields[1] == sink and fields[-1] == "RUNNING"
               for fields in (line.split() for line in pactl("list", "sinks", "short").splitlines()))


def change_output_volume(sink, level):
    silence = None
    try:
        # Some PipeWire devices do not accept mixer updates while suspended.
        if not sink_running(sink):
            silence = subprocess.Popen(("/usr/bin/paplay", "--raw", f"--device={sink}",
                "--format=s16le", "--rate=48000", "--channels=1", "/dev/zero"),
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            deadline = time.monotonic() + 1
            while silence.poll() is None and not sink_running(sink) and time.monotonic() < deadline:
                time.sleep(.045)
        pactl("set-sink-volume", sink, f"{level}%")
        if level > 0:
            pactl("set-sink-mute", sink, "0")
        for _ in range(5):
            if read_volume(sink) == level:
                return
            time.sleep(.045)
        raise RuntimeError("volume change was not confirmed")
    finally:
        if silence and silence.poll() is None:
            silence.terminate()
            try:
                silence.wait(timeout=.5)
            except subprocess.TimeoutExpired:
                silence.kill()
                silence.wait()


def apply_volume(level=None):
    """Serialize initialization and settings changes, using the same sink for both writes."""
    path = Path(GLib.get_user_config_dir(), "applecy")
    path.mkdir(parents=True, exist_ok=True)
    with (path / "audio.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        stored = load(STATE, {}).get("volume")
        if level is None:
            level = stored if type(stored) is int and 0 <= stored <= DEFAULT else DEFAULT
        sink = output()
        change_output_volume(sink, level)
        if level != stored:
            save(STATE, {"volume": level})
