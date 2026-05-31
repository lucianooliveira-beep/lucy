"""Tools de email Gmail (SMTP/IMAP)."""
from __future__ import annotations

import email
import imaplib
import os
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import parseaddr
from pathlib import Path

import config
from lucy.tools.base import tool


def _check_creds() -> str | None:
    if not config.GMAIL_USER or not config.GMAIL_APP_PASSWORD:
        return "Configure GMAIL_USER e GMAIL_APP_PASSWORD no .env."
    return None


@tool(
    name="send_email",
    description="Envia email via SMTP. AÇÃO SENSÍVEL.",
    parameters={
        "type": "object",
        "properties": {
            "to": {"type": "string"},
            "subject": {"type": "string"},
            "body": {"type": "string"},
            "cc": {"type": "string"},
            "html": {"type": "boolean"},
            "attachments": {"type": "array", "items": {"type": "string"}},
        },
        "required": ["to", "subject", "body"],
    },
    dangerous=True,
)
def send_email(to: str, subject: str, body: str, cc: str = "", html: bool = False,
               attachments: list[str] | None = None) -> dict:
    err = _check_creds()
    if err:
        return {"ok": False, "erro": err}
    msg = EmailMessage()
    msg["From"] = config.GMAIL_USER
    msg["To"] = to
    if cc:
        msg["Cc"] = cc
    msg["Subject"] = subject
    if html:
        msg.set_content("Email em HTML.")
        msg.add_alternative(body, subtype="html")
    else:
        msg.set_content(body)
    for path_str in attachments or []:
        p = Path(os.path.expanduser(os.path.expandvars(path_str)))
        if not p.exists() or not p.is_file():
            return {"ok": False, "erro": f"Anexo não encontrado: {p}"}
        msg.add_attachment(p.read_bytes(), maintype="application",
                           subtype="octet-stream", filename=p.name)
    try:
        ctx = ssl.create_default_context()
        with smtplib.SMTP_SSL(config.SMTP_HOST, config.SMTP_PORT, context=ctx) as s:
            s.login(config.GMAIL_USER, config.GMAIL_APP_PASSWORD)
            s.send_message(msg)
    except Exception as e:
        return {"ok": False, "erro": f"Falha SMTP: {e}"}
    return {"ok": True, "mensagem": "Email enviado.", "para": to,
            "assunto": subject, "anexos": len(attachments or [])}


@tool(
    name="read_recent_emails",
    description="Lê emails recentes do Gmail/IMAP.",
    parameters={
        "type": "object",
        "properties": {
            "limit": {"type": "integer"},
            "unread_only": {"type": "boolean"},
            "folder": {"type": "string"},
        },
    },
)
def read_recent_emails(limit: int = 10, unread_only: bool = False,
                       folder: str = "INBOX") -> dict:
    err = _check_creds()
    if err:
        return {"ok": False, "erro": err}
    try:
        m = imaplib.IMAP4_SSL(config.IMAP_HOST, config.IMAP_PORT)
        m.login(config.GMAIL_USER, config.GMAIL_APP_PASSWORD)
        m.select(folder)
        criteria = "UNSEEN" if unread_only else "ALL"
        typ, data = m.search(None, criteria)
        if typ != "OK":
            return {"ok": False, "erro": "Falha ao buscar."}
        ids = data[0].split()[-limit:][::-1]
        out = []
        for i in ids:
            typ, msg_data = m.fetch(i, "(RFC822)")
            if typ != "OK":
                continue
            msg = email.message_from_bytes(msg_data[0][1])
            from_name, from_addr = parseaddr(msg.get("From", ""))
            body_preview = ""
            if msg.is_multipart():
                for part in msg.walk():
                    if part.get_content_type() == "text/plain":
                        try:
                            body_preview = part.get_payload(decode=True).decode(
                                part.get_content_charset() or "utf-8", errors="replace")[:300]
                        except Exception:
                            pass
                        break
            else:
                try:
                    body_preview = msg.get_payload(decode=True).decode(
                        msg.get_content_charset() or "utf-8", errors="replace")[:300]
                except Exception:
                    pass
            out.append({"id": i.decode(), "de_nome": from_name, "de_email": from_addr,
                        "assunto": msg.get("Subject", ""), "data": msg.get("Date", ""),
                        "previa": body_preview.strip()})
        m.close()
        m.logout()
        return {"ok": True, "total": len(out), "emails": out}
    except Exception as e:
        return {"ok": False, "erro": str(e)}
