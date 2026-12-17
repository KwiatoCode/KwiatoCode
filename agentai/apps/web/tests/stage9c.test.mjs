import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { loadStage5 } from "./load-stage5.mjs";
const { readMaterial, isMaterialCreate, isMaterialPage } = await loadStage5("src/lib/material-validate.ts");
const { approvalHash, isApprovalRequest } = await loadStage5("src/lib/approval-validate.ts");
const draft = JSON.parse(readFileSync("tests/fixtures/material.json", "utf8"));
const ready = JSON.parse(readFileSync("tests/fixtures/approved-material.json", "utf8"));
const receipt = ready.content.approval;

test("Python and JS agree on exact review hash; READY needs independent receipt", async () => {
  assert.equal(await approvalHash(draft), receipt.content_hash);
  assert.deepEqual(await readMaterial(ready, draft.id), ready);
  const summary = Object.fromEntries(Object.entries(ready).filter(([key]) => key !== "content"));
  assert.equal(isMaterialPage({ items: [summary], total: 1, offset: 0, limit: 20 }), true);
  assert.equal(ready.content.report.approval_status, "UNAPPROVED");
});
for (const [name, mutate] of [
  ["no receipt", (x) => { x.content.approval = null; }],
  ["stale title", (x) => { x.title = "Changed title"; }],
  ["wrong hash", (x) => { x.content.approval.content_hash = "0".repeat(64); }],
  ["different id", (x) => { x.id = crypto.randomUUID(); }],
  ["invalid time", (x) => { x.content.approval.approved_at = "yesterday"; }],
  ["naive time", (x) => { x.content.approval.approved_at = "2026-09-16T12:00:00"; }],
  ["unknown reviewer", (x) => { x.content.approval.reviewer = "OTHER"; }],
  ["draft with receipt", (x) => { x.status = "DRAFT"; }],
  ["forged result", (x) => { x.validation_status = "REJECTED"; }],
  ["wrong receipt version", (x) => { x.content.approval.schema_version = "fake"; }],
  ["extra secret", (x) => { x.content.approval.secret = "hidden"; }],
]) test(`refuse inconsistent approval: ${name}`, async () => {
  const value = structuredClone(ready); mutate(value);
  await assert.rejects(readMaterial(value));
});
test("confirmation is explicit, bounded and does not accept a client receipt", () => {
  const valid = { confirmed: true, expected_hash: receipt.content_hash };
  assert.equal(isApprovalRequest(valid), true);
  for (const bad of [{}, { ...valid, confirmed: 1 }, { ...valid, confirmed: "true" }, { ...valid, confirmed: false },
    { ...valid, expected_hash: "bad" }, { ...valid, approval: receipt }, { ...valid, status: "READY" }]) {
    assert.equal(isApprovalRequest(bad), false);
  }
  assert.equal(isMaterialCreate({ request_id: draft.id, title: draft.title, worksheet: draft.content.worksheet, approval: receipt }), false);
});
test("UI uses explicit submit and checkbox; ready preview differs from a new copy", () => {
  const panel = readFileSync("src/components/materials/approval-panel.tsx", "utf8");
  assert.match(panel, /type="checkbox"/); assert.match(panel, /!confirmed/); assert.match(panel, /approveMaterial\(material, confirmed\)/);
  assert.doesNotMatch(panel, /localStorage|dangerouslySetInnerHTML|window.confirm/);
  assert.match(readFileSync("src/components/materials/material-detail.tsx", "utf8"), /approved=\{material.status === "READY"\}/);
  assert.doesNotMatch(readFileSync("src/components/materials/material-editor.tsx", "utf8"), /approved=/);
});
