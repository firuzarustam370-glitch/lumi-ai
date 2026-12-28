import json
import random
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.accounts import load_account

NEXT_CEFR = {"A1": "A2", "A2": "B1", "B1": "B2", "B2": "C1", "C1": "C2"}


class StudyError(Exception):
    def __init__(self, message: str, status: int = 400) -> None:
        self.message = message
        self.status = status


def _choices(value) -> list:
    if isinstance(value, str):
        items = json.loads(value)
    else:
        items = list(value or [])
    random.shuffle(items)
    return items


def _same(left: str, right: str) -> bool:
    return " ".join(left.split()) == " ".join(right.split())


async def _language_id(db: AsyncSession, code: str):
    row = await db.execute(text("SELECT id FROM languages WHERE code = :code"), {"code": code})
    language_id = row.scalar()
    if language_id is None:
        raise StudyError("Язык не найден", 404)
    return language_id


async def unenroll(db: AsyncSession, user_id: str, code: str) -> dict:
    language_id = await _language_id(db, code)
    await db.execute(
        text("DELETE FROM user_languages WHERE user_id = :user_id AND language_id = :language_id"),
        {"user_id": UUID(user_id), "language_id": language_id},
    )
    await db.commit()
    return await load_account(db, UUID(user_id))


async def enroll(db: AsyncSession, user_id: str, code: str) -> dict:
    language_id = await _language_id(db, code)
    await db.execute(
        text(
            """
            INSERT INTO user_languages (user_id, language_id)
            VALUES (:user_id, :language_id)
            ON CONFLICT (user_id, language_id) DO NOTHING
            """
        ),
        {"user_id": UUID(user_id), "language_id": language_id},
    )
    await db.commit()
    return await load_account(db, UUID(user_id))


async def course(db: AsyncSession, user_id: str, code: str) -> dict:
    language_id = await _language_id(db, code)
    enrolled = await db.execute(
        text("SELECT cefr, progress_percent FROM user_languages WHERE user_id = :user_id AND language_id = :language_id"),
        {"user_id": UUID(user_id), "language_id": language_id},
    )
    enrollment = enrolled.mappings().first()
    rows = await db.execute(
        text(
            """
            SELECT lv.cefr, lv.title AS level_title, lv.sort_order AS level_order,
                   m.title AS module_title, m.sort_order AS module_order,
                   s.id AS lesson_id, s.title AS lesson_title, s.difficulty, s.sort_order AS lesson_order,
                   COALESCE(up.status, 'available') AS status
            FROM levels lv
            JOIN modules m ON m.level_id = lv.id
            JOIN lessons s ON s.module_id = m.id
            LEFT JOIN user_progress up ON up.lesson_id = s.id AND up.user_id = :user_id
            WHERE lv.language_id = :language_id
            ORDER BY lv.sort_order, m.sort_order, s.sort_order
            """
        ),
        {"user_id": UUID(user_id), "language_id": language_id},
    )
    levels: dict[str, dict] = {}
    for row in rows.mappings():
        level = levels.setdefault(
            row["cefr"],
            {"cefr": row["cefr"], "title": row["level_title"], "modules": {}},
        )
        module = level["modules"].setdefault(
            row["module_title"],
            {"title": row["module_title"], "lessons": []},
        )
        module["lessons"].append(
            {
                "id": str(row["lesson_id"]),
                "title": row["lesson_title"],
                "difficulty": row["difficulty"],
                "status": row["status"],
            }
        )
    return {
        "code": code,
        "enrolled": enrollment is not None,
        "cefr": None if enrollment is None else enrollment["cefr"],
        "progress_percent": 0 if enrollment is None else enrollment["progress_percent"],
        "levels": [
            {"cefr": item["cefr"], "title": item["title"], "modules": list(item["modules"].values())}
            for item in levels.values()
        ],
    }


async def lesson(db: AsyncSession, user_id: str, lesson_id: str) -> dict:
    row = await db.execute(
        text(
            """
            SELECT s.id, s.title, s.difficulty, s.introduction, s.theory, s.grammar_note,
                   lang.code, lang.name_ru, lang.script_direction, lv.cefr
            FROM lessons s
            JOIN modules m ON m.id = s.module_id
            JOIN levels lv ON lv.id = m.level_id
            JOIN languages lang ON lang.id = lv.language_id
            WHERE s.id = :lesson_id
            """
        ),
        {"lesson_id": UUID(lesson_id)},
    )
    found = row.mappings().first()
    if found is None:
        raise StudyError("Урок не найден", 404)
    enrolled = await db.execute(
        text(
            """
            SELECT 1 FROM user_languages ul
            JOIN languages lang ON lang.id = ul.language_id
            WHERE ul.user_id = :user_id AND lang.code = :code
            """
        ),
        {"user_id": UUID(user_id), "code": found["code"]},
    )
    if enrolled.first() is None:
        raise StudyError("Сначала добавьте этот язык")
    words = await db.execute(
        text(
            """
            SELECT word, translation, example
            FROM vocabulary_entries
            WHERE language_id = (SELECT id FROM languages WHERE code = :code)
              AND word IN (
                SELECT answer FROM exercises WHERE lesson_id = :lesson_id
              )
            ORDER BY word
            """
        ),
        {"code": found["code"], "lesson_id": found["id"]},
    )
    exercises = await db.execute(
        text(
            """
            SELECT id, prompt, choices
            FROM exercises
            WHERE lesson_id = :lesson_id
            ORDER BY sort_order
            """
        ),
        {"lesson_id": found["id"]},
    )
    return {
        "id": str(found["id"]),
        "title": found["title"],
        "difficulty": found["difficulty"],
        "cefr": found["cefr"],
        "language": {"code": found["code"], "name_ru": found["name_ru"], "script_direction": found["script_direction"]},
        "introduction": found["introduction"],
        "theory": found["theory"],
        "grammar": found["grammar_note"],
        "words": [dict(item) for item in words.mappings()],
        "exercises": [
            {"id": str(item["id"]), "prompt": item["prompt"], "choices": _choices(item["choices"])}
            for item in exercises.mappings()
        ],
    }


async def _grade(db: AsyncSession, lesson_id: UUID, answers: dict[str, str]) -> tuple[list[dict], bool]:
    rows = await db.execute(
        text("SELECT id, answer, explanation FROM exercises WHERE lesson_id = :lesson_id ORDER BY sort_order"),
        {"lesson_id": lesson_id},
    )
    results = []
    for row in rows.mappings():
        expected = row["answer"]
        given = answers.get(str(row["id"]), "")
        ok = _same(given, expected)
        results.append(
            {
                "id": str(row["id"]),
                "ok": ok,
                "expected": expected,
                "explanation": row["explanation"],
            }
        )
    return results, bool(results) and all(item["ok"] for item in results)


async def check_lesson(db: AsyncSession, user_id: str, lesson_id: str, answers: dict[str, str]) -> dict:
    detail = await lesson(db, user_id, lesson_id)
    results, passed = await _grade(db, UUID(lesson_id), answers)
    if passed:
        await _complete(db, UUID(user_id), UUID(lesson_id), detail["language"]["code"])
    else:
        await db.commit()
    account = await load_account(db, UUID(user_id))
    return {"passed": passed, "correct": sum(item["ok"] for item in results), "total": len(results), "results": results, "account": account}


async def _complete(db: AsyncSession, user_id: UUID, lesson_id: UUID, language_code: str) -> None:
    existing = await db.execute(
        text("SELECT status FROM user_progress WHERE user_id = :user_id AND lesson_id = :lesson_id"),
        {"user_id": user_id, "lesson_id": lesson_id},
    )
    already = existing.scalar() == "completed"
    await db.execute(
        text(
            """
            INSERT INTO user_progress (user_id, lesson_id, status)
            VALUES (:user_id, :lesson_id, 'completed')
            ON CONFLICT (user_id, lesson_id) DO UPDATE SET status = 'completed'
            """
        ),
        {"user_id": user_id, "lesson_id": lesson_id},
    )
    await db.execute(
        text(
            """
            INSERT INTO user_vocabulary (user_id, entry_id, strength)
            SELECT :user_id, v.id, 1
            FROM vocabulary_entries v
            JOIN languages lang ON lang.id = v.language_id
            WHERE lang.code = :code
              AND v.word IN (SELECT answer FROM exercises WHERE lesson_id = :lesson_id)
            ON CONFLICT (user_id, entry_id) DO UPDATE SET strength = LEAST(user_vocabulary.strength + 1, 5)
            """
        ),
        {"user_id": user_id, "lesson_id": lesson_id, "code": language_code},
    )
    if not already:
        await db.execute(
            text(
                """
                UPDATE user_profiles
                SET hero_xp = hero_xp + 25,
                    coins = coins + 5,
                    hero_level = 1 + ((hero_xp + 25) / 100)
                WHERE user_id = :user_id
                """
            ),
            {"user_id": user_id},
        )
    totals = await db.execute(
        text(
            """
            SELECT
                count(*) FILTER (WHERE up.status = 'completed') AS done,
                count(*) AS total,
                ul.cefr
            FROM lessons s
            JOIN modules m ON m.id = s.module_id
            JOIN levels lv ON lv.id = m.level_id
            JOIN languages lang ON lang.id = lv.language_id
            JOIN user_languages ul ON ul.language_id = lang.id AND ul.user_id = :user_id
            LEFT JOIN user_progress up ON up.lesson_id = s.id AND up.user_id = :user_id
            WHERE lang.code = :code
            GROUP BY ul.cefr
            """
        ),
        {"user_id": user_id, "code": language_code},
    )
    summary = totals.mappings().one()
    progress = int(round(100 * summary["done"] / summary["total"])) if summary["total"] else 0
    current = summary["cefr"]
    level_done = await db.execute(
        text(
            """
            SELECT count(*) = count(up.lesson_id) AND count(*) > 0
            FROM lessons s
            JOIN modules m ON m.id = s.module_id
            JOIN levels lv ON lv.id = m.level_id
            JOIN languages lang ON lang.id = lv.language_id
            LEFT JOIN user_progress up ON up.lesson_id = s.id AND up.user_id = :user_id AND up.status = 'completed'
            WHERE lang.code = :code AND lv.cefr = :cefr
            """
        ),
        {"user_id": user_id, "code": language_code, "cefr": current},
    )
    next_cefr = NEXT_CEFR.get(current, current) if level_done.scalar() else current
    await db.execute(
        text(
            """
            UPDATE user_languages
            SET progress_percent = :progress_percent, cefr = :cefr
            WHERE user_id = :user_id
              AND language_id = (SELECT id FROM languages WHERE code = :code)
            """
        ),
        {"user_id": user_id, "progress_percent": progress, "cefr": next_cefr, "code": language_code},
    )
    await db.commit()


async def grammar(db: AsyncSession, code: str) -> list[dict]:
    language_id = await _language_id(db, code)
    rows = await db.execute(
        text(
            """
            SELECT title, body, cefr
            FROM grammar_topics
            WHERE language_id = :language_id
            ORDER BY CASE cefr
                WHEN 'A1' THEN 1 WHEN 'A2' THEN 2 WHEN 'B1' THEN 3
                WHEN 'B2' THEN 4 WHEN 'C1' THEN 5 ELSE 6 END, title
            """
        ),
        {"language_id": language_id},
    )
    return [dict(row) for row in rows.mappings()]


async def vocabulary(db: AsyncSession, user_id: str, code: str) -> list[dict]:
    language_id = await _language_id(db, code)
    rows = await db.execute(
        text(
            """
            SELECT v.id, v.word, v.translation, v.example,
                   COALESCE(uv.is_favorite, FALSE) AS is_favorite,
                   COALESCE(uv.strength, 0) AS strength
            FROM vocabulary_entries v
            LEFT JOIN user_vocabulary uv ON uv.entry_id = v.id AND uv.user_id = :user_id
            WHERE v.language_id = :language_id
            ORDER BY v.word
            """
        ),
        {"user_id": UUID(user_id), "language_id": language_id},
    )
    return [{**dict(row), "id": str(row["id"])} for row in rows.mappings()]


async def practice(db: AsyncSession, user_id: str, code: str) -> dict:
    language_id = await _language_id(db, code)
    enrolled = await db.execute(
        text("SELECT 1 FROM user_languages WHERE user_id = :user_id AND language_id = :language_id"),
        {"user_id": UUID(user_id), "language_id": language_id},
    )
    if enrolled.first() is None:
        raise StudyError("Сначала добавьте этот язык")
    rows = await db.execute(
        text(
            """
            SELECT e.id, e.prompt, e.choices, e.lesson_id
            FROM exercises e
            JOIN lessons s ON s.id = e.lesson_id
            JOIN modules m ON m.id = s.module_id
            JOIN levels lv ON lv.id = m.level_id
            WHERE lv.language_id = :language_id
            ORDER BY random()
            LIMIT 4
            """
        ),
        {"language_id": language_id},
    )
    items = [
        {"id": str(row["id"]), "prompt": row["prompt"], "choices": _choices(row["choices"]), "lesson_id": str(row["lesson_id"])}
        for row in rows.mappings()
    ]
    return {"code": code, "exercises": items}


async def check_practice(db: AsyncSession, user_id: str, answers: dict[str, str]) -> dict:
    if not answers:
        raise StudyError("Нет ответов для проверки")
    params = {f"id{index}": UUID(item) for index, item in enumerate(answers)}
    placeholders = ", ".join(f":id{index}" for index in range(len(params)))
    rows = await db.execute(
        text(f"SELECT id, answer, explanation FROM exercises WHERE id IN ({placeholders})"),
        params,
    )
    found = list(rows.mappings())
    if len(found) != len(answers):
        raise StudyError("Вопрос тренировки не найден", 404)
    results = []
    for row in found:
        expected = row["answer"]
        ok = _same(answers.get(str(row["id"]), ""), expected)
        results.append({"id": str(row["id"]), "ok": ok, "expected": expected, "explanation": row["explanation"]})
    passed = all(item["ok"] for item in results)
    if passed:
        await db.execute(
            text(
                """
                UPDATE user_profiles
                SET coins = coins + 2, hero_xp = hero_xp + 10, hero_level = 1 + ((hero_xp + 10) / 100)
                WHERE user_id = :user_id
                """
            ),
            {"user_id": UUID(user_id)},
        )
        await db.commit()
    account = await load_account(db, UUID(user_id))
    return {"passed": passed, "correct": sum(item["ok"] for item in results), "total": len(results), "results": results, "account": account}
