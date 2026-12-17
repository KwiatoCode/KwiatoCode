import { notFound } from "next/navigation";
import { materialId } from "@/lib/material-validate";
import { PlansPanel } from "@/components/study-plans/plans-panel";
export default async function StudyPlanPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  if (!materialId(id)) notFound();
  return <PlansPanel id={id} />;
}
