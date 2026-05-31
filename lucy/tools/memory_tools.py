"""Tools de memória: remember/recall."""
from __future__ import annotations

from lucy.core.memory import get_memory
from lucy.tools.base import tool


@tool(
    name="remember",
    description="Salva informação importante na memória de longo prazo da Lucy.",
    parameters={
        "type": "object",
        "properties": {
            "fato": {"type": "string"},
            "tags": {"type": "array", "items": {"type": "string"}},
        },
        "required": ["fato"],
    },
)
def remember(fato: str, tags: list[str] | None = None) -> dict:
    mem_id = get_memory().remember(fato, tags=tags or [])
    return {"ok": True, "id": mem_id, "mensagem": "Memorizado."}


@tool(
    name="recall",
    description="Busca na memória por similaridade semântica.",
    parameters={
        "type": "object",
        "properties": {
            "consulta": {"type": "string"},
            "limite": {"type": "integer"},
        },
        "required": ["consulta"],
    },
)
def recall(consulta: str, limite: int = 5) -> dict:
    items = get_memory().recall(consulta, k=limite)
    return {
        "encontrados": len(items),
        "memorias": [
            {"texto": it["text"], "tags": (it.get("metadata") or {}).get("tags", "")}
            for it in items
        ],
    }
