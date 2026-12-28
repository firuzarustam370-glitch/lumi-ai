import json
import secrets
from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import hash_token, sign_init_data, validate_init_data
from app.core.security import AuthError

STUDENT_LOOKS = {"astra", "leo", "nova", "iris", "sol", "ren"}


def development_init_data() -> str:
    user = {"id": 10001, "first_name": "Ученик", "last_name": "LUMI", "username": "lumi_local"}
    return sign_init_data(
        {
            "auth_date": str(int(datetime.now(timezone.utc).timestamp())),
            "user": json.dumps(user, ensure_ascii=False, separators=(",", ":")),
        },
        settings.telegram_bot_token,
    )


async def login(db: AsyncSession, init_data: str) -> dict:
    telegram_user = validate_init_data(
        init_data,
        settings.telegram_bot_token,
        settings.telegram_initdata_max_age_seconds,
    )
    telegram_id = int(telegram_user["id"])
    name = " ".join(
        part for part in [telegram_user.get("first_name"), telegram_user.get("last_name")] if part
    ).strip() or "Ученик LUMI"
    row = await db.execute(text("SELECT id, status FROM users WHERE telegram_id = :telegram_id"), {"telegram_id": telegram_id})
    existing = row.first()
    is_new = existing is None
    if existing is None:
        created = await db.execute(
            text(
                """
                INSERT INTO users (telegram_id, telegram_username, telegram_first_name, telegram_last_name, last_login_at)
                VALUES (:telegram_id, :username, :first_name, :last_name, NOW())
                RETURNING id
                """
            ),
            {
                "telegram_id": telegram_id,
                "username": telegram_user.get("username"),
                "first_name": telegram_user.get("first_name"),
                "last_name": telegram_user.get("last_name"),
            },
        )
        user_id = created.scalar_one()
        await db.execute(
            text("INSERT INTO user_profiles (user_id, display_name) VALUES (:user_id, :name)"),
            {"user_id": user_id, "name": name[:64]},
        )
    else:
        if existing.status != "active":
            raise AuthError("Аккаунт недоступен")
        user_id = existing.id
        await db.execute(
            text("UPDATE users SET last_login_at = NOW(), telegram_username = :username WHERE id = :user_id"),
            {"user_id": user_id, "username": telegram_user.get("username")},
        )
    token = secrets.token_urlsafe(32)
    await db.execute(
        text(
            """
            INSERT INTO sessions (user_id, token_hash, expires_at)
            VALUES (:user_id, :token_hash, :expires_at)
            """
        ),
        {
            "user_id": user_id,
            "token_hash": hash_token(token),
            "expires_at": datetime.now(timezone.utc) + timedelta(seconds=settings.session_ttl_seconds),
        },
    )
    await db.commit()
    account = await load_account(db, user_id)
    account["token"] = token
    account["is_new"] = is_new
    return account


async def open_guest(db: AsyncSession) -> dict:
    telegram_id = -secrets.randbelow(9_000_000_000_000) - 1_000_000_000
    name = f"Ученик {abs(telegram_id) % 10000:04d}"
    created = await db.execute(
        text(
            """
            INSERT INTO users (telegram_id, telegram_first_name, last_login_at)
            VALUES (:telegram_id, :first_name, NOW())
            RETURNING id
            """
        ),
        {"telegram_id": telegram_id, "first_name": name},
    )
    user_id = created.scalar_one()
    await db.execute(
        text("INSERT INTO user_profiles (user_id, display_name) VALUES (:user_id, :name)"),
        {"user_id": user_id, "name": name},
    )
    token = secrets.token_urlsafe(32)
    await db.execute(
        text(
            """
            INSERT INTO sessions (user_id, token_hash, expires_at)
            VALUES (:user_id, :token_hash, :expires_at)
            """
        ),
        {
            "user_id": user_id,
            "token_hash": hash_token(token),
            "expires_at": datetime.now(timezone.utc) + timedelta(seconds=settings.session_ttl_seconds),
        },
    )
    await db.commit()
    account = await load_account(db, user_id)
    account["token"] = token
    account["is_new"] = True
    return account


async def account_from_token(db: AsyncSession, token: str) -> dict:
    row = await db.execute(
        text(
            """
            SELECT user_id FROM sessions
            WHERE token_hash = :token_hash AND revoked_at IS NULL AND expires_at > NOW()
            """
        ),
        {"token_hash": hash_token(token)},
    )
    user_id = row.scalar()
    if user_id is None:
        raise AuthError("Нужно войти в академию")
    return await load_account(db, user_id)


async def load_account(db: AsyncSession, user_id: UUID) -> dict:
    row = await db.execute(
        text(
            """
            SELECT u.id, u.telegram_id, p.display_name, p.hero_level, p.hero_xp, p.coins,
                   f.code AS faculty_code, f.name AS faculty_name, f.symbol AS faculty_symbol
            FROM users u
            JOIN user_profiles p ON p.user_id = u.id
            LEFT JOIN faculties f ON f.id = p.faculty_id
            WHERE u.id = :user_id
            """
        ),
        {"user_id": user_id},
    )
    account = row.mappings().one()
    completed = await db.execute(
        text("SELECT count(*) FROM user_progress WHERE user_id = :user_id AND status = 'completed'"),
        {"user_id": user_id},
    )
    learned = await db.execute(
        text("SELECT count(*) FROM user_vocabulary WHERE user_id = :user_id"),
        {"user_id": user_id},
    )
    languages = await db.execute(
        text(
            """
            SELECT l.code, l.name_ru, ul.cefr, ul.progress_percent
            FROM user_languages ul
            JOIN languages l ON l.id = ul.language_id
            WHERE ul.user_id = :user_id
            ORDER BY l.sort_order
            """
        ),
        {"user_id": user_id},
    )
    look = await db.execute(
        text("SELECT presentation FROM user_characters WHERE user_id = :user_id"),
        {"user_id": user_id},
    )
    presentation = look.scalar()
    return {
        "user": {
            "id": str(account["id"]),
            "telegram_id": account["telegram_id"],
            "display_name": account["display_name"],
            "hero_level": account["hero_level"],
            "hero_xp": account["hero_xp"],
            "coins": account["coins"],
            "lessons_completed": completed.scalar() or 0,
            "words_learned": learned.scalar() or 0,
            "character": presentation if presentation in STUDENT_LOOKS else "astra",
            "faculty": None
            if account["faculty_code"] is None
            else {
                "code": account["faculty_code"],
                "name": account["faculty_name"],
                "symbol": account["faculty_symbol"],
            },
        },
        "languages": [dict(item) for item in languages.mappings()],
    }


async def choose_character(db: AsyncSession, user_id: str, code: str) -> dict:
    if code not in STUDENT_LOOKS:
        raise AuthError("Такого образа нет")
    await db.execute(
        text(
            """
            INSERT INTO user_characters (user_id, presentation)
            VALUES (:user_id, :code)
            ON CONFLICT (user_id) DO UPDATE
            SET presentation = :code, updated_at = NOW()
            """
        ),
        {"user_id": UUID(user_id), "code": code},
    )
    await db.commit()
    return await load_account(db, UUID(user_id))


async def choose_faculty(db: AsyncSession, user_id: str, code: str) -> dict:
    faculty = await db.execute(text("SELECT id FROM faculties WHERE code = :code"), {"code": code})
    faculty_id = faculty.scalar()
    if faculty_id is None:
        raise AuthError("Факультет не найден")
    await db.execute(
        text("UPDATE user_profiles SET faculty_id = :faculty_id WHERE user_id = :user_id"),
        {"faculty_id": faculty_id, "user_id": UUID(user_id)},
    )
    await db.commit()
    return await load_account(db, UUID(user_id))
