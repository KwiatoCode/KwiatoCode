import { learningProxy } from "@/lib/server/learning-upstream";
export const dynamic="force-dynamic";
type Context={params:Promise<{path:string[]}>};
export async function GET(request:Request,context:Context){return learningProxy(request,`learning/${(await context.params).path.join("/")}`);}
export async function POST(request:Request,context:Context){return learningProxy(request,`learning/${(await context.params).path.join("/")}`);}
