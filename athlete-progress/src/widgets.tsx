// @ts-nocheck
// UI primitives. Functions are invoked after React is initialised in app.tsx.
function Icon({ name, size = 21 }) {
  const paths = {
    dashboard: 'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
    athletes:
      'M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2 M13 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0 M17 4a3.5 3.5 0 0 1 0 7 M22 21v-2a4 4 0 0 0-3-4',
    tests: 'M20 14a8 8 0 1 1-16 0 8 8 0 0 1 16 0M10 2h4M12 2v3M19 8l2-2M12 14l3-4',
    analysis: 'M3 3v18h18M6 15l5-6 4 3 6-7M17 5h4v4',
    reports: 'M5 2h10l5 5v15H5zM14 2v6h6M9 12h7M9 16h6',
    settings:
      'M9 3l.7-1h4.6L15 5l2 1 3-.8 2 4-2.2 2v2l2.2 2-2 3.6-3-.8-2 1-.7 3H9.7L9 19l-2-1-3 .8-2-3.6 2.2-2v-2L2 9l2-3.8 3 .8 2-1zM15.5 12a3.5 3.5 0 1 1-7 0 3.5 3.5 0 0 1 7 0',
    calendar: 'M3 5h18v16H3zM7 3v4M17 3v4M3 10h18M8 14h2M14 14h2M8 17h2',
    check: 'M16 5a8.7 8.7 0 1 0 4.4 7.6M8 11l4 4L21 5',
    plus: 'M12 4v16M4 12h16',
    right: 'M9 5l7 7-7 7',
    arrow: 'M3 12h17M14 5l7 7-7 7',
    upload: 'M4 15v5h16v-5M12 16V3M7 8l5-5 5 5',
    run: 'M17 4a1.6 1.6 0 1 1-3.2 0A1.6 1.6 0 0 1 17 4M5 10l3-3 5 1 3 4h5M13 8l-3 6 5 3-1 5M3 18h4l3-4',
    run5000:
      'M8 18H5a3 3 0 0 1 0-6h10a3 3 0 0 0 0-6h-3M11 18a3 3 0 1 1-6 0 3 3 0 0 1 6 0M10 6a3 3 0 1 1-6 0 3 3 0 0 1 6 0',
    benchEmpty30: 'M2 12h20M4 8v8M7 5v14M17 5v14M20 8v8',
    rowEmpty30: 'M2 18h20M4 15v6M7 14v8M17 14v8M20 15v6M12 11V2M8 6l4-4 4 4',
    situpsTimed: 'M2 20h20M3 8a2 2 0 1 0 4 0 2 2 0 1 0-4 0M7 12l4 5 5-6 5 6M8 13l4-2',
    jump: 'M3 18v3M21 18v3M3 15Q12 -5 21 15M15 13l6 2 1-6M7 19h10',
    hangTime:
      'M2 3h20M7 3v5l5 5 5-5V3M12 13v5l-3 4M12 18l3 4M13.5 8a1.5 1.5 0 1 0-3 0 1.5 1.5 0 1 0 3 0',
    search: 'M18 10a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0M16 16l5 5',
  };
  return (
    <svg
      className="glyph"
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.85"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d={paths[name] || paths.run} />
    </svg>
  );
}
function Brand() {
  return (
    <div className="brand">
      <svg width="37" height="37" viewBox="0 0 38 38" aria-hidden="true">
        <rect width="38" height="38" rx="11" fill="#1761d8" />
        <path d="M5 27 17 10h5l-12 17zm9 0 11-16 8 16h-5l-4-8-5 8z" fill="#fff" />
        <path d="M22 27h4l-2-4z" fill="#75f8e6" />
      </svg>
      <strong>
        Athlete <span>Progress</span>
      </strong>
    </div>
  );
}
// Original vector track with staggered starts and lane markings.
function Track() {
  return (
    <svg className="track" viewBox="0 0 510 210" preserveAspectRatio="xMaxYMid slice" aria-hidden="true">
      <defs>
        <linearGradient id="lanes" x1="0" x2="1" y1="0.4" y2="0.15">
          <stop stopColor="#0d438e" />
          <stop offset="0.66" stopColor="#1966dc" />
          <stop offset="1" stopColor="#3793fa" />
        </linearGradient>
        <linearGradient id="shade">
          <stop stopColor="#103567" />
          <stop offset="1" stopColor="#103567" stopOpacity="0" />
        </linearGradient>
      </defs>
      <g transform="skewX(-19) translate(68 -2)">
        <path d="M-50 86H171Q275 86 315 0L516 -15Q409 280 -50 280Z" fill="url(#lanes)" />
        {[0, 1, 2, 3, 4, 5, 6, 7, 8].map((i) => {
          const y = 86 + i * 24,
            x = 315 + i * 24;
          return (
            <g key={i}>
              <path
                d={'M-50 ' + y + 'H171 Q' + (275 + i * 16) + ' ' + y + ' ' + x + ' 0'}
                stroke="#a9daff"
                strokeOpacity=".67"
                fill="none"
                strokeWidth="1.45"
              />
              {i < 6 && (
                <g
                  transform={
                    'translate(' +
                    (75 + i * 39) +
                    ' ' +
                    (y + 12) +
                    ') rotate(' +
                    -Math.max(i - 2, 0) * 5 +
                    ')'
                  }
                >
                  <path stroke="white" strokeWidth="3" d="M0 -12v24" />
                  <text x="12" y="6" fill="white" fontSize="16" fontWeight="800">
                    {i + 1}
                  </text>
                  <path d="M-11 -5v10l8-5z" fill="#8df3e4" />
                </g>
              )}
            </g>
          );
        })}
        <path d="M305 17l182 65" stroke="#fff" strokeWidth="4" opacity=".8" />
      </g>
      <rect width="255" height="210" fill="url(#shade)" />
    </svg>
  );
}
function Delta({ value }) {
  return <b className={value > 0 ? 'positive' : value < 0 ? 'negative' : ''}>{fmtPct(value)}</b>;
}
function latestFirst(sessions) {
  return [...sessions].reverse().sort((a, b) => b.date.localeCompare(a.date));
}
function sessionOption(s, i) {
  return (
    <option value={s.id} key={s.id}>
      {fDate(s.date)} · {s.name} · {s.group || 'Grupa'} (#{i + 1})
    </option>
  );
}
function initials(a) {
  return a.name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((x) => x[0])
    .join('');
}
function cloudConfig(c) {
  const url = new URL(c.url);
  if (
    url.protocol !== 'https:' ||
    url.username ||
    url.password ||
    url.search ||
    url.hash ||
    url.pathname !== '/'
  )
    throw Error('Sprawdź adres HTTPS projektu.');
  const key = c.key.trim();
  if (!key.startsWith('sb_publishable_')) {
    try {
      const fields = JSON.parse(atob(key.split('.')[1].replace(/-/g, '+').replace(/_/g, '/')));
      if (fields.role !== 'anon') throw Error();
    } catch {
      throw Error('Użyj wyłącznie publicznego klucza publishable lub anon.');
    }
  }
  return { url: url.origin, key };
}
function FormLabels({ children }) {
  return (
    <div
      style={{ display: 'contents' }}
      ref={(node) => {
        if (node)
          for (const label of node.querySelectorAll('.field>label:first-child:not([for])')) {
            const control = label.nextElementSibling;
            if (control?.matches('input, select, textarea')) {
              if (!control.id) control.id = 'field-' + uid();
              label.htmlFor = control.id;
            }
          }
      }}
    >
      {children}
    </div>
  );
}
