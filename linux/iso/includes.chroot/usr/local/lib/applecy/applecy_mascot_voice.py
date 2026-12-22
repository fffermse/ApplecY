"""Synthesize Bubble's offline voice away from the desktop thread."""
from array import array
from io import BytesIO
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
        voice.synthesize_wav(text, stream, SynthesisConfig(length_scale=1.0, sentence_silence=.15))
    dry.seek(0)
    with wave.open(dry, "rb") as stream:
        samples = array("h", stream.readframes(stream.getnframes()))
        rate = stream.getframerate()
    if not samples or not any(samples):
        raise ValueError("The voice produced no audible samples")

    with wave.open(output, "wb") as stream:
        stream.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        stream.writeframes(samples.tobytes())


if __name__ == "__main__":
    synthesize(sys.stdin.read(), sys.argv[1])
