import {isLocalRequest,serviceHeaders} from "./local-request";
import {isAllowedApiOrigin} from "../api-origin";
import {smallJson} from "./small-json";
import {authHeaders} from "./auth-upstream";
import {workResponse} from "../cke-work";
import {bankBytes} from "./cke-bank-upstream";
const uuid="[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}",hash="[a-f0-9]{64}";
export function workPath(path:string,method:string):boolean {
 return method==="GET"&&(["teacher/students","teacher/assignments","learner/assignments","learner/progress"].includes(path)||new RegExp(`^(teacher|learner)/assignments/${uuid}$`).test(path)||new RegExp(`^teacher/students/${uuid}/progress$`).test(path)||new RegExp(`^learner/assignments/${uuid}/pages/${hash}/[1-9][0-9]{0,2}$`).test(path))||method==="POST"&&(path==="teacher/assignments"||new RegExp(`^teacher/assignments/${uuid}/grade$`).test(path)||new RegExp(`^learner/assignments/${uuid}/actions$`).test(path));
}
export async function workProxy(request:Request,path:string):Promise<Response>{
 const fail=(status:number)=>Response.json({detail:status===409?"Stan zmienił się, brakuje dostępnej wskazówki lub operacja została już zamknięta. Odśwież zestaw, zachowując swoją odpowiedź.":status===422?"Sprawdź konto ucznia, wszystkie punkty, klucze i potwierdzenie przeglądu. AI wymaga istniejącego budżetu oraz treści i wskazówek.":status===429?"Osiągnięto limit operacji lub budżetu. Zwykły zapis odpowiedzi nadal działa.":status===401?"Sesja wygasła. Zaloguj się ponownie.":"Nie udało się potwierdzić operacji zestawu."},{status,headers:authHeaders});
 if(!workPath(path,request.method))return fail(400);
 if(!isLocalRequest(request,request.method!=="GET"))return fail(403);
 const params=new URL(request.url).searchParams;
 const allowed=request.method==="GET"?(path==="teacher/students"?["offset"]:path==="teacher/assignments"?["offset","student","state"]:path==="learner/assignments"?["offset","state"]:[]):[];
 if(params.toString().length>300||[...params.keys()].some(k=>!allowed.includes(k)||params.getAll(k).length!==1))return fail(400);
 try{
  const origin=process.env.AGENTAI_API_ORIGIN??"http://127.0.0.1:8000";
  if(!isAllowedApiOrigin(origin,process.env.AGENTAI_CONTAINER_MODE==="1"))return fail(503);
  const body=request.method==="POST"?JSON.stringify(await smallJson(request,path==="teacher/assignments"?220000:120000)):undefined;
  const r=await fetch(`${origin}/cke-work/${path}${params.size?"?"+params:""}`,{method:request.method,headers:{...await serviceHeaders(),"Content-Type":"application/json"},body,cache:"no-store",redirect:"error",signal:AbortSignal.timeout(65000)});
  if(r.headers.get("x-agentai-service")!=="agentai-api"){await r.body?.cancel();return fail(502);}
  if(!r.ok){await r.body?.cancel();return fail([400,401,403,404,409,422,429].includes(r.status)?r.status:503);}
  if(r.status!==200&&!(path==="teacher/assignments"&&request.method==="POST"&&r.status===201)){await r.body?.cancel();return fail(502);}
  if(path.includes("/pages/")){const data=await bankBytes(r,4000000);if(data[0]!==255||data[1]!==216||data[2]!==255)return fail(502);return new Response(data as BodyInit,{headers:{...authHeaders,"Content-Type":"image/jpeg"}});}
  const value=await smallJson(r,3000000);if(!workResponse(path,request.method,value))return fail(502);
  return Response.json(value,{status:r.status,headers:authHeaders});
 }catch{return fail(503);}
}
