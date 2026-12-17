import { spawn } from "node:child_process";
import { join } from "node:path";
import type { Audience } from "../edition-validate";

export class PdfBusyError extends Error {}
const state = globalThis as typeof globalThis & { __agentaiPdfBusy?: boolean };
export async function renderPdf(html: string, audience: Audience): Promise<Uint8Array> {
  if (state.__agentaiPdfBusy) throw new PdfBusyError("PDF_BUSY");
  if (Buffer.byteLength(html, "utf8") > 512000) throw new Error("PDF_INPUT_LIMIT");
  state.__agentaiPdfBusy = true;
  try {
    return await new Promise<Uint8Array>((resolve, reject) => {
      const child = spawn(process.execPath, [join(process.cwd(), "pdf/cli.mjs")], {
        cwd: process.cwd(), detached: process.platform !== "win32",
        stdio: ["pipe", "pipe", "ignore"], shell: false,
        env: { NODE_ENV: "production", PATH: process.env.PATH, HOME: "/tmp", LANG: "C.UTF-8",
          PLAYWRIGHT_BROWSERS_PATH: process.env.PLAYWRIGHT_BROWSERS_PATH ?? "/opt/agentai-browsers" },
      });
      const chunks: Buffer[] = [];
      let length = 0, done = false;
      function terminate() {
        try {
          if (process.platform !== "win32" && child.pid) process.kill(-child.pid, "SIGKILL");
          else child.kill("SIGKILL");
        } catch { /* Already closed. */ }
      }
      function fail() {
        if (done) return;
        done = true; clearTimeout(timer); terminate(); reject(new Error("PDF_RENDER_FAILED"));
      }
      const timer = setTimeout(fail, 35000);
      child.once("error", fail);
      child.stdin.on("error", fail);
      child.stdout.on("data", (chunk: Buffer) => {
        length += chunk.length;
        if (length > 6000000) fail();
        else if (!done) chunks.push(chunk);
      });
      child.once("close", (code) => {
        if (done) return;
        const data = Buffer.concat(chunks);
        if (code !== 0 || data.length < 1000 || !data.subarray(0, 5).equals(Buffer.from("%PDF-")) ||
            !data.subarray(-100).includes(Buffer.from("%%EOF"))) { fail(); return; }
        done = true; clearTimeout(timer); resolve(new Uint8Array(data));
      });
      child.stdin.end(JSON.stringify({ html, audience }));
    });
  } finally { state.__agentaiPdfBusy = false; }
}
