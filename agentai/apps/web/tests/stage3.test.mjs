import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import ts from "typescript";

const source = readFileSync("src/lib/api-origin.ts", "utf8");
const { outputText } = ts.transpileModule(source, {
  compilerOptions: { module: ts.ModuleKind.ES2022, target: ts.ScriptTarget.ES2022 },
});
const { isAllowedApiOrigin } = await import(
  `data:text/javascript;base64,${Buffer.from(outputText).toString("base64")}`
);
const allowed = ["http://127.0.0.1:8000", "http://127.0.0.1:1", "http://127.0.0.1:65535"];
const denied = ["http://evil.example", "http://api:8000.evil", "http://api:8001",
  "http://api:8000/", "https://api:8000", "http://api:8000@evil.example",
  "http://169.254.169.254:80", "http://127.0.0.1:0", "http://127.0.0.1:65536",
  "http://127.0.0.1:8000/path", "http://127.0.0.1:8000#api", "http://localhost:8000"];
for (const origin of allowed) {
  test(`loopback: ${origin}`, () => {
    assert.equal(isAllowedApiOrigin(origin, false), true);
    assert.equal(isAllowedApiOrigin(origin, true), true);
  });
}
for (const origin of denied) {
  test(`odrzucony: ${origin}`, () => {
    assert.equal(isAllowedApiOrigin(origin, false), false);
    assert.equal(isAllowedApiOrigin(origin, true), false);
  });
}
test("nazwa api jest dostepna tylko w jawnym trybie kontenera", () => {
  assert.equal(isAllowedApiOrigin("http://api:8000", false), false);
  assert.equal(isAllowedApiOrigin("http://api:8000", true), true);
});
test("proxy rzeczywiscie korzysta z allowlisty", () => {
  const route = readFileSync("src/app/api/health/route.ts", "utf8");
  assert.ok(route.includes('isAllowedApiOrigin(origin, process.env.AGENTAI_CONTAINER_MODE === "1")'));
});
