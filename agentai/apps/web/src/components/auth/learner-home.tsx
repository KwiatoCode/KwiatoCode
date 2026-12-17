"use client";
import { WorkListPanel } from "@/components/cke-work/list";
import { WorkProgressPanel } from "@/components/cke-work/progress";
import { LearningPanel } from "./learning-panel";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
export function LearnerHome() {
  const router = useRouter();
  const [profile, setProfile] = useState<{ pseudonym: string; exam_year: number; target_percent: number } | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    void fetch("/api/learner/home", { cache: "no-store", signal: controller.signal }).then(async response => {
      if (response.status === 401) { router.replace("/logowanie"); router.refresh(); return; }
      if (!response.ok) throw new Error();
      setProfile(await response.json());
    }).catch(() => { if (!controller.signal.aborted) setError("Nie udało się odczytać profilu. Odśwież stronę."); });
    return () => controller.abort();
  }, [router]);
  return <section className="module-page"><p className="eyebrow">TWÓJ PLAN · TWOJE TEMPO</p><h1 className="page-title">Twoja nauka</h1><p className="page-intro">Pracuj nad zestawami od nauczyciela, wracaj do zapisanych odpowiedzi i obserwuj wyniki. Każde rozwiązane zadanie to krok dalej.</p>
    {error && <p role="alert">{error}</p>}
    {profile && <p>{profile.pseudonym} · matura {profile.exam_year} · cel {profile.target_percent}%</p>}
    <WorkListPanel />
    <WorkProgressPanel />
    <section className="panel learning-panel"><h2>Ćwiczenia z programu nauki</h2><LearningPanel /></section>
  </section>;
}
