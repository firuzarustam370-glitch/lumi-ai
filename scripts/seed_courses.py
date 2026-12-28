import asyncio
import json
import sys
from pathlib import Path

import asyncpg

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "database"))
from course_content import lessons_for  # noqa: E402

CODES = ["en", "de", "fr", "es", "ru", "zh", "ja", "ar", "tg"]


async def seed(dsn: str, reset: bool = True, ssl: str | None = None) -> None:
    connection = await asyncpg.connect(dsn, ssl=ssl)
    try:
        if not reset and await connection.fetchval("SELECT count(*) FROM lessons"):
            return
        async with connection.transaction():
            if reset:
                await connection.execute("DELETE FROM user_progress")
                await connection.execute("DELETE FROM user_vocabulary")
                await connection.execute("DELETE FROM exercises")
                await connection.execute("DELETE FROM lessons")
                await connection.execute("DELETE FROM modules")
                await connection.execute("DELETE FROM vocabulary_entries")
                await connection.execute("DELETE FROM grammar_topics")
                await connection.execute("DELETE FROM language_courses")
            for code in CODES:
                language_id = await connection.fetchval("SELECT id FROM languages WHERE code = $1", code)
                name = await connection.fetchval("SELECT name_ru FROM languages WHERE code = $1", code)
                await connection.execute(
                    "INSERT INTO language_courses (language_id, title, is_published) VALUES ($1, $2, TRUE)",
                    language_id,
                    f"{name}: программа A1–C2",
                )
                modules: dict[tuple, object] = {}
                for lesson in lessons_for(code):
                    level_id = await connection.fetchval(
                        "SELECT id FROM levels WHERE language_id = $1 AND cefr = $2",
                        language_id,
                        lesson["cefr"],
                    )
                    key = (level_id, lesson["module"])
                    if key not in modules:
                        modules[key] = await connection.fetchval(
                            """
                            INSERT INTO modules (level_id, title, sort_order)
                            VALUES ($1, $2, $3) RETURNING id
                            """,
                            level_id,
                            lesson["module"],
                            len(modules) + 1,
                        )
                    lesson_id = await connection.fetchval(
                        """
                        INSERT INTO lessons
                            (module_id, title, difficulty, sort_order, introduction, theory, grammar_note)
                        VALUES ($1, $2, $3, $4, $5, $6, $7)
                        RETURNING id
                        """,
                        modules[key],
                        lesson["title"],
                        lesson["difficulty"],
                        lesson["sort_order"],
                        lesson["introduction"],
                        lesson["theory"],
                        lesson["grammar"],
                    )
                    await connection.execute(
                        """
                        INSERT INTO grammar_topics (language_id, title, body, cefr)
                        VALUES ($1, $2, $3, $4)
                        """,
                        language_id,
                        lesson["title"],
                        lesson["grammar"] + "\n\n" + lesson["theory"],
                        lesson["cefr"],
                    )
                    for index, word in enumerate(lesson["words"], start=1):
                        await connection.execute(
                            """
                            INSERT INTO vocabulary_entries (language_id, word, translation, example)
                            VALUES ($1, $2, $3, $4)
                            """,
                            language_id,
                            word["word"],
                            word["translation"],
                            word["example"],
                        )
                    for index, exercise in enumerate(lesson["exercises"], start=1):
                        await connection.execute(
                            """
                            INSERT INTO exercises (lesson_id, prompt, sort_order, choices, answer, explanation)
                            VALUES ($1, $2, $3, $4::jsonb, $5, $6)
                            """,
                            lesson_id,
                            exercise["prompt"],
                            index,
                            json.dumps(exercise["choices"], ensure_ascii=False),
                            exercise["answer"],
                            exercise["explanation"],
                        )
            await connection.execute(
                """
                UPDATE academy_spaces SET description = CASE code
                    WHEN 'classrooms' THEN 'Здесь открываются уроки добавленных языков.'
                    WHEN 'library' THEN 'Короткие объяснения грамматики по каждому языку.'
                    WHEN 'tower' THEN 'Тренировка по фразам курса: вопросы и проверка ответа.'
                    WHEN 'theatre' THEN 'Короткие диалоговые фразы из уроков. Ответ выбирается и проверяется.'
                    WHEN 'arena' THEN 'Серия вопросов по словам курса. Балл виден сразу.'
                    WHEN 'international' THEN 'Можно вести несколько языков. Совместные комнаты появятся позже.'
                    WHEN 'champions' THEN 'Здесь видны опыт, монеты и пройденные уроки.'
                    WHEN 'residence' THEN 'Имя, образ и языки ученика.'
                    WHEN 'castle' THEN 'Четыре факультета. Выбор не закрывает уроки.'
                    ELSE description
                END
                """
            )
        count = await connection.fetchval("SELECT count(*) FROM lessons")
        print(f"lessons {count}")
    finally:
        await connection.close()


async def main() -> None:
    await seed("postgresql://lumi:lumi_local_dev@127.0.0.1:5433/lumi_academy")


if __name__ == "__main__":
    asyncio.run(main())
