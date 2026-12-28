from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_session
from app.core.security import AuthError
from app.core.bootstrap import prepare_database
from app.services.accounts import account_from_token, choose_character, choose_faculty, development_init_data, login, open_guest
from app.services.study import (
    StudyError,
    check_lesson,
    check_practice,
    course,
    enroll,
    unenroll,
    grammar,
    lesson,
    practice,
    vocabulary,
)

@asynccontextmanager
async def lifespan(_app: FastAPI):
    await prepare_database()
    yield


app = FastAPI(title="LUMI Academy", version="1.0.0", lifespan=lifespan)
origins = ["http://127.0.0.1:5173", "http://localhost:5173"]
if settings.frontend_origin:
    origins.append(settings.frontend_origin.rstrip("/"))
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class LoginBody(BaseModel):
    init_data: str = Field(min_length=1, max_length=8192)


class FacultyBody(BaseModel):
    code: str


class CharacterBody(BaseModel):
    code: str


class AnswerBody(BaseModel):
    answers: dict[str, str]


def bearer_token(authorization: str | None = Header(default=None)) -> str:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Нужно войти в академию")
    return authorization.split(" ", 1)[1].strip()


@app.exception_handler(AuthError)
async def auth_error(_, exc: AuthError):
    return JSONResponse(status_code=401, content={"ok": False, "error": {"message": exc.message}})


@app.exception_handler(StudyError)
async def study_error(_, exc: StudyError):
    return JSONResponse(status_code=exc.status, content={"ok": False, "error": {"message": exc.message}})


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


@app.post("/api/v1/auth/guest")
async def guest_login(db: AsyncSession = Depends(get_session)) -> dict:
    return {"ok": True, "data": await open_guest(db)}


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


@app.put("/api/v1/profile/character")
async def set_character(
    body: CharacterBody,
    token: str = Depends(bearer_token),
    db: AsyncSession = Depends(get_session),
) -> dict:
    account = await account_from_token(db, token)
    return {"ok": True, "data": await choose_character(db, account["user"]["id"], body.code)}


@app.get("/api/v1/spaces")
async def spaces(db: AsyncSession = Depends(get_session)) -> dict:
    rows = await db.execute(text("SELECT code, title, subtitle, description FROM academy_spaces ORDER BY sort_order"))
    return {"ok": True, "data": [dict(row) for row in rows.mappings()]}


@app.get("/api/v1/faculties")
async def faculties(db: AsyncSession = Depends(get_session)) -> dict:
    rows = await db.execute(text("SELECT code, name, symbol, focus, story, color FROM faculties ORDER BY sort_order"))
    return {"ok": True, "data": [dict(row) for row in rows.mappings()]}


@app.post("/api/v1/languages/{code}/enroll")
async def enroll_language(code: str, token: str = Depends(bearer_token), db: AsyncSession = Depends(get_session)) -> dict:
    account = await account_from_token(db, token)
    return {"ok": True, "data": await enroll(db, account["user"]["id"], code)}


@app.delete("/api/v1/languages/{code}")
async def unenroll_language(code: str, token: str = Depends(bearer_token), db: AsyncSession = Depends(get_session)) -> dict:
    account = await account_from_token(db, token)
    return {"ok": True, "data": await unenroll(db, account["user"]["id"], code)}


@app.get("/api/v1/languages/{code}/course")
async def language_course(code: str, token: str = Depends(bearer_token), db: AsyncSession = Depends(get_session)) -> dict:
    account = await account_from_token(db, token)
    return {"ok": True, "data": await course(db, account["user"]["id"], code)}


@app.get("/api/v1/languages/{code}/grammar")
async def language_grammar(code: str, token: str = Depends(bearer_token), db: AsyncSession = Depends(get_session)) -> dict:
    await account_from_token(db, token)
    return {"ok": True, "data": await grammar(db, code)}


@app.get("/api/v1/languages/{code}/vocabulary")
async def language_vocabulary(code: str, token: str = Depends(bearer_token), db: AsyncSession = Depends(get_session)) -> dict:
    account = await account_from_token(db, token)
    return {"ok": True, "data": await vocabulary(db, account["user"]["id"], code)}


@app.get("/api/v1/languages/{code}/practice")
async def language_practice(code: str, token: str = Depends(bearer_token), db: AsyncSession = Depends(get_session)) -> dict:
    account = await account_from_token(db, token)
    return {"ok": True, "data": await practice(db, account["user"]["id"], code)}


@app.post("/api/v1/practice/check")
async def practice_check(body: AnswerBody, token: str = Depends(bearer_token), db: AsyncSession = Depends(get_session)) -> dict:
    account = await account_from_token(db, token)
    return {"ok": True, "data": await check_practice(db, account["user"]["id"], body.answers)}


@app.get("/api/v1/lessons/{lesson_id}")
async def lesson_detail(lesson_id: str, token: str = Depends(bearer_token), db: AsyncSession = Depends(get_session)) -> dict:
    account = await account_from_token(db, token)
    return {"ok": True, "data": await lesson(db, account["user"]["id"], lesson_id)}


@app.post("/api/v1/lessons/{lesson_id}/check")
async def lesson_check(
    lesson_id: str,
    body: AnswerBody,
    token: str = Depends(bearer_token),
    db: AsyncSession = Depends(get_session),
) -> dict:
    account = await account_from_token(db, token)
    return {"ok": True, "data": await check_lesson(db, account["user"]["id"], lesson_id, body.answers)}


@app.get("/api/v1/languages")
async def languages(db: AsyncSession = Depends(get_session)) -> dict:
    rows = await db.execute(
        text("SELECT code, name_ru, name_native, script_direction FROM languages ORDER BY sort_order")
    )
    return {"ok": True, "data": [dict(row) for row in rows.mappings()]}


SITE = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if SITE.exists():
    app.mount("/", StaticFiles(directory=SITE, html=True), name="site")
