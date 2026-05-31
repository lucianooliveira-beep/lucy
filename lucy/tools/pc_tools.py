"""Controle do PC: apps, mouse, teclado, screenshot, shell."""
from __future__ import annotations

import platform
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any

from lucy.core.logger import get_logger
from lucy.tools.base import tool

log = get_logger(__name__)
SYSTEM = platform.system()

APP_REGISTRY: dict[str, dict[str, str]] = {
    "chrome":       {"Windows": "chrome",       "Darwin": "Google Chrome",       "Linux": "google-chrome"},
    "firefox":      {"Windows": "firefox",      "Darwin": "Firefox",             "Linux": "firefox"},
    "edge":         {"Windows": "msedge",       "Darwin": "Microsoft Edge",      "Linux": "microsoft-edge"},
    "notepad":      {"Windows": "notepad",      "Darwin": "TextEdit",            "Linux": "gedit"},
    "calculadora":  {"Windows": "calc",         "Darwin": "Calculator",          "Linux": "gnome-calculator"},
    "calculator":   {"Windows": "calc",         "Darwin": "Calculator",          "Linux": "gnome-calculator"},
    "explorer":     {"Windows": "explorer",     "Darwin": "Finder",              "Linux": "nautilus"},
    "finder":       {"Windows": "explorer",     "Darwin": "Finder",              "Linux": "nautilus"},
    "word":         {"Windows": "winword",      "Darwin": "Microsoft Word",      "Linux": "libreoffice --writer"},
    "excel":        {"Windows": "excel",        "Darwin": "Microsoft Excel",     "Linux": "libreoffice --calc"},
    "powerpoint":   {"Windows": "powerpnt",     "Darwin": "Microsoft PowerPoint","Linux": "libreoffice --impress"},
    "spotify":      {"Windows": "spotify",      "Darwin": "Spotify",             "Linux": "spotify"},
    "vscode":       {"Windows": "code",         "Darwin": "Visual Studio Code",  "Linux": "code"},
    "terminal":     {"Windows": "wt",           "Darwin": "Terminal",            "Linux": "gnome-terminal"},
    "cmd":          {"Windows": "cmd",          "Darwin": "Terminal",            "Linux": "gnome-terminal"},
    "settings":     {"Windows": "ms-settings:", "Darwin": "System Settings",     "Linux": "gnome-control-center"},
    "configuracoes":{"Windows": "ms-settings:", "Darwin": "System Settings",     "Linux": "gnome-control-center"},
}


def _resolve_app_command(app_name: str) -> str | None:
    key = app_name.lower().strip()
    if key in APP_REGISTRY:
        return APP_REGISTRY[key].get(SYSTEM)
    if shutil.which(app_name):
        return app_name
    return None


@tool(
    name="open_application",
    description="Abre um aplicativo no PC.",
    parameters={
        "type": "object",
        "properties": {"app_name": {"type": "string"}},
        "required": ["app_name"],
    },
)
def open_application(app_name: str) -> dict:
    cmd = _resolve_app_command(app_name)
    if not cmd:
        return {"ok": False, "erro": f"App '{app_name}' não reconhecido em {SYSTEM}."}
    try:
        if SYSTEM == "Windows":
            subprocess.Popen(f'start "" {cmd}', shell=True)
        elif SYSTEM == "Darwin":
            subprocess.Popen(["open", "-a", cmd])
        else:
            subprocess.Popen(cmd, shell=True, start_new_session=True)
        return {"ok": True, "mensagem": f"Abrindo {app_name}.", "comando": cmd}
    except Exception as e:
        return {"ok": False, "erro": str(e)}


@tool(
    name="close_application",
    description="Fecha aplicativo pelo nome do processo. AÇÃO SENSÍVEL.",
    parameters={
        "type": "object",
        "properties": {
            "process_name": {"type": "string"},
            "force": {"type": "boolean"},
        },
        "required": ["process_name"],
    },
    dangerous=True,
)
def close_application(process_name: str, force: bool = False) -> dict:
    import psutil
    target = process_name.lower().strip()
    if SYSTEM == "Windows" and not target.endswith(".exe"):
        target_variants = {target, target + ".exe"}
    else:
        target_variants = {target}
    closed = []
    for proc in psutil.process_iter(["pid", "name"]):
        try:
            pname = (proc.info["name"] or "").lower()
            if pname in target_variants or any(v in pname for v in target_variants):
                if force:
                    proc.kill()
                else:
                    proc.terminate()
                closed.append({"pid": proc.info["pid"], "name": proc.info["name"]})
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return {"ok": len(closed) > 0, "encerrados": closed, "total": len(closed),
            "mensagem": f"{len(closed)} processo(s) encerrado(s)." if closed
            else f"Nenhum processo '{process_name}' encontrado."}


@tool(
    name="list_running_applications",
    description="Lista apps em execução.",
    parameters={"type": "object", "properties": {"limit": {"type": "integer"}}},
)
def list_running_applications(limit: int = 30) -> dict:
    import psutil
    procs = []
    seen = set()
    for p in psutil.process_iter(["pid", "name", "username"]):
        try:
            info = p.info
            n = info.get("name")
            if n and n not in seen:
                seen.add(n)
                procs.append(info)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return {"total": len(procs), "processos": procs[:limit]}


def _pg():
    import pyautogui
    pyautogui.FAILSAFE = True
    pyautogui.PAUSE = 0.05
    return pyautogui


@tool(
    name="type_text",
    description="Digita texto na janela em foco. AÇÃO SENSÍVEL.",
    parameters={
        "type": "object",
        "properties": {"text": {"type": "string"}, "interval": {"type": "number"}},
        "required": ["text"],
    },
    dangerous=True,
)
def type_text(text: str, interval: float = 0.02) -> dict:
    pg = _pg()
    try:
        pg.typewrite(text, interval=interval)
    except Exception:
        try:
            import pyperclip
            pyperclip.copy(text)
            pg.hotkey("ctrl", "v")
        except Exception as e:
            return {"ok": False, "erro": f"Falha ao digitar: {e}"}
    return {"ok": True, "digitado": text}


@tool(
    name="press_keys",
    description="Pressiona combinação de teclas. AÇÃO SENSÍVEL.",
    parameters={
        "type": "object",
        "properties": {"keys": {"type": "array", "items": {"type": "string"}}},
        "required": ["keys"],
    },
    dangerous=True,
)
def press_keys(keys: list[str]) -> dict:
    pg = _pg()
    if len(keys) == 1:
        pg.press(keys[0])
    else:
        pg.hotkey(*keys)
    return {"ok": True, "teclas": keys}


@tool(
    name="move_mouse",
    description="Move o mouse para posição absoluta.",
    parameters={
        "type": "object",
        "properties": {"x": {"type": "integer"}, "y": {"type": "integer"},
                       "duration": {"type": "number"}},
        "required": ["x", "y"],
    },
)
def move_mouse(x: int, y: int, duration: float = 0.3) -> dict:
    _pg().moveTo(x, y, duration=duration)
    return {"ok": True, "posicao": [x, y]}


@tool(
    name="click_mouse",
    description="Clica com mouse. AÇÃO SENSÍVEL.",
    parameters={
        "type": "object",
        "properties": {"x": {"type": "integer"}, "y": {"type": "integer"},
                       "button": {"type": "string"}, "clicks": {"type": "integer"}},
    },
    dangerous=True,
)
def click_mouse(x: int | None = None, y: int | None = None,
                button: str = "left", clicks: int = 1) -> dict:
    pg = _pg()
    kwargs: dict[str, Any] = {"button": button, "clicks": clicks}
    if x is not None and y is not None:
        kwargs["x"] = x
        kwargs["y"] = y
    pg.click(**kwargs)
    return {"ok": True, "posicao": [x, y], "button": button, "clicks": clicks}


@tool(
    name="get_screen_size",
    description="Resolução da tela primária.",
    parameters={"type": "object", "properties": {}},
)
def get_screen_size() -> dict:
    w, h = _pg().size()
    return {"largura": w, "altura": h}


@tool(
    name="take_screenshot",
    description="Captura de tela em PNG.",
    parameters={"type": "object", "properties": {"save_path": {"type": "string"}}},
)
def take_screenshot(save_path: str | None = None) -> dict:
    pg = _pg()
    if save_path:
        out = Path(save_path)
    else:
        from config import DATA_DIR
        out_dir = DATA_DIR / "screenshots"
        out_dir.mkdir(parents=True, exist_ok=True)
        out = out_dir / f"screen_{int(time.time())}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    img = pg.screenshot()
    img.save(str(out))
    return {"ok": True, "caminho": str(out), "tamanho": list(img.size)}


@tool(
    name="run_shell_command",
    description="Executa shell. AÇÃO SENSÍVEL. Timeout 30s.",
    parameters={
        "type": "object",
        "properties": {"command": {"type": "string"}, "cwd": {"type": "string"}},
        "required": ["command"],
    },
    dangerous=True,
)
def run_shell_command(command: str, cwd: str | None = None) -> dict:
    try:
        proc = subprocess.run(command, shell=True, capture_output=True,
                              text=True, cwd=cwd, timeout=30)
        return {"ok": proc.returncode == 0, "returncode": proc.returncode,
                "stdout": proc.stdout[-2000:], "stderr": proc.stderr[-2000:]}
    except subprocess.TimeoutExpired:
        return {"ok": False, "erro": "Timeout 30s."}
    except Exception as e:
        return {"ok": False, "erro": str(e)}
