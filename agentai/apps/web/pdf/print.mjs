import { chromium } from "playwright-core";

// Input comes only from the server-owned, escaped edition template, never a URL.
export async function printPdf(html, audience) {
  if (!["student", "teacher"].includes(audience) || typeof html !== "string" ||
      Buffer.byteLength(html, "utf8") > 512000 || !html.startsWith("<!doctype html>")) {
    throw new Error("INVALID_PDF_INPUT");
  }
  const browser = await chromium.launch({ headless: true, timeout: 15000 });
  try {
    const context = await browser.newContext({ javaScriptEnabled: false, offline: true,
      serviceWorkers: "block", acceptDownloads: false, locale: "pl-PL" });
    await context.route("**/*", (route) => route.abort());
    const page = await context.newPage();
    page.setDefaultTimeout(10000);
    await page.setContent(html, { waitUntil: "load", timeout: 10000 });
    await page.emulateMedia({ media: "print" });
    await page.evaluate(() => document.fonts.ready);
    const label = audience === "student" ? "Wersja ucznia" : "Wersja nauczyciela";
    const footer = '<div style="font:9px Arial,sans-serif;color:#555;width:100%;' +
      'margin:0 17mm;display:flex;justify-content:space-between">' +
      `<span>AgentAI Korepetycje · ${label}<br>Materiał autorski. Nie jest oficjalnym arkuszem CKE.</span>` +
      '<span>Strona <span class="pageNumber"></span> z <span class="totalPages"></span></span></div>';
    return await page.pdf({ format: "A4", preferCSSPageSize: true, printBackground: true,
      displayHeaderFooter: true, headerTemplate: "<span></span>", footerTemplate: footer,
      margin: { top: "18mm", right: "17mm", bottom: "20mm", left: "17mm" },
      tagged: true, outline: false });
  } finally {
    await browser.close();
  }
}
