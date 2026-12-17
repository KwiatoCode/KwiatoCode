import type { Edition } from "../edition-contract";
import { renderEdition } from "./render";
import { pdfStyle } from "./pdf-style";

export function pdfMarkup(edition: Edition): string {
  // renderEdition escapes free text and uses the student projection when needed.
  return renderEdition(edition)
    .replace("</style>", `${pdfStyle}</style>`)
    .replace("· Wersja HTML</footer>", "· PDF</footer>");
}
