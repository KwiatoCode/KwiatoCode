import {inlineMath,statementHtml} from "@/lib/math-text";
export function MathText({text}:{text:string}){return <span className="math-copy" dangerouslySetInnerHTML={{__html:inlineMath(text)}}/>;}
export function TaskStatement({text,className=""}:{text:string;className?:string}){return <div className={`exam-statement ${className}`} data-plain-text={text} dangerouslySetInnerHTML={{__html:statementHtml(text)}}/>;}
