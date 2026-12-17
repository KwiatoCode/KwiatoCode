import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";

const read = (path) => readFileSync(path, "utf8");
const manifest = JSON.parse(read("package.json"));
function sources(dir) {
  return readdirSync(dir, { withFileTypes: true }).flatMap((item) => {
    const path = join(dir, item.name);
    return item.isDirectory() ? sources(path) : [path];
  });
}
test("pakiet prywatny, przypiete wersje bez beta/canary", () => {
  assert.equal(manifest.private, true);
  for (const version of Object.values({ ...manifest.dependencies, ...manifest.devDependencies })) {
    assert.match(version, /^\d+\.\d+\.\d+$/);
  }
});
test("polska lokalizacja i wszystkie trasy", () => {
  assert.match(read("src/app/layout.tsx"), /lang="pl"/);
  for (const route of ["", "uczniowie/", "generator/", "materialy/", "ustawienia/"]) {
    assert.ok(read(`src/app/${route}page.tsx`).includes("export default"));
  }
  for (const text of ["Język", "Polski (pl-PL)", "dostęp i kontrola płatnych prób AI"]) assert.ok(read("src/app/ustawienia/page.tsx").includes(text));
});
test("kod zrodlowy UTF-8 bez znakow zastepczych", () => {
  const decoder = new TextDecoder("utf-8", { fatal: true });
  for (const file of sources("src")) {
    const text = decoder.decode(readFileSync(file));
    assert.equal(text.includes("\uFFFD"), false, file);
  }
});
test("serwery domyslnie sluchaja tylko na interfejsie lokalnym", () => {
  assert.ok(manifest.scripts.dev.includes("--hostname 127.0.0.1"));
  assert.ok(manifest.scripts.start.includes("--hostname 127.0.0.1"));
});
test("menu ma oznaczenie aktywnej strony i sterowanie mobilne", () => {
  const shell = read("src/components/app-shell.tsx");
  assert.ok(shell.includes('aria-controls="main-navigation"'));
  assert.ok(shell.includes("aria-expanded={open}"));
  assert.ok(shell.includes("aria-current="));
  assert.ok(shell.includes('href="#main"'));
});
test("brak integracji AI w zaleznosciach etapu 1", () => {
  assert.equal("openai" in manifest.dependencies, false);
  assert.equal("@anthropic-ai/sdk" in manifest.dependencies, false);
});
