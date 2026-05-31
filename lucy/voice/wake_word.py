"""Wake word detector via openwakeword."""
from __future__ import annotations

import time
from typing import Callable

import numpy as np
import sounddevice as sd

import config
from lucy.core.logger import get_logger

log = get_logger(__name__)

SAMPLE_RATE = 16000
FRAME_SAMPLES = 1280
DETECTION_THRESHOLD = 0.5


class WakeWordDetector:
    def __init__(self, wake_word: str | None = None, threshold: float = DETECTION_THRESHOLD):
        self.wake_word = (wake_word or config.WAKE_WORD).lower()
        self.threshold = threshold
        self._model = None

    def _load_model(self):
        if self._model is not None:
            return self._model
        from openwakeword.model import Model
        from openwakeword import utils
        try:
            utils.download_models()
        except Exception as e:
            log.warning("Falha download wake word: %s", e)
        self._model = Model(wakeword_models=[self.wake_word], inference_framework="onnx")
        return self._model

    def wait_for_wake_word(self, on_listening: Callable[[], None] | None = None) -> None:
        model = self._load_model()
        model.reset()
        if on_listening:
            on_listening()
        log.info("Aguardando wake word ('%s')...", self.wake_word)

        with sd.InputStream(samplerate=SAMPLE_RATE, channels=1,
                            dtype="int16", blocksize=FRAME_SAMPLES) as stream:
            while True:
                frame, _ = stream.read(FRAME_SAMPLES)
                frame_int16 = np.array(frame, dtype=np.int16).flatten()
                predictions = model.predict(frame_int16)
                for kw, score in predictions.items():
                    if score >= self.threshold:
                        log.info("Wake word: %s (%.2f)", kw, score)
                        time.sleep(0.1)
                        return


_default: WakeWordDetector | None = None


def get_wake_word() -> WakeWordDetector:
    global _default
    if _default is None:
        _default = WakeWordDetector()
    return _default
