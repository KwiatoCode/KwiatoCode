import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { createServer } from "node:net";
import { once } from "node:events";
import { resolve } from "node:path";
import { setTimeout as delay } from "node:timers/promises";

// Rezerwacja wolnego portu tylko na czas wyboru; test nie zamyka cudzych procesow.
const probe = createServer();
probe.listen(0, "127.0.0.1");
await once(probe, "listening");
const port = probe.address().port;
await new Promise((done) => probe.close(done));
const base = `http://127.0.0.1:${port}`;
const child = spawn(process.execPath, [resolve("node_modules/next/dist/bin/next"),
  "start", "--hostname", "127.0.0.1", "--port", String(port)],
{ env: { ...process.env, NEXT_TELEMETRY_DISABLED: "1" }, stdio: ["ignore", "pipe", "pipe"] });
let output = "";
let spawnError;
let exited = false;
const closed = new Promise((done) => child.once("close", () => { exited = true; done(); }));
child.on("error", (error) => { spawnError = error; });
for (const stream of [child.stdout, child.stderr]) {
  stream.on("data", (data) => { output = (output + data).slice(-16000); });
}
try {
  let ready = false;
  const deadline = Date.now() + 45000;
  while (Date.now() < deadline) {
    if (spawnError) throw spawnError;
    if (exited) throw new Error(`Serwer testowy zakonczyl prace.\n${output}`);
    try {
      const response = await fetch(base, { signal: AbortSignal.timeout(3000) });
      const html = await response.text();
      if (response.ok && html.includes('id="app-shell"')) { ready = true; break; }
    } catch { /* Serwer jeszcze startuje; timeout calego testu pozostaje aktywny. */ }
    await delay(400);
  }
  assert.ok(ready, `Brak gotowosci serwera testowego.\n${output}`);
  for (const [route, expected] of [["/", "Mniej przygotowań."],
    ["/uczniowie", "Miejsce na indywidualne cele"], ["/generator", "Tu przygotujesz materiał"],
    ["/materialy", "Biblioteka materiałów"], ["/ustawienia", "Zażółć gęślą jaźń."]]) {
    const response = await fetch(base + route, { signal: AbortSignal.timeout(15000) });
    const html = await response.text();
    assert.equal(response.status, 200, route);
    assert.ok(html.includes('lang="pl"'), `Brak polskiej lokalizacji: ${route}`);
    assert.ok(html.includes(expected), `Brak oczekiwanej tresci: ${route}`);
    console.log(`HTTP OK: ${route}`);
  }
  const missing = await fetch(base + "/nieistniejaca-strona", { signal: AbortSignal.timeout(15000) });
  assert.equal(missing.status, 404);
  console.log("HTTP OK: nieistniejaca strona -> 404");
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
} finally {
  if (!exited) child.kill("SIGTERM");
  await Promise.race([closed, delay(4000)]);
  if (!exited) child.kill("SIGKILL");
}
