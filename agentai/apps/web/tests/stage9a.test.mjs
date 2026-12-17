import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { loadStage5 } from "./load-stage5.mjs";
const { readMaterial, isMaterialPage, isMaterialCreate } = await loadStage5("src/lib/material-validate.ts");
const material = JSON.parse(readFileSync("tests/fixtures/material.json", "utf8"));
const input = { request_id: material.id, title: material.title, worksheet: material.content.worksheet };
const summary = Object.fromEntries(Object.entries(material).filter(([key]) => key !== "content"));

test("stored draft preserves contract and report, never approval", async () => {
  assert.equal(isMaterialCreate(input), true);
  assert.deepEqual(await readMaterial(material, input), material);
  assert.deepEqual(await readMaterial(material, material.id), material);
  assert.equal(isMaterialPage({ items: [summary], total: 1, offset: 0, limit: 20 }), true);
});
for (const [name, mutate] of [
  ["ready", (x) => { x.status = "READY"; }], ["owner leak", (x) => { x.owner_id = "hidden"; }],
  ["stale report", (x) => { x.content.worksheet.questions[0].answer = "x = 999"; }],
  ["false summary", (x) => { x.validation_status = "REJECTED"; }],
  ["wrong count", (x) => { x.question_count = 1; }],
  ["false approval", (x) => { x.content.report.approval_status = "APPROVED"; }],
  ["bad schema", (x) => { x.content.schema_version = "unknown"; }],
  ["extra content", (x) => { x.content.secret = "hidden"; }],
]) test(`material rejects ${name}`, async () => {
  const data = structuredClone(material); mutate(data);
  await assert.rejects(readMaterial(data));
});
test("save acknowledgement must concern requested id, title and worksheet", async () => {
  for (const data of [{ ...input, request_id: crypto.randomUUID() }, { ...input, title: "Inny tytuł" },
    { ...input, worksheet: { ...input.worksheet, title: "Zmiana" } }]) {
    await assert.rejects(readMaterial(material, data));
  }
});
test("list schema rejects private content, duplicate records, invalid page and false readiness", () => {
  const good = { items: [summary], total: 1, offset: 0, limit: 20 };
  for (const bad of [{ ...good, items: [material] }, { ...good, items: [summary, summary], total: 2 },
    { ...good, offset: -1 }, { ...good, limit: 21 }, { ...good, total: 0 },
    { ...good, items: [{ ...summary, status: "READY", validation_status: "REJECTED" }] }]) assert.equal(isMaterialPage(bad), false);
});
test("request disallows supplied report, status, owner and malformed title", () => {
  for (const bad of [{ ...input, status: "READY" }, { ...input, report: material.content.report },
    { ...input, owner_id: "fake" }, { ...input, title: "<script>" }, { ...input, title: "x".repeat(151) },
    { ...input, title: " " }]) assert.equal(isMaterialCreate(bad), false);
});
test("UI preserves request id on retry, saves explicitly and has no fake local persistence", () => {
  const code = readFileSync("src/components/materials/save-material.tsx", "utf8");
  assert.match(code, /request.current.title !== normalized/); assert.match(code, /saveMaterial\(request.current\)/);
  assert.doesNotMatch(code, /localStorage|sessionStorage|dangerouslySetInnerHTML/);
});
