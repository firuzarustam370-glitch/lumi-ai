import { CheckResult, Lesson } from "../api";

const COLORS = ["orange", "purple", "blue"] as const;

function QuestionArt({ kind }: { kind: number }) {
  if (kind === 1) {
    return (
      <svg viewBox="0 0 120 120" aria-hidden="true">
        <circle cx="60" cy="62" r="28" fill="#fff" opacity="0.9" />
        <path d="M46 58h28M52 70h16" stroke="#6d4ad4" strokeWidth="4" />
        <path d="M78 84l10 14" stroke="#fff" strokeWidth="6" />
      </svg>
    );
  }
  if (kind === 2) {
    return (
      <svg viewBox="0 0 120 120" aria-hidden="true">
        <rect x="34" y="36" width="52" height="40" rx="6" fill="#fff" />
        <path d="M42 48h36M42 58h24" stroke="#2f6fed" strokeWidth="4" />
        <path d="M48 76h24l-4 12h-16z" fill="#d7e6ff" />
      </svg>
    );
  }
  return (
    <svg viewBox="0 0 120 120" aria-hidden="true">
      <circle cx="60" cy="58" r="26" fill="#fff" />
      <path d="M60 40l4 12h12l-10 7 4 12-10-7-10 7 4-12-10-7h12z" fill="#e25b3a" />
    </svg>
  );
}

export function QuizGrid({
  title,
  description,
  exercises,
  answers,
  results,
  locked,
  onPick,
}: {
  title: string;
  description: string;
  exercises: Lesson["exercises"];
  answers: Record<string, string>;
  results?: CheckResult["results"];
  locked?: boolean;
  onPick: (id: string, choice: string) => void;
}) {
  return (
    <section className="feature-quiz">
      <h2>{title}</h2>
      <p className="muted">{description}</p>
      <div className="feature-grid">
        {exercises.map((exercise, index) => {
          const verdict = results?.find((item) => item.id === exercise.id);
          const color = COLORS[index % COLORS.length];
          return (
            <article className={`feature-card feature-${color}`} key={exercise.id}>
              <div className="feature-art">
                <QuestionArt kind={index % 3} />
              </div>
              <div className="feature-copy">
                <span className="feature-index">{String(index + 1).padStart(3, "0")}</span>
                <span className="feature-tag">ВОПРОС</span>
                <h3>{exercise.prompt}</h3>
                {exercise.choices.map((choice) => (
                  <button
                    key={choice}
                    type="button"
                    className={`feature-choice ${answers[exercise.id] === choice ? "picked" : ""} ${verdict && choice === verdict.expected ? "good" : ""} ${verdict && !verdict.ok && answers[exercise.id] === choice ? "bad" : ""}`}
                    disabled={locked}
                    onClick={() => onPick(exercise.id, choice)}
                  >
                    {choice}
                  </button>
                ))}
                {verdict && <p className="feature-note">{verdict.explanation}</p>}
              </div>
            </article>
          );
        })}
      </div>
    </section>
  );
}
