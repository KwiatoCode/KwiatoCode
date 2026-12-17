"use client";
import { useEffect, useState } from "react";
import { fetchStudents } from "@/lib/students-client";
import type { StudentPage } from "@/lib/students-contract";

export function useStudents() {
  const [offset, setOffset] = useState(0);
  const [revision, setRevision] = useState(0);
  const [data, setData] = useState<StudentPage | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    fetchStudents(offset, controller.signal).then((page) => {
      if (!controller.signal.aborted) { setData(page); setError(""); }
    }).catch((cause: unknown) => {
      if (!controller.signal.aborted) {
        setData(null);
        setError(cause instanceof Error ? cause.message : "Nie udało się pobrać listy.");
      }
    }).finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [offset, revision]);
  function refresh(nextOffset = offset) {
    setLoading(true); setError(""); setOffset(nextOffset); setRevision((value) => value + 1);
  }
  return { data, loading, error, refresh };
}
