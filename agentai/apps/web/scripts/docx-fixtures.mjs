import { mkdir, writeFile, readFile } from "node:fs/promises";
import { loadStage5 } from "../tests/load-stage5.mjs";
const { renderDocx } = await loadStage5("src/lib/editions/docx.ts");
await mkdir("/output",{recursive:true});
for(const audience of ["student","teacher"]){
 const fixture=JSON.parse(await readFile(`tests/fixtures/edition-${audience}.json`,"utf8"));
 await writeFile(`/output/${audience}.docx`,renderDocx(fixture,fixture.id,audience));
}
console.log("Two synthetic DOCX fixtures generated for visual QA.");
