import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { MaterialDetail } from "@/components/materials/material-detail";
import { materialId } from "@/lib/material-validate";
export const metadata: Metadata = { title: "Zapisany szkic" };
export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  if (!materialId(id)) notFound();
  return <MaterialDetail key={id} id={id} />;
}
