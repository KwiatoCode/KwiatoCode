"use client";
import { StudentForm } from "./student-form";
import { StudentList } from "./student-list";
import { useStudents } from "./use-students";
import styles from "./students.module.css";

export function StudentWorkspace() {
  const state = useStudents();
  return <div className={styles.workspace}>
    <StudentForm onSaved={() => state.refresh(0)} />
    <StudentList {...state} />
  </div>;
}
