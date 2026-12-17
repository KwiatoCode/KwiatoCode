/** Presentation only: bounded grammar, escaped text fallback, no evaluation or external assets. */
export const escapeText=(text:string)=>text.replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]!));
type Token={value:string;start:number;end:number};
type Node={html:string;kind:string;special:boolean;end:number;inner?:string};
const row=(html:string)=>`<mrow>${html}</mrow>`;
const mo=(value:string)=>`<mo>${escapeText(value)}</mo>`;
const supMap:Record<string,string>={"⁰":"0","¹":"1","²":"2","³":"3","⁴":"4","⁵":"5","⁶":"6","⁷":"7","⁸":"8","⁹":"9","⁻":"−","⁺":"+"};
const subMap:Record<string,string>={"₀":"0","₁":"1","₂":"2","₃":"3","₄":"4","₅":"5","₆":"6","₇":"7","₈":"8","₉":"9","ₙ":"n","ₖ":"k"};
const identifier=(s:string)=>/^[a-zA-Zαβγδπθ]$/.test(s)||["ax","bx","mx","kx","xy","ab","sin","cos","tg","ctg","log","ln"].includes(s);
function tokens(text:string):Token[]{return [...text.matchAll(/\d+(?:[.,]\d+)?|(?:(?![ₙₖ])\p{L})+|>=|<=|[⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺]+|[₀₁₂₃₄₅₆₇₈₉ₙₖ]+|[^\s]/gu)].map(m=>({value:m[0],start:m.index,end:m.index+m[0].length}));}
class Parser{
 index:number;depth=0;operands=0;
 constructor(readonly list:Token[],start:number){this.index=start;}
 peek(){return this.list[this.index]?.value??"";}
 take(){return this.list[this.index++];}
 node(html:string,kind:string,special=false,inner?:string):Node{return {html,kind,special,end:this.list[this.index-1].end,inner};}
 primary():Node{
  if(++this.depth>24||++this.operands>128)throw Error("Depth");
  const t=this.take();if(!t)throw Error("Missing operand");
  let value:Node;
  if(/^\d/.test(t.value))value=this.node(`<mn>${escapeText(t.value)}</mn>`,"number");
  else if(identifier(t.value))value=this.node(`<mi${t.value.length>2?' mathvariant="normal"':""}>${escapeText(t.value)}</mi>`,"identifier");
  else if(t.value==="("){
   const inside=this.expression();if(this.peek()!==")")throw Error("Unclosed group");this.take();
   value=this.node(row(mo("(")+inside.html+mo(")")),"group",inside.special,inside.html);
  }else if(t.value==="√"){
   const inside=this.power();value=this.node(`<msqrt>${inside.inner??inside.html}</msqrt>`,"root",true);
  }else throw Error("Unsupported operand");
  this.depth--;return value;
 }
 power():Node{
  let value=this.primary();
  while(this.peek()==="_"||/^[₀₁₂₃₄₅₆₇₈₉ₙₖ]+$/.test(this.peek())){
   const op=this.take().value;
   const sub=op==="_"?this.primary():this.node(`<mn>${[...op].map(c=>subMap[c]).join("")}</mn>`,"number");
   value=this.node(`<msub>${value.html}${sub.inner??sub.html}</msub>`,"subscript",true);
  }
  if(this.peek()==="^"){
   this.take();const exponent=this.unary();value=this.node(`<msup>${value.html}${exponent.inner??exponent.html}</msup>`,"power",true);
  }else if(/^[⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺]+$/.test(this.peek())){
   const op=this.take().value;value=this.node(`<msup>${value.html}<mn>${[...op].map(c=>supMap[c]).join("")}</mn></msup>`,"power",true);
  }
  return value;
 }
 unary():Node{if(["-","−","+"].includes(this.peek())){const op=this.take().value;const value=this.power();return this.node(row(mo(op==="-"?"−":op)+value.html),"signed",value.special);}return this.power();}
 product():Node{
  let value=this.unary();
  while(true){
   const op=this.peek(),next=this.list[this.index];
   const implicit=next&&next.start===value.end&&(identifier(op)||op==="("||op==="√");
   if(!["/","·","*","×","÷"].includes(op)&&!implicit)break;
   if(!implicit)this.take();
   const rhs=this.unary();
   // Ambiguous unparenthesized division followed immediately by a variable stays literal.
   const after=this.list[this.index];
   if(op==="/"&&after&&after.start===rhs.end&&(identifier(after.value)||after.value==="("))throw Error("Ambiguous division");
   value=this.node(op==="/"?`<mfrac>${value.inner??value.html}${rhs.inner??rhs.html}</mfrac>`:row(value.html+(implicit?"":mo(op==="*"?"·":op))+rhs.html),op==="/"?"fraction":"product",true);
  }
  return value;
 }
 sum():Node{let value=this.product();while(["+","-","−"].includes(this.peek())){const op=this.take().value;const rhs=this.product();value=this.node(row(value.html+mo(op==="-"?"−":op)+rhs.html),"sum",true);}return value;}
 expression():Node{let value=this.sum();while(["=","<",">","≤","≥","<=",">=","≈"].includes(this.peek())){const op=this.take().value;const rhs=this.sum();value=this.node(row(value.html+mo(op==="<="?"≤":op===">="?"≥":op)+rhs.html),"relation",true);}return value;}
}
export function inlineMath(text:string):string{
 if(text.length>12000)return escapeText(text);
 const list=tokens(text);if(list.length>2500)return escapeText(text);
 let result="",position=0,index=0;
 while(index<list.length){
  const token=list[index],parser=new Parser(list,index);
  try{
   const value=parser.expression();const end=list[parser.index-1].end;
   const original=text.slice(token.start,end);
   if(value.special&&original.length<=600){
    result+=escapeText(text.slice(position,token.start))+`<math xmlns="http://www.w3.org/1998/Math/MathML" display="inline" aria-label="${escapeText(original)}">${value.html}</math>`;
    position=end;index=parser.index;continue;
   }
  }catch{
   // Do not partially transform an unsupported mathematical island.
   if(parser.index>index+1){index=parser.index;continue;}
  }
  index++;
 }
 return result+escapeText(text.slice(position));
}
/** Preserve paragraph order; only a complete A-D block becomes a list of answer choices. */
export function statementHtml(text:string):string{
 const lines=text.split(/\r?\n/);let result="";
 for(let i=0;i<lines.length;i++){
  if(/^A\.\s+/.test(lines[i])&&["B","C","D"].every((letter,n)=>new RegExp(`^${letter}\\.\\s+`).test(lines[i+n+1]??""))){
   result+='<div class="exam-choices" role="list" aria-label="Odpowiedzi do wyboru">';
   for(let n=0;n<4;n++){const line=lines[i+n];result+=`<div class="exam-choice" role="listitem"><strong>${line[0]}.</strong><span>${inlineMath(line.slice(3))}</span></div>`;}
   result+='</div>';i+=3;
  }else result+=`<p class="exam-line">${inlineMath(lines[i])||"<br>"}</p>`;
 }
 return result;
}
export const mathStyle=`
.math-copy{white-space:pre-wrap;overflow-wrap:anywhere;font-weight:400}
math{font-family:"AgentAI Math","Cambria Math","STIX Two Math","DejaVu Math TeX Gyre",math;font-size:1.12em;math-style:normal;max-width:100%;vertical-align:middle}
.exam-statement{font-family:Georgia,"Times New Roman",serif;font-size:20px;line-height:1.85;color:#18251f;font-weight:400;letter-spacing:normal;overflow-wrap:anywhere}
.exam-line{margin:0 0 .9em;white-space:pre-wrap}.exam-line:last-child{margin-bottom:0}
.exam-choices{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px 30px;margin:22px 0;break-inside:avoid}
.exam-choice{display:flex;align-items:baseline;gap:14px;min-width:0;padding:8px 0;font-weight:400}.exam-choice>span{min-width:0;overflow-wrap:anywhere}.exam-choice strong{font-family:Arial,sans-serif;font-size:.8em}
@media(max-width:500px){.exam-statement{font-size:19px}.exam-choices{grid-template-columns:minmax(0,1fr);gap:8px}.exam-choice{padding:5px 0}}
`;
