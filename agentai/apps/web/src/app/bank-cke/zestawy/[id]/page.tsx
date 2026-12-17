import {notFound} from "next/navigation";
import {bankId} from "@/lib/cke-bank";
import {BankSetDetail} from "@/components/cke-bank/set-detail";
export default async function Page({params}:{params:Promise<{id:string}>}){const {id}=await params;if(!bankId(id))notFound();return <section className="module-page"><BankSetDetail id={id}/></section>;}
