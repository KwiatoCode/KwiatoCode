import {chromium} from "playwright-core";
let raw="";
for await(const part of process.stdin){raw+=part.toString("utf8");if(Buffer.byteLength(raw)>45000000)process.exit(1);}
const {html}=JSON.parse(raw);
if(typeof html!=="string"||!html.startsWith("<!doctype html>"))process.exit(1);
const browser=await chromium.launch({headless:true,timeout:15000});
try{
 const context=await browser.newContext({javaScriptEnabled:false,offline:true,serviceWorkers:"block",acceptDownloads:false});
 await context.route("**/*",route=>route.abort());
 const page=await context.newPage();await page.setContent(html,{waitUntil:"load",timeout:45000});await page.emulateMedia({media:"print"});
 await page.evaluate(()=>document.fonts.ready);
 if(!await page.evaluate(()=>[...document.images].every(i=>i.complete&&i.naturalWidth>0)))throw Error("Incomplete source images");
 const pdf=await page.pdf({format:"A4",preferCSSPageSize:true,printBackground:true,tagged:true,outline:false});
 if(pdf.length>25000000)throw Error("PDF too large");process.stdout.write(pdf);
}finally{await browser.close();}
