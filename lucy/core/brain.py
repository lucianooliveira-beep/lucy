"""
Cérebro da Lucy: orquestrador LLM com function calling.
Suporta: ollama, groq, openai (todos OpenAI-compatible).
"""
from __future__ import annotations

import json
from typing import Any

import config
from lucy.core.logger import get_logger
from lucy.core.memory import Memory, get_memory
from lucy.tools.base import ToolRegistry, get_registry

log = get_logger(__name__)
MAX_TOOL_LOOPS = 6


def _provider_config(provider: str) -> dict:
    p = (provider or "ollama").lower()
    if p == "ollama":
        return {
            "base_url": config.OLLAMA_BASE_URL.rstrip("/") + "/v1",
            "api_key": "ollama",
            "default_model": config.OLLAMA_MODEL,
            "needs_key_env": None,
        }
    if p == "groq":
        return {
            "base_url": "https://api.groq.com/openai/v1",
            "api_key": config.GROQ_API_KEY,
            "default_model": config.GROQ_MODEL,
            "needs_key_env": "GROQ_API_KEY",
        }
    if p == "openai":
        return {
            "base_url": None,
            "api_key": config.OPENAI_API_KEY,
            "default_model": config.LLM_MODEL,
            "needs_key_env": "OPENAI_API_KEY",
        }
    raise ValueError(f"LLM_PROVIDER='{provider}' inválido.")


class Brain:
    def __init__(self, memory: Memory | None = None, registry: ToolRegistry | None = None,
                 provider: str | None = None, model: str | None = None):
        self.memory = memory or get_memory()
        self.registry = registry or get_registry()
        self.provider = (provider or config.LLM_PROVIDER).lower()
        self._cfg = _provider_config(self.provider)
        self.model = model or self._cfg["default_model"]
        self._client = None

    def _client_for(self):
        if self._client is not None:
            return self._client
        from openai import OpenAI

        env_var = self._cfg.get("needs_key_env")
        if env_var and not self._cfg["api_key"]:
            raise RuntimeError(
                f"{env_var} não configurada. Edite o .env, "
                "ou use LLM_PROVIDER=ollama (grátis, local)."
            )
        kwargs: dict = {"api_key": self._cfg["api_key"] or "no-key"}
        if self._cfg["base_url"]:
            kwargs["base_url"] = self._cfg["base_url"]
        log.info("Cérebro: provider=%s, model=%s", self.provider, self.model)
        self._client = OpenAI(**kwargs)
        return self._client

    def _build_system_prompt(self, user_input: str) -> str:
        base = config.LUCY_PERSONA
        try:
            relevant = self.memory.recall(user_input, k=5)
        except Exception as e:
            log.warning("Falha recall: %s", e)
            relevant = []
        if relevant:
            mem_block = "\n".join(f"- {m['text']}" for m in relevant)
            base += "\n\nMemórias relevantes:\n" + mem_block
        return base

    def _build_messages(self, user_input: str) -> list[dict[str, Any]]:
        msgs = [{"role": "system", "content": self._build_system_prompt(user_input)}]
        for m in self.memory.recent_history(limit=12):
            if m.role in ("user", "assistant"):
                msgs.append({"role": m.role, "content": m.content})
        msgs.append({"role": "user", "content": user_input})
        return msgs

    def think(self, user_input: str) -> str:
        if not user_input or not user_input.strip():
            return ""
        self.memory.log_message("user", user_input)
        client = self._client_for()
        messages = self._build_messages(user_input)
        tools_schema = self.registry.schemas()

        for loop in range(MAX_TOOL_LOOPS):
            kwargs: dict = {"model": self.model, "messages": messages}
            if tools_schema:
                kwargs["tools"] = tools_schema
                kwargs["tool_choice"] = "auto"
            resp = client.chat.completions.create(**kwargs)
            msg = resp.choices[0].message

            if not getattr(msg, "tool_calls", None):
                final = (msg.content or "").strip()
                self.memory.log_message("assistant", final)
                return final

            messages.append({
                "role": "assistant",
                "content": msg.content,
                "tool_calls": [
                    {"id": tc.id, "type": "function",
                     "function": {"name": tc.function.name, "arguments": tc.function.arguments}}
                    for tc in msg.tool_calls
                ],
            })

            for tc in msg.tool_calls:
                try:
                    targs = json.loads(tc.function.arguments or "{}")
                except json.JSONDecodeError:
                    targs = {}
                result = self.registry.call(tc.function.name, targs)
                if not isinstance(result, str):
                    try:
                        result_str = json.dumps(result, ensure_ascii=False, default=str)
                    except Exception:
                        result_str = str(result)
                else:
                    result_str = result
                self.memory.log_message("tool", result_str,
                                        meta={"tool": tc.function.name, "args": targs})
                messages.append({"role": "tool", "tool_call_id": tc.id, "content": result_str})

        fallback = "Desculpe, fiquei confusa. Pode repetir?"
        self.memory.log_message("assistant", fallback)
        return fallback


_default: Brain | None = None


def get_brain() -> Brain:
    global _default
    if _default is None:
        _default = Brain()
    return _default
