import { isLocalRequest, serviceHeaders } from "./local-request";
import { isAllowedApiOrigin } from "../api-origin";
import { smallJson } from "./small-json";
import { authHeaders } from "./auth-upstream";
import { validLearningResponse } from "../learning";
const uuid="[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}";
export function allowedLearningPath(path: string, method: string): boolean {
  return method==="GET" && (path==="learning/home" || path==="tutoring/catalog" || new RegExp(`^(learning/sessions|tutoring/students)/${uuid}$`).test(path)) || method==="POST" && (path==="learning/sessions" || new RegExp(`^learning/sessions/${uuid}/actions$`).test(path)) || method==="PUT" && new RegExp(`^tutoring/students/${uuid}$`).test(path);
}
export async function learningProxy(request: Request, path: string): Promise<Response> {
  const failure=(status:number)=>Response.json({detail: status===409 ? "Stan lub program zmienił się. Odśwież dane; AI może oczekiwać na rozliczenie." : status===429 ? "Osiągnięto limit. Zwykłe wskazówki pozostają dostępne." : status===401 ? "Sesja logowania wygasła." : "Nie potwierdzono operacji nauki."},{status,headers:authHeaders});
  if (!allowedLearningPath(path,request.method) || new URL(request.url).search) return failure(400);
  if (!isLocalRequest(request,request.method!=="GET")) return failure(403);
  try {
    let body: string | undefined;
    if (request.method!=="GET") body=JSON.stringify(await smallJson(request,8192));
    const origin=process.env.AGENTAI_API_ORIGIN??"http://127.0.0.1:8000";
    if (!isAllowedApiOrigin(origin,process.env.AGENTAI_CONTAINER_MODE==="1")) return failure(503);
    const upstream=await fetch(`${origin}/${path}`,{method:request.method,headers:{...await serviceHeaders(),"Content-Type":"application/json"},body,cache:"no-store",redirect:"error",signal:AbortSignal.timeout(65000)});
    if (upstream.headers.get("x-agentai-service")!=="agentai-api") return failure(502);
    if (!upstream.ok) { await upstream.body?.cancel(); return failure([400,401,403,404,409,422,429].includes(upstream.status)?upstream.status:503); }
    const data=await smallJson(upstream,262144);
    if (upstream.status!==200 || !validLearningResponse(path,request.method,data)) return failure(502);
    return Response.json(data,{headers:authHeaders});
  } catch { return failure(503); }
}
