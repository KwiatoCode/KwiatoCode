import assert from "node:assert/strict";
import {writeFile,readFile} from "node:fs/promises";
import {join} from "node:path";
import {chromium} from "../pdf/node_modules/playwright-core/index.mjs";
if(process.env.AGENTAI_ACCEPTANCE!=="1"||process.env.AGENTAI_REPORT_DIR!=="/out")throw Error("Isolated acceptance only");
const base="https://tutor.example.test",output="/out",errors=[],forbidden=[],checks=[];
const watchdog=setTimeout(()=>{console.error("BANK overall deadline exceeded");process.exit(1);},240000);watchdog.unref();
const browser=await chromium.launch({headless:true,args:["--no-sandbox"]});let page;
try{
 const context=await browser.newContext({baseURL:base,ignoreHTTPSErrors:true,viewport:{width:1440,height:1060}});context.setDefaultTimeout(20000);
 await context.route("**/*",async route=>{const r=route.request(),u=new URL(r.url());if(u.origin!==base||r.method()==="POST"&&u.pathname.startsWith("/api/ai/")){forbidden.push(u.pathname);await route.abort();}else await route.continue();});
 page=await context.newPage();page.on("pageerror",e=>errors.push(e.message));
 async function shot(name){await page.screenshot({path:join(output,"bank-"+name+".png"),fullPage:false});}
 async function json(path){const r=await context.request.get(base+path);assert.equal(r.status(),200,path);return r.json();}
 await page.goto("/logowanie");await page.getByLabel("Login",{exact:true}).fill("teacher");await page.getByLabel("Hasło",{exact:true}).fill("acceptance-password-ONLY");await page.getByRole("button",{name:"Zaloguj",exact:true}).click();await page.waitForURL(base+"/");
 await page.getByRole("navigation",{name:"Nawigacja główna"}).getByRole("link",{name:"Bank zadań CKE",exact:true}).click();
 await page.getByRole("heading",{name:"Bank zadań CKE",exact:true}).waitFor();await page.getByRole("status").filter({hasText:"Znaleziono: 1259"}).waitFor();
 const options=await json("/api/cke-bank/catalog");assert.equal(options.task_count,1259);assert.equal(options.documents.length,76);assert.equal(options.without_rules_count,102);
 await shot("catalog");checks.push("1259 authentic indexed references and 76 source documents");
 const doc=options.documents.find(d=>d.year===2025&&d.formula==="2023"&&d.kind==="ARKUSZ"&&d.session==="maj");assert(doc);
 await page.getByRole("combobox",{name:/^Konkretny arkusz/}).selectOption(doc.id);await page.getByRole("button",{name:"Szukaj w banku",exact:true}).click();await page.getByRole("status").filter({hasText:"Znaleziono: 35"}).waitFor();
 const one=await json("/api/cke-bank/tasks?document="+doc.id),two=await json("/api/cke-bank/tasks?document="+doc.id+"&offset=20");assert.equal(one.total,35);assert.equal([...one.items,...two.items].reduce((n,t)=>n+(t.points??0),0),50);
 await page.getByRole("button",{name:"Następne zadania",exact:true}).click();await page.getByRole("status").filter({hasText:"strona 2 z 2"}).waitFor();await page.getByRole("button",{name:"Poprzednie zadania",exact:true}).click();await page.getByRole("status").filter({hasText:"strona 1 z 2"}).waitFor();
 await page.getByRole("button",{name:"Podgląd zadania "+one.items[0].number,exact:true}).click();let preview=page.getByRole("region",{name:"Podgląd zadania",exact:true});await preview.locator("img").waitFor();await preview.locator("img").evaluate(img=>img.decode());assert(await preview.locator("img").evaluate(img=>img.naturalWidth>1000));await shot("preview");
 await preview.getByRole("button",{name:"Zasady oceniania",exact:true}).first().click();await preview.locator("img").evaluate(img=>img.decode());assert((await preview.locator("img").getAttribute("src")).includes(one.items[0].rules[0]));await preview.getByRole("button",{name:"Zamknij podgląd",exact:true}).click();
 checks.push("2025 basic paper: 35 entries and 50 indexed points, pagination, original diagrams and marking document");
 const allMaterials=await json("/api/materials");
 await page.getByRole("button",{name:"Dodaj do zestawu",exact:true}).first().click();await page.getByRole("button",{name:"Dodaj do zestawu",exact:true}).first().click();
 await page.getByLabel("Tytuł zestawu",{exact:true}).fill("CKE ACCEPTANCE — dwa zadania");
 await page.getByRole("button",{name:"Zapisz zestaw CKE",exact:true}).click();const open=page.getByRole("link",{name:"Otwórz zapisany zestaw",exact:true});await open.waitFor();const href=await open.getAttribute("href"),id=href.split("/").at(-1);await open.click();await page.getByRole("heading",{name:"CKE ACCEPTANCE — dwa zadania",exact:true}).waitFor();
 let saved=await json("/api/cke-bank/sets/"+id);assert.equal(saved.status,"DRAFT");assert.equal(saved.math_status,"NOT_EVALUATED");assert.equal((await context.request.get(base+"/api/cke-bank-export/"+id+"/student")).status(),409);
 assert.equal((await json("/api/materials")).total,allMaterials.total);
 await page.reload();await page.getByRole("heading",{name:"CKE ACCEPTANCE — dwa zadania",exact:true}).waitFor();
 await page.getByRole("checkbox").check();await page.getByRole("button",{name:"Zatwierdź dobór zestawu",exact:true}).click();await page.getByRole("heading",{name:"Wydania do pobrania",exact:true}).waitFor();
 saved=await json("/api/cke-bank/sets/"+id);assert.equal(saved.status,"READY");assert.equal(saved.math_status,"NOT_EVALUATED");
 const approvals=await Promise.all([1,2].map(()=>context.request.post(base+"/api/cke-bank/sets/"+id+"/approve",{headers:{Origin:base},data:{confirmed:true,expected_hash:saved.review_hash}})));
 for(const r of approvals){assert.equal(r.status(),200);assert.equal((await r.json()).content.approval.approved_at,saved.content.approval.approved_at);}
 const pupil=await json("/api/cke-bank/sets/"+id+"/edition/student"),teacher=await json("/api/cke-bank/sets/"+id+"/edition/teacher");assert(pupil.pages.every(p=>p.kind==="ARKUSZ"));assert(teacher.pages.some(p=>p.kind==="ZASADY"));
 for(const [audience,label]of [["student","ucznia"],["teacher","nauczyciela"]]){
  for(const format of ["HTML","PDF"]){console.log("BANK export "+audience+" "+format);const waiting=page.waitForEvent("download",{timeout:140000});await page.getByRole("button",{name:`Pobierz ${format} ${label}`,exact:true}).click();const download=await waiting;assert.equal(await download.failure(),null);const data=await readFile(await download.path());assert(data.length>1000);if(format==="PDF")assert.equal(data.subarray(0,5).toString(),"%PDF-");else{const html=data.toString("utf8");assert(html.includes("data:image/jpeg;base64,"));if(audience==="student"){assert(!html.includes("NOT_EVALUATED"));assert(!html.includes("Wydanie nauczyciela"));}}await download.saveAs(join(output,`bank-${audience}.${format.toLowerCase()}`));}
 }
 await shot("approved");checks.push("persistent owner set, separate teacher approval, idempotent PostgreSQL approval, student/teacher HTML and PDF");
 await page.setViewportSize({width:390,height:844});await page.goto("/bank-cke");await page.getByRole("status").filter({hasText:"Znaleziono: 1259"}).waitFor();assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1),false);await shot("mobile");await page.getByRole("button",{name:"Moje zestawy CKE",exact:true}).click();await page.getByRole("heading",{name:"CKE ACCEPTANCE — dwa zadania",exact:true}).waitFor();await shot("mobile-sets");checks.push("mobile bank, saved set list and no horizontal overflow");
 const other=await browser.newContext({baseURL:base,ignoreHTTPSErrors:true});const login=await other.request.post(base+"/api/auth/login",{headers:{Origin:base},data:{username:"other",password:"acceptance-password-ONLY"}});assert.equal(login.status(),200);
 for(const path of ["/api/cke-bank/catalog","/api/cke-bank/pages/"+doc.id+"/1","/api/cke-bank/sets/"+id,"/api/cke-bank-export/"+id+"/teacher"]){assert.equal((await other.request.get(base+path)).status(),403,path);}
 await other.close();checks.push("student cannot read teacher bank, originals, saved sets or teacher exports");
 assert.deepEqual(errors,[]);assert.deepEqual(forbidden,[]);await context.storageState({path:join(output,"bank-teacher-session.json")});await writeFile(join(output,"bank.json"),JSON.stringify({status:"PASS",checks,catalog_hash:options.catalog_hash,task_count:options.task_count,student_pages:pupil.pages.length,teacher_pages:teacher.pages.length,console_errors:errors,forbidden_requests:forbidden},null,2));console.log("BANK BROWSER PASS: "+checks.join("; "));
}catch(error){console.error(error);await writeFile(join(output,"bank-failure.txt"),String(error));if(page)try{await page.screenshot({path:join(output,"bank-failure.png"),timeout:5000});}catch{console.error("Failure screenshot unavailable");}throw error;}finally{clearTimeout(watchdog);await browser.close();}
