"""
Feed — input layer.
Handles both voice (Whisper STT + VAD) and wake word (openWakeWord hey_jarvis).
"""
import os
import warnings
import tempfile
import wave

import numpy as np
import sounddevice as sd
import whisper
from openwakeword.model import Model
from termcolor import colored

warnings.filterwarnings("ignore", message="Specified provider 'CUDAExecutionProvider'")

# ── Whisper (STT) ────────────────────────────────────────────────────────────

SAMPLE_RATE      = 16000
SPEECH_THRESHOLD = 0.03    # RMS level to detect speech starting
SILENCE_THRESHOLD = 0.025  # RMS level to detect silence
SILENCE_DURATION = 1.2     # seconds of silence to stop after speech
MAX_DURATION     = 10      # max recording seconds
LOOP_MS          = 30      # main loop sleep interval in ms

_whisper_model = None


def _load_whisper():
    global _whisper_model
    if _whisper_model is None:
        print(colored("Loading Whisper model (small)...", "cyan"))
        try:
            _whisper_model = whisper.load_model("small", device="cpu")
            print(colored("Whisper ready.           ", "cyan"))
        except Exception as e:
            raise RuntimeError(f"Whisper failed to load: {e}") from e
    return _whisper_model


def _record_until_silence() -> np.ndarray:
    blocksize     = 512
    silence_limit = int(SILENCE_DURATION * 1000 / LOOP_MS)
    max_iters     = int(MAX_DURATION * 1000 / LOOP_MS)
    rms_window    = max(1, int(0.16 * SAMPLE_RATE / blocksize))

    frames         = []
    speech_started = False
    silent_iters   = 0
    total_iters    = 0

    def callback(indata, frame_count, time_info, status):
        frames.append(indata.copy())

    print(colored("Waiting for speech...", "dark_grey"), end="\r")

    try:
        with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="float32",
                            blocksize=blocksize, callback=callback):
            while True:
                sd.sleep(LOOP_MS)
                if not frames:
                    continue

                window = np.concatenate(frames[-rms_window:], axis=0)
                rms    = float(np.sqrt(np.mean(window ** 2)))

                if not speech_started:
                    if rms >= SPEECH_THRESHOLD:
                        speech_started = True
                        print(colored("Recording...         ", "green"), end="\r")
                    else:
                        frames.clear()
                        continue

                total_iters += 1

                if rms < SILENCE_THRESHOLD:
                    silent_iters += 1
                else:
                    silent_iters = 0

                if silent_iters >= silence_limit or total_iters >= max_iters:
                    break
    except sd.PortAudioError as e:
        raise RuntimeError(f"Microphone not found or unavailable: {e}") from e

    return np.concatenate(frames, axis=0).flatten()


def _transcribe(audio: np.ndarray) -> str:
    model = _load_whisper()
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        path = f.name
    try:
        with wave.open(path, "w") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(SAMPLE_RATE)
            wf.writeframes((audio * 32767).astype(np.int16).tobytes())
        result = model.transcribe(path, fp16=False, language="en")
        return result["text"].strip()
    finally:
        if os.path.exists(path):
            os.unlink(path)


def listen() -> str:
    """Record from mic until silence, transcribe with Whisper, return text. Returns '' on failure."""
    try:
        audio = _record_until_silence()
    except RuntimeError as e:
        print(colored(f"\n  mic error: {e}", "red"))
        return ""

    print(colored("Transcribing...      ", "cyan"), end="\r")
    try:
        text = _transcribe(audio)
    except RuntimeError as e:
        print(colored(f"\n  whisper error: {e}", "red"))
        return ""

    print(colored(f"You said: {text}", "yellow") + "          ")
    return text


# ── Wake word (openWakeWord) ─────────────────────────────────────────────────

WAKE_CHUNK     = 1280   # 80ms @ 16kHz — required by openWakeWord
WAKE_THRESHOLD = 0.5

_WAKE_MODEL_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)),
    "venv/lib/python3.14/site-packages/openwakeword/resources/models/hey_jarvis_v0.1.onnx"
)

_wake_model = None


def _load_wake_model():
    global _wake_model
    if _wake_model is None:
        try:
            _wake_model = Model(wakeword_model_paths=[_WAKE_MODEL_PATH])
        except Exception as e:
            raise RuntimeError(f"Wake word model failed to load: {e}") from e
    return _wake_model


def listen_for_wake_word() -> bool:
    """Block until 'Hey Jarvis' is detected. Returns False if mic unavailable."""
    try:
        model = _load_wake_model()
    except RuntimeError as e:
        print(colored(f"\n  wake word error: {e}", "red"))
        return False

    print(colored("  Listening for wake word ('Hey Jarvis')...", "dark_grey"))

    try:
        with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="int16",
                            blocksize=WAKE_CHUNK) as stream:
            while True:
                audio, _ = stream.read(WAKE_CHUNK)
                chunk     = audio.flatten()
                model.predict(chunk)
                scores    = model.prediction_buffer.get("hey_jarvis_v0.1", [])
                if scores and scores[-1] >= WAKE_THRESHOLD:
                    model.reset()
                    print(colored("\n  Wake word detected!", "cyan"))
                    return True
    except sd.PortAudioError as e:
        print(colored(f"\n  mic error: {e}", "red"))
        return False
