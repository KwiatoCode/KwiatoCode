"use client";
import { useEffect, useRef, useState } from "react";
import type { MaterialRead } from "@/lib/material-contract";
import type { Worksheet } from "@/lib/generator-contract";
import type { Question } from "@/lib/question-contract";
import type { CurriculumQuestion } from "@/lib/curriculum-contract";
import type { ExamQuestion } from "@/lib/exam-contract";
import { requestPreview } from "@/lib/generator-client";
import { copyDraft, editSolution, removeQuestion, replaceQuestion } from "@/lib/editor-operations";
import { useValidation } from "../generator/use-validation";

export function useEditor(material: MaterialRead) {
  const [draft, setDraft] = useState(() => copyDraft(material.content.worksheet, material.title));
  const [revision, setRevision] = useState(0), [saving, setSaving] = useState(false);
  const [replacing, setReplacing] = useState(false), [error, setError] = useState("");
  const pending = useRef(false), mounted = useRef(true);
  const validation = useValidation();
  useEffect(() => { mounted.current = true; return () => { mounted.current = false; }; }, []);
  function apply(next: Worksheet) {
    validation.clearValidation(); setError(""); setDraft(next); setRevision((n) => n + 1);
  }
  function edit(question: Question | CurriculumQuestion | ExamQuestion, answer: string, steps: string[]) {
    if (saving || pending.current) return;
    apply(editSolution(draft, question.id, { answer, solution_steps: steps }));
  }
  function remove(id: string) {
    if (saving || pending.current || draft.questions.length <= 1) return;
    if (window.confirm("Usunąć to zadanie tylko z roboczej kopii? Oryginał pozostanie bez zmian."))
      apply(removeQuestion(draft, id));
  }
  async function replace(id: string) {
    if (saving || pending.current) return;
    pending.current = true; setReplacing(true); setError("");
    validation.clearValidation();
    try {
      const seed = crypto.getRandomValues(new Uint32Array(1))[0] % 1000000000;
      const original = draft.questions.find((q) => q.id === id);
      if (!original) throw Error("Nie ma już tego zadania w kopii.");
      const parameters = (draft.parameters.topic === "BASIC_MATHEMATICS" && original.verification_spec.kind === "CURRICULUM") ||
        (draft.parameters.topic === "EXAM_MATHEMATICS" && original.verification_spec.kind === "EXAM")
        ? { ...draft.parameters, skill_ids: [original.verification_spec.skill], count: 10, seed }
        : { ...draft.parameters, count: 10, seed };
      const batch = await requestPreview(parameters);
      if (mounted.current) apply(replaceQuestion(draft, id, batch));
    } catch (cause) {
      if (mounted.current) setError(cause instanceof Error ? cause.message : "Nie udało się wymienić zadania.");
    } finally { pending.current = false; if (mounted.current) setReplacing(false); }
  }
  return { draft, revision, saving, setSaving, replacing, error, edit, remove, replace, ...validation };
}
