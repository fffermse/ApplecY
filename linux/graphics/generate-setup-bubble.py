#!/usr/bin/env python3
"""Synthesize a short, soft glass bubble for ApplecY's setup controls."""
from math import exp, sin, tau
from pathlib import Path
import struct
import wave

RATE = 44100
DURATION = .20
target = Path(__file__).resolve().parents[1] / "iso/includes.chroot/usr/share/applecy/sounds/setup-bubble.wav"
frames = bytearray()
for sample in range(round(RATE * DURATION)):
    time = sample / RATE
    envelope = min(time / .009, 1) * exp(-time * 27) * min((DURATION - time) / .025, 1)
    pitch = 510 * time + 900 * time ** 2
    shimmer = 910 * time + 420 * time ** 2
    value = envelope * (.62 * sin(tau * pitch) + .18 * sin(tau * shimmer))
    frames.extend(struct.pack("<h", round(value * 25000)))
with wave.open(str(target), "wb") as track:
    track.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
    track.writeframes(frames)
