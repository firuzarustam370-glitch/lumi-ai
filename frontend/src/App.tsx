import { useEffect, useRef, useState } from "react";
import BadgeWithAvatar from "./components/badge11";
import { GradientCard } from "./components/gradient-card";
import { QuizGrid } from "./components/quiz-grid";
import { Dock } from "./components/dock";
import { SignIn1 } from "./components/sign-in";
import { STUDENT_LOOKS, StudentFigure, StudentPass } from "./components/student-pass";
import {
  Account,
  AcademySpace,
  CheckResult,
  Course,
  GrammarTopic,
  LanguageItem,
  Lesson,
  WordEntry,
  api,
  setToken,
  token,
} from "./api";

type View =
  | "academy"
  | "space"
  | "languages"
  | "profile"
  | "course"
  | "lesson"
  | "grammar"
  | "vocabulary"
  | "practice"
  | "champions";

declare global {
  interface Window {
    Telegram?: { WebApp?: { initData?: string; ready?: () => void; expand?: () => void } };
  }
}

const SPACE_MARK: Record<string, string> = {
  hall: "✦",
  castle: "🏰",
  library: "📖",
  classrooms: "🖋",
  tower: "🗼",
  theatre: "🎭",
  arena: "⚔",
  international: "🌍",
  champions: "🏆",
  residence: "🕯",
};

const DIFFICULTY: Record<string, string> = { easy: "легко", medium: "средне", advanced: "сложно" };

const LANGUAGE_LOOK: Record<string, { dot: string; blurb: string }> = {
  en: { dot: "#9ec2ff", blurb: "Разговор, грамматика и первые фразы. Программа от A1 до C2." },
  zh: { dot: "#ffb199", blurb: "Иероглифы, приветствия и вежливые просьбы. Программа от A1 до C2." },
  ru: { dot: "#d7e4ff", blurb: "Живая речь и точные формулы. Программа от A1 до C2." },
  de: { dot: "#ffe1a8", blurb: "Вежливые формы и порядок слов. Программа от A1 до C2." },
  fr: { dot: "#d7d0ff", blurb: "Знакомство, просьбы и связная речь. Программа от A1 до C2." },
  es: { dot: "#ffc89a", blurb: "Короткие диалоги и прошедшее время. Программа от A1 до C2." },
  ja: { dot: "#ffc0d6", blurb: "Вежливые фразы и вопросы. Программа от A1 до C2." },
  ar: { dot: "#b7ebc8", blurb: "Приветствие, просьба и связное предложение. Программа от A1 до C2." },
  tg: { dot: "#b7e7f5", blurb: "Салом, имя и бытовые фразы. Программа от A1 до C2." },
};

export function App() {
  const [account, setAccount] = useState<Account | null>(null);
  const [booting, setBooting] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [environment, setEnvironment] = useState("");
  const [view, setView] = useState<View>("academy");
  const [spaces, setSpaces] = useState<AcademySpace[]>([]);
  const [languages, setLanguages] = useState<LanguageItem[]>([]);
  const [activeSpace, setActiveSpace] = useState<AcademySpace | null>(null);
  const [languageCode, setLanguageCode] = useState("");
  const [course, setCourse] = useState<Course | null>(null);
  const [lesson, setLesson] = useState<Lesson | null>(null);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [check, setCheck] = useState<CheckResult | null>(null);
  const [topics, setTopics] = useState<GrammarTopic[]>([]);
  const [words, setWords] = useState<WordEntry[]>([]);
  const [practiceTitle, setPracticeTitle] = useState("Тренировка");
  const [practiceItems, setPracticeItems] = useState<Lesson["exercises"]>([]);
  const [registering, setRegistering] = useState(false);
  const [languagesOpen, setLanguagesOpen] = useState(false);
  const languageMenu = useRef<HTMLDivElement>(null);

  useEffect(() => {
    window.Telegram?.WebApp?.ready?.();
    window.Telegram?.WebApp?.expand?.();
    api.health().then((data) => setEnvironment(data.environment)).catch(() => setEnvironment(""));
    const restore = async () => {
      if (!token()) return;
      try {
        setAccount(await api.me());
      } catch {
        setToken("");
      }
    };
    restore().finally(() => setBooting(false));
  }, []);

  useEffect(() => {
    if (!languagesOpen) return;
    const close = (event: MouseEvent) => {
      if (!languageMenu.current?.contains(event.target as Node)) setLanguagesOpen(false);
    };
    document.addEventListener("mousedown", close);
    return () => document.removeEventListener("mousedown", close);
  }, [languagesOpen]);

  useEffect(() => {
    if (!account) return;
    Promise.all([api.spaces(), api.languages()])
      .then(([nextSpaces, nextLanguages]) => {
        setSpaces(nextSpaces);
        setLanguages(nextLanguages);
      })
      .catch((err: Error) => setError(err.message));
  }, [account]);

  const activeLanguage = languages.find((item) => item.code === languageCode);
  const studied = account?.languages.find((item) => item.code === languageCode);

  async function enter() {
    setBusy(true);
    setError("");
    try {
      const initData = window.Telegram?.WebApp?.initData || "";
      const result = initData ? await api.telegramLogin(initData) : await api.guestLogin();
      setToken(result.token || "");
      setAccount(result);
      setView("academy");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Не удалось войти");
    } finally {
      setBusy(false);
    }
  }

  async function pickCharacter(code: string) {
    setBusy(true);
    setError("");
    try {
      setAccount(await api.chooseCharacter(code));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Образ не сохранён");
    } finally {
      setBusy(false);
    }
  }

  async function openCourse(code: string) {
    setBusy(true);
    setError("");
    setLanguageCode(code);
    try {
      setCourse(await api.course(code));
      setView("course");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Курс не открылся");
    } finally {
      setBusy(false);
    }
  }

  async function removeLanguage(code: string) {
    setBusy(true);
    setError("");
    try {
      setAccount(await api.unenroll(code));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Язык не убран");
    } finally {
      setBusy(false);
    }
  }

  async function addLanguage(code: string) {
    setBusy(true);
    setError("");
    try {
      setAccount(await api.enroll(code));
      setCourse(await api.course(code));
      setLanguageCode(code);
      setView("course");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Язык не добавлен");
    } finally {
      setBusy(false);
    }
  }

  async function openLesson(id: string) {
    setBusy(true);
    setError("");
    setAnswers({});
    setCheck(null);
    try {
      setLesson(await api.lesson(id));
      setView("lesson");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Урок не открылся");
    } finally {
      setBusy(false);
    }
  }

  async function submitLesson() {
    if (!lesson) return;
    if (lesson.exercises.some((item) => !answers[item.id])) {
      setError("Ответьте на все три вопроса");
      return;
    }
    setBusy(true);
    setError("");
    try {
      const result = await api.checkLesson(lesson.id, answers);
      setCheck(result);
      setAccount(result.account);
      if (languageCode) setCourse(await api.course(languageCode));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Ответ не проверен");
    } finally {
      setBusy(false);
    }
  }

  async function openGrammar(code: string) {
    setBusy(true);
    setError("");
    setLanguageCode(code);
    try {
      setTopics(await api.grammar(code));
      setView("grammar");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Грамматика не открылась");
    } finally {
      setBusy(false);
    }
  }

  async function openWords(code: string) {
    setBusy(true);
    setError("");
    setLanguageCode(code);
    try {
      setWords(await api.vocabulary(code));
      setView("vocabulary");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Словарь не открылся");
    } finally {
      setBusy(false);
    }
  }

  async function openPractice(code: string, title: string) {
    setBusy(true);
    setError("");
    setCheck(null);
    setAnswers({});
    setPracticeTitle(title);
    setLanguageCode(code);
    try {
      const data = await api.practice(code);
      setPracticeItems(data.exercises);
      setView("practice");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Тренировка не открылась");
      setView("languages");
    } finally {
      setBusy(false);
    }
  }

  async function submitPractice() {
    if (practiceItems.some((item) => !answers[item.id])) {
      setError("Ответьте на все вопросы");
      return;
    }
    setBusy(true);
    setError("");
    try {
      const result = await api.checkPractice(answers);
      setCheck(result);
      setAccount(result.account);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Ответ не проверен");
    } finally {
      setBusy(false);
    }
  }

  function openSpace(space: AcademySpace) {
    setActiveSpace(space);
    setError("");
    const code = account?.languages[0]?.code || "";
    if (space.code === "castle") return setView("languages");
    if (space.code === "residence") return setView("profile");
    if (space.code === "champions") return setView("champions");
    if (space.code === "classrooms" || space.code === "international") return setView("languages");
    if (space.code === "library") return code ? openGrammar(code) : setView("languages");
    if (space.code === "tower") return code ? openPractice(code, "Башня преподавателя") : setView("languages");
    if (space.code === "theatre") return code ? openPractice(code, "Театр диалогов") : setView("languages");
    if (space.code === "arena") return code ? openPractice(code, "Арена") : setView("languages");
    setView("space");
  }

  if (booting) {
    return (
      <main className="app">
        <section className="shell">
          <p className="eyebrow">LUMI</p>
          <h1>Академия открывается</h1>
        </section>
      </main>
    );
  }

  if (!account && registering) {
    return (
      <SignIn1
        busy={busy}
        error={error}
        onSubmit={enter}
        onBack={() => {
          setRegistering(false);
          setError("");
        }}
      />
    );
  }

  if (!account) {
    return (
      <main className="app">
        <section className="shell">
          <p className="eyebrow">International Magical Language Academy</p>
          <h1>LUMI</h1>
          <p className="lead">Волшебная академия языков. Войдите, выберите факультет и начните урок.</p>
          <div className="actions">
            <button className="btn primary" onClick={() => setRegistering(true)} disabled={busy}>
              Регистрация
            </button>
            <button className="btn ghost" onClick={enter} disabled={busy}>
              {busy ? "Открываем ворота…" : "Войти в академию"}
            </button>
            {environment === "development" && (
              <p className="note">Вне Telegram используется локальный вход разработчика. В Mini App вход идёт через Telegram.</p>
            )}
          </div>
          {error && <p className="error">{error}</p>}
        </section>
      </main>
    );
  }

  return (
    <main className="app">
      <section className="shell">
        <header className="topbar">
          <div>
            <p className="eyebrow">LUMI</p>
            <div className="brand">{account.user.display_name}</div>
          </div>
          <div className="level">Уровень {account.user.hero_level}</div>
        </header>

        <Dock
          items={[
            { icon: "languages", label: "Языки", active: view === "languages" || view === "course" || view === "lesson", onClick: () => setView("languages") },
            { icon: "cabinet", label: "Кабинет", active: view === "profile", onClick: () => setView("profile") },
          ]}
        />

        {error && <p className="error">{error}</p>}

        {view === "academy" && (
          <div className="page">
            <h2>{spaces.find((space) => space.code === "hall")?.title || "Главный зал"}</h2>
            <p className="muted">{spaces.find((space) => space.code === "hall")?.description}</p>
            <div className="grid">
              {spaces.filter((space) => space.code !== "castle").map((space) => (
                <button key={space.code} className="space" onClick={() => openSpace(space)}>
                  <span>{SPACE_MARK[space.code] || "✦"} {space.subtitle}</span>
                  <strong>{space.title}</strong>
                  <p className="muted">{space.description}</p>
                </button>
              ))}
            </div>
          </div>
        )}

        {view === "space" && activeSpace && (
          <article className="card stack">
            <p className="eyebrow">{activeSpace.subtitle}</p>
            <h2>{activeSpace.title}</h2>
            <p className="lead">{activeSpace.description}</p>
            <button className="btn primary" onClick={() => setView("languages")}>Перейти к языкам</button>
            <button className="btn ghost" onClick={() => setView("academy")}>Назад</button>
          </article>
        )}

        {view === "languages" && (
          <div className="page">
            <h2>Языки</h2>
            <p className="muted">Добавьте язык и откройте уроки. Прогресс каждого языка хранится отдельно.</p>
            <BadgeWithAvatar
              users={account.languages.map((item) => ({ id: item.code, name: item.name_ru }))}
              onRemove={removeLanguage}
            />
            <div className="lang-drop" ref={languageMenu}>
              {(() => {
                const current = languages.find((item) => item.code === (languageCode || account.languages[0]?.code));
                const look = LANGUAGE_LOOK[current?.code || ""] || { dot: "#e4c27a", blurb: "" };
                return (
                  <button
                    type="button"
                    className="lang-trigger"
                    aria-expanded={languagesOpen}
                    onClick={() => setLanguagesOpen((open) => !open)}
                  >
                    <i style={{ background: look.dot }} />
                    <span>{current?.name_ru || "Выберите язык"}</span>
                    <span className={`lang-chevron ${languagesOpen ? "open" : ""}`} aria-hidden="true">⌄</span>
                  </button>
                );
              })()}
              {languagesOpen && (
                <div className="lang-menu" role="listbox">
                  {languages.map((language) => {
                    const mine = account.languages.find((item) => item.code === language.code);
                    const look = LANGUAGE_LOOK[language.code] || { dot: "#e4c27a", blurb: "Программа от A1 до C2." };
                    return (
                      <GradientCard
                        key={language.code}
                        code={language.code}
                        badge={mine ? `${mine.cefr} · ${mine.progress_percent}%` : "Можно добавить"}
                        dot={look.dot}
                        title={language.name_ru}
                        nativeName={language.name_native}
                        description={look.blurb}
                        cta={mine ? "Учиться" : "Добавить язык"}
                        direction={language.script_direction}
                        disabled={busy}
                        onSelect={() => {
                          setLanguagesOpen(false);
                          if (mine) openCourse(language.code);
                          else addLanguage(language.code);
                        }}
                      />
                    );
                  })}
                </div>
              )}
            </div>
          </div>
        )}

        {view === "course" && course && activeLanguage && (
          <div className="stack">
            <p className="eyebrow">{activeLanguage.name_native}</p>
            <h2>{activeLanguage.name_ru}</h2>
            <p className="muted">
              {studied ? `Сейчас ${studied.cefr}. Пройдено ${studied.progress_percent}%.` : "Добавьте язык, чтобы ответы сохранялись."}
            </p>
            <div className="actions">
              {!course.enrolled && (
                <button className="btn primary" disabled={busy} onClick={() => addLanguage(course.code)}>Добавить язык</button>
              )}
              <button className="btn ghost" onClick={() => openGrammar(course.code)}>Грамматика</button>
              <button className="btn ghost" onClick={() => openWords(course.code)}>Словарь</button>
              {course.enrolled && (
                <button className="btn ghost" onClick={() => openPractice(course.code, "Тренировка")}>Тренировка</button>
              )}
            </div>
            {course.levels.map((level) => (
              <section key={level.cefr} className="stack">
                <h2>{level.cefr} · {level.title}</h2>
                {level.modules.map((module) => (
                  <div key={module.title} className="stack">
                    <p className="muted">{module.title}</p>
                    {module.lessons.map((item) => (
                      <button key={item.id} className="space" disabled={busy || !course.enrolled} onClick={() => openLesson(item.id)}>
                        <span>{item.status === "completed" ? "Пройден" : "Открыт"} · {DIFFICULTY[item.difficulty] || item.difficulty}</span>
                        <strong>{item.title}</strong>
                      </button>
                    ))}
                  </div>
                ))}
              </section>
            ))}
            <button className="btn ghost" onClick={() => setView("languages")}>Ко всем языкам</button>
          </div>
        )}

        {view === "lesson" && lesson && (
          <div className="stack" dir={lesson.language.script_direction}>
            <p className="eyebrow">{lesson.language.name_ru} · {lesson.cefr}</p>
            <h2>{lesson.title}</h2>
            <article className="lesson-block"><strong>Введение</strong><p>{lesson.introduction}</p></article>
            <article className="lesson-block"><strong>Теория</strong><p>{lesson.theory}</p></article>
            <article className="lesson-block"><strong>Правило</strong><p>{lesson.grammar}</p></article>
            <div className="grid">
              {lesson.words.map((word) => (
                <article className="card" key={word.word}>
                  <strong className="word">{word.word}</strong>
                  <p>{word.translation}</p>
                  <p className="muted">{word.example}</p>
                </article>
              ))}
            </div>
            <QuizGrid
              title="Опрос"
              description="Выберите ответ на каждой карточке"
              exercises={lesson.exercises}
              answers={answers}
              results={check?.results}
              locked={Boolean(check?.passed)}
              onPick={(id, choice) => setAnswers({ ...answers, [id]: choice })}
            />
            {check && (
              <p className={check.passed ? "note" : "error"}>
                {check.passed
                  ? `Урок засчитан: ${check.correct} из ${check.total}. Опыт и слова сохранены.`
                  : `Верно ${check.correct} из ${check.total}. Исправьте ответы и проверьте снова.`}
              </p>
            )}
            <button className="btn primary" disabled={busy || check?.passed} onClick={submitLesson}>Проверить урок</button>
            <button className="btn ghost" onClick={() => setView("course")}>К программе</button>
          </div>
        )}

        {view === "grammar" && (
          <div className="stack">
            <h2>Грамматика · {activeLanguage?.name_ru}</h2>
            {topics.map((topic) => (
              <article className="card" key={`${topic.cefr}-${topic.title}`}>
                <span>{topic.cefr}</span>
                <strong>{topic.title}</strong>
                <p className="muted">{topic.body}</p>
              </article>
            ))}
            <button className="btn ghost" onClick={() => (languageCode ? openCourse(languageCode) : setView("languages"))}>К урокам</button>
          </div>
        )}

        {view === "vocabulary" && (
          <div className="stack" dir={activeLanguage?.script_direction}>
            <h2>Словарь · {activeLanguage?.name_ru}</h2>
            <div className="grid">
              {words.map((word) => (
                <article className="card" key={word.id}>
                  <strong className="word">{word.word}</strong>
                  <p>{word.translation}</p>
                  <p className="muted">{word.example}</p>
                  <p className="note">{word.strength > 0 ? `Повторено: ${word.strength}` : "Появится в личном словаре после урока"}</p>
                </article>
              ))}
            </div>
            <button className="btn ghost" onClick={() => (languageCode ? openCourse(languageCode) : setView("languages"))}>К урокам</button>
          </div>
        )}

        {view === "practice" && (
          <div className="stack">
            <QuizGrid
              title={practiceTitle}
              description={`Вопросы курса ${activeLanguage?.name_ru || ""}`}
              exercises={practiceItems}
              answers={answers}
              results={check?.results}
              onPick={(id, choice) => setAnswers({ ...answers, [id]: choice })}
            />
            {check && <p className="note">Верно {check.correct} из {check.total}.{check.passed ? " Начислено 10 опыта и 2 монеты." : ""}</p>}
            <button className="btn primary" disabled={busy} onClick={submitPractice}>Проверить</button>
            <button className="btn ghost" disabled={busy} onClick={() => openPractice(languageCode, practiceTitle)}>Другие вопросы</button>
          </div>
        )}

        {view === "champions" && (
          <article className="card stack">
            <h2>Зал достижений</h2>
            <p>Опыт: {account.user.hero_xp}</p>
            <p>Монеты: {account.user.coins}</p>
            <p>Игровой уровень: {account.user.hero_level}</p>
            <p>Пройденные уроки: {account.user.lessons_completed}</p>
            <p>Слова в личном словаре: {account.user.words_learned}</p>
            <p className="note">Игровой уровень не меняет академический уровень языка.</p>
            <button className="btn ghost" onClick={() => setView("academy")}>Назад</button>
          </article>
        )}

        {view === "profile" && (
          <div className="page">
            <h2>Кабинет</h2>
            <StudentPass account={account} />
            <p className="muted">Выберите человечка. Образ можно сменить в любой момент.</p>
            <div className="figure-row">
              {STUDENT_LOOKS.map((look) => (
                <button
                  key={look.code}
                  className={`figure-pick ${account.user.character === look.code ? "picked" : ""}`}
                  disabled={busy}
                  onClick={() => pickCharacter(look.code)}
                >
                  <StudentFigure code={look.code} />
                  <span>{look.name}</span>
                </button>
              ))}
            </div>
            <BadgeWithAvatar
              users={account.languages.map((item) => ({ id: item.code, name: item.name_ru }))}
              onRemove={removeLanguage}
            />
            <button className="btn primary" onClick={() => setView("languages")}>К языкам</button>
            <button className="btn ghost" onClick={() => { setToken(""); setAccount(null); }}>Выйти</button>
          </div>
        )}
      </section>
    </main>
  );
}
