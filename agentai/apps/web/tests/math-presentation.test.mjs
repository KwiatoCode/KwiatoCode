import test from "node:test";
import assert from "node:assert/strict";
import {loadStage5} from "./load-stage5.mjs";
const {inlineMath,statementHtml}=await loadStage5("src/lib/math-text.ts");
test("fractions, powers, roots and subscripts use native mathematical structure",()=>{
 for(const [input,tag] of [["1/3 + 1/4","mfrac"],["(x + 13)/2 = -7","mfrac"],["2^(-3)","msup"],["x² + 3x = 0","msup"],["√(16+9)","msqrt"],["a_(k+1)=2a_k+4","msub"],["a₁=2","msub"],["aₙ=3","msub"]])assert(inlineMath(input).includes(`<${tag}>`),input);
});
test("source labels preserve exactly what the author wrote",()=>{const value="Rozwiąż 2x + 3 = 7. Podaj wynik.";const html=inlineMath(value);assert(html.startsWith("Rozwiąż "));assert(html.endsWith(". Podaj wynik."));assert(html.includes('aria-label="2x + 3 = 7"'));assert.equal(inlineMath("Maja ma 3 zeszyty, a Ola ma 5."),"Maja ma 3 zeszyty, a Ola ma 5.");});
test("minus is outside the power and grouped negative base is inside",()=>{const a=inlineMath("-2^2"),b=inlineMath("(-2)^2");assert.match(a,/<mrow><mo>−<\/mo><msup><mn>2<\/mn>/);assert.match(b,/<msup><mrow><mo>\(<\/mo><mrow><mo>−/);});
test("nested fractions and root powers preserve grouping",()=>{const a=inlineMath("a/(b/c)"),b=inlineMath("√(x²+1)");assert.equal((a.match(/<mfrac>/g)||[]).length,2);assert.match(b,/<msqrt>.*<msup>/);assert(!b.includes("<script"));});
test("ambiguous and unsupported expressions remain literal",()=>{assert.equal(inlineMath("1/2x"),"1/2x");assert.equal(inlineMath("(x+2"),"(x+2");assert.equal(inlineMath("\\frac{1}{2}"),"\\frac{1}{2}");});
test("markup, links, entities and scripts are only escaped text",()=>{for(const s of ['<img src=x onerror="alert(1)">','<svg><script>alert(1)</script></svg>','&lt;script&gt;','\\href{https://evil.example}{x}','<math href="javascript:1">']){const html=statementHtml(s);assert(!/<(?:img|svg|script)\b/.test(html));assert(!/<[^>]*\s(?:onerror|href)=["']/.test(html));}assert(inlineMath('<script>').includes('&lt;script&gt;'));});
test("complete choices become four distinct rows while incomplete blocks stay intact",()=>{const html=statementHtml("Oblicz 1/2.\nA. 1/3\nB. 2/3\nC. 3/4\nD. 1\nWybierz jedną odpowiedź.");assert.equal((html.match(/class="exam-choice"/g)||[]).length,4);assert(html.includes("<mfrac>"));assert(!statementHtml("A. 1\nB. 2").includes('class="exam-choices"'));});
test("pathological inputs are bounded and preserve escaped content",()=>{const long="(".repeat(4000)+"x";assert.doesNotThrow(()=>inlineMath(long));assert.equal(inlineMath("x".repeat(13000)),"x".repeat(13000));assert.doesNotThrow(()=>inlineMath("2^".repeat(900)+"2"));});
