"use client";
import { useEffect, useRef, useState } from "react";
import type { Worksheet } from "@/lib/generator-contract";
import type { MathReport } from "@/lib/validation-contract";
import { requestValidation } from "@/lib/validation-client";

export function useValidation() {
  const [report, setReport] = useState<MathReport | null>(null);
  const [validating, setValidating] = useState(false);
  const [validationError, setValidationError] = useState("");
  const epoch = useRef(0);
  useEffect(() => () => { epoch.current += 1; }, []);
  function clearValidation() {
    epoch.current += 1;
    setReport(null); setValidationError(""); setValidating(false);
  }
  async function runValidation(worksheet: Worksheet) {
    const current = ++epoch.current;
    setReport(null); setValidationError(""); setValidating(true);
    try {
      const next = await requestValidation(worksheet);
      if (current === epoch.current) setReport(next);
    } catch (failure) {
      if (current === epoch.current) setValidationError(failure instanceof Error ? failure.message : "Błąd walidatora.");
    } finally { if (current === epoch.current) setValidating(false); }
  }
  return { report, validating, validationError, runValidation, clearValidation };
}
