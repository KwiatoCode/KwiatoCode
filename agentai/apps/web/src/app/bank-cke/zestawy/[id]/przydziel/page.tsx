import {AssignForm} from "@/components/cke-work/assign-form";
export default async function Page({params}:{params:Promise<{id:string}>}){return <AssignForm id={(await params).id}/>;}
