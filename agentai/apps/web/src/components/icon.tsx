import type { SVGProps } from "react";

const paths = {
  home: "m3 10 9-7 9 7M5 9v11h5v-6h4v6h5V9",
  people: "M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2M22 21v-2a4 4 0 0 0-3-3.87M16 3a4 4 0 0 1 0 8",
  spark: "m12 3 2.7 6.3L21 12l-6.3 2.7L12 21l-2.7-6.3L3 12l6.3-2.7ZM20 2v4M18 4h4",
  document: "M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8ZM14 2v6h6M8 13h8M8 17h5",
  settings: "M4 7h16M4 17h16M9 4v6M15 14v6",
  arrow: "M5 12h14m-6-6 6 6-6 6",
  check: "m5 12 4 4L19 6",
  lock: "M6 10h12v11H6ZM8 10V7a4 4 0 0 1 8 0v3",
  menu: "M4 6h16M4 12h16M4 18h16",
} as const;
export type IconName = keyof typeof paths;

type Props = SVGProps<SVGSVGElement> & { name: IconName };
export function Icon({ name, ...props }: Props) {
  return (
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none"
      stroke="currentColor" strokeWidth="1.7" strokeLinecap="round"
      strokeLinejoin="round" aria-hidden="true" focusable="false" {...props}>
      <path d={paths[name]} />
      {name === "people" && <circle cx="9" cy="7" r="4" />}
    </svg>
  );
}
