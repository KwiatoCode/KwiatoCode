import {workProxy} from "@/lib/server/cke-work-upstream";
export const dynamic="force-dynamic";
export const runtime="nodejs";
type Context={params:Promise<{path:string[]}>};
export async function GET(r:Request,c:Context){return workProxy(r,(await c.params).path.join("/"));}
export async function POST(r:Request,c:Context){return workProxy(r,(await c.params).path.join("/"));}
