import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import ts from "typescript";

const cache = new Map();
function encode(path) {
  path = resolve(path);
  if (cache.has(path)) return cache.get(path);
  let { outputText } = ts.transpileModule(readFileSync(path, "utf8"), {
    compilerOptions: { target: ts.ScriptTarget.ES2022, module: ts.ModuleKind.ES2022 },
  });
  outputText = outputText.replace(/from ["']([^"']+)["']/g, (match, specifier) => {
    if (!specifier.startsWith(".") && !specifier.startsWith("@/")) return match;
    const target = specifier.startsWith("@/") ? resolve("src", specifier.slice(2)) : resolve(dirname(path), specifier);
    return `from "${encode(`${target}.ts`)}"`;
  });
  const url = `data:text/javascript;base64,${Buffer.from(outputText).toString("base64")}`;
  cache.set(path, url);
  return url;
}
export function loadStage5(path) { return import(encode(path)); }
