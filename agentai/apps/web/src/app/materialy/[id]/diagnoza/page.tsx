import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { AssessmentPanel } from "@/components/assessments/assessment-panel";
import { materialId } from "@/lib/material-validate";
export const metadata: Metadata = { title: "Odpowiedzi ucznia" };
export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  if (!materialId(id)) notFound();
  return <AssessmentPanel key={id} id={id} />;
}
