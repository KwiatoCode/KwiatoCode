import assert from 'node:assert/strict';
import {readFileSync,writeFileSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import {chromium} from '../pdf/node_modules/playwright-core/index.mjs';
import {loadStage5} from '../tests/load-stage5.mjs';
if(process.env.AGENTAI_ACCEPTANCE!=='1'||process.env.AGENTAI_REPORT_DIR!=='/out')throw Error('Offline synthetic QA only');
const {pdfMarkup}=await loadStage5('src/lib/editions/pdf-markup.ts');
const {renderEdition}=await loadStage5('src/lib/editions/render.ts');
const {renderPdf}=await loadStage5('src/lib/server/pdf-process.ts');
const statements=[
 'Oblicz wartość wyrażenia 1/3 + 1/4.\nA. 1/7\nB. 7/12\nC. 2/7\nD. 1/12',
 'Oblicz wartość wyrażenia 2^(-3) + √(81/16).',
 'Ciąg geometryczny ma pierwszy wyraz a₁ = 3 i iloraz q = 2. Oblicz a₄.',
 'Rozwiąż równanie (2x + 1)/3 = 5. Zapisz obliczenia.'
];
const answers=['B','19/8','a₄ = 24','x = 7'];
const solutions=['1/3 + 1/4 = 4/12 + 3/12 = 7/12','2^(-3) + √(81/16) = 1/8 + 9/4 = 19/8','a₄ = 3·2^3 = 24','2x + 1 = 15; x = 7'];
const browser=await chromium.launch({headless:true,args:['--no-sandbox']});
const checks=[];
try{
 const context=await browser.newContext({javaScriptEnabled:false,offline:true,viewport:{width:1240,height:1100}});
 await context.route('**/*',route=>route.abort());
 const page=await context.newPage();
 for(const audience of ['student','teacher']){
  const edition=JSON.parse(readFileSync(`tests/fixtures/edition-${audience}.json`,'utf8'));
  edition.title='Matematyka — czytelny zapis zadań';edition.total_points=8;
  edition.instructions='Rozwiąż zadania. W zadaniu 1 wybierz jedną odpowiedź. W pozostałych zapisz obliczenia.';
  edition.questions=statements.map((statement,index)=>({number:index+1,points:2,statement,...(audience==='teacher'?{answer:answers[index],solution_steps:[solutions[index]],scoring_rubric:[{points:2,criterion:'Poprawna metoda i wynik.'}]}:{})}));
  const html=renderEdition(edition);
  if(audience==='student')assert.doesNotMatch(html,/19\/8|a₄ = 24|x = 7|class="answer"/);
  writeFileSync(`/out/typography-${audience}.html`,html);
  await page.setContent(html);await page.evaluate(()=>document.fonts.ready);
  assert(await page.evaluate(()=>[...document.fonts].some(font=>font.family==='AgentAI Math'&&font.status==='loaded')),'Bundled math font must load offline');
  assert.equal(await page.locator('.exam-choice').count(),4);
  assert(await page.locator('msqrt').count()>0);assert(await page.locator('msup').count()>0);assert(await page.locator('msub').count()>0);
  for(const frac of await page.locator('mfrac').all()){
   const good=await frac.evaluate(el=>{const a=el.children[0].getBoundingClientRect(),b=el.children[1].getBoundingClientRect();return a.width>0&&b.width>0&&a.bottom<=b.top+1;});
   assert(good,'Numerator must appear above denominator');
  }
  for(const power of await page.locator('msup').all())assert(await power.evaluate(el=>el.children[1].getBoundingClientRect().top<el.children[0].getBoundingClientRect().top),'Superscript must be raised');
  await page.screenshot({path:`/out/typography-${audience}-desktop.png`,fullPage:true});
  await page.setViewportSize({width:390,height:844});
  assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'Mobile overflow');
  await page.screenshot({path:`/out/typography-${audience}-mobile.png`,fullPage:true});
  await page.setViewportSize({width:1240,height:1100});
  const pdf=await renderPdf(pdfMarkup(edition),audience);writeFileSync(`/out/typography-${audience}.pdf`,pdf);
  const pdfText=execFileSync('pdftotext',['-layout','-','-'],{input:Buffer.from(pdf),encoding:'utf8'});
  assert.doesNotMatch(pdfText,/\uFFFD/);for(let n=1;n<=4;n++)assert(pdfText.includes(`Zadanie ${n}`));
  execFileSync('pdftoppm',['-scale-to','1500','-png',`/out/typography-${audience}.pdf`,`/out/typography-${audience}-page`]);
  checks.push(`${audience}: fraction geometry, superscripts, roots, subscripts, A-D, mobile overflow, PDF task presence`);
 }
 writeFileSync('/out/typography-print.json',JSON.stringify({status:'PASS',checks,synthetic:true,network:false},null,2));
 console.log('TYPOGRAPHY PRINT PASS: '+checks.join('; '));
}finally{await browser.close();}