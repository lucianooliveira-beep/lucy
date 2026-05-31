"""Webcam via OpenCV."""
from __future__ import annotations

import time
from pathlib import Path

import config
from lucy.core.logger import get_logger

log = get_logger(__name__)


class Camera:
    def __init__(self, index: int | None = None):
        self.index = index if index is not None else config.WEBCAM_INDEX
        self._cap = None

    def _ensure_open(self):
        import cv2
        if self._cap is not None and self._cap.isOpened():
            return self._cap
        self._cap = cv2.VideoCapture(self.index)
        if not self._cap.isOpened():
            raise RuntimeError(f"Não consegui abrir webcam (index={self.index}).")
        for _ in range(3):
            self._cap.read()
            time.sleep(0.05)
        return self._cap

    def capture_frame(self):
        cap = self._ensure_open()
        ok, frame = cap.read()
        return frame if ok else None

    def capture_jpeg(self, quality: int = 85) -> bytes:
        import cv2
        frame = self.capture_frame()
        if frame is None:
            raise RuntimeError("Falha ao capturar frame.")
        ok, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, quality])
        if not ok:
            raise RuntimeError("Falha ao codificar JPEG.")
        return buf.tobytes()

    def save_snapshot(self, path: Path | str | None = None) -> Path:
        import cv2
        frame = self.capture_frame()
        if frame is None:
            raise RuntimeError("Falha ao capturar frame.")
        if path:
            out = Path(path)
        else:
            out_dir = config.DATA_DIR / "webcam"
            out_dir.mkdir(parents=True, exist_ok=True)
            out = out_dir / f"snap_{int(time.time())}.jpg"
        out.parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(out), frame)
        return out

    def close(self):
        if self._cap is not None:
            try:
                self._cap.release()
            except Exception:
                pass
            self._cap = None


_default: Camera | None = None


def get_camera() -> Camera:
    global _default
    if _default is None:
        _default = Camera()
    return _default


_face_cascade = None


def _get_face_cascade():
    global _face_cascade
    if _face_cascade is not None:
        return _face_cascade
    import cv2
    cascade_path = Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"
    _face_cascade = cv2.CascadeClassifier(str(cascade_path))
    if _face_cascade.empty():
        raise RuntimeError("Falha ao carregar classificador de rostos.")
    return _face_cascade


def detect_faces(frame) -> list[dict]:
    import cv2
    if frame is None:
        return []
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    cascade = _get_face_cascade()
    faces = cascade.detectMultiScale(gray, scaleFactor=1.15, minNeighbors=5, minSize=(60, 60))
    return [{"x": int(x), "y": int(y), "w": int(w), "h": int(h)} for (x, y, w, h) in faces]
