import {WorkDetail} from "@/components/cke-work/detail";
export default async function Page({params,searchParams}:{params:Promise<{id:string}>;searchParams:Promise<{zadanie?:string|string[]}>}){const focus=(await searchParams).zadanie;return <WorkDetail id={(await params).id} focus={typeof focus==="string"&&/^[a-f0-9]{64}$/.test(focus)?focus:undefined} teacher/>;}
