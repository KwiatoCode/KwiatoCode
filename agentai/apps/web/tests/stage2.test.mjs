import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
const read = (path) => readFileSync(path, "utf8");

test("atrybut przewijania odpowiada ustawieniu CSS", () => {
  assert.ok(read("src/app/layout.tsx").includes('data-scroll-behavior="smooth"'));
});
test("panel sprawdza API; nie deklaruje dzialania AI", () => {
  const source = read("src/components/api-status.tsx");
  assert.ok(source.includes('fetch("/api/health"'));
  assert.ok(source.includes('role="status"'));
  assert.ok(source.includes('"offline"'));
  assert.ok(source.includes('clearInterval(repeat)'));
  assert.ok(source.includes("bez wywołań AI"));
});
test("proxy ma timeout, sprawdza kontrakt i nie cacheuje odpowiedzi", () => {
  const route = read("src/app/api/health/route.ts");
  assert.ok(route.includes('cache: "no-store"'));
  assert.ok(route.includes('AbortSignal.timeout(2500)'));
  assert.ok(route.includes('!isHealthResponse(data)'));
  assert.ok(route.includes('status: 503'));
});
