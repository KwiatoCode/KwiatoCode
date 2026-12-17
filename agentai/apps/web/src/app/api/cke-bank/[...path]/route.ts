import {bankProxy} from "@/lib/server/cke-bank-upstream";
export const dynamic="force-dynamic";
export const runtime="nodejs";
type Context={params:Promise<{path:string[]}>};
export async function GET(request:Request,context:Context){return bankProxy(request,(await context.params).path.join("/"));}
export async function POST(request:Request,context:Context){return bankProxy(request,(await context.params).path.join("/"));}
