// Self-contained document: no external fonts, assets, JavaScript or network calls.
export const editionStyle = `
*{box-sizing:border-box}html{font-family:Arial,sans-serif;color:#172c3b;background:#edf1f4}
body{margin:0;padding:32px 16px}main{max-width:820px;margin:auto;background:#fff;padding:48px 56px;box-shadow:0 8px 35px #172c3b12}
.brand{font-weight:700;font-size:13px;letter-spacing:.08em;color:#456470}
.tag{font-size:12px;letter-spacing:.16em;font-weight:700;margin-top:24px;color:#176a62}
h1{font-size:28px;line-height:1.2;margin:12px 0 18px;overflow-wrap:anywhere}
p{line-height:1.55}.meta{display:flex;flex-wrap:wrap;gap:8px 22px;font-size:13px;color:#4f6572}
.fields{display:flex;flex-wrap:wrap;gap:22px;margin:28px 0;font-size:14px}
.rule{border-top:2px solid #172c3b;margin:24px 0}.task{break-inside:avoid;margin:24px 0 30px}
.task-head{display:flex;justify-content:space-between;align-items:baseline;border-bottom:1px solid #dbe3e7;padding-bottom:9px}
h2{font-size:16px;margin:0}.points{font-size:13px;color:#526873}.statement{white-space:pre-line;font-size:20px;line-height:1.6;margin:16px 0;overflow-wrap:anywhere}
.workspace{height:110px;border:1px solid #e4e9ec;margin:16px 0;background:repeating-linear-gradient(transparent,transparent 27px,#e8edef 27px,#e8edef 28px)}
.workspace.workspace-long{height:220px}
.blank{font-size:14px;margin:18px 0}.answer{font-weight:700;background:#f0f5f3;padding:12px 16px;overflow-wrap:anywhere}
.steps{font-size:15px;line-height:1.6;padding-left:24px;overflow-wrap:anywhere}.steps li{padding:3px 0;white-space:pre-wrap}
.rubric{font-size:13px;color:#465b68;border-top:1px solid #dbe3e7;padding-top:12px;overflow-wrap:anywhere}
footer{font-size:11px;color:#647683;border-top:1px solid #dbe3e7;padding-top:18px;margin-top:32px;line-height:1.5}
@media(max-width:600px){body{padding:0}main{padding:28px 20px;box-shadow:none}h1{font-size:24px}}
@media print{html{background:#fff}body{padding:0}main{max-width:none;padding:0;box-shadow:none}.workspace{background:none}footer{color:#333}}
@page{size:A4;margin:18mm}
`;
