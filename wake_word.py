import os
import warnings
import numpy as np
import sounddevice as sd
warnings.filterwarnings("ignore", message="Specified provider 'CUDAExecutionProvider'")
from openwakeword.model import Model
from termcolor import colored

SAMPLE_RATE = 16000
CHUNK = 1280          # 80ms @ 16kHz — required by openWakeWord
THRESHOLD = 0.5       # confidence score to trigger

_MODEL_PATH = os.path.join(
    os.path.dirname(__file__),
    "venv/lib/python3.14/site-packages/openwakeword/resources/models/hey_jarvis_v0.1.onnx"
)

_model = None

def _load_model():
    global _model
    if _model is None:
        _model = Model(wakeword_model_paths=[_MODEL_PATH])
    return _model

def listen_for_wake_word():
    """Block until wake word is detected. Returns when triggered."""
    model = _load_model()
    print(colored("  Listening for wake word ('Hey Jarvis')...", "dark_grey"))

    with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="int16",
                        blocksize=CHUNK) as stream:
        while True:
            audio, _ = stream.read(CHUNK)
            chunk = audio.flatten()
            model.predict(chunk)
            scores = model.prediction_buffer.get("hey_jarvis_v0.1", [])
            if scores and scores[-1] >= THRESHOLD:
                model.reset()
                print(colored("\n  Wake word detected!", "cyan"))
                return
