"""Speech-to-Text via faster-whisper."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import sounddevice as sd
import soundfile as sf

import config
from lucy.core.logger import get_logger

log = get_logger(__name__)

SAMPLE_RATE = 16000
CHANNELS = 1
SILENCE_THRESHOLD = 0.012
SILENCE_DURATION = 1.2
MAX_RECORD_SECONDS = 30
PRE_ROLL_SECONDS = 0.3


class STT:
    def __init__(self, model_size: str | None = None, language: str | None = None,
                 device: str | None = None):
        self.model_size = model_size or config.STT_MODEL
        self.language = language or config.STT_LANGUAGE
        self.device = device or config.STT_DEVICE
        self._model = None

    def _load_model(self):
        if self._model is not None:
            return self._model
        from faster_whisper import WhisperModel

        device = self.device
        compute_type = "int8"
        if device == "auto":
            try:
                import torch
                if torch.cuda.is_available():
                    device = "cuda"
                    compute_type = "float16"
                else:
                    device = "cpu"
            except Exception:
                device = "cpu"
        log.info("Carregando Whisper '%s' em %s...", self.model_size, device)
        self._model = WhisperModel(self.model_size, device=device, compute_type=compute_type)
        return self._model

    def record_until_silence(self) -> np.ndarray:
        frame_duration = 0.05
        frame_samples = int(SAMPLE_RATE * frame_duration)
        max_frames = int(MAX_RECORD_SECONDS / frame_duration)
        silence_frames_needed = int(SILENCE_DURATION / frame_duration)
        pre_roll_frames = int(PRE_ROLL_SECONDS / frame_duration)

        buffer: list[np.ndarray] = []
        pre_roll: list[np.ndarray] = []
        speaking = False
        silent_count = 0

        with sd.InputStream(samplerate=SAMPLE_RATE, channels=CHANNELS,
                            dtype="float32", blocksize=frame_samples) as stream:
            for _ in range(max_frames):
                frame, _ = stream.read(frame_samples)
                frame = frame.flatten()
                rms = float(np.sqrt(np.mean(frame * frame) + 1e-12))

                if not speaking:
                    pre_roll.append(frame)
                    if len(pre_roll) > pre_roll_frames:
                        pre_roll.pop(0)
                    if rms > SILENCE_THRESHOLD:
                        speaking = True
                        buffer.extend(pre_roll)
                        buffer.append(frame)
                        silent_count = 0
                else:
                    buffer.append(frame)
                    if rms < SILENCE_THRESHOLD:
                        silent_count += 1
                        if silent_count >= silence_frames_needed:
                            break
                    else:
                        silent_count = 0

        if not buffer:
            return np.zeros(0, dtype="float32")
        return np.concatenate(buffer).astype("float32")

    def transcribe(self, audio: np.ndarray) -> str:
        if audio.size == 0:
            return ""
        model = self._load_model()
        segments, _ = model.transcribe(audio, language=self.language, beam_size=1, vad_filter=True)
        return " ".join(seg.text.strip() for seg in segments).strip()

    def listen(self) -> str:
        return self.transcribe(self.record_until_silence())


_default: STT | None = None


def get_stt() -> STT:
    global _default
    if _default is None:
        _default = STT()
    return _default
