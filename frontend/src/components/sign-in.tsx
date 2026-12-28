import { FormEvent } from "react";
import { STUDENT_LOOKS, StudentFigure } from "./student-pass";

export function SignIn1({
  busy,
  error,
  onSubmit,
  onBack,
}: {
  busy: boolean;
  error: string;
  onSubmit: () => void;
  onBack: () => void;
}) {
  function submit(event: FormEvent) {
    event.preventDefault();
    onSubmit();
  }

  return (
    <div className="signin">
      <form className="signin-card" onSubmit={submit}>
        <span className="signin-orb" aria-hidden="true" />
        <h1>LUMI</h1>
        <label>
          <span className="sr">Имя</span>
          <input name="name" placeholder="Имя" autoComplete="name" />
        </label>
        <label>
          <span className="sr">Пароль</span>
          <input name="secret" type="password" placeholder="Пароль" autoComplete="new-password" />
        </label>
        <div className="signin-rule" />
        <button className="signin-main" type="submit" disabled={busy}>
          {busy ? "Открываем ворота…" : "Зарегистрироваться"}
        </button>
        <button className="signin-social" type="button" disabled={busy} onClick={onSubmit}>
          <span className="signin-mark" aria-hidden="true">✦</span>
          Продолжить через Telegram
        </button>
        <p className="signin-switch">
          Уже есть пропуск?{" "}
          <button type="button" onClick={onBack}>
            Войти
          </button>
        </p>
        {error && <p className="error">{error}</p>}
      </form>
      <p className="signin-proof">
        К академии уже присоединяются <strong>ученики</strong> со всего мира.
      </p>
      <div className="signin-faces" aria-hidden="true">
        {STUDENT_LOOKS.slice(0, 4).map((look) => (
          <StudentFigure key={look.code} code={look.code} />
        ))}
      </div>
    </div>
  );
}
