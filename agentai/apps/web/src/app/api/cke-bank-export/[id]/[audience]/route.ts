import {bankId} from "@/lib/cke-bank";
import {isLocalRequest} from "@/lib/server/local-request";
import {bankEditionHtml} from "@/lib/server/cke-bank-export";
import {renderBankPdf} from "@/lib/server/cke-bank-pdf";
import {authHeaders} from "@/lib/server/auth-upstream";
export const dynamic="force-dynamic";
export const runtime="nodejs";
type Context={params:Promise<{id:string;audience:string}>};
export async function GET(request:Request,context:Context){
 const {id,audience}=await context.params,params=new URL(request.url).searchParams,format=params.get("format")??"pdf";
 if(!isLocalRequest(request))return new Response(null,{status:403});
 if(!bankId(id)||!["student","teacher"].includes(audience)||!["pdf","html"].includes(format)||[...params.keys()].some(k=>k!=="format"||params.getAll(k).length!==1))return new Response(null,{status:400});
 try{const html=await bankEditionHtml(id,audience as "student"|"teacher");const data=format==="html"?html:await renderBankPdf(html);
 return new Response(data as BodyInit,{headers:{...authHeaders,"Content-Type":format==="html"?"text/html; charset=utf-8":"application/pdf","Content-Disposition":`attachment; filename="cke-${id}-${audience}.${format}"`,"Content-Security-Policy":"default-src 'none'; img-src data:; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"}});
 }catch(e){const status=typeof e==="object"&&e&&"status"in e&&[401,403,404,409,422,429].includes(Number(e.status))?Number(e.status):503;return Response.json({detail:"Nie potwierdzono eksportu. Sprawdź zatwierdzenie i liczbę stron zestawu."},{status,headers:authHeaders});}
}
