#!/usr/bin/env python3
"""Synthesize the original ApplecY startup chime and ambient bed as WAV."""
import argparse
from array import array
import math
from pathlib import Path
import wave

RATE = 24000
TAU = math.tau


def tone(freq, time):
    phase = TAU * freq * time
    return math.sin(phase) + 0.21 * math.sin(phase * 2.003) + 0.08 * math.sin(phase * 3.01)


def chime(time):
    sample = 0.0
    for start, freq, gain in ((0.06, 329.63, 0.23), (0.24, 440.0, 0.19),
                              (0.39, 554.37, 0.16), (0.55, 659.25, 0.15)):
        age = time - start
        if age >= 0:
            envelope = min(age / 0.045, 1) * math.exp(-3.2 * age)
            sample += gain * envelope * tone(freq, age)
    return sample * min(1, max(0, (2.8 - time) / 0.6))


CHORDS = (
    (110.0, 164.81, 220.0, 261.63),
    (87.31, 130.81, 174.61, 220.0),
    (130.81, 196.0, 261.63, 329.63),
    (98.0, 146.83, 196.0, 246.94),
)
CHORD_SECONDS = 9
LOOP_SECONDS = len(CHORDS) * CHORD_SECONDS


def ambient(time):
    position = time % CHORD_SECONDS
    current = int(time // CHORD_SECONDS) % len(CHORDS)
    blend = 0.5 - 0.5 * math.cos(math.pi * min(position / 3.3, 1))
    sample = 0.0
    for chord, gain in ((CHORDS[current - 1], 1 - blend), (CHORDS[current], blend)):
        if gain == 0:
            continue
        for index, frequency in enumerate(chord):
            # Quantize to full cycles so the oscillator wraps cleanly at the loop point.
            frequency = round(frequency * LOOP_SECONDS) / LOOP_SECONDS
            shimmer = 0.75 + 0.25 * math.sin(TAU * (index + 1) * time / LOOP_SECONDS)
            sample += gain * shimmer * (
                0.060 * math.sin(TAU * frequency * time) +
                0.024 * math.sin(TAU * frequency * 2 * time)
            )
    return sample


def write_track(path, seconds, signal):
    samples = array("h", (round(32767 * signal(index / RATE)) for index in range(round(seconds * RATE))))
    with wave.open(str(path), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes(samples.tobytes())


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("output", type=Path)
output = parser.parse_args().output
output.mkdir(parents=True, exist_ok=True)
write_track(output / "startup.wav", 2.8, chime)
write_track(output / "ambient.wav", LOOP_SECONDS, ambient)
