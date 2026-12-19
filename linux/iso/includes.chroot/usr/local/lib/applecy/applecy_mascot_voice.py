"""Synthesize and color Bubble's offline voice away from the desktop thread."""
from array import array
from io import BytesIO
from math import exp, tau
from pathlib import Path
import re
import sys
import wave

from piper_tts import PiperVoice, SynthesisConfig

MODELS = Path("/usr/lib/applecy-voice/models")
RUSSIAN = re.compile("[а-яё]", re.IGNORECASE)


def synthesize(text, output):
    model = "ru_RU-denis-medium" if RUSSIAN.search(text) else "en_US-john-medium"
    voice = PiperVoice.load(MODELS / f"{model}.onnx")
    dry = BytesIO()
    with wave.open(dry, "wb") as stream:
        voice.synthesize_wav(text, stream, SynthesisConfig(length_scale=1.03, sentence_silence=.15))
    dry.seek(0)
    with wave.open(dry, "rb") as stream:
        samples = array("h", stream.readframes(stream.getnframes()))
        # A small pitch drop also slows the delivery without stretching artifacts.
        rate = round(stream.getframerate() * .94)
    if not samples or not any(samples):
        raise ValueError("The voice produced no audible samples")

    # Keep the consonants dry. The two filtered reflections give the quieter
    # second layer a room-like sound without a distinct repeated syllable.
    near, far = round(rate * .026), round(rate * .067)
    reflection = array("h", [0]) * far
    mix = array("h")
    decay = exp(-tau * 1700 / rate)
    low = 0.0
    for index in range(len(samples) + far):
        sample = samples[index] if index < len(samples) else 0
        low = decay * low + (1 - decay) * sample
        first = reflection[(index - near) % far]
        second = reflection[index % far]
        mix.append(round(.86 * sample + .10 * first + .04 * second))
        reflection[index % far] = round(low)

    with wave.open(output, "wb") as stream:
        stream.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        stream.writeframes(mix.tobytes())


if __name__ == "__main__":
    synthesize(sys.stdin.read(), sys.argv[1])
