"""Tools de arquivos."""
from __future__ import annotations

import os
import shutil
from pathlib import Path

from lucy.tools.base import tool


def _expand(path: str) -> Path:
    return Path(os.path.expandvars(os.path.expanduser(path))).resolve()


@tool(
    name="list_files",
    description="Lista arquivos e pastas em um diretório.",
    parameters={
        "type": "object",
        "properties": {
            "path": {"type": "string"},
            "show_hidden": {"type": "boolean"},
        },
        "required": ["path"],
    },
)
def list_files(path: str, show_hidden: bool = False) -> dict:
    p = _expand(path)
    if not p.exists():
        return {"ok": False, "erro": f"Não existe: {p}"}
    if not p.is_dir():
        return {"ok": False, "erro": f"Não é diretório: {p}"}
    items = []
    for entry in sorted(p.iterdir(), key=lambda e: (e.is_file(), e.name.lower())):
        if not show_hidden and entry.name.startswith("."):
            continue
        try:
            size = entry.stat().st_size if entry.is_file() else None
        except OSError:
            size = None
        items.append({
            "nome": entry.name,
            "tipo": "diretorio" if entry.is_dir() else "arquivo",
            "tamanho_bytes": size,
        })
    return {"ok": True, "caminho": str(p), "total": len(items), "itens": items}


@tool(
    name="read_text_file",
    description="Lê texto de um arquivo (max 100 KB).",
    parameters={
        "type": "object",
        "properties": {"path": {"type": "string"}, "encoding": {"type": "string"}},
        "required": ["path"],
    },
)
def read_text_file(path: str, encoding: str = "utf-8") -> dict:
    p = _expand(path)
    if not p.exists() or not p.is_file():
        return {"ok": False, "erro": f"Não encontrado: {p}"}
    if p.stat().st_size > 100_000:
        return {"ok": False, "erro": "Maior que 100 KB."}
    try:
        return {"ok": True, "caminho": str(p),
                "conteudo": p.read_text(encoding=encoding, errors="replace")}
    except Exception as e:
        return {"ok": False, "erro": str(e)}


@tool(
    name="write_text_file",
    description="Cria/sobrescreve arquivo de texto. AÇÃO SENSÍVEL.",
    parameters={
        "type": "object",
        "properties": {
            "path": {"type": "string"},
            "content": {"type": "string"},
            "append": {"type": "boolean"},
        },
        "required": ["path", "content"],
    },
    dangerous=True,
)
def write_text_file(path: str, content: str, append: bool = False) -> dict:
    p = _expand(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    mode = "a" if append else "w"
    with open(p, mode, encoding="utf-8") as f:
        f.write(content)
    return {"ok": True, "caminho": str(p), "bytes": len(content.encode("utf-8"))}


@tool(
    name="delete_file",
    description="Apaga arquivo ou diretório. AÇÃO SENSÍVEL.",
    parameters={"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]},
    dangerous=True,
)
def delete_file(path: str) -> dict:
    p = _expand(path)
    if not p.exists():
        return {"ok": False, "erro": f"Não existe: {p}"}
    try:
        if p.is_dir():
            shutil.rmtree(p)
        else:
            p.unlink()
        return {"ok": True, "removido": str(p)}
    except Exception as e:
        return {"ok": False, "erro": str(e)}


@tool(
    name="move_file",
    description="Move/renomeia arquivo ou diretório. AÇÃO SENSÍVEL.",
    parameters={
        "type": "object",
        "properties": {"src": {"type": "string"}, "dst": {"type": "string"}},
        "required": ["src", "dst"],
    },
    dangerous=True,
)
def move_file(src: str, dst: str) -> dict:
    s, d = _expand(src), _expand(dst)
    if not s.exists():
        return {"ok": False, "erro": f"Origem não existe: {s}"}
    d.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(s), str(d))
    return {"ok": True, "de": str(s), "para": str(d)}


@tool(
    name="get_user_folders",
    description="Caminhos das pastas comuns do usuário.",
    parameters={"type": "object", "properties": {}},
)
def get_user_folders() -> dict:
    home = Path.home()
    candidatos = {
        "home": home, "documentos": home / "Documents",
        "downloads": home / "Downloads", "area_de_trabalho": home / "Desktop",
        "imagens": home / "Pictures", "musica": home / "Music", "videos": home / "Videos",
    }
    return {k: str(v) for k, v in candidatos.items() if v.exists()}
