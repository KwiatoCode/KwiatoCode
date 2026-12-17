"use client";
import { useState } from "react";
import Link from "next/link";
import type { MaterialRead } from "@/lib/material-contract";
import { isWorksheet } from "@/lib/generator-validate";
import { WorksheetPreview } from "../generator/worksheet-preview";
import { SaveMaterial } from "./save-material";
import { QuestionEditor } from "./question-editor";
import { useEditor } from "./use-editor";
import styles from "./editor.module.css";

export function MaterialEditor({ material }: { material: MaterialRead }) {
  const e = useEditor(material), locked = e.saving || e.replacing;
  const [title, setTitle] = useState(e.draft.title);
  const valid = isWorksheet(e.draft);
  return <div className={styles.editor}>
    <section className={`panel ${styles.intro}`}>
      <p className="eyebrow">05 / EDYCJA KOPII</p><h2>Popraw szkic bez zmieniania oryginału</h2>
      <p>Odpowiedzi i kroki możesz poprawić ręcznie. Każda zmiana unieważnia poprzedni raport.</p>
      <p>Nietypowy zapis rozwiązania może otrzymać „Wymaga przeglądu”, nawet gdy jest matematycznie poprawny.</p>
      <p>Po edycji sam numer zestawu nie odtworzy wszystkich zmian. Zapisz kopię, aby zachować dokładną treść.</p>
      <Link href={`/materialy/${material.id}`}>Otwórz niezmieniony oryginał (opuścisz edytor)</Link>
      <p className={styles.warning}>Brak automatycznego zapisu. Odświeżenie lub opuszczenie strony usuwa niezapisaną kopię.</p>
    </section>
    <div className={styles.fields}>
      {e.draft.questions.map((q) => <QuestionEditor key={q.id} question={q} disabled={locked}
        canRemove={e.draft.questions.length > 1} onEdit={e.edit} onRemove={e.remove} onReplace={e.replace} />)}
    </div>
    <p role="status">{e.replacing ? "Pobieranie wariantu tylko dla wybranego zadania…" : "Oryginał w bazie pozostaje bez zmian."}</p>
    {e.error && <p role="alert" className={styles.warning}>{e.error} Dotychczasowe zadania zachowano.</p>}
    {!valid && <p role="alert" className={styles.warning}>Uzupełnij odpowiedzi i wszystkie kroki. Puste pola blokują walidację i zapis.</p>}
    <SaveMaterial key={e.revision} worksheet={e.draft} copyMode disabled={!valid || e.replacing || e.validating}
      initialTitle={title} onTitleChange={setTitle} onBusyChange={e.setSaving} />
    <WorksheetPreview worksheet={e.draft} report={e.report} validationBusy={e.validating}
      validationError={e.validationError} onValidate={valid && !locked ? () => e.runValidation(e.draft) : undefined} />
  </div>;
}
