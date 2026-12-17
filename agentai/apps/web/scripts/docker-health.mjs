try {
  const response = await fetch("http://127.0.0.1:3000/api/health", {
    cache: "no-store", redirect: "error", signal: AbortSignal.timeout(4000),
  });
  const data = await response.json();
  if (!response.ok || data.status !== "ok" || Object.keys(data).length !== 1) {
    process.exitCode = 1;
  }
} catch { process.exitCode = 1; }
