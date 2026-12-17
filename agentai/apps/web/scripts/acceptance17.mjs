import assert from "node:assert/strict";
import { randomUUID } from "node:crypto";
import { readFile } from "node:fs/promises";
import { chromium } from "../pdf/node_modules/playwright-core/index.mjs";
if (process.env.AGENTAI_ACCEPTANCE !== "1") throw Error("Isolated acceptance only");
const browser = await chromium.launch({ headless: true });
const baseURL = "http://127.0.0.1:3000";
try {
  const context = await browser.newContext({ baseURL, acceptDownloads: true });
  const forbidden = [];
  await context.route("**/*", async route => {
    const url = new URL(route.request().url());
    if (url.origin !== baseURL || url.pathname.startsWith("/api/ai/")) {forbidden.push(url.pathname); await route.abort();}
    else await route.continue();
  });
  const worksheetResponse = await context.request.post("/api/generation/preview", {headers:{Origin:baseURL},data:{topic:"LINEAR_EQUATIONS",kind:"WORKSHEET",difficulty:"P1",count:2,duration_minutes:15,seed:2027}});
  assert.equal(worksheetResponse.status(),200);
  const id = randomUUID();
  const saved = await context.request.post("/api/materials", {headers:{Origin:baseURL},data:{request_id:id,title:"Próba DOCX Łąka",worksheet:await worksheetResponse.json()}});
  assert.equal(saved.status(),201);
  const page = await context.newPage();
  await page.goto(`/materialy/${id}`);
  await page.getByRole("heading",{name:"Zatwierdź zapisany materiał"}).waitFor();
  assert.equal(await page.getByRole("link",{name:"Pobierz DOCX ucznia",exact:true}).count(),0);
  await page.getByRole("checkbox").check();
  await page.getByRole("button",{name:"Zatwierdź materiał",exact:true}).click();
  await page.getByRole("heading",{name:"Materiał zatwierdzony",exact:true}).waitFor();
  for(const [audience,label] of [["uczen","ucznia"],["nauczyciel","nauczyciela"]]) {
    const waiting=page.waitForEvent("download");
    await page.getByRole("link",{name:`Pobierz DOCX ${label}`,exact:true}).click();
    const download=await waiting;
    assert.equal(await download.failure(),null);
    assert.equal(download.suggestedFilename(),`agentai-${id}-${audience}.docx`);
    const data=await readFile(await download.path());
    assert.equal(data.readUInt32LE(0),0x04034b50);
    assert(data.length>1000);
  }
  await page.reload();
  await page.getByRole("link",{name:"Pobierz DOCX ucznia",exact:true}).waitFor();
  assert.deepEqual(forbidden,[]);
  console.log("DOCX BROWSER OK: approval required, two real downloads, F5, no AI/external requests.");
} finally { await browser.close(); }
