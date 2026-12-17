import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { loadStage5 } from "./load-stage5.mjs";

const { readEdition } = await loadStage5("src/lib/edition-validate.ts");
const { renderEdition } = await loadStage5("src/lib/editions/render.ts");
const { renderDocx } = await loadStage5("src/lib/editions/docx.ts");
const { pdfMarkup } = await loadStage5("src/lib/editions/pdf-markup.ts");
const id = "40000000-0000-4000-8000-000000000001";
const instruction = "Rozwiąż zadania. W zadaniach otwartych zapisz obliczenia i uzasadnienia.";
const student = {
  schema_version: "edition-v1", id, title: "Matematyka — zadania maturalne", instructions: instruction,
  audience: "STUDENT", duration_minutes: 45, estimated_minutes: 20, total_points: 6,
  questions: [
    { number: 1, statement: "Wybierz poprawną odpowiedź.\nA. 2\nB. 4\nC. 6\nD. 8", points: 1 },
    { number: 2, statement: "Oceń oba stwierdzenia.\n1. Liczba 8 jest parzysta. P / F\n2. Liczba 9 jest parzysta. P / F", points: 1 },
    { number: 3, statement: "Wyznacz największe pole prostokąta. Zapisz obliczenia i uzasadnienie.", points: 4 },
  ],
};
const teacher = {
  ...student, audience: "TEACHER", title: "Autorski zestaw — rozwiązania",
  questions: student.questions.map((question) => ({
    ...question, answer: "ANSWER_PRIVATE", solution_steps: ["METHOD_PRIVATE\nDrugi wiersz obliczeń."],
    scoring_rubric: Array.from({ length: question.points }, (_, index) => ({ criterion: `RUBRIC_PRIVATE_${index}`, points: 1 })),
  })),
};
function documentXml(bytes) {
  const data = Buffer.from(bytes);
  let offset = 0;
  while (data.readUInt32LE(offset) === 0x04034b50) {
    assert.equal(data.readUInt16LE(offset + 8), 0);
    const size = data.readUInt32LE(offset + 18), nameLength = data.readUInt16LE(offset + 26), extraLength = data.readUInt16LE(offset + 28);
    const name = data.subarray(offset + 30, offset + 30 + nameLength).toString("utf8");
    const start = offset + 30 + nameLength + extraLength;
    if (name === "word/document.xml") return data.subarray(start, start + size).toString("utf8");
    offset = start + size;
  }
  assert.fail("DOCX document part is missing");
}

test("exam editions accept four-point open questions and four separate rubric criteria", () => {
  assert.deepEqual(readEdition(student, id, "student"), student);
  assert.deepEqual(readEdition(teacher, id, "teacher"), teacher);
  assert.equal(teacher.questions[2].scoring_rubric.length, 4);
});

test("HTML and PDF preserve visible ABCD and P/F lines without teacher content", () => {
  for (const markup of [renderEdition(student), pdfMarkup(student)]) {
    assert.match(markup, /white-space:pre-line/);
    assert.match(markup, /A\. 2\nB\. 4\nC\. 6\nD\. 8/);
    assert.match(markup, /1\. Liczba 8 jest parzysta\. P \/ F\n2\. Liczba 9 jest parzysta\. P \/ F/);
    assert.match(markup, /class="workspace workspace-long"/);
    assert.doesNotMatch(markup, /ANSWER_PRIVATE|METHOD_PRIVATE|RUBRIC_PRIVATE|solution_steps|scoring_rubric/);
  }
  assert.match(renderEdition(teacher), /ANSWER_PRIVATE/);
  assert.match(pdfMarkup(teacher), /METHOD_PRIVATE/);
});

test("DOCX emits explicit line breaks for every ABCD/PF line and teacher solution line", () => {
  const xml = documentXml(renderDocx(student, id, "student"));
  assert.match(xml, /A\. 2<\/w:t><w:br\/><w:t xml:space="preserve">B\. 4/);
  assert.match(xml, /P \/ F<\/w:t><w:br\/><w:t xml:space="preserve">2\. Liczba 9/);
  assert.equal((xml.match(/<w:br\/>/g) || []).length, 6);
  assert.doesNotMatch(xml, /ANSWER_PRIVATE|METHOD_PRIVATE|RUBRIC_PRIVATE/);
  assert.equal((xml.match(/w:pStyle w:val="Workspace"/g) || []).length, 16);
  const solutions = documentXml(renderDocx(teacher, id, "teacher"));
  assert.match(solutions, /METHOD_PRIVATE<\/w:t><w:br\/><w:t xml:space="preserve">Drugi wiersz/);
  assert.match(solutions, /RUBRIC_PRIVATE_3/);
});

test("DOCX supports LF, CRLF and CR while escaping markup on both sides", () => {
  const value = structuredClone(student);
  value.questions[0].statement = "<A>&\r\n<B>\r<C>\n<D>";
  const xml = documentXml(renderDocx(value, id, "student"));
  assert.match(xml, /&lt;A&gt;&amp;<\/w:t><w:br\/><w:t xml:space="preserve">&lt;B&gt;/);
  assert.match(xml, /&lt;B&gt;<\/w:t><w:br\/><w:t xml:space="preserve">&lt;C&gt;/);
  assert.match(xml, /&lt;C&gt;<\/w:t><w:br\/><w:t xml:space="preserve">&lt;D&gt;/);
  assert.doesNotMatch(xml, /<A>|<B>|<C>|<D>|\r/);
});

for (const key of ["answer", "solution_steps", "scoring_rubric", "verification_spec", "correct_option", "seed"]) {
  test(`student projection rejects hidden question field ${key}`, () => {
    const value = structuredClone(student);
    value.questions[0][key] = "PRIVATE";
    assert.throws(() => readEdition(value, id, "student"));
    assert.throws(() => renderDocx(value, id, "student"));
  });
}

test("exam documents reject swapped audiences, unknown fields and inconsistent numbering", () => {
  assert.throws(() => readEdition(teacher, id, "student"));
  assert.throws(() => readEdition(student, id, "teacher"));
  assert.throws(() => renderDocx(teacher, id, "student"));
  for (const change of [
    (value) => { value.instructions += " "; },
    (value) => { value.title = "Matematyka — karta pracy"; },
    (value) => { value.questions[0].number = 2; },
    (value) => { value.total_points = 5; },
    (value) => { value.teacher_answer = "PRIVATE"; },
    (value) => { value.questions[0].points = 1.5; },
  ]) {
    const value = structuredClone(student); change(value);
    assert.throws(() => readEdition(value, id, "student"));
  }
});

test("thirty maximum-sized exam questions, 120 points and 360 minutes remain bounded", () => {
  const value = structuredClone(teacher);
  value.questions = Array.from({ length: 30 }, (_, index) => ({
    number: index + 1, statement: "Ż".repeat(1800), points: 4, answer: "ą".repeat(300),
    solution_steps: Array(5).fill("ł".repeat(1500)), scoring_rubric: Array.from({ length: 4 }, () => ({ criterion: "ę".repeat(250), points: 1 })),
  }));
  value.total_points = 120; value.duration_minutes = 180; value.estimated_minutes = 360;
  assert.deepEqual(readEdition(value, id, "teacher"), value);
  const bytes = renderDocx(value, id, "teacher");
  assert(bytes.length > 600_000 && bytes.length < 1_000_000);
  const projection = { ...value, audience: "STUDENT", title: student.title,
    questions: value.questions.map(({ number, statement, points }) => ({ number, statement, points })) };
  assert.deepEqual(readEdition(projection, id, "student"), projection);
  assert.equal((renderEdition(projection).match(/class="task"/g) || []).length, 30);
});

test("exam projection refuses every field limit overflow and invalid rubric sum", () => {
  for (const change of [
    (value) => { value.questions[0].statement = "x".repeat(1801); },
    (value) => { value.questions[0].answer = "x".repeat(301); },
    (value) => { value.questions[0].solution_steps = ["x".repeat(1501)]; },
    (value) => { value.questions[0].solution_steps = Array(6).fill("step"); },
    (value) => { value.questions[0].solution_steps = []; },
    (value) => { value.questions[0].scoring_rubric = Array(5).fill({ criterion: "step", points: 1 }); },
    (value) => { value.questions[0].scoring_rubric = []; },
    (value) => { value.questions[0].scoring_rubric[0].criterion = "x".repeat(251); },
    (value) => { value.questions[0].scoring_rubric[0].points = 3; },
    (value) => { value.questions[0].scoring_rubric[0].points = 2; },
    (value) => { value.questions[0].points = 5; value.total_points = 10; },
    (value) => { value.questions = Array.from({ length: 31 }, (_, index) => ({ ...value.questions[0], number: index + 1 })); value.total_points = 31; },
    (value) => { value.duration_minutes = 181; },
    (value) => { value.duration_minutes = 4; },
    (value) => { value.estimated_minutes = 361; },
    (value) => { value.estimated_minutes = 0; },
    (value) => { value.total_points = 121; },
    (value) => { value.total_points = 0; },
  ]) {
    const value = structuredClone(teacher); change(value);
    assert.throws(() => readEdition(value, id, "teacher"));
    assert.throws(() => renderDocx(value, id, "teacher"));
  }
});

test("legacy equation editions keep their old limits and single-line DOCX structure", () => {
  const value = JSON.parse(readFileSync("tests/fixtures/edition-teacher.json", "utf8"));
  assert.deepEqual(readEdition(value, value.id, "teacher"), value);
  const xml = documentXml(renderDocx(value, value.id, "teacher"));
  assert.doesNotMatch(xml, /<w:br\/>/);
  for (const change of [
    (copy) => { copy.questions[0].statement = "x".repeat(501); },
    (copy) => { copy.questions[0].answer = "x".repeat(151); },
    (copy) => { copy.questions[0].solution_steps = ["x".repeat(251)]; },
    (copy) => { copy.questions[0].points = 3; },
    (copy) => { copy.duration_minutes = 91; },
    (copy) => { copy.estimated_minutes = 51; },
    (copy) => { copy.total_points = 21; },
    (copy) => { copy.questions = Array.from({ length: 11 }, (_, index) => ({ ...copy.questions[0], number: index + 1 })); copy.total_points = 22; },
  ]) {
    const copy = structuredClone(value); change(copy);
    assert.throws(() => readEdition(copy, value.id, "teacher"));
  }
});

test("curriculum editions retain two-point tasks and their original 1000/240 limits", () => {
  const value = { ...student, title: "Matematyka — karta pracy", instructions: "Rozwiąż zadania. Zapisz obliczenia i uzasadnienia.",
    questions: [{ number: 1, statement: "x".repeat(1000), points: 2 }], total_points: 2, estimated_minutes: 240 };
  assert.deepEqual(readEdition(value, id, "student"), value);
  for (const change of [
    (copy) => { copy.questions[0].statement += "x"; },
    (copy) => { copy.questions[0].points = 3; copy.total_points = 3; },
    (copy) => { copy.estimated_minutes = 241; },
    (copy) => { copy.title = student.title; },
  ]) {
    const copy = structuredClone(value); change(copy);
    assert.throws(() => readEdition(copy, id, "student"));
  }
});

test("current Python exam fixture projects all thirty questions into separate downloadable editions", () => {
  const worksheet = JSON.parse(readFileSync("tests/fixtures/exam-worksheet.json", "utf8"));
  assert.equal(worksheet.questions.length, 30);
  assert.deepEqual([...new Set(worksheet.questions.map((question) => question.answer_type))].sort(), ["CHOICE", "OPEN", "TRUE_FALSE"]);
  const common = { schema_version: "edition-v1", id, title: student.title, instructions: instruction,
    duration_minutes: worksheet.parameters.duration_minutes, estimated_minutes: worksheet.estimated_minutes, total_points: worksheet.total_points };
  for (const audience of ["student", "teacher"]) {
    const questions = worksheet.questions.map(({ number, statement, points, answer, solution_steps, scoring_rubric }) => audience === "student"
      ? { number, statement, points }
      : { number, statement, points, answer, solution_steps, scoring_rubric });
    const value = { ...common, audience: audience.toUpperCase(), questions };
    assert.deepEqual(readEdition(value, id, audience), value);
    const html = renderEdition(value), pdf = pdfMarkup(value), xml = documentXml(renderDocx(value, id, audience));
    assert.equal((html.match(/class="task"/g) || []).length, 30);
    assert.equal((pdf.match(/class="task"/g) || []).length, 30);
    assert.match(xml, /Zadanie 30/);
    if (audience === "student") {
      assert.doesNotMatch(html + pdf + xml, /Propozycja punktacji|verification_spec|solution_steps|scoring_rubric/);
      for (const question of questions) assert.deepEqual(Object.keys(question), ["number", "statement", "points"]);
    } else assert.match(html + xml, /Propozycja punktacji/);
  }
});

test("only exam teacher exports explain equivalent methods and manual partial credit", () => {
  const note = "Kryteria są propozycją dla tego zadania. Uznaj również inne poprawne, równoważne metody rozwiązania; sam wynik nie oznacza pełnej punktacji.";
  for (const [audience, value] of [["teacher", teacher], ["student", student]]) {
    for (const document of [renderEdition(value), pdfMarkup(value), documentXml(renderDocx(value, id, audience))]) {
      assert.equal(document.includes(note), audience === "teacher");
    }
  }
  const legacy = JSON.parse(readFileSync("tests/fixtures/edition-teacher.json", "utf8"));
  const curriculum = { ...teacher, instructions: "Rozwiąż zadania. Zapisz obliczenia i uzasadnienia.",
    questions: teacher.questions.slice(0, 2), total_points: 2 };
  for (const value of [legacy, curriculum]) {
    for (const document of [renderEdition(value), pdfMarkup(value), documentXml(renderDocx(value, value.id, "teacher"))]) {
      assert.equal(document.includes(note), false);
    }
  }
});
