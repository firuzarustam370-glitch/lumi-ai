export type Faculty = {
  code: string;
  name: string;
  symbol: string;
  focus: string;
  story: string;
  color: string;
};

export type AcademySpace = {
  code: string;
  title: string;
  subtitle: string;
  description: string;
};

export type LanguageItem = {
  code: string;
  name_ru: string;
  name_native: string;
  script_direction: string;
};

export type Account = {
  token?: string;
  is_new?: boolean;
  user: {
    id: string;
    display_name: string;
    hero_level: number;
    hero_xp: number;
    coins: number;
    lessons_completed: number;
    words_learned: number;
    character: string;
    faculty: { code: string; name: string; symbol: string } | null;
  };
  languages: { code: string; name_ru: string; cefr: string; progress_percent: number }[];
};

export type Course = {
  code: string;
  enrolled: boolean;
  cefr: string | null;
  progress_percent: number;
  levels: {
    cefr: string;
    title: string;
    modules: { title: string; lessons: { id: string; title: string; difficulty: string; status: string }[] }[];
  }[];
};

export type Lesson = {
  id: string;
  title: string;
  difficulty: string;
  cefr: string;
  language: { code: string; name_ru: string; script_direction: string };
  introduction: string;
  theory: string;
  grammar: string;
  words: { word: string; translation: string; example: string }[];
  exercises: { id: string; prompt: string; choices: string[] }[];
};

export type CheckResult = {
  passed: boolean;
  correct: number;
  total: number;
  results: { id: string; ok: boolean; expected: string; explanation: string }[];
  account: Account;
};

export type GrammarTopic = { title: string; body: string; cefr: string };
export type WordEntry = { id: string; word: string; translation: string; example: string; is_favorite: boolean; strength: number };

const TOKEN_KEY = "lumi.academy.session";

export function token() {
  return localStorage.getItem(TOKEN_KEY) || "";
}

export function setToken(value: string) {
  if (value) localStorage.setItem(TOKEN_KEY, value);
  else localStorage.removeItem(TOKEN_KEY);
}

const API = (import.meta.env.VITE_API_URL || "").replace(/\/$/, "");

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers);
  headers.set("Content-Type", "application/json");
  if (token()) headers.set("Authorization", `Bearer ${token()}`);
  const response = await fetch(`${API}${path}`, { ...options, headers });
  const body = await response.json();
  if (!response.ok || body.ok === false) {
    throw new Error(body.error?.message || body.detail || "Академия временно недоступна");
  }
  return body.data as T;
}

export const api = {
  health: () => request<{ environment: string }>("/api/v1/health"),
  devLogin: () => request<Account>("/api/v1/auth/dev", { method: "POST", body: "{}" }),
  guestLogin: () => request<Account>("/api/v1/auth/guest", { method: "POST", body: "{}" }),
  telegramLogin: (initData: string) =>
    request<Account>("/api/v1/auth/telegram", { method: "POST", body: JSON.stringify({ init_data: initData }) }),
  me: () => request<Account>("/api/v1/auth/me"),
  spaces: () => request<AcademySpace[]>("/api/v1/spaces"),
  faculties: () => request<Faculty[]>("/api/v1/faculties"),
  languages: () => request<LanguageItem[]>("/api/v1/languages"),
  chooseFaculty: (code: string) =>
    request<Account>("/api/v1/profile/faculty", { method: "PUT", body: JSON.stringify({ code }) }),
  chooseCharacter: (code: string) =>
    request<Account>("/api/v1/profile/character", { method: "PUT", body: JSON.stringify({ code }) }),
  enroll: (code: string) => request<Account>(`/api/v1/languages/${code}/enroll`, { method: "POST", body: "{}" }),
  unenroll: (code: string) => request<Account>(`/api/v1/languages/${code}`, { method: "DELETE" }),
  course: (code: string) => request<Course>(`/api/v1/languages/${code}/course`),
  lesson: (id: string) => request<Lesson>(`/api/v1/lessons/${id}`),
  checkLesson: (id: string, answers: Record<string, string>) =>
    request<CheckResult>(`/api/v1/lessons/${id}/check`, { method: "POST", body: JSON.stringify({ answers }) }),
  grammar: (code: string) => request<GrammarTopic[]>(`/api/v1/languages/${code}/grammar`),
  vocabulary: (code: string) => request<WordEntry[]>(`/api/v1/languages/${code}/vocabulary`),
  practice: (code: string) => request<{ exercises: Lesson["exercises"] }>(`/api/v1/languages/${code}/practice`),
  checkPractice: (answers: Record<string, string>) =>
    request<CheckResult>("/api/v1/practice/check", { method: "POST", body: JSON.stringify({ answers }) }),
};
