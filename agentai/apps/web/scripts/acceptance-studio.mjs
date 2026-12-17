import assert from "node:assert/strict";
import { writeFile } from "node:fs/promises";
import { join } from "node:path";
import { chromium } from "../pdf/node_modules/playwright-core/index.mjs";
if (process.env.AGENTAI_ACCEPTANCE !== "1") throw Error("Isolated acceptance only");
const base="https://tutor.example.test", output=process.env.AGENTAI_REPORT_DIR;
if(output!=="/out") throw Error("Only isolated report directory is allowed");
const watchdog=setTimeout(()=>{console.error("STUDIO: overall 120-second deadline exceeded");process.exit(1);},120000);watchdog.unref();
const browser=await chromium.launch({headless:true,args:["--no-sandbox"]});
const errors=[],forbidden=[],checks=[];
let page;
try {
 const context=await browser.newContext({baseURL:base,ignoreHTTPSErrors:true,viewport:{width:1440,height:1060}});
 await context.route("**/*",async route=>{
  const request=route.request(),url=new URL(request.url());
  if(url.origin!==base || (request.method()==="POST" && url.pathname.startsWith("/api/ai/"))){forbidden.push(url.pathname);await route.abort();}else await route.continue();
 });
 context.setDefaultTimeout(20000);context.setDefaultNavigationTimeout(30000);
 page=await context.newPage();page.on("pageerror",e=>errors.push(e.message));
 async function screenshot(name){await page.evaluate(()=>scrollTo(0,0));await page.screenshot({path:join(output,`studio-${name}.png`),fullPage:false});}
 async function noOverflow(name){assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1),false,`Horizontal overflow: ${name}`);}
 await page.goto("/logowanie");await page.getByLabel("Login",{exact:true}).waitFor();await screenshot("login");
 await page.getByLabel("Login",{exact:true}).fill("teacher");await page.getByLabel("Hasło",{exact:true}).fill("acceptance-password-ONLY");await page.getByRole("button",{name:"Zaloguj",exact:true}).click();await page.waitForURL(base+"/");
 await page.getByRole("heading",{name:"Dobra lekcja zaczyna się tutaj.",exact:true}).waitFor();
 assert.equal(await page.locator('[data-interface="studio-2026-09"]').count(),1);
 await screenshot("dashboard");checks.push("new shell and dashboard");
 await page.goto("/generator");await page.getByRole("group",{name:"Tematy zadań"}).getByRole("checkbox").first().waitFor();
 assert.equal(await page.getByLabel("Tryb generatora",{exact:true}).inputValue(),"exam");
 assert.equal(await page.getByRole("group",{name:"Tematy zadań"}).getByRole("checkbox").count(),28);
 await page.getByRole("button",{name:/Szybka powtórka/}).click();
 assert.equal(await page.getByLabel("Liczba zadań",{exact:true}).inputValue(),"5");assert.equal(await page.getByLabel("Planowany czas (min)",{exact:true}).inputValue(),"20");
 assert.equal(await page.getByRole("group",{name:"Tematy zadań"}).getByRole("checkbox",{checked:true}).count(),5);
 await screenshot("generator");
 // Capture the response body immediately, before click/focus auto-wait completes.
 const responseWait=page.waitForResponse(r=>r.url()===base+"/api/generation/preview"&&r.request().method()==="POST").then(async response=>{assert.equal(response.status(),200);return response.json();});
 const [generated]=await Promise.all([responseWait,page.getByRole("button",{name:"Generuj zestaw",exact:true}).click()]);assert.equal(generated.questions.length,5);assert.equal(generated.provider,"exam");
 await page.getByText("5/5 zadań sprawdzonych matematycznie",{exact:true}).waitFor();
 await page.waitForFunction(()=>document.activeElement?.id==="worksheet-preview");
 checks.push("quick preset generates 5 validated exam tasks and focuses preview");
 await page.getByLabel("Tryb generatora",{exact:true}).selectOption("curriculum");
 await page.waitForFunction(()=>document.querySelectorAll('[role="group"][aria-label="Tematy zadań"] input[type="checkbox"]').length===114);
 await page.getByRole("button",{name:/Przekrój działów/}).click();assert.equal(await page.getByLabel("Liczba zadań",{exact:true}).inputValue(),"30");assert.equal(await page.getByLabel("Planowany czas (min)",{exact:true}).inputValue(),"120");
 checks.push("both generator modes and preset parameters");
 await page.goto("/zrodla-cke");await page.getByRole("status").filter({hasText:"Znaleziono dokumentów"}).waitFor();
 const all=await (await context.request.get(base+"/api/cke/sources")).json();assert.equal(all.total,79);
 await screenshot("cke");
 console.log("STUDIO: filter year"); await page.getByLabel("Rok dokumentu",{exact:true}).fill("2003");
 console.log("STUDIO: year filled"); const filterWait=page.waitForResponse(r=>r.url().includes("/api/cke/sources?")&&r.url().includes("year=2003"));
 await page.getByRole("button",{name:"Szukaj źródeł",exact:true}).click();console.log("STUDIO: search clicked"); const filterResponse=await filterWait;console.log("STUDIO: response "+filterResponse.status());assert.equal(filterResponse.status(),200,"Historical year filter must succeed");const filtered=await filterResponse.json();console.log("STUDIO: total "+filtered.total);assert.equal(filtered.total,4);assert.ok(filtered.items.every(r=>r.year===2003&&r.formula==="2002"));
 await page.getByRole("status").filter({hasText:"Znaleziono dokumentów: 4"}).waitFor();
 console.log("STUDIO: filtered results"); for(const href of await page.getByRole("link",{name:"Otwórz PDF u źródła ↗",exact:true}).evaluateAll(els=>els.map(e=>e.href)))assert.equal(new URL(href).protocol,"https:");
 console.log("STUDIO: history"); await page.getByRole("button",{name:"Pokaż historię wersji",exact:true}).first().click();await page.getByRole("heading",{name:"Historia wersji — 1",exact:true}).waitFor();
 console.log("STUDIO: reset filters"); const resetWait=page.waitForResponse(r=>new URL(r.url()).pathname==="/api/cke/sources"&&!new URL(r.url()).searchParams.has("year"));await page.getByRole("button",{name:"Wyczyść filtry",exact:true}).click();await resetWait;
 await page.getByRole("button",{name:"Następna",exact:true}).click();await page.getByText("Strona 2 z 8",{exact:true}).waitFor();
 checks.push("79 actual catalogue records, historical filter, official links, history, pagination");
 console.log("STUDIO: route screenshots"); for(const [name,path] of [["students","/uczniowie"],["materials","/materialy"],["teaching","/program-nauki"],["settings","/ustawienia"]]){
  await page.goto(path);await page.locator("main h1").first().waitFor();console.log("STUDIO: "+name);await noOverflow(name);await screenshot(name);
 }
 await page.setViewportSize({width:390,height:844});
 console.log("STUDIO: route screenshots"); for(const [name,path] of [["dashboard","/"],["generator","/generator"],["cke","/zrodla-cke"],["students","/uczniowie"],["materials","/materialy"],["teaching","/program-nauki"],["settings","/ustawienia"]]){
  await page.goto(path);await page.locator("main h1").first().waitFor();
  if(name==="generator")await page.getByRole("group",{name:"Tematy zadań"}).getByRole("checkbox").first().waitFor();
  if(name==="cke")await page.getByRole("status").filter({hasText:"Znaleziono dokumentów"}).waitFor();
  console.log("STUDIO: mobile "+name);await noOverflow("mobile "+name);await screenshot("mobile-"+name);
 }
 await page.getByRole("button",{name:"Menu",exact:true}).click();assert.equal(await page.getByRole("button",{name:"Menu",exact:true}).getAttribute("aria-expanded"),"true");
 await page.getByRole("navigation",{name:"Nawigacja główna",exact:true}).getByRole("link",{name:"Generator",exact:true}).click();await page.waitForURL(base+"/generator");assert.equal(await page.getByRole("button",{name:"Menu",exact:true}).getAttribute("aria-expanded"),"false");
 checks.push("seven teacher routes desktop/mobile and mobile navigation");
 assert.deepEqual(errors,[]);assert.deepEqual(forbidden,[]);
 await writeFile(join(output,"studio.json"),JSON.stringify({status:"PASS",checks,consoleErrors:errors,forbiddenRequests:forbidden,sourceCount:79},null,2));
 console.log("STUDIO BROWSER PASS: "+checks.join("; "));
} catch(error){console.error(error);await writeFile(join(output,"studio-failure.txt"),String(error));if(page){try{await page.screenshot({path:join(output,"studio-failure.png"),fullPage:false,timeout:5000});}catch{console.error("Failure screenshot unavailable");}}throw error;}finally{clearTimeout(watchdog);await browser.close();}