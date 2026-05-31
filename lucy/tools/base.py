"""Sistema de tools (skills) da Lucy."""
from __future__ import annotations

import inspect
from dataclasses import dataclass
from typing import Any, Callable

import config
from lucy.core.logger import get_logger

log = get_logger(__name__)

ConfirmHandler = Callable[[str, dict[str, Any]], bool]


def _default_confirm(tool_name: str, args: dict[str, Any]) -> bool:
    from lucy.core.logger import console
    console.print(f"\n[bold red]Ação sensível:[/bold red] [cyan]{tool_name}[/cyan]")
    if args:
        console.print(f"  Args: {args}")
    resp = console.input("[bold]Autorizar? (s/n): [/bold]").strip().lower()
    return resp in ("s", "sim", "y", "yes")


_confirm_handler: ConfirmHandler = _default_confirm


def set_confirm_handler(handler: ConfirmHandler) -> None:
    global _confirm_handler
    _confirm_handler = handler


@dataclass
class Tool:
    name: str
    description: str
    parameters: dict[str, Any]
    fn: Callable[..., Any]
    dangerous: bool = False

    def to_openai_schema(self) -> dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }

    def call(self, **kwargs) -> Any:
        log.info("Tool '%s' chamada com %s", self.name, kwargs)
        if self.dangerous and config.CONFIRM_DANGEROUS_ACTIONS:
            if not _confirm_handler(self.name, kwargs):
                return {"ok": False, "cancelado": True,
                        "mensagem": f"Ação '{self.name}' não autorizada."}
        try:
            return self.fn(**kwargs)
        except Exception as e:
            log.exception("Erro tool '%s'", self.name)
            return {"error": str(e)}


class ToolRegistry:
    def __init__(self):
        self._tools: dict[str, Tool] = {}

    def register(self, tool_obj: Tool) -> None:
        self._tools[tool_obj.name] = tool_obj

    def get(self, name: str) -> Tool | None:
        return self._tools.get(name)

    def all(self) -> list[Tool]:
        return list(self._tools.values())

    def schemas(self) -> list[dict[str, Any]]:
        return [t.to_openai_schema() for t in self._tools.values()]

    def call(self, name: str, arguments: dict[str, Any]) -> Any:
        t = self.get(name)
        if t is None:
            return {"error": f"Tool '{name}' não existe."}
        return t.call(**arguments)


_registry = ToolRegistry()


def get_registry() -> ToolRegistry:
    return _registry


def tool(name: str | None = None, description: str = "",
         parameters: dict[str, Any] | None = None, dangerous: bool = False):
    def decorator(fn):
        tname = name or fn.__name__
        tdesc = description or (fn.__doc__ or "").strip().split("\n")[0]
        params = parameters or _infer_parameters(fn)
        _registry.register(Tool(name=tname, description=tdesc, parameters=params,
                                fn=fn, dangerous=dangerous))
        return fn
    return decorator


def _infer_parameters(fn) -> dict[str, Any]:
    sig = inspect.signature(fn)
    properties: dict[str, Any] = {}
    required: list[str] = []
    type_map = {str: "string", int: "integer", float: "number", bool: "boolean",
                list: "array", dict: "object"}
    for pname, param in sig.parameters.items():
        ptype = "string"
        if param.annotation is not inspect.Parameter.empty:
            ptype = type_map.get(param.annotation, "string")
        properties[pname] = {"type": ptype}
        if param.default is inspect.Parameter.empty:
            required.append(pname)
    schema = {"type": "object", "properties": properties}
    if required:
        schema["required"] = required
    return schema
