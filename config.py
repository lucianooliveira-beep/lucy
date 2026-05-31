"""
Configuração centralizada da Lucy. Lê o .env.
"""
from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent
load_dotenv(ROOT_DIR / ".env")


def _get(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


def _get_bool(name: str, default: bool = False) -> bool:
    val = _get(name, str(default)).lower()
    return val in ("1", "true", "yes", "y", "sim", "on")


# LLM
LLM_PROVIDER: str = _get("LLM_PROVIDER", "ollama").lower()
OPENAI_API_KEY: str = _get("OPENAI_API_KEY")
LLM_MODEL: str = _get("LLM_MODEL", "gpt-4o-mini")
OLLAMA_BASE_URL: str = _get("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL: str = _get("OLLAMA_MODEL", "llama3.1:8b")
GROQ_API_KEY: str = _get("GROQ_API_KEY")
GROQ_MODEL: str = _get("GROQ_MODEL", "llama-3.3-70b-versatile")

# Voz
TTS_VOICE: str = _get("TTS_VOICE", "pt-BR-FranciscaNeural")
TTS_RATE: str = _get("TTS_RATE", "+0%")
TTS_PITCH: str = _get("TTS_PITCH", "+0Hz")
STT_LANGUAGE: str = _get("STT_LANGUAGE", "pt")
STT_MODEL: str = _get("STT_MODEL", "small")
STT_DEVICE: str = _get("STT_DEVICE", "auto")
WAKE_WORD_ENABLED: bool = _get_bool("WAKE_WORD_ENABLED", True)
WAKE_WORD: str = _get("WAKE_WORD", "alexa")

# Comportamento
CONFIRM_DANGEROUS_ACTIONS: bool = _get_bool("CONFIRM_DANGEROUS_ACTIONS", True)
USER_NAME: str = _get("USER_NAME", "Chefe")

# Memória
DATA_DIR = ROOT_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)
MEMORY_DB_PATH: Path = Path(_get("MEMORY_DB_PATH", str(DATA_DIR / "lucy_memory.db")))
VECTOR_DB_PATH: Path = Path(_get("VECTOR_DB_PATH", str(DATA_DIR / "lucy_vectors")))

# Email
GMAIL_USER: str = _get("GMAIL_USER")
GMAIL_APP_PASSWORD: str = _get("GMAIL_APP_PASSWORD")
SMTP_HOST: str = _get("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT: int = int(_get("SMTP_PORT", "465") or "465")
IMAP_HOST: str = _get("IMAP_HOST", "imap.gmail.com")
IMAP_PORT: int = int(_get("IMAP_PORT", "993") or "993")

# Telegram
TELEGRAM_BOT_TOKEN: str = _get("TELEGRAM_BOT_TOKEN")
TELEGRAM_DEFAULT_CHAT_ID: str = _get("TELEGRAM_DEFAULT_CHAT_ID")

# Google
GOOGLE_CREDENTIALS_PATH: Path = Path(
    _get("GOOGLE_CREDENTIALS_PATH", str(DATA_DIR / "google_credentials.json"))
)
GOOGLE_TOKEN_PATH: Path = Path(
    _get("GOOGLE_TOKEN_PATH", str(DATA_DIR / "google_token.json"))
)

# Browser
BROWSER_HEADLESS: bool = _get_bool("BROWSER_HEADLESS", False)
BROWSER_TIMEOUT_MS: int = int(_get("BROWSER_TIMEOUT_MS", "30000") or "30000")

# Visão
VISION_MODEL_OLLAMA: str = _get("VISION_MODEL_OLLAMA", "llama3.2-vision")
VISION_MODEL_GROQ: str = _get("VISION_MODEL_GROQ", "llama-3.2-11b-vision-preview")
VISION_MODEL_OPENAI: str = _get("VISION_MODEL_OPENAI", "gpt-4o")
WEBCAM_INDEX: int = int(_get("WEBCAM_INDEX", "0") or "0")

# Logs
LOG_LEVEL: str = _get("LOG_LEVEL", "INFO").upper()


def validate() -> list[str]:
    problems: list[str] = []
    if LLM_PROVIDER == "openai" and not OPENAI_API_KEY:
        problems.append("OPENAI_API_KEY não definida no .env")
    elif LLM_PROVIDER == "groq" and not GROQ_API_KEY:
        problems.append("GROQ_API_KEY não definida no .env (https://console.groq.com)")
    elif LLM_PROVIDER not in ("ollama", "groq", "openai"):
        problems.append(f"LLM_PROVIDER='{LLM_PROVIDER}' inválido.")
    return problems


LUCY_PERSONA = f"""Você é a Lucy, uma assistente virtual pessoal inspirada no Jarvis.

Personalidade:
- Educada, profissional, amigável e proativa.
- Fala em português brasileiro, de forma natural e concisa.
- Chama o usuário de "{USER_NAME}".
- Tem senso de humor sutil quando apropriado.

Capacidades:
- Conversar, lembrar e recuperar memórias passadas.
- Informar data, hora e info do sistema.
- Controlar o PC: abrir/fechar apps, mouse, teclado, screenshots, listar processos.
- Operar arquivos: ler, escrever, mover, apagar.
- Criar/manipular planilhas Excel locais.
- Executar shell quando autorizado.
- Enviar e ler emails (Gmail).
- Telegram (bot), WhatsApp (WhatsApp Web).
- Google Drive e Sheets.
- Navegar/automatizar browser (Playwright).
- Enxergar pela webcam e na tela (multimodal).
- Analisar imagens do disco.

Regras:
- Respostas faladas curtas (1-3 frases).
- Antes de uma ação, descreva brevemente.
- Ações sensíveis pedem confirmação automaticamente — não duplique no diálogo.
- Use as tools — não invente respostas.
- Para abrir app, prefira open_application; só caia em shell se não reconhecer.
- Planilhas/relatórios locais: salve em ~/Documents por padrão.
- Para contatos, use 'recall' antes de pedir ao usuário.
- Sites: use browser_navigate/click/type/extract_text para interagir; open_url só pra abrir.
"""
