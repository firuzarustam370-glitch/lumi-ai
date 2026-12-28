import { Account } from "../api";

export const STUDENT_LOOKS = [
  { code: "astra", name: "Астра", hair: "#2a1b24", robe: "#e4c27a", skin: "#f3d2bc" },
  { code: "leo", name: "Лео", hair: "#3a2416", robe: "#e25b3a", skin: "#e8c4a4" },
  { code: "nova", name: "Нова", hair: "#f4efe4", robe: "#3aa0c8", skin: "#f6d7c3" },
  { code: "iris", name: "Ирис", hair: "#6a3a1c", robe: "#3d8f62", skin: "#e7b898" },
  { code: "sol", name: "Соль", hair: "#c9c4ff", robe: "#7b6cff", skin: "#f3d2be" },
  { code: "ren", name: "Рен", hair: "#15181f", robe: "#d7d3c7", skin: "#c98b62" },
];

export function lookFor(code: string) {
  return STUDENT_LOOKS.find((item) => item.code === code) || STUDENT_LOOKS[0];
}

export function StudentFigure({ code, large = false }: { code: string; large?: boolean }) {
  const look = lookFor(code);
  return (
    <svg className={large ? "figure figure-lg" : "figure"} viewBox="0 0 80 104" aria-hidden="true">
      <path d="M18 78c8-16 36-16 44 0l6 26H12z" fill={look.robe} />
      <circle cx="40" cy="40" r="16" fill={look.skin} />
      {code === "nova" && <path d="M24 38c2-16 30-16 32 0v8H24z" fill={look.hair} />}
      {code === "leo" && <path d="M25 34c0-12 30-14 31 2 0 6-4 4-6 2-4 6-16 6-20 0-2 2-5 4-5-4z" fill={look.hair} />}
      {code === "astra" && <path d="M24 36c1-18 32-18 32 2v28c-6 4-22 4-32-2z" fill={look.hair} />}
      {code === "iris" && (
        <>
          <path d="M24 36c2-16 28-16 30 0v6H24z" fill={look.hair} />
          <path d="M50 42c8 8 6 28 2 36" stroke={look.hair} strokeWidth="5" fill="none" />
        </>
      )}
      {code === "sol" && <path d="M26 36c2-14 26-16 28 0 1 8-2 8-4 4-6 6-14 6-20 0-2 4-5 4-4-4z" fill={look.hair} />}
      {code === "ren" && (
        <>
          <path d="M22 42c2-20 34-20 36 2v6H22z" fill={look.robe} />
          <path d="M28 36h24v6H28z" fill={look.hair} />
        </>
      )}
      <circle cx="34" cy="40" r="1.4" fill="#1b1408" />
      <circle cx="46" cy="40" r="1.4" fill="#1b1408" />
      <path d="M36 46c2 2 6 2 8 0" stroke="#a36858" strokeWidth="1.2" fill="none" />
    </svg>
  );
}

export function StudentPass({ account }: { account: Account }) {
  const look = lookFor(account.user.character || "astra");
  return (
    <div className="shine-frame">
      <article className="student-pass">
        <header className="pass-head">
          <div>
            <strong>Студент академии</strong>
            <p>Пропуск LUMI</p>
          </div>
          <span className="pass-secure">
            <i />
            Ученик
          </span>
        </header>
        <div className="pass-person">
          <StudentFigure code={look.code} large />
          <div>
            <strong>{account.user.display_name}</strong>
            <p>Образ {look.name}</p>
            <p>ID {account.user.id.slice(0, 8).toUpperCase()}</p>
          </div>
        </div>
        <div className="pass-grid">
          <div><span>Уровень</span><strong>{account.user.hero_level}</strong></div>
          <div><span>Опыт</span><strong>{account.user.hero_xp}</strong></div>
          <div><span>Монеты</span><strong>{account.user.coins}</strong></div>
          <div><span>Уроки</span><strong>{account.user.lessons_completed}</strong></div>
        </div>
      </article>
    </div>
  );
}
