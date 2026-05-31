"""Tools de Telegram via Bot API."""
from __future__ import annotations

import os
from pathlib import Path

import config
from lucy.tools.base import tool


def _check() -> str | None:
    if not config.TELEGRAM_BOT_TOKEN:
        return "TELEGRAM_BOT_TOKEN não configurado."
    return None


@tool(
    name="send_telegram_message",
    description="Envia mensagem via bot do Telegram. AÇÃO SENSÍVEL.",
    parameters={
        "type": "object",
        "properties": {
            "text": {"type": "string"},
            "chat_id": {"type": "string"},
            "parse_mode": {"type": "string"},
        },
        "required": ["text"],
    },
    dangerous=True,
)
def send_telegram_message(text: str, chat_id: str = "", parse_mode: str = "") -> dict:
    err = _check()
    if err:
        return {"ok": False, "erro": err}
    import requests
    cid = chat_id or config.TELEGRAM_DEFAULT_CHAT_ID
    if not cid:
        return {"ok": False, "erro": "chat_id não informado."}
    url = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/sendMessage"
    payload: dict = {"chat_id": cid, "text": text}
    if parse_mode:
        payload["parse_mode"] = parse_mode
    try:
        r = requests.post(url, json=payload, timeout=15)
        if r.status_code == 200:
            return {"ok": True, "mensagem": "Enviado.", "chat_id": cid}
        return {"ok": False, "erro": f"HTTP {r.status_code}: {r.text[:200]}"}
    except Exception as e:
        return {"ok": False, "erro": str(e)}


@tool(
    name="send_telegram_file",
    description="Envia arquivo pelo bot. AÇÃO SENSÍVEL.",
    parameters={
        "type": "object",
        "properties": {
            "path": {"type": "string"},
            "caption": {"type": "string"},
            "chat_id": {"type": "string"},
        },
        "required": ["path"],
    },
    dangerous=True,
)
def send_telegram_file(path: str, caption: str = "", chat_id: str = "") -> dict:
    err = _check()
    if err:
        return {"ok": False, "erro": err}
    import requests
    p = Path(os.path.expanduser(os.path.expandvars(path)))
    if not p.exists() or not p.is_file():
        return {"ok": False, "erro": f"Não encontrado: {p}"}
    cid = chat_id or config.TELEGRAM_DEFAULT_CHAT_ID
    if not cid:
        return {"ok": False, "erro": "chat_id não informado."}
    url = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/sendDocument"
    try:
        with open(p, "rb") as f:
            r = requests.post(url, data={"chat_id": cid, "caption": caption},
                              files={"document": (p.name, f)}, timeout=120)
        if r.status_code == 200:
            return {"ok": True, "mensagem": "Arquivo enviado.", "arquivo": p.name}
        return {"ok": False, "erro": f"HTTP {r.status_code}: {r.text[:200]}"}
    except Exception as e:
        return {"ok": False, "erro": str(e)}


@tool(
    name="get_telegram_updates",
    description="Lê mensagens recebidas pelo bot.",
    parameters={"type": "object", "properties": {"limit": {"type": "integer"}}},
)
def get_telegram_updates(limit: int = 20) -> dict:
    err = _check()
    if err:
        return {"ok": False, "erro": err}
    import requests
    url = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/getUpdates"
    try:
        r = requests.get(url, params={"limit": limit}, timeout=15)
        if r.status_code != 200:
            return {"ok": False, "erro": f"HTTP {r.status_code}"}
        data = r.json()
        if not data.get("ok"):
            return {"ok": False, "erro": str(data)}
        msgs = []
        for upd in data.get("result", []):
            m = upd.get("message") or upd.get("edited_message") or {}
            chat = m.get("chat", {})
            msgs.append({"update_id": upd.get("update_id"), "chat_id": chat.get("id"),
                         "chat_nome": chat.get("title") or chat.get("first_name"),
                         "de": (m.get("from") or {}).get("first_name"),
                         "texto": m.get("text", ""), "data": m.get("date")})
        return {"ok": True, "total": len(msgs), "mensagens": msgs}
    except Exception as e:
        return {"ok": False, "erro": str(e)}
