import {smallJson} from "@/lib/server/small-json";
export async function workRead(path:string,init?:RequestInit):Promise<unknown>{
 const r=await fetch("/api/cke-work/"+path,{cache:"no-store",...init});
 const value=await smallJson(r,3000000);
 if(!r.ok)throw Error(typeof value==="object"&&value&&"detail"in value?String(value.detail):"Nie potwierdzono operacji.");
 return value;
}
