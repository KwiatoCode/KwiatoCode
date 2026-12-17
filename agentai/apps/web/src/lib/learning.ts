export type Skill = { id: string; title: string };
export type Progress = Record<string, { attempted: number; correct: number; independent: number }>;
export type LearningSession = { id: string; version: number; status: "ACTIVE" | "COMPLETE" | "STOPPED" | "EXPIRED"; number: number; total: number; created_at: string; ai_pending: string | null; ai_status: string | null;
  task: { skill: string; title: string; statement: string; answer_format: string; hints: string[]; answers: { text: string; grade: string }[]; grade: string; finished: boolean; solution: string | null };
  summary: { skill: string; title: string; grade: string; assisted: boolean; finished: boolean }[] };
export type Dashboard = { skills: Skill[]; progress: Progress; sessions: LearningSession[]; ai_enabled: boolean; coverage: "PARTIAL_BASIC" };
export type Grant = { version: number; catalog_hash: string; skills: string[]; session_limit_grosz: number; month_limit_grosz: number };
export type Catalogue = { version: string; catalog_hash: string; coverage: "PARTIAL_BASIC"; skills: (Skill & { area: string; area_id: string; coverage: string; sample: { statement: string; answer_format: string }; solution: string; hints: string[] })[] };
export const gradeLabel: Record<string,string> = { CORRECT: "Poprawnie", INCORRECT: "Spróbuj ponownie", UNRECOGNIZED: "Nie rozpoznano zapisu — sprawdź format", UNANSWERED: "Brak odpowiedzi", SKIPPED: "Pominięto" };
const record = (v: unknown): v is Record<string,unknown> => !!v && typeof v === "object" && !Array.isArray(v);
const keys = (v: Record<string,unknown>, expected: string[]) => Object.keys(v).length === expected.length && expected.every(k=>k in v);
const str = (v: unknown, n=200) => typeof v === "string" && v.length<=n;
const integer = (v: unknown, max=100000) => Number.isInteger(v) && Number(v)>=0 && Number(v)<=max;
export function isSession(v: unknown): v is LearningSession {
  if (!record(v) || !keys(v,["id","version","status","number","total","task","summary","ai_pending","ai_status","created_at"]) || !str(v.id,36) || !integer(v.version,100) || !["ACTIVE","COMPLETE","STOPPED","EXPIRED"].includes(String(v.status)) || !integer(v.number,5) || v.total!==5 || !str(v.created_at,50) || !(v.ai_pending===null || str(v.ai_pending,36))) return false;
  if (!(v.ai_status===null || ["PENDING","COMPLETE","FAILED","UNKNOWN","OVERRUN"].includes(String(v.ai_status)))) return false;
  const t=v.task;
  if (!record(t) || !keys(t,["skill","title","statement","answer_format","hints","answers","grade","finished","solution"]) || !str(t.skill,32) || !str(t.title) || !str(t.statement,1500) || !str(t.answer_format,300) || !Object.hasOwn(gradeLabel,String(t.grade)) || typeof t.finished!=="boolean" || !(t.solution===null || str(t.solution,2000))) return false;
  if (!Array.isArray(t.hints) || t.hints.length>3 || !t.hints.every(h=>str(h,1000)) || !Array.isArray(t.answers) || t.answers.length>3 || !t.answers.every(a=>record(a) && keys(a,["text","grade"]) && str(a.text,300) && Object.hasOwn(gradeLabel,String(a.grade)))) return false;
  if (v.status==="ACTIVE" && !t.finished && t.solution!==null) return false;
  return Array.isArray(v.summary) && v.summary.length<=5 && v.summary.every(s=>record(s) && keys(s,["skill","title","grade","assisted","finished"]) && str(s.skill,32) && str(s.title) && Object.hasOwn(gradeLabel,String(s.grade)) && typeof s.assisted==="boolean" && typeof s.finished==="boolean");
}
function isProgress(v: unknown): boolean { return record(v) && Object.keys(v).length<=50 && Object.values(v).every(p=>record(p) && keys(p,["attempted","correct","independent"]) && integer(p.attempted,1000) && integer(p.correct,1000) && integer(p.independent,1000) && Number(p.independent)<=Number(p.correct) && Number(p.correct)<=Number(p.attempted)); }
export function isGrant(v: unknown): v is Grant { return record(v) && keys(v,["version","catalog_hash","skills","session_limit_grosz","month_limit_grosz"]) && integer(v.version) && typeof v.catalog_hash==="string" && /^[a-f0-9]{64}$/.test(v.catalog_hash) && Array.isArray(v.skills) && v.skills.length<=29 && v.skills.every(s=>str(s,32)) && integer(v.session_limit_grosz,1000) && integer(v.month_limit_grosz) && Number(v.session_limit_grosz)<=Number(v.month_limit_grosz); }
export function validLearningResponse(path: string, method: string, v: unknown): boolean {
  if (path.startsWith("learning/sessions")) return isSession(v);
  if (!record(v)) return false;
  if (path==="learning/home") return keys(v,["skills","progress","sessions","ai_enabled","coverage"]) && v.coverage==="PARTIAL_BASIC" && typeof v.ai_enabled==="boolean" && Array.isArray(v.skills) && v.skills.length<=29 && v.skills.every(s=>record(s) && keys(s,["id","title"]) && str(s.id,32) && str(s.title)) && isProgress(v.progress) && Array.isArray(v.sessions) && v.sessions.length<=20 && v.sessions.every(isSession);
  if (path==="tutoring/catalog") return keys(v,["version","catalog_hash","coverage","skills"]) && v.coverage==="PARTIAL_BASIC" && str(v.version,64) && str(v.catalog_hash,64) && Array.isArray(v.skills) && v.skills.length<=29 && v.skills.every(s=>record(s) && keys(s,["id","area","area_id","title","coverage","sample","solution","hints"]) && str(s.id,32) && str(s.area) && str(s.area_id,8) && str(s.title) && s.coverage==="EXERCISE_FAMILY" && record(s.sample) && keys(s.sample,["skill","title","statement","answer_format"]) && str(s.sample.skill,32) && str(s.sample.title) && str(s.sample.statement,1500) && str(s.sample.answer_format,300) && str(s.solution,2000) && Array.isArray(s.hints) && s.hints.length===3 && s.hints.every(h=>str(h,1000)));
  if (method==="PUT") return isGrant(v);
  return keys(v,["grant","progress","sessions","calls"]) && isGrant(v.grant) && isProgress(v.progress) && Array.isArray(v.sessions) && v.sessions.length<=20 && v.sessions.every(isSession) && Array.isArray(v.calls) && v.calls.length<=20 && v.calls.every(c=>record(c) && keys(c,["id","state","counted_grosz","created_at"]) && str(c.id,36) && ["PENDING","COMPLETE","FAILED","UNKNOWN","OVERRUN"].includes(String(c.state)) && integer(c.counted_grosz,4000000) && str(c.created_at,50));
}
