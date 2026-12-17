import { printPdf } from "./print.mjs";

// No shell, filenames, URLs, credentials or arbitrary renderer options from input.
async function main() {
  const chunks = [];
  let length = 0;
  for await (const chunk of process.stdin) {
    length += chunk.length;
    if (length > 640000) throw new Error("INPUT_LIMIT");
    chunks.push(chunk);
  }
  const input = JSON.parse(Buffer.concat(chunks).toString("utf8"));
  if (!input || Object.keys(input).sort().join(",") !== "audience,html") {
    throw new Error("INVALID_INPUT");
  }
  const pdf = await printPdf(input.html, input.audience);
  if (pdf.length > 6000000 || !pdf.subarray(0, 5).equals(Buffer.from("%PDF-"))) {
    throw new Error("INVALID_OUTPUT");
  }
  process.stdout.write(pdf);
}
main().catch(() => {
  // Do not include document contents, local paths or browser diagnostics in logs.
  process.stderr.write("PDF_RENDER_FAILED\n");
  process.exitCode = 1;
});
