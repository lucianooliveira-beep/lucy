"""Google Drive + Sheets via API oficial (OAuth desktop)."""
from __future__ import annotations

import io
import os
from pathlib import Path

import config
from lucy.core.logger import get_logger
from lucy.tools.base import tool

log = get_logger(__name__)

SCOPES = [
    "https://www.googleapis.com/auth/drive",
    "https://www.googleapis.com/auth/spreadsheets",
]

_drive_service = None
_sheets_service = None


def _get_credentials():
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow

    creds = None
    token_path = config.GOOGLE_TOKEN_PATH
    cred_path = config.GOOGLE_CREDENTIALS_PATH

    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not cred_path.exists():
                raise FileNotFoundError(f"credentials.json não encontrado em {cred_path}.")
            flow = InstalledAppFlow.from_client_secrets_file(str(cred_path), SCOPES)
            creds = flow.run_local_server(port=0)
        token_path.parent.mkdir(parents=True, exist_ok=True)
        token_path.write_text(creds.to_json())
    return creds


def _drive():
    global _drive_service
    if _drive_service is None:
        from googleapiclient.discovery import build
        _drive_service = build("drive", "v3", credentials=_get_credentials())
    return _drive_service


def _sheets():
    global _sheets_service
    if _sheets_service is None:
        from googleapiclient.discovery import build
        _sheets_service = build("sheets", "v4", credentials=_get_credentials())
    return _sheets_service


@tool(
    name="open_google_drive",
    description="Abre o Google Drive no browser.",
    parameters={"type": "object", "properties": {}},
)
def open_google_drive() -> dict:
    import webbrowser
    webbrowser.open("https://drive.google.com")
    return {"ok": True, "mensagem": "Drive aberto."}


@tool(
    name="list_drive_files",
    description="Lista arquivos do Drive.",
    parameters={
        "type": "object",
        "properties": {"query": {"type": "string"}, "limit": {"type": "integer"}},
    },
)
def list_drive_files(query: str = "", limit: int = 20) -> dict:
    try:
        results = _drive().files().list(
            q=query or None, pageSize=limit,
            fields="files(id,name,mimeType,modifiedTime,webViewLink)",
            orderBy="modifiedTime desc").execute()
    except Exception as e:
        return {"ok": False, "erro": str(e)}
    files = results.get("files", [])
    return {"ok": True, "total": len(files), "arquivos": files}


@tool(
    name="upload_to_drive",
    description="Upload de arquivo local para o Drive. AÇÃO SENSÍVEL.",
    parameters={
        "type": "object",
        "properties": {
            "local_path": {"type": "string"},
            "drive_name": {"type": "string"},
            "folder_id": {"type": "string"},
        },
        "required": ["local_path"],
    },
    dangerous=True,
)
def upload_to_drive(local_path: str, drive_name: str = "", folder_id: str = "") -> dict:
    from googleapiclient.http import MediaFileUpload
    p = Path(os.path.expanduser(os.path.expandvars(local_path)))
    if not p.exists() or not p.is_file():
        return {"ok": False, "erro": f"Não encontrado: {p}"}
    body = {"name": drive_name or p.name}
    if folder_id:
        body["parents"] = [folder_id]
    media = MediaFileUpload(str(p), resumable=True)
    try:
        result = _drive().files().create(body=body, media_body=media,
                                         fields="id,name,webViewLink").execute()
    except Exception as e:
        return {"ok": False, "erro": str(e)}
    return {"ok": True, "arquivo": result}


@tool(
    name="download_from_drive",
    description="Baixa arquivo do Drive pelo ID.",
    parameters={
        "type": "object",
        "properties": {"file_id": {"type": "string"}, "save_path": {"type": "string"}},
        "required": ["file_id"],
    },
)
def download_from_drive(file_id: str, save_path: str = "") -> dict:
    from googleapiclient.http import MediaIoBaseDownload
    try:
        meta = _drive().files().get(fileId=file_id, fields="name,mimeType").execute()
        request = _drive().files().get_media(fileId=file_id)
    except Exception as e:
        return {"ok": False, "erro": str(e)}
    if save_path:
        out = Path(os.path.expanduser(os.path.expandvars(save_path)))
    else:
        out_dir = config.DATA_DIR / "drive_downloads"
        out_dir.mkdir(parents=True, exist_ok=True)
        out = out_dir / meta["name"]
    out.parent.mkdir(parents=True, exist_ok=True)
    fh = io.FileIO(str(out), "wb")
    downloader = MediaIoBaseDownload(fh, request)
    done = False
    while not done:
        _, done = downloader.next_chunk()
    fh.close()
    return {"ok": True, "caminho": str(out), "nome": meta["name"]}


@tool(
    name="create_google_sheet",
    description="Cria nova Google Sheet. AÇÃO SENSÍVEL.",
    parameters={"type": "object", "properties": {"title": {"type": "string"}}, "required": ["title"]},
    dangerous=True,
)
def create_google_sheet(title: str) -> dict:
    try:
        result = _sheets().spreadsheets().create(
            body={"properties": {"title": title}},
            fields="spreadsheetId,spreadsheetUrl").execute()
    except Exception as e:
        return {"ok": False, "erro": str(e)}
    return {"ok": True, "id": result["spreadsheetId"],
            "url": result["spreadsheetUrl"], "titulo": title}


@tool(
    name="read_google_sheet",
    description="Lê valores de Google Sheet.",
    parameters={
        "type": "object",
        "properties": {"spreadsheet_id": {"type": "string"}, "range": {"type": "string"}},
        "required": ["spreadsheet_id"],
    },
)
def read_google_sheet(spreadsheet_id: str, range: str = "A1:Z1000") -> dict:
    try:
        result = _sheets().spreadsheets().values().get(
            spreadsheetId=spreadsheet_id, range=range).execute()
    except Exception as e:
        return {"ok": False, "erro": str(e)}
    values = result.get("values", [])
    return {"ok": True, "linhas": len(values), "dados": values}


@tool(
    name="append_google_sheet",
    description="Adiciona linhas a Google Sheet. AÇÃO SENSÍVEL.",
    parameters={
        "type": "object",
        "properties": {
            "spreadsheet_id": {"type": "string"}, "range": {"type": "string"},
            "values": {"type": "array", "items": {"type": "array", "items": {"type": "string"}}},
        },
        "required": ["spreadsheet_id", "range", "values"],
    },
    dangerous=True,
)
def append_google_sheet(spreadsheet_id: str, range: str, values: list[list[str]]) -> dict:
    try:
        result = _sheets().spreadsheets().values().append(
            spreadsheetId=spreadsheet_id, range=range,
            valueInputOption="USER_ENTERED", body={"values": values}).execute()
    except Exception as e:
        return {"ok": False, "erro": str(e)}
    updates = result.get("updates", {})
    return {"ok": True, "linhas_adicionadas": updates.get("updatedRows"),
            "celulas": updates.get("updatedCells"), "range": updates.get("updatedRange")}


@tool(
    name="update_google_sheet",
    description="Atualiza intervalo de Google Sheet. AÇÃO SENSÍVEL.",
    parameters={
        "type": "object",
        "properties": {
            "spreadsheet_id": {"type": "string"}, "range": {"type": "string"},
            "values": {"type": "array", "items": {"type": "array", "items": {"type": "string"}}},
        },
        "required": ["spreadsheet_id", "range", "values"],
    },
    dangerous=True,
)
def update_google_sheet(spreadsheet_id: str, range: str, values: list[list[str]]) -> dict:
    try:
        result = _sheets().spreadsheets().values().update(
            spreadsheetId=spreadsheet_id, range=range,
            valueInputOption="USER_ENTERED", body={"values": values}).execute()
    except Exception as e:
        return {"ok": False, "erro": str(e)}
    return {"ok": True, "celulas_atualizadas": result.get("updatedCells"),
            "range": result.get("updatedRange")}
