"""Text-to-Speech via edge-tts."""
from __future__ import annotations

import asyncio
import os
import tempfile
from pathlib import Path

import edge_tts

import config
from lucy.core.logger import get_logger

log = get_logger(__name__)


class TTS:
    def __init__(self, voice: str | None = None, rate: str | None = None,
                 pitch: str | None = None):
        self.voice = voice or config.TTS_VOICE
        self.rate = rate or config.TTS_RATE
        self.pitch = pitch or config.TTS_PITCH
        self._mixer_ready = False

    def _ensure_mixer(self) -> None:
        if self._mixer_ready:
            return
        os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
        import pygame
        pygame.mixer.init()
        self._mixer_ready = True

    async def synthesize(self, text: str, out_path: Path) -> None:
        communicate = edge_tts.Communicate(
            text=text, voice=self.voice, rate=self.rate, pitch=self.pitch)
        await communicate.save(str(out_path))

    async def speak(self, text: str) -> None:
        if not text or not text.strip():
            return
        self._ensure_mixer()
        import pygame

        with tempfile.NamedTemporaryFile(prefix="lucy_tts_", suffix=".mp3", delete=False) as f:
            tmp_path = Path(f.name)
        try:
            await self.synthesize(text, tmp_path)
            pygame.mixer.music.load(str(tmp_path))
            pygame.mixer.music.play()
            while pygame.mixer.music.get_busy():
                await asyncio.sleep(0.05)
        finally:
            try:
                pygame.mixer.music.unload()
            except Exception:
                pass
            try:
                tmp_path.unlink(missing_ok=True)
            except Exception:
                pass


_default: TTS | None = None


def get_tts() -> TTS:
    global _default
    if _default is None:
        _default = TTS()
    return _default
