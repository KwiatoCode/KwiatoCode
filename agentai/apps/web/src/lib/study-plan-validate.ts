import type { PlanBasis, PlanCreate, PlanPage, PlanParameters, PlanRead } from "./study-plan-contract";
import { hasKeys, integer, text } from "./contract-values";
import { materialId } from "./material-validate";
import { addDays, calendarDate, planSkills, sessionsFor } from "./study-plan-rules";
const stamp = (x: unknown): x is string => typeof x === "string" && Number.isFinite(Date.parse(x));
export function isPlanParameters(v: unknown): v is PlanParameters {
  return hasKeys(v, ["start_date", "weeks", "minutes_per_week"]) && calendarDate(v.start_date) && integer(v.weeks, 1, 4) && integer(v.minutes_per_week, 15, 180);
}
export function isPlanCreate(v: unknown): v is PlanCreate {
  if (!hasKeys(v, ["start_date", "weeks", "minutes_per_week", "request_id", "student_id", "confirmed"])) return false;
  const { request_id, student_id, confirmed, ...parameters } = v;
  return materialId(request_id) && materialId(student_id) && confirmed === true && isPlanParameters(parameters);
}
function basis(v: unknown): v is PlanBasis {
  if (!hasKeys(v, ["captured_at", "assessment_ids", "has_older_records", "oldest_at", "newest_at", "profile_minutes_per_week", "skills"]) ||
    !stamp(v.captured_at) || !Array.isArray(v.assessment_ids) || v.assessment_ids.length > 50 || !v.assessment_ids.every(materialId) ||
    new Set(v.assessment_ids).size !== v.assessment_ids.length || typeof v.has_older_records !== "boolean" ||
    v.has_older_records && v.assessment_ids.length !== 50 || !integer(v.profile_minutes_per_week, 0, 10080) ||
    !Array.isArray(v.skills) || v.skills.length !== 2) return false;
  if (v.assessment_ids.length === 0 ? v.oldest_at !== null || v.newest_at !== null :
    !stamp(v.oldest_at) || !stamp(v.newest_at) || Date.parse(v.oldest_at) > Date.parse(v.newest_at)) return false;
  const counts = ["total", "correct", "incorrect", "unanswered", "unrecognized", "independent_correct", "independent", "hinted", "guided", "assistance_unknown", "timed"];
  let total = 0;
  for (const [index, s] of v.skills.entries()) {
    if (!hasKeys(s, ["skill_id", ...counts, "seconds_total"]) || s.skill_id !== planSkills[index] || !counts.every((k) => integer(s[k], 0, 500))) return false;
    const number = (k: string) => s[k] as number;
    if (number("correct") + number("incorrect") + number("unanswered") + number("unrecognized") !== s.total ||
      number("independent") + number("hinted") + number("guided") + number("assistance_unknown") !== s.total ||
      number("independent_correct") > Math.min(number("correct"), number("independent")) || number("timed") > number("total") ||
      (s.timed === 0 ? s.seconds_total !== null : !integer(s.seconds_total, 0, 43200000))) return false;
    total += number("total");
  }
  return total >= v.assessment_ids.length && total <= v.assessment_ids.length * 10;
}
export function isPlan(v: unknown): v is PlanRead {
  if (!hasKeys(v, ["id", "student_id", "created_at", "content"]) || !materialId(v.id) || !materialId(v.student_id) || !stamp(v.created_at)) return false;
  const c = v.content;
  if (!hasKeys(c, ["schema_version", "algorithm_version", "parameters", "student_pseudonym", "basis", "end_date", "sessions"]) ||
    c.schema_version !== "study-plan-v1" || c.algorithm_version !== "linear-review-v1" || !isPlanParameters(c.parameters) ||
    !text(c.student_pseudonym, 80) || !basis(c.basis) || c.end_date !== addDays(c.parameters.start_date, c.parameters.weeks * 7 - 1) || !Array.isArray(c.sessions)) return false;
  const expected = sessionsFor(c.parameters, c.basis.skills), sessions = c.sessions;
  return sessions.length === expected.length && expected.every((session, i) => {
    const actual = sessions[i];
    return hasKeys(actual, Object.keys(session)) && Object.entries(session).every(([k, value]) => actual[k] === value);
  });
}
export function isPlanPage(v: unknown): v is PlanPage {
  return hasKeys(v, ["items", "total", "offset", "limit"]) && integer(v.total, 0, Number.MAX_SAFE_INTEGER) &&
    integer(v.offset, 0, 1000000) && v.limit === 10 && Array.isArray(v.items) && v.items.every(isPlan) &&
    v.items.length <= 10 && v.items.length === Math.min(10, Math.max(0, v.total - v.offset)) && new Set(v.items.map((r) => r.id)).size === v.items.length;
}
