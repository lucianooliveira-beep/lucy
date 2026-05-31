"""Browser tools: Playwright (interativo) + atalhos."""
from __future__ import annotations

import os
import time
import webbrowser
from pathlib import Path
from urllib.parse import quote_plus

import config
from lucy.core.logger import get_logger
from lucy.tools.base import tool

log = get_logger(__name__)


class BrowserSession:
    def __init__(self):
        self._playwright = None
        self._browser = None
        self._context = None
        self._page = None

    def _ensure(self):
        if self._page is not None:
            return self._page
        from playwright.sync_api import sync_playwright
        self._playwright = sync_playwright().start()
        self._browser = self._playwright.chromium.launch(headless=config.BROWSER_HEADLESS)
        self._context = self._browser.new_context()
        self._context.set_default_timeout(config.BROWSER_TIMEOUT_MS)
        self._page = self._context.new_page()
        return self._page

    def page(self):
        return self._ensure()

    def close(self):
        try:
            if self._context:
                self._context.close()
            if self._browser:
                self._browser.close()
            if self._playwright:
                self._playwright.stop()
        finally:
            self._page = None
            self._context = None
            self._browser = None
            self._playwright = None


_session: BrowserSession | None = None


def _sess() -> BrowserSession:
    global _session
    if _session is None:
        _session = BrowserSession()
    return _session


@tool(
    name="open_url",
    description="Abre URL no navegador padrão.",
    parameters={"type": "object", "properties": {"url": {"type": "string"}}, "required": ["url"]},
)
def open_url(url: str) -> dict:
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    webbrowser.open(url)
    return {"ok": True, "url": url}


@tool(
    name="web_search",
    description="Busca no Google no navegador padrão.",
    parameters={"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]},
)
def web_search(query: str) -> dict:
    url = f"https://www.google.com/search?q={quote_plus(query)}"
    webbrowser.open(url)
    return {"ok": True, "query": query, "url": url}


@tool(
    name="browser_navigate",
    description="Navega para URL no browser controlado (Playwright).",
    parameters={
        "type": "object",
        "properties": {"url": {"type": "string"}, "wait_for": {"type": "string"}},
        "required": ["url"],
    },
)
def browser_navigate(url: str, wait_for: str = "") -> dict:
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    try:
        page = _sess().page()
        page.goto(url)
        if wait_for:
            page.wait_for_selector(wait_for)
        return {"ok": True, "url": page.url, "title": page.title()}
    except Exception as e:
        return {"ok": False, "erro": str(e)}


@tool(
    name="browser_click",
    description="Clica em elemento por seletor CSS. AÇÃO SENSÍVEL.",
    parameters={"type": "object", "properties": {"selector": {"type": "string"}}, "required": ["selector"]},
    dangerous=True,
)
def browser_click(selector: str) -> dict:
    try:
        _sess().page().click(selector)
        return {"ok": True, "clicado": selector}
    except Exception as e:
        return {"ok": False, "erro": str(e)}


@tool(
    name="browser_type",
    description="Digita em campo. AÇÃO SENSÍVEL.",
    parameters={
        "type": "object",
        "properties": {
            "selector": {"type": "string"}, "text": {"type": "string"},
            "submit": {"type": "boolean"},
        },
        "required": ["selector", "text"],
    },
    dangerous=True,
)
def browser_type(selector: str, text: str, submit: bool = False) -> dict:
    try:
        page = _sess().page()
        page.fill(selector, text)
        if submit:
            page.press(selector, "Enter")
        return {"ok": True, "campo": selector, "submetido": submit}
    except Exception as e:
        return {"ok": False, "erro": str(e)}


@tool(
    name="browser_extract_text",
    description="Extrai texto da página.",
    parameters={
        "type": "object",
        "properties": {"selector": {"type": "string"}, "max_chars": {"type": "integer"}},
    },
)
def browser_extract_text(selector: str = "", max_chars: int = 4000) -> dict:
    try:
        page = _sess().page()
        if selector:
            elements = page.query_selector_all(selector)
            text = "\n---\n".join(e.inner_text() for e in elements)
        else:
            text = page.inner_text("body")
        return {"ok": True, "texto": text[:max_chars], "truncado": len(text) > max_chars}
    except Exception as e:
        return {"ok": False, "erro": str(e)}


@tool(
    name="browser_screenshot",
    description="Screenshot da página atual.",
    parameters={
        "type": "object",
        "properties": {"save_path": {"type": "string"}, "full_page": {"type": "boolean"}},
    },
)
def browser_screenshot(save_path: str = "", full_page: bool = True) -> dict:
    try:
        page = _sess().page()
        if save_path:
            out = Path(os.path.expanduser(os.path.expandvars(save_path)))
        else:
            out_dir = config.DATA_DIR / "screenshots"
            out_dir.mkdir(parents=True, exist_ok=True)
            out = out_dir / f"web_{int(time.time())}.png"
        out.parent.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(out), full_page=full_page)
        return {"ok": True, "caminho": str(out)}
    except Exception as e:
        return {"ok": False, "erro": str(e)}


@tool(
    name="browser_close",
    description="Fecha sessão do browser.",
    parameters={"type": "object", "properties": {}},
)
def browser_close() -> dict:
    global _session
    if _session is not None:
        _session.close()
        _session = None
    return {"ok": True, "mensagem": "Sessão fechada."}
