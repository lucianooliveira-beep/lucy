"""Tools de sistema: data/hora, info."""
from __future__ import annotations

import platform
import time
from datetime import datetime

from lucy.tools.base import tool

_DIAS = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira",
         "sexta-feira", "sábado", "domingo"]
_MESES = ["", "janeiro", "fevereiro", "março", "abril", "maio", "junho",
          "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]


@tool(name="get_current_datetime",
      description="Retorna a data e hora atual em PT-BR.",
      parameters={"type": "object", "properties": {}})
def get_current_datetime() -> dict:
    now = datetime.now()
    return {
        "iso": now.isoformat(timespec="seconds"),
        "data": f"{now.day} de {_MESES[now.month]} de {now.year}",
        "hora": now.strftime("%H:%M"),
        "dia_semana": _DIAS[now.weekday()],
        "timestamp_unix": int(time.time()),
    }


@tool(name="get_system_info",
      description="Info do sistema operacional onde a Lucy roda.",
      parameters={"type": "object", "properties": {}})
def get_system_info() -> dict:
    return {
        "sistema": platform.system(),
        "versao": platform.version(),
        "release": platform.release(),
        "arquitetura": platform.machine(),
        "python": platform.python_version(),
        "host": platform.node(),
    }
