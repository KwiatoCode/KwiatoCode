// Applied only to PDF, leaving the existing standalone HTML unchanged.
export const pdfStyle = `
@page{size:A4;margin:18mm 17mm 20mm}
@media print{
  html{font-family:Arial,"Liberation Sans","DejaVu Sans",sans-serif;color:#172c3b}
  body,main{margin:0;padding:0;background:#fff;box-shadow:none}
  main{max-width:none}.brand{font-size:10px}.tag{font-size:11px;margin-top:14px}
  h1{font-size:23px;line-height:1.2;margin:10px 0 14px}
  p{font-size:13px;line-height:1.5}.meta{font-size:11px;gap:6px 18px}
  .fields{font-size:12px;gap:18px;margin:20px 0}.rule{margin:18px 0}
  .task{break-inside:avoid-page;page-break-inside:avoid;margin:18px 0 22px}
  .task-head{padding-bottom:7px}h2{font-size:14px}.points{font-size:11px}
  .statement{font-size:17px;line-height:1.75;margin:14px 0}.statement .exam-line{font:inherit;margin-bottom:10px}.exam-choices{gap:8px 20px;margin:14px 0}.exam-choice{padding:3px 0}math{font-size:1.1em}
  .workspace{height:96px;margin:12px 0;border:1px solid #d6dfe4;background:none}
  .blank{font-size:12px;margin:12px 0}.answer{font-size:13px;padding:9px 12px}
  .steps{font-size:13px;line-height:1.45}.steps li{padding:2px 0}
  .rubric{font-size:11px}.rubric p{font-size:11px;margin:7px 0}
  footer{display:none}
  h1,h2{break-after:avoid}p,li{orphans:3;widows:3}
}
`;
