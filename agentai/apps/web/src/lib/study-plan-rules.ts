import type { ProgressSkill } from "./progress-contract";
import type { PlanParameters, StudySession } from "./study-plan-contract";
export const planSkills = ["linear-equations.one-step", "linear-equations.two-step"] as const;
export function activity(s: ProgressSkill): StudySession["activity"] {
  if (s.incorrect) return "PRACTICE";
  if (!s.correct) return "CHECK";
  return s.independent_correct < s.correct ? "INDEPENDENCE" : "REVIEW";
}
export function addDays(date: string, days: number) {
  const d = new Date(`${date}T12:00:00Z`); d.setUTCDate(d.getUTCDate() + days);
  return d.toISOString().slice(0, 10);
}
export function calendarDate(value: unknown): value is string {
  return typeof value === "string" && /^20\d{2}-\d{2}-\d{2}$/.test(value) &&
    Number.isFinite(Date.parse(`${value}T12:00:00Z`)) && addDays(value, 0) === value;
}
export function sessionsFor(p: PlanParameters, skills: ProgressSkill[]): StudySession[] {
  const priority = { PRACTICE: 0, CHECK: 1, INDEPENDENCE: 2, REVIEW: 3 };
  const ordered = skills.filter((skill): skill is ProgressSkill & { skill_id: StudySession["skill_id"] } =>
    skill.skill_id === "linear-equations.one-step" || skill.skill_id === "linear-equations.two-step")
    .sort((a, b) => priority[activity(a)] - priority[activity(b)]);
  if (ordered.length !== 2 || new Set(ordered.map((skill) => skill.skill_id)).size !== 2) throw Error("Niekompletny zakres planu równań.");
  return Array.from({ length: p.weeks * 3 }, (_, i) => {
    const slot = i % 3, week = Math.floor(i / 3), skill = ordered[i % 2];
    return { number: i + 1, week: week + 1, date: addDays(p.start_date, week * 7 + [0, 2, 5][slot]),
      minutes: Math.floor(p.minutes_per_week / 3) + Number(slot < p.minutes_per_week % 3),
      skill_id: skill.skill_id, activity: activity(skill) };
  });
}
