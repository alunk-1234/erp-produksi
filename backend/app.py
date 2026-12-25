import os
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import urlsplit
from uuid import UUID

import httpx
from fastapi import FastAPI, Header, HTTPException, Request, Response
from fastapi.responses import FileResponse


def load_config():
    url = os.environ.get("SUPABASE_URL", "").strip()
    key = os.environ.get("SUPABASE_PUBLISHABLE_KEY", "").strip()
    parsed = urlsplit(url)
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.path not in ("", "/")
        or parsed.query
        or parsed.fragment
    ):
        raise RuntimeError("SUPABASE_URL harus berupa origin HTTPS Supabase")
    if not key.startswith("sb_publishable_") or any(c.isspace() for c in key):
        raise RuntimeError("SUPABASE_PUBLISHABLE_KEY harus berupa publishable key")
    return url.rstrip("/"), key


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.supabase_url, app.state.supabase_key = load_config()
    async with httpx.AsyncClient(timeout=10.0, follow_redirects=False) as client:
        app.state.http_client = client
        yield


app = FastAPI(title="ERP API", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
INDEX_PATH = Path(__file__).resolve().parent.parent / "index.html"


async def supabase_get(request: Request, path: str, token: str, params=None):
    try:
        return await request.app.state.http_client.get(
            request.app.state.supabase_url + path,
            params=params,
            headers={"apikey": request.app.state.supabase_key, "Authorization": f"Bearer {token}"},
        )
    except httpx.TimeoutException as exc:
        raise HTTPException(504, "Supabase tidak merespons tepat waktu") from exc
    except httpx.RequestError as exc:
        raise HTTPException(503, "Supabase tidak dapat dihubungi") from exc


def response_json(response):
    try:
        return response.json()
    except ValueError as exc:
        raise HTTPException(502, "Respons Supabase tidak valid") from exc


@app.get("/api/health")
async def health():
    return {"status": "ok"}


@app.get("/", include_in_schema=False)
async def index():
    return FileResponse(INDEX_PATH, headers={"Cache-Control": "no-cache"})


@app.get("/api/session")
async def session(request: Request, response: Response, authorization: str | None = Header(default=None)):
    response.headers["Cache-Control"] = "no-store"
    parts = (authorization or "").split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise HTTPException(401, "Sesi Supabase diperlukan", headers={"WWW-Authenticate": "Bearer"})
    token = parts[1]
    user_response = await supabase_get(request, "/auth/v1/user", token)
    if user_response.status_code in (400, 401, 403):
        raise HTTPException(401, "Sesi Supabase tidak valid", headers={"WWW-Authenticate": "Bearer"})
    if user_response.status_code != 200:
        raise HTTPException(502, "Gagal memverifikasi sesi Supabase")
    user = response_json(user_response)
    try:
        user_id = str(UUID(user["id"]))
    except (KeyError, TypeError, ValueError) as exc:
        raise HTTPException(502, "Identitas Supabase tidak valid") from exc

    profile_response = await supabase_get(
        request, "/rest/v1/profiles", token,
        params={"select": "id,role,is_active", "id": f"eq.{user_id}"},
    )
    if profile_response.status_code in (401, 403):
        raise HTTPException(403, "Profil tidak dapat diakses")
    if profile_response.status_code != 200:
        raise HTTPException(502, "Gagal memeriksa profil Supabase")
    profiles = response_json(profile_response)
    if not isinstance(profiles, list) or len(profiles) != 1 or not isinstance(profiles[0], dict):
        raise HTTPException(403, "Profil aktif tidak ditemukan")
    profile = profiles[0]
    if profile.get("id") != user_id or profile.get("is_active") is not True:
        raise HTTPException(403, "Profil aktif tidak ditemukan")
    role = profile.get("role")
    if not isinstance(role, str) or not role.strip():
        raise HTTPException(403, "Role profil tidak tersedia")
    return {"user_id": user_id, "role": role}
