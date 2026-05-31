"""Análise multimodal de imagens via LLM com visão."""
from __future__ import annotations

import base64
from pathlib import Path

import config
from lucy.core.logger import get_logger

log = get_logger(__name__)


def _vision_model_for(provider: str) -> str:
    p = provider.lower()
    if p == "ollama":
        return config.VISION_MODEL_OLLAMA
    if p == "groq":
        return config.VISION_MODEL_GROQ
    if p == "openai":
        return config.VISION_MODEL_OPENAI
    raise ValueError(f"Provider desconhecido: {provider}")


def _client_for(provider: str):
    from openai import OpenAI
    p = provider.lower()
    if p == "ollama":
        return OpenAI(base_url=config.OLLAMA_BASE_URL.rstrip("/") + "/v1", api_key="ollama")
    if p == "groq":
        if not config.GROQ_API_KEY:
            raise RuntimeError("GROQ_API_KEY ausente.")
        return OpenAI(base_url="https://api.groq.com/openai/v1", api_key=config.GROQ_API_KEY)
    if p == "openai":
        if not config.OPENAI_API_KEY:
            raise RuntimeError("OPENAI_API_KEY ausente.")
        return OpenAI(api_key=config.OPENAI_API_KEY)
    raise ValueError(f"Provider inválido: {provider}")


def analyze_image_bytes(image_bytes: bytes,
                        prompt: str = "Descreva o que vê em PT-BR.",
                        provider: str | None = None,
                        model: str | None = None,
                        mime: str = "image/jpeg",
                        max_tokens: int = 400) -> str:
    p = (provider or config.LLM_PROVIDER).lower()
    m = model or _vision_model_for(p)
    client = _client_for(p)
    b64 = base64.b64encode(image_bytes).decode("ascii")
    data_url = f"data:{mime};base64,{b64}"
    log.info("Visão: provider=%s, model=%s", p, m)
    try:
        resp = client.chat.completions.create(
            model=m,
            messages=[{"role": "user", "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": data_url}},
            ]}],
            max_tokens=max_tokens,
        )
        return (resp.choices[0].message.content or "").strip()
    except Exception as e:
        log.exception("Erro visão")
        return f"[erro de visão] {e}"


def analyze_image_file(path, prompt="Descreva em PT-BR.", **kwargs) -> str:
    p = Path(path)
    if not p.exists() or not p.is_file():
        return f"[erro] Arquivo não encontrado: {p}"
    ext = p.suffix.lower().lstrip(".")
    mime = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg",
            "webp": "image/webp", "gif": "image/gif"}.get(ext, "image/jpeg")
    return analyze_image_bytes(p.read_bytes(), prompt=prompt, mime=mime, **kwargs)
