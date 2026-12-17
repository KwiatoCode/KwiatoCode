import { curriculumSkillLabels, examSkillLabels } from "./generator-contract";
export const assistanceLabels = { UNKNOWN: "Nie odnotowano", INDEPENDENT: "Samodzielnie", HINT: "Z podpowiedzią", GUIDED: "Wspólnie / z pomocą" } as const;
export const errorLabels = { UNKNOWN: "Nie ustalono", KNOWLEDGE: "Brak wiedzy", CALCULATION: "Rachunkowy", INTERPRETATION: "Interpretacja", METHOD: "Metoda", INATTENTION: "Nieuwaga", TIME: "Czas" } as const;
export const gradeLabels = { CORRECT: "Poprawna", INCORRECT: "Błędna", UNANSWERED: "Brak odpowiedzi", UNRECOGNIZED: "Zapis do sprawdzenia" } as const;
export const skillLabels: Record<string, string> = { ...curriculumSkillLabels, ...examSkillLabels, "linear-equations.one-step": "Równania jednoetapowe (P0)", "linear-equations.two-step": "Równania dwuetapowe (P1)" };
