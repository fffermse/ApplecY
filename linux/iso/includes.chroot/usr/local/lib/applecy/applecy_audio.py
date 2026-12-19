"""One volume control for the current PipeWire output."""
import fcntl
import json
import os
from pathlib import Path
import re
import subprocess
import time

from applecy_state import load, save
from gi.repository import GLib

DEFAULT = 100
MAXIMUM = 150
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
    return 0 if muted else min(MAXIMUM, max(map(int, levels)))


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
            level = stored if type(stored) is int and 0 <= stored <= MAXIMUM else DEFAULT
        sink = output()
        change_output_volume(sink, level)
        if level != stored:
            save(STATE, {"volume": level})


SERVICES = ("pipewire.service", "wireplumber.service", "pipewire-pulse.service")
ERRORS = (OSError, RuntimeError, subprocess.SubprocessError)


def service(action, *units):
    subprocess.run(("/usr/bin/systemctl", "--user", action, *units),
                   check=True, timeout=9, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def recover_audio():
    """Explicit repair. Leave volume, mute and routing to WirePlumber's saved state."""
    service("restart", *SERVICES)
    # PipeWire's sockets can be ready before the session manager lists the card.
    deadline = time.monotonic() + 6
    while time.monotonic() < deadline:
        try:
            return read_volume()
        except ERRORS:
            time.sleep(.25)
    raise RuntimeError("no output after restart")


def monitor_level():
    # A single snapshot suffices on single-output machines. Avoid polling
    # volume and mute separately while the default device may be changing.
    sinks = json.loads(pactl("--format=json", "list", "sinks"))
    name = sinks[0]["name"] if len(sinks) == 1 else output()
    for sink in sinks:
        if sink["name"] == name and name != "auto_null":
            levels = [channel["value"] for channel in sink["volume"].values()]
            if levels:
                return 0 if sink["mute"] else min(MAXIMUM, round(100 * max(levels) / 65536))
    raise RuntimeError("no real output")


class AudioMonitor:
    """Called serially off the UI thread. Only repair confirmed service outages."""
    def __init__(self):
        self.failures = 0
        self.retry_after = 0

    def poll(self):
        try:
            level = monitor_level()
        except (*ERRORS, ValueError, TypeError, KeyError, AttributeError):
            self.failures += 1
            if self.failures >= 3 and time.monotonic() >= self.retry_after:
                self.retry_after = time.monotonic() + 60
                try:
                    # 'start' is a no-op on running services. A missing device
                    # (e.g. unplugged headphones) must not interrupt other apps.
                    service("start", *SERVICES)
                    try:
                        pactl("info")
                    except (OSError, subprocess.SubprocessError):
                        service("restart", "pipewire-pulse.service")
                except ERRORS:
                    pass
            return None
        self.failures = 0
        return level
