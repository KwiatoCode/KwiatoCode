// Offline preprocessing only. Runtime serves previously checked immutable images.
import {readFile,mkdir,readdir,rename} from "node:fs/promises";
import {execFile} from "node:child_process";
import {promisify} from "node:util";
const run=promisify(execFile),root="/bank";
if(process.env.AGENTAI_BANK_BUILD!=="1")throw Error("Offline build only");
const plan=JSON.parse(await readFile(root+"/render-plan.json","utf8"));
if(!Array.isArray(plan)||plan.length>2000)throw Error("Invalid plan");
for(const doc of plan){
 if(!/^[a-f0-9]{64}$/.test(doc.id)||!Number.isInteger(doc.pages)||doc.pages<1||doc.pages>150)throw Error("Invalid document");
 const dir=root+"/pages/"+doc.id;await mkdir(dir,{recursive:true});
 const info=await run("pdfinfo",[root+"/pdf/"+doc.id+".pdf"],{timeout:10000,maxBuffer:100000});
 const actual=Number(info.stdout.match(/^Pages:\s+(\d+)$/m)?.[1]);if(!Number.isInteger(actual)||actual<1||actual>150)throw Error("Invalid physical page count");
 const existing=(await readdir(dir)).filter(n=>/^[1-9][0-9]*\.jpg$/.test(n));
 if(existing.length===actual&&Array.from({length:actual},(_,i)=>`${i+1}.jpg`).every(n=>existing.includes(n))){console.log("Already rendered "+doc.id.slice(0,12)+": "+existing.length);continue;}
 await run("pdftoppm",["-jpeg","-jpegopt","quality=85","-scale-to","1754",root+"/pdf/"+doc.id+".pdf",dir+"/page"],{timeout:120000,maxBuffer:1000000});
 const pages=(await readdir(dir)).filter(n=>/^page-\d+\.jpg$/.test(n));
 if(pages.length!==actual||pages.length<doc.pages||pages.length>150)throw Error("Page count mismatch");
 if(pages.length!==doc.pages)console.log("Trailing blank pages retained: "+doc.id+" indexed="+doc.pages+" physical="+pages.length);
 for(const name of pages)await rename(dir+"/"+name,dir+"/"+Number(name.match(/\d+/)[0])+".jpg");
 console.log("Rendered "+doc.id.slice(0,12)+": "+pages.length+" pages");
}
