import { readFileSync } from "node:fs";
import ts from "typescript";

const encode = (code) => {
  const { outputText } = ts.transpileModule(code, {
    compilerOptions: { target: ts.ScriptTarget.ES2022, module: ts.ModuleKind.ES2022 },
  });
  return `data:text/javascript;base64,${Buffer.from(outputText).toString("base64")}`;
};
export async function loadProxy() {
  let source = readFileSync("src/app/api/health/route.ts", "utf8");
  for (const name of ["api-origin", "health"]) {
    const url = encode(readFileSync(`src/lib/${name}.ts`, "utf8"));
    source = source.replace(`"@/lib/${name}"`, `"${url}"`);
  }
  return import(encode(source));
}
