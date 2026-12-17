"use client";
import { useEffect, useState } from "react";
import { fetchMaterials } from "@/lib/material-client";
import type { MaterialPage } from "@/lib/material-contract";

export function useMaterials() {
  const [offset, setOffset] = useState(0), [revision, setRevision] = useState(0);
  const [data, setData] = useState<MaterialPage | null>(null);
  const [loading, setLoading] = useState(true), [error, setError] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    fetchMaterials(offset, controller.signal).then((page) => {
      if (!controller.signal.aborted) { setData(page); setError(""); }
    }).catch((cause: unknown) => {
      if (!controller.signal.aborted) { setData(null); setError(cause instanceof Error ? cause.message : "Błąd listy."); }
    }).finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [offset, revision]);
  function refresh(next = offset) {
    setLoading(true); setData(null); setError(""); setOffset(next); setRevision((value) => value + 1);
  }
  return { data, loading, error, refresh };
}
