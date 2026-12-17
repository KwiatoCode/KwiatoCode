import {isAllowedApiOrigin} from "../api-origin";
import {bankResponse} from "../cke-bank";
import {isLocalRequest,serviceHeaders} from "./local-request";
import {smallJson} from "./small-json";
import {authHeaders} from "./auth-upstream";
const hash="[a-f0-9]{64}",uuid="[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}";
export function bankPath(path:string,method:string):boolean {return method==="GET"&&(path==="catalog"||path==="tasks"||path==="sets"||new RegExp(`^(tasks|files)/${hash}$`).test(path)||new RegExp(`^pages/${hash}/[1-9][0-9]{0,2}$`).test(path)||new RegExp(`^sets/${uuid}(/edition/(student|teacher))?$`).test(path))||method==="POST"&&(path==="sets"||new RegExp(`^sets/${uuid}/approve$`).test(path));}
export async function bankFetch(path:string,query="",method="GET",body?:string):Promise<Response>{
 const origin=process.env.AGENTAI_API_ORIGIN??"http://127.0.0.1:8000";
 if(!bankPath(path,method)||!isAllowedApiOrigin(origin,process.env.AGENTAI_CONTAINER_MODE==="1"))throw Error("Invalid upstream");
 const response=await fetch(`${origin}/cke-bank/${path}${query}`,{method,headers:{...await serviceHeaders(),"Content-Type":"application/json"},body,cache:"no-store",redirect:"error",signal:AbortSignal.timeout(20000)});
 if(response.headers.get("x-agentai-service")!=="agentai-api"){await response.body?.cancel();throw Error("Invalid service");}return response;
}
export async function bankBytes(response:Response,max:number):Promise<Uint8Array>{
 if(!response.body)throw Error("Empty body");const reader=response.body.getReader(),chunks:Uint8Array[]=[];let size=0;
 try{while(true){const {done,value}=await reader.read();if(done)break;size+=value.length;if(size>max){await reader.cancel();throw Error("Body too large");}chunks.push(value);}}finally{reader.releaseLock();}
 const result=new Uint8Array(size);let offset=0;for(const chunk of chunks){result.set(chunk,offset);offset+=chunk.length;}return result;
}
export async function bankProxy(request:Request,path:string):Promise<Response>{
 const fail=(code:number)=>Response.json({detail:code===409?"Stan zmienił się lub zestaw wymaga zatwierdzenia. Odśwież bank.":code===422?"Sprawdź wybór: maksymalnie 50 zadań, bez łączenia zadania głównego z jego podpunktami.":code===401?"Sesja wygasła. Zaloguj się ponownie.":"Nie potwierdzono odczytu lub zapisu w banku CKE."},{status:code,headers:authHeaders});
 if(!bankPath(path,request.method))return fail(400);
 if(!isLocalRequest(request,request.method!=="GET"))return fail(403);
 const params=new URL(request.url).searchParams,allowed=path==="tasks"?["q","year","formula","topic","document","rules","offset"]:path==="sets"&&request.method==="GET"?["offset"]:[];
 if(params.toString().length>1500||[...params.keys()].some(k=>!allowed.includes(k)||params.getAll(k).length!==1))return fail(400);
 try{
 const response=await bankFetch(path,params.size?"?"+params.toString():"",request.method,request.method==="POST"?JSON.stringify(await smallJson(request,12000)):undefined);
 if(!response.ok){await response.body?.cancel();return fail([400,401,403,404,409,422,429].includes(response.status)?response.status:503);}
 if(response.status!==200&&!(request.method==="POST"&&path==="sets"&&response.status===201)){await response.body?.cancel();return fail(502);}
 if(path.startsWith("files/")||path.startsWith("pages/")){
  const pdf=path.startsWith("files/"),data=await bankBytes(response,pdf?20000000:4000000);
  if(pdf?!Buffer.from(data).subarray(0,5).equals(Buffer.from("%PDF-")):data[0]!==255||data[1]!==216||data[2]!==255)return fail(502);
  return new Response(data as BodyInit,{headers:{...authHeaders,"Content-Type":pdf?"application/pdf":"image/jpeg",...(pdf?{"Content-Disposition":`attachment; filename="cke-${path.split("/")[1]}.pdf"`}:{})}});
 }
 const value=await smallJson(response,3000000);
 if(!bankResponse(path,value,request.method))return fail(502);
 return Response.json(value,{status:response.status,headers:authHeaders});
 }catch{return fail(503);}
}
