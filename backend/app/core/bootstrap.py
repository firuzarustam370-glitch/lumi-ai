import sys
from pathlib import Path

import asyncpg

from app.core.config import settings

ROOT = Path(__file__).resolve().parents[3]


def statements(sql: str) -> list[str]:
    chunks: list[str] = []
    current: list[str] = []
    for line in sql.splitlines():
        if line.strip().startswith("--"):
            continue
        current.append(line)
        if line.rstrip().endswith(";"):
            piece = "\n".join(current).strip()
            if piece:
                chunks.append(piece)
            current = []
    return chunks


def connection_target() -> tuple[str, str | None]:
    raw = settings.database_url.replace("postgresql+asyncpg://", "postgresql://", 1)
    secure = "ssl=" in raw or "sslmode=" in raw
    return raw.split("?", 1)[0], "require" if secure else None


async def prepare_database() -> None:
    dsn, ssl = connection_target()
    connection = await asyncpg.connect(dsn, ssl=ssl)
    try:
        exists = await connection.fetchval("SELECT to_regclass('public.users')")
        if exists is None:
            for name in ("schema.sql", "seed.sql"):
                script = (ROOT / "database" / name).read_text(encoding="utf-8")
                for statement in statements(script):
                    await connection.execute(statement)
        lessons = await connection.fetchval("SELECT count(*) FROM lessons")
        if lessons:
            return
    finally:
        await connection.close()
    sys.path.insert(0, str(ROOT / "scripts"))
    from seed_courses import seed

    await seed(dsn, reset=False, ssl=ssl)
