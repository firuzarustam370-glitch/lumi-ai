from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "backend"

FILES = {
    "app/__init__.py": '"""LUMI Academy backend."""\n',
    "app/core/__init__.py": '"""Core settings, database and Telegram checks."""\n',
    "app/services/__init__.py": '"""Account and academy services."""\n',
    "app/core/config.py": r'''from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    app_env: str = "development"
    app_name: str = "LUMI Academy"
    database_url: str = "postgresql+asyncpg://lumi:lumi_local_dev@localhost:5433/lumi"
    telegram_bot_token: str = ""
    telegram_initdata_max_age_seconds: int = 86400
    session_ttl_seconds: int = 604800


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
''',
    "app/core/database.py": r'''from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings

engine = create_async_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


async def get_session() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as session:
        yield session
''',
    "app/core/security.py": r'''import hashlib
import hmac
import json
import time
from urllib.parse import parse_qsl, urlencode


class AuthError(Exception):
    def __init__(self, message: str) -> None:
        self.message = message


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def sign_init_data(fields: dict[str, str], bot_token: str) -> str:
    lines = [f"{key}={value}" for key, value in sorted(fields.items()) if key != "hash"]
    secret = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
    digest = hmac.new(secret, "\n".join(lines).encode(), hashlib.sha256).hexdigest()
    payload = dict(fields)
    payload["hash"] = digest
    return urlencode(payload)


def validate_init_data(init_data: str, bot_token: str, max_age_seconds: int) -> dict:
    if not init_data or not bot_token:
        raise AuthError("Данные входа Telegram отсутствуют")
    pairs = parse_qsl(init_data, keep_blank_values=True)
    received = dict(pairs).get("hash", "")
    lines = [f"{key}={value}" for key, value in pairs if key != "hash"]
    lines.sort()
    secret = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
    expected = hmac.new(secret, "\n".join(lines).encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, received):
        raise AuthError("Подпись Telegram не прошла проверку")
    try:
        auth_date = int(dict(pairs).get("auth_date", "0"))
    except ValueError as exc:
        raise AuthError("Дата входа некорректна") from exc
    if auth_date <= 0 or time.time() - auth_date > max_age_seconds:
        raise AuthError("Срок входа истёк. Откройте академию заново")
    try:
        user = json.loads(dict(pairs).get("user", ""))
    except json.JSONDecodeError as exc:
        raise AuthError("Профиль Telegram не удалось прочитать") from exc
    if "id" not in user:
        raise AuthError("Идентификатор Telegram отсутствует")
    return user
''',
    "app/main.py": r'''from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_session
from app.core.security import AuthError
from app.services.accounts import account_from_token, choose_faculty, development_init_data, login

app = FastAPI(title="LUMI Academy", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class LoginBody(BaseModel):
    init_data: str = Field(min_length=1, max_length=8192)


class FacultyBody(BaseModel):
    code: str


def bearer_token(authorization: str | None = Header(default=None)) -> str:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Нужно войти в академию")
    return authorization.split(" ", 1)[1].strip()


@app.exception_handler(AuthError)
async def auth_error(_, exc: AuthError):
    return JSONResponse(status_code=401, content={"ok": False, "error": {"message": exc.message}})


@app.get("/api/v1/health")
async def health() -> dict:
    return {"ok": True, "data": {"name": "LUMI Academy", "environment": settings.app_env}}


@app.post("/api/v1/auth/telegram")
async def telegram_login(body: LoginBody, db: AsyncSession = Depends(get_session)) -> dict:
    return {"ok": True, "data": await login(db, body.init_data)}


@app.post("/api/v1/auth/dev")
async def development_login(db: AsyncSession = Depends(get_session)) -> dict:
    if settings.app_env != "development":
        raise HTTPException(status_code=404)
    return {"ok": True, "data": await login(db, development_init_data())}


@app.get("/api/v1/auth/me")
async def me(token: str = Depends(bearer_token), db: AsyncSession = Depends(get_session)) -> dict:
    return {"ok": True, "data": await account_from_token(db, token)}


@app.put("/api/v1/profile/faculty")
async def set_faculty(
    body: FacultyBody,
    token: str = Depends(bearer_token),
    db: AsyncSession = Depends(get_session),
) -> dict:
    account = await account_from_token(db, token)
    return {"ok": True, "data": await choose_faculty(db, account["user"]["id"], body.code)}


@app.get("/api/v1/spaces")
async def spaces(db: AsyncSession = Depends(get_session)) -> dict:
    rows = await db.execute(text("SELECT code, title, subtitle, description FROM academy_spaces ORDER BY sort_order"))
    return {"ok": True, "data": [dict(row) for row in rows.mappings()]}


@app.get("/api/v1/faculties")
async def faculties(db: AsyncSession = Depends(get_session)) -> dict:
    rows = await db.execute(text("SELECT code, name, symbol, focus, story, color FROM faculties ORDER BY sort_order"))
    return {"ok": True, "data": [dict(row) for row in rows.mappings()]}


@app.get("/api/v1/languages")
async def languages(db: AsyncSession = Depends(get_session)) -> dict:
    rows = await db.execute(
        text("SELECT code, name_ru, name_native, script_direction FROM languages ORDER BY sort_order")
    )
    return {"ok": True, "data": [dict(row) for row in rows.mappings()]}
''',
}

for relative, content in FILES.items():
    path = ROOT / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    print(relative)
