"""Tools de visão: webcam, tela, análise de imagens."""
from __future__ import annotations

import time
from pathlib import Path

import config
from lucy.core.logger import get_logger
from lucy.tools.base import tool
from lucy.vision.analyzer import analyze_image_bytes, analyze_image_file
from lucy.vision.camera import detect_faces, get_camera

log = get_logger(__name__)


@tool(
    name="see_camera",
    description="Captura webcam e descreve o que vê via IA multimodal.",
    parameters={
        "type": "object",
        "properties": {"prompt": {"type": "string"}, "save": {"type": "boolean"}},
    },
)
def see_camera(prompt: str = "Descreva detalhadamente o que vê em PT-BR.",
               save: bool = False) -> dict:
    cam = get_camera()
    try:
        jpeg = cam.capture_jpeg()
    except Exception as e:
        return {"ok": False, "erro": str(e)}
    saved_path = None
    if save:
        out_dir = config.DATA_DIR / "webcam"
        out_dir.mkdir(parents=True, exist_ok=True)
        saved_path = out_dir / f"snap_{int(time.time())}.jpg"
        saved_path.write_bytes(jpeg)
    description = analyze_image_bytes(jpeg, prompt=prompt)
    return {"ok": True, "descricao": description, "fonte": "webcam",
            "salvo_em": str(saved_path) if saved_path else None}


@tool(
    name="capture_webcam_snapshot",
    description="Foto da webcam (sem IA), salva arquivo.",
    parameters={"type": "object", "properties": {"save_path": {"type": "string"}}},
)
def capture_webcam_snapshot(save_path: str = "") -> dict:
    cam = get_camera()
    try:
        out = cam.save_snapshot(save_path or None)
        return {"ok": True, "caminho": str(out)}
    except Exception as e:
        return {"ok": False, "erro": str(e)}


@tool(
    name="detect_faces_webcam",
    description="Detecta rostos pela webcam (sem identificar).",
    parameters={"type": "object", "properties": {}},
)
def detect_faces_webcam() -> dict:
    cam = get_camera()
    try:
        frame = cam.capture_frame()
    except Exception as e:
        return {"ok": False, "erro": str(e)}
    if frame is None:
        return {"ok": False, "erro": "Falha ao capturar."}
    faces = detect_faces(frame)
    return {"ok": True, "total_rostos": len(faces), "rostos": faces}


@tool(
    name="see_screen",
    description="Captura tela e descreve via IA.",
    parameters={
        "type": "object",
        "properties": {"prompt": {"type": "string"}, "save": {"type": "boolean"}},
    },
)
def see_screen(prompt: str = "Descreva o que aparece na tela em PT-BR.",
               save: bool = False) -> dict:
    try:
        import io
        import pyautogui
    except ImportError:
        return {"ok": False, "erro": "pyautogui não instalado."}
    img = pyautogui.screenshot()
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    jpeg = buf.getvalue()
    saved_path = None
    if save:
        out_dir = config.DATA_DIR / "screenshots"
        out_dir.mkdir(parents=True, exist_ok=True)
        saved_path = out_dir / f"screen_{int(time.time())}.jpg"
        saved_path.write_bytes(jpeg)
    description = analyze_image_bytes(jpeg, prompt=prompt)
    return {"ok": True, "descricao": description, "fonte": "tela",
            "resolucao": list(img.size), "salvo_em": str(saved_path) if saved_path else None}


@tool(
    name="analyze_image",
    description="Analisa imagem do disco via IA multimodal.",
    parameters={
        "type": "object",
        "properties": {"path": {"type": "string"}, "prompt": {"type": "string"}},
        "required": ["path"],
    },
)
def analyze_image(path: str, prompt: str = "Descreva em PT-BR.") -> dict:
    return {"ok": True, "caminho": path,
            "descricao": analyze_image_file(path, prompt=prompt)}
