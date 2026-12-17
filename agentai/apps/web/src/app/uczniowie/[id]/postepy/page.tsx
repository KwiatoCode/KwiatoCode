import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { ProgressPanel } from "@/components/progress/progress-panel";
import { materialId } from "@/lib/material-validate";
export const metadata: Metadata = { title: "Historia i wyniki ucznia" };
export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  if (!materialId(id)) notFound();
  return <ProgressPanel key={id} id={id} />;
}
