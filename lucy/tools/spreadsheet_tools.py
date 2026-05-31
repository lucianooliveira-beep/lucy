"""Tools de planilhas Excel locais (openpyxl)."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from lucy.tools.base import tool


def _expand(path: str) -> Path:
    return Path(os.path.expandvars(os.path.expanduser(path))).resolve()


def _ensure_xlsx(path: Path) -> Path:
    if path.suffix.lower() not in (".xlsx", ".xlsm"):
        path = path.with_suffix(".xlsx")
    return path


@tool(
    name="create_spreadsheet",
    description="Cria nova planilha Excel (.xlsx). AÇÃO SENSÍVEL.",
    parameters={
        "type": "object",
        "properties": {
            "path": {"type": "string"},
            "sheet_name": {"type": "string"},
            "headers": {"type": "array", "items": {"type": "string"}},
            "rows": {"type": "array", "items": {"type": "array", "items": {"type": "string"}}},
        },
        "required": ["path"],
    },
    dangerous=True,
)
def create_spreadsheet(path: str, sheet_name: str = "Sheet1",
                       headers: list[str] | None = None,
                       rows: list[list[Any]] | None = None) -> dict:
    from openpyxl import Workbook
    from openpyxl.styles import Font

    p = _ensure_xlsx(_expand(path))
    p.parent.mkdir(parents=True, exist_ok=True)
    wb = Workbook()
    ws = wb.active
    ws.title = (sheet_name or "Sheet1")[:31]
    if headers:
        ws.append(list(headers))
        bold = Font(bold=True)
        for c in ws[1]:
            c.font = bold
    if rows:
        for row in rows:
            ws.append(list(row))
    wb.save(str(p))
    return {"ok": True, "caminho": str(p), "aba": ws.title,
            "linhas": ws.max_row, "colunas": ws.max_column}


@tool(
    name="read_spreadsheet",
    description="Lê uma planilha Excel.",
    parameters={
        "type": "object",
        "properties": {
            "path": {"type": "string"},
            "sheet_name": {"type": "string"},
            "max_rows": {"type": "integer"},
        },
        "required": ["path"],
    },
)
def read_spreadsheet(path: str, sheet_name: str | None = None, max_rows: int = 100) -> dict:
    from openpyxl import load_workbook
    p = _expand(path)
    if not p.exists():
        return {"ok": False, "erro": f"Não existe: {p}"}
    wb = load_workbook(str(p), data_only=True, read_only=True)
    ws = wb[sheet_name] if sheet_name and sheet_name in wb.sheetnames else wb.active
    data = []
    for i, row in enumerate(ws.iter_rows(values_only=True)):
        if i >= max_rows:
            break
        data.append(list(row))
    return {"ok": True, "caminho": str(p), "aba": ws.title,
            "abas_disponiveis": wb.sheetnames, "linhas_lidas": len(data), "dados": data}


@tool(
    name="update_spreadsheet_cell",
    description="Atualiza uma célula da planilha. AÇÃO SENSÍVEL.",
    parameters={
        "type": "object",
        "properties": {
            "path": {"type": "string"},
            "cell": {"type": "string"},
            "row": {"type": "integer"},
            "col": {"type": "integer"},
            "value": {"type": "string"},
            "sheet_name": {"type": "string"},
        },
        "required": ["path", "value"],
    },
    dangerous=True,
)
def update_spreadsheet_cell(path: str, value: str, cell: str | None = None,
                            row: int | None = None, col: int | None = None,
                            sheet_name: str | None = None) -> dict:
    from openpyxl import load_workbook
    p = _expand(path)
    if not p.exists():
        return {"ok": False, "erro": f"Não existe: {p}"}
    wb = load_workbook(str(p))
    ws = wb[sheet_name] if sheet_name and sheet_name in wb.sheetnames else wb.active
    if cell:
        ws[cell] = value
        coord = cell
    elif row and col:
        ws.cell(row=row, column=col, value=value)
        coord = ws.cell(row=row, column=col).coordinate
    else:
        return {"ok": False, "erro": "Forneça 'cell' ou ('row' e 'col')."}
    wb.save(str(p))
    return {"ok": True, "caminho": str(p), "celula": coord, "valor": value}


@tool(
    name="append_spreadsheet_row",
    description="Adiciona linha ao final da planilha. AÇÃO SENSÍVEL.",
    parameters={
        "type": "object",
        "properties": {
            "path": {"type": "string"},
            "row": {"type": "array", "items": {"type": "string"}},
            "sheet_name": {"type": "string"},
        },
        "required": ["path", "row"],
    },
    dangerous=True,
)
def append_spreadsheet_row(path: str, row: list[Any],
                           sheet_name: str | None = None) -> dict:
    from openpyxl import Workbook, load_workbook
    p = _ensure_xlsx(_expand(path))
    if p.exists():
        wb = load_workbook(str(p))
        ws = wb[sheet_name] if sheet_name and sheet_name in wb.sheetnames else wb.active
    else:
        p.parent.mkdir(parents=True, exist_ok=True)
        wb = Workbook()
        ws = wb.active
        if sheet_name:
            ws.title = sheet_name[:31]
    ws.append(list(row))
    wb.save(str(p))
    return {"ok": True, "caminho": str(p), "aba": ws.title, "total_linhas": ws.max_row}
