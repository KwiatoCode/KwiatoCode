import type { AssessmentRead } from "./assessment-contract";
import type { ProgressSkill } from "./progress-contract";
const legacySkills = ["linear-equations.one-step", "linear-equations.two-step"];
export function summarizeProgress(records: AssessmentRead[]): ProgressSkill[] {
  const items = records.flatMap((record) => record.report.items);
  const catalogue = [...new Set(items.map((item) => item.skill_id).filter((id) => id.startsWith("catalog.") || id.startsWith("exam.")))].sort();
  const skills = [...legacySkills, ...catalogue];
  return skills.map((skill_id) => {
    const rows = items.filter((item) => item.skill_id === skill_id);
    const timed = rows.filter((a) => a.seconds !== null);
    return { skill_id, total: rows.length,
      correct: rows.filter((a) => a.grade === "CORRECT").length,
      incorrect: rows.filter((a) => a.grade === "INCORRECT").length,
      unanswered: rows.filter((a) => a.grade === "UNANSWERED").length,
      unrecognized: rows.filter((a) => a.grade === "UNRECOGNIZED").length,
      independent_correct: rows.filter((a) => a.grade === "CORRECT" && a.assistance === "INDEPENDENT").length,
      independent: rows.filter((a) => a.assistance === "INDEPENDENT").length,
      hinted: rows.filter((a) => a.assistance === "HINT").length,
      guided: rows.filter((a) => a.assistance === "GUIDED").length,
      assistance_unknown: rows.filter((a) => a.assistance === "UNKNOWN").length,
      timed: timed.length, seconds_total: timed.length ? timed.reduce((n, a) => n + (a.seconds ?? 0), 0) : null,
    };
  });
}
