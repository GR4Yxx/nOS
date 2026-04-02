import sounddevice as sd
import numpy as np
import whisper
import tempfile
import os
import wave
from termcolor import colored

SAMPLE_RATE = 16000
SPEECH_THRESHOLD = 0.03   # RMS level to detect speech starting
SILENCE_THRESHOLD = 0.025 # RMS level to detect silence (just below speech threshold)
SILENCE_DURATION = 1.2    # seconds of silence to stop after speech
MAX_DURATION = 10         # max recording seconds
LOOP_MS = 30              # main loop sleep interval in ms

_model = None

def _load_model():
    global _model
    if _model is None:
        print(colored("Loading Whisper model (small)...", "cyan"))
        _model = whisper.load_model("small", device="cpu")
        print(colored("Whisper ready.           ", "cyan"))
    return _model

def record_until_silence() -> np.ndarray:
    blocksize = 512
    # count in loop iterations (LOOP_MS each), not audio frames
    silence_limit = int(SILENCE_DURATION * 1000 / LOOP_MS)   # ~40 iters
    max_iters = int(MAX_DURATION * 1000 / LOOP_MS)           # ~333 iters
    # average RMS over last N frames (~160ms window) to smooth noise spikes
    rms_window = max(1, int(0.16 * SAMPLE_RATE / blocksize))

    frames = []
    speech_started = False
    silent_iters = 0
    total_iters = 0

    def callback(indata, frame_count, time_info, status):
        frames.append(indata.copy())

    print(colored("Waiting for speech...", "dark_grey"), end="\r")

    with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="float32",
                        blocksize=blocksize, callback=callback):
        while True:
            sd.sleep(LOOP_MS)
            if not frames:
                continue

            # smooth RMS over recent window
            window = np.concatenate(frames[-rms_window:], axis=0)
            rms = float(np.sqrt(np.mean(window ** 2)))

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

            if silent_iters >= silence_limit:
                break
            if total_iters >= max_iters:
                break

    return np.concatenate(frames, axis=0).flatten()

def transcribe(audio: np.ndarray) -> str:
    model = _load_model()
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        path = f.name
    with wave.open(path, "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes((audio * 32767).astype(np.int16).tobytes())
    result = model.transcribe(path, fp16=False, language="en")
    os.unlink(path)
    return result["text"].strip()

def listen() -> str:
    audio = record_until_silence()
    print(colored("Transcribing...      ", "cyan"), end="\r")
    text = transcribe(audio)
    print(colored(f"You said: {text}", "yellow") + "          ")
    return text
