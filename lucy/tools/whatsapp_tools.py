"""Tools de WhatsApp via WhatsApp Web (pywhatkit)."""
from __future__ import annotations

import re

from lucy.core.logger import get_logger
from lucy.tools.base import tool

log = get_logger(__name__)


def _normalize_phone(phone: str) -> str:
    digits = re.sub(r"\D", "", phone)
    if not digits.startswith("55") and len(digits) in (10, 11):
        digits = "55" + digits
    return "+" + digits


@tool(
    name="send_whatsapp_message",
    description="Envia WhatsApp pelo WhatsApp Web. AÇÃO SENSÍVEL.",
    parameters={
        "type": "object",
        "properties": {
            "phone": {"type": "string"},
            "message": {"type": "string"},
            "wait_seconds": {"type": "integer"},
        },
        "required": ["phone", "message"],
    },
    dangerous=True,
)
def send_whatsapp_message(phone: str, message: str, wait_seconds: int = 15) -> dict:
    try:
        import pywhatkit
    except ImportError:
        return {"ok": False, "erro": "pywhatkit não instalado."}
    formatted = _normalize_phone(phone)
    log.info("Enviando WhatsApp para %s", formatted)
    try:
        pywhatkit.sendwhatmsg_instantly(phone_no=formatted, message=message,
                                        wait_time=wait_seconds, tab_close=True, close_time=3)
        return {"ok": True, "mensagem": "Enviado (verifique o WhatsApp Web).", "para": formatted}
    except Exception as e:
        return {"ok": False, "erro": str(e)}


@tool(
    name="schedule_whatsapp_message",
    description="Agenda WhatsApp para horário. AÇÃO SENSÍVEL.",
    parameters={
        "type": "object",
        "properties": {
            "phone": {"type": "string"}, "message": {"type": "string"},
            "hour": {"type": "integer"}, "minute": {"type": "integer"},
        },
        "required": ["phone", "message", "hour", "minute"],
    },
    dangerous=True,
)
def schedule_whatsapp_message(phone: str, message: str, hour: int, minute: int) -> dict:
    try:
        import pywhatkit
    except ImportError:
        return {"ok": False, "erro": "pywhatkit não instalado."}
    formatted = _normalize_phone(phone)
    try:
        pywhatkit.sendwhatmsg(phone_no=formatted, message=message,
                              time_hour=hour, time_min=minute, wait_time=15,
                              tab_close=True, close_time=3)
        return {"ok": True, "mensagem": f"Agendado para {hour:02d}:{minute:02d}.",
                "para": formatted}
    except Exception as e:
        return {"ok": False, "erro": str(e)}
