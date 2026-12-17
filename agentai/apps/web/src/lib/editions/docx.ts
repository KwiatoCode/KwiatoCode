import type { Edition } from "../edition-contract";
import { readEdition, type Audience } from "../edition-validate";
import { examScoringNote } from "./render";

const word = "http://schemas.openxmlformats.org/wordprocessingml/2006/main";
const rel = "http://schemas.openxmlformats.org/package/2006/relationships";
const office = "http://schemas.openxmlformats.org/officeDocument/2006/relationships";
const xml = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>';
export const docxMime = "application/vnd.openxmlformats-officedocument.wordprocessingml.document";

function escape(value: string): string {
  for (const character of value) {
    const code = character.codePointAt(0)!;
    if (!(code === 9 || code === 10 || code === 13 || code >= 32 && code <= 0xd7ff ||
          code >= 0xe000 && code <= 0xfffd || code >= 0x10000 && code <= 0x10ffff)) throw Error("Invalid XML text");
  }
  return value.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&apos;");
}
function paragraph(text: string, style = "Normal", extra = ""): string {
  const lines = escape(text).split(/\r\n|\r|\n/);
  const runs = lines.map((line) => `<w:t xml:space="preserve">${line}</w:t>`).join("<w:br/>");
  return `<w:p><w:pPr><w:pStyle w:val="${style}"/>${extra}</w:pPr><w:r>${runs}</w:r></w:p>`;
}
function crc32(data: Uint8Array): number {
  let crc = 0xffffffff;
  for (const byte of data) {
    crc ^= byte;
    for (let bit = 0; bit < 8; bit++) crc = (crc >>> 1) ^ ((crc & 1) ? 0xedb88320 : 0);
  }
  return (crc ^ 0xffffffff) >>> 0;
}
// Bounded, deterministic ZIP STORE writer. Only fixed package part names are accepted here.
function archive(parts: Record<string, string>): Uint8Array {
  const files: Buffer[] = [], directory: Buffer[] = [];
  let offset = 0;
  for (const [path, source] of Object.entries(parts)) {
    const name = Buffer.from(path), data = Buffer.from(xml + source), crc = crc32(data);
    const local = Buffer.alloc(30);
    local.writeUInt32LE(0x04034b50, 0); local.writeUInt16LE(20, 4);
    local.writeUInt16LE(0x800, 6); local.writeUInt16LE(33, 12); // 1980-01-01
    local.writeUInt32LE(crc, 14); local.writeUInt32LE(data.length, 18); local.writeUInt32LE(data.length, 22);
    local.writeUInt16LE(name.length, 26);
    files.push(local, name, data);
    const central = Buffer.alloc(46);
    central.writeUInt32LE(0x02014b50, 0); central.writeUInt16LE(20, 4); central.writeUInt16LE(20, 6);
    central.writeUInt16LE(0x800, 8); central.writeUInt16LE(33, 14);
    central.writeUInt32LE(crc, 16); central.writeUInt32LE(data.length, 20); central.writeUInt32LE(data.length, 24);
    central.writeUInt16LE(name.length, 28); central.writeUInt32LE(offset, 42);
    directory.push(central, name); offset += local.length + name.length + data.length;
  }
  const central = Buffer.concat(directory), end = Buffer.alloc(22), count = Object.keys(parts).length;
  end.writeUInt32LE(0x06054b50, 0); end.writeUInt16LE(count, 8); end.writeUInt16LE(count, 10);
  end.writeUInt32LE(central.length, 12); end.writeUInt32LE(offset, 16);
  const result = Buffer.concat([...files, central, end]);
  if (result.length > 1_000_000) throw Error("Document too large");
  return new Uint8Array(result);
}

export function renderDocx(value: Edition, id: string, audience: Audience): Uint8Array {
  // Revalidate even callers outside HTTP: a teacher projection cannot enter a student document.
  const edition = readEdition(value, id, audience), teacher = edition.audience === "TEACHER";
  let body = paragraph("AgentAI Korepetycje", "Small") +
    paragraph(teacher ? "Wersja nauczyciela z rozwiązaniami" : "Wersja ucznia", "Subtitle") +
    paragraph(edition.title, "Title") +
    paragraph(`Zadania: ${edition.questions.length}   Punkty: ${edition.total_points}   Czas: ${edition.duration_minutes} min`, "Small") +
    paragraph(edition.instructions);
  const scoringNote = examScoringNote(edition);
  if (scoringNote) body += paragraph(scoringNote, "Small");
  if (!teacher) body += paragraph("Imię lub pseudonim: .....................................   Data: ..................", "Small");
  for (const question of edition.questions) {
    const pageBreak = question.number > 1 && (teacher || question.number % 2 === 1) ? '<w:pageBreakBefore/>' : "";
    body += paragraph(`Zadanie ${question.number}    ${question.points} pkt`, "Heading1", pageBreak) + paragraph(question.statement);
    if (teacher && "answer" in question) {
      body += paragraph(`Odpowiedź: ${question.answer}`, "Answer");
      for (const [index, step] of question.solution_steps.entries()) body += paragraph(`${index + 1}. ${step}`);
      body += paragraph("Propozycja punktacji", "Heading2");
      for (const rule of question.scoring_rubric) body += paragraph(`${rule.points} pkt — ${rule.criterion}`);
    } else {
      body += paragraph("Miejsce na obliczenia", "Small");
      for (let line = 0; line < Math.max(4, question.points * 2); line++) body += paragraph("................................................................................................", "Workspace");
      body += paragraph("Odpowiedź: ..................................................................................");
    }
  }
  body += paragraph("Materiał autorski. Nie jest oficjalnym arkuszem CKE. Zmiany w pobranym DOCX wymagają ponownego sprawdzenia przez nauczyciela.", "Small");
  body += '<w:sectPr><w:footerReference w:type="default" r:id="footer"/><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" w:header="567" w:footer="567" w:gutter="0"/></w:sectPr>';
  const style = (id: string, name: string, size: number, bold: boolean, spacing: number, keep = false) =>
    `<w:style w:type="paragraph" w:styleId="${id}"><w:name w:val="${name}"/><w:basedOn w:val="Normal"/><w:pPr>${keep ? '<w:keepNext/>' : ''}<w:spacing w:before="${spacing}" w:after="100"/></w:pPr><w:rPr>${bold ? '<w:b/>' : ''}<w:color w:val="000000"/><w:sz w:val="${size}"/></w:rPr></w:style>`;
  return archive({
    "[Content_Types].xml": '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/><Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/></Types>',
    "_rels/.rels": `<Relationships xmlns="${rel}"><Relationship Id="document" Type="${office}/officeDocument" Target="word/document.xml"/></Relationships>`,
    "word/document.xml": `<w:document xmlns:w="${word}" xmlns:r="${office}"><w:body>${body}</w:body></w:document>`,
    "word/_rels/document.xml.rels": `<Relationships xmlns="${rel}"><Relationship Id="styles" Type="${office}/styles" Target="styles.xml"/><Relationship Id="footer" Type="${office}/footer" Target="footer1.xml"/></Relationships>`,
    "word/styles.xml": `<w:styles xmlns:w="${word}"><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Liberation Sans" w:hAnsi="Liberation Sans"/><w:color w:val="000000"/><w:sz w:val="22"/><w:lang w:val="pl-PL"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="120" w:line="276" w:lineRule="auto"/><w:widowControl/></w:pPr></w:pPrDefault></w:docDefaults><w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>${style("Title", "Title", 36, true, 120, true)}${style("Subtitle", "Subtitle", 24, true, 60, true)}${style("Heading1", "heading 1", 28, true, 220, true)}${style("Heading2", "heading 2", 23, true, 180, true)}${style("Small", "Small", 18, false, 40)}${style("Answer", "Answer", 24, true, 80)}${style("Workspace", "Workspace", 22, false, 100)}</w:styles>`,
    "word/footer1.xml": `<w:ftr xmlns:w="${word}"><w:p><w:pPr><w:jc w:val="center"/></w:pPr><w:r><w:t>AgentAI Korepetycje · ${teacher ? 'nauczyciel' : 'uczeń'} · </w:t></w:r><w:fldSimple w:instr="PAGE"><w:r><w:t>1</w:t></w:r></w:fldSimple></w:p></w:ftr>`,
  });
}
