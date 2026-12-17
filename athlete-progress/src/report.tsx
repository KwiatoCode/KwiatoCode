// The same document powers the mobile preview, the system print dialog and PDF tests.
// Only escaped text and locally generated SVG cross the boundary into the report.
const reportTitles = new Map([
  ['s30', 'Bieg 30 m'],
  ['run5000', 'Bieg 5 km'],
  ['situpsTimed', 'Brzuszki'],
  ['benchEmpty30', 'Wyciskanie'],
  ['rowEmpty30', 'Dociąg'],
  ['jump', 'Skok w dal z miejsca'],
  ['hangTime', 'Zwis na drążku'],
]);

function reportTitle(stat) {
  const name = reportTitles.get(stat.tid) || stat.test.name;
  return escapeHTML(name.length > 33 ? name.slice(0, 32).trim() + '…' : name);
}

function reportProcedure(s, tid) {
  if (tid === 'situpsTimed') {
    const limit = getTestDuration(s, tid);
    return limit ? 'Limit ' + limit + ' s' : 'Brak limitu w sesji';
  }
  return tid === 'benchEmpty30' || tid === 'rowEmpty30' ? 'Pusty gryf · 30 s' : '';
}

function reportPct(value) {
  return Number.isFinite(value) ? escapeHTML(fmtPct(value)) : '—';
}

function reportChange(value) {
  const tone = value > 0 ? 'ap-gain' : value < 0 ? 'ap-loss' : '';
  return `<b class="${tone}">${reportPct(value)}</b>`;
}

// Anonymised horizontal dot plot. Place a tied class at the centre, not at either extreme.
function reportMicroPlot(stat) {
  if (!stat?.canCompare || stat.n < 5 || !stat.values?.length || stat.value == null) return '—';
  const low = Math.min(...stat.values),
    high = Math.max(...stat.values);
  const x = (value) =>
    high === low
      ? 65
      : (6 + (118 * (stat.test.lower ? high - value : value - low)) / (high - low)).toFixed(2);
  const dots = stat.values
    .map((value) => `<circle cx="${x(value)}" cy="12" r="2.75" fill="#8496ac"/>`)
    .join('');
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 130 24" role="img" aria-label="Anonimowy rozkład wyników. Lepsze wyniki po prawej.">
    <path d="M6 12H124" stroke="#cfdae9" stroke-width="2"/>${dots}
    <rect x="${Number(x(stat.mean)) - 5}" y="7" width="10" height="10" fill="white" stroke="#087e70" stroke-width="2"/>
    <circle cx="${x(stat.value)}" cy="12" r="4.65" fill="#1761d8" stroke="white" stroke-width="1.25"/>
  </svg>`;
}

function reportRow(s, stat, index) {
  const t = stat.test;
  const compare = stat.canCompare && stat.n >= 5 && stat.value != null;
  const procedure = reportProcedure(s, stat.tid);
  const status = stat.outside
    ? 'Poza sesją'
    : stat.status === 'absent'
      ? 'Nieobecność'
      : stat.status === 'dnf'
        ? 'Nieukończona'
        : 'Brak wyniku';
  const record = stat.isRecord
    ? '<small class="ap-gain">Rekord</small>'
    : stat.measurementCount > 1
      ? `<small>Rek. ${escapeHTML(fmt(stat.record, t))}</small>`
      : '';
  const value =
    stat.value == null
      ? `<small>${status}</small>`
      : `<strong>${escapeHTML(fmt(stat.value, t))}</strong>${record}`;
  return `<div class="test-row" role="row">
    <div role="rowheader"><span>${String(index + 1).padStart(2, '0')}</span><div><b>${reportTitle(stat)}</b>${procedure ? '<small>' + procedure + '</small>' : ''}</div></div>
    <div role="cell">${value}</div>
    <div role="cell">${compare ? escapeHTML(fmt(stat.mean, t)) : '—'}</div>
    <div role="cell">${compare ? reportChange(stat.relativeToMeanPct) + '<small>' + escapeHTML(fmtDiff(stat.diffToMean, t)) + '</small>' : '—'}</div>
    <div role="cell">${compare ? stat.rank + '/' + stat.n + (stat.tied ? '*' : '') : '—'}</div>
    <div role="cell">${reportChange(stat.previousPct)}</div>
    <div role="cell">${reportChange(stat.firstPct)}</div>
    <div role="cell" class="test-mini">${compare ? reportMicroPlot(stat) : '—'}</div>
  </div>`;
}

function reportInsights(completed, improved, compared) {
  // Select strengths in the current class and two concrete areas to practise.
  // Never infer a weakness from a single individual result or a hidden ranking.
  const positive = compared.filter((x) => x.relativeToMeanPct > 0).reverse();
  const sinceFirst = completed.filter((x) => x.firstPct > 0).sort((a, b) => b.firstPct - a.firstPct);
  const behind = compared.filter((x) => x.relativeToMeanPct < 0);
  const declines = completed
    .filter((x) => x.previousPct < 0)
    .sort((a, b) => a.previousPct - b.previousPct);
  function findings(list, field) {
    return list
      .slice(0, 2)
      .map(
        (x) => `<div class="ap-finding"><span>${reportTitle(x)}</span>${reportChange(x[field])}</div>`,
      )
      .join('');
  }
  const strengths = positive.length
    ? '<p>Przewaga nad średnią klasy</p>' + findings(positive, 'relativeToMeanPct')
    : improved.length
      ? '<p>Poprawa od poprzedniego pomiaru</p>' + findings(improved, 'previousPct')
      : sinceFirst.length
        ? '<p>Poprawa od pierwszego pomiaru</p>' + findings(sinceFirst, 'firstPct')
        : !completed.length
          ? '<p>Do wskazania mocnych stron potrzeba wyników ukończonych prób.</p>'
          : '<p>Brak potwierdzonej przewagi lub poprawy. Warto powtórzyć próby w podobnych warunkach.</p>';
  const priorities = behind.length
    ? '<p>Różnica względem średniej klasy</p>' + findings(behind, 'relativeToMeanPct')
    : declines.length
      ? '<p>Zmiana od poprzedniego pomiaru</p>' + findings(declines, 'previousPct')
      : completed.length
        ? '<p>Utrwalaj technikę i sprawdź, czy wyniki się powtórzą. Pojedynczy pomiar nie przesądza o formie.</p>'
        : '<p>Najpierw zapisz wyniki ukończonych prób. Zanotuj warunki pomiaru.</p>';
  const practice = Array.from(new Set([...behind, ...declines, ...compared, ...completed])).slice(0, 3);
  const tips = practice.map((x) => [reportTitle(x), escapeHTML(testTrainingAdvice(x.tid))]);
  const general = [
    ['Rozgrzewka', 'Przed próbami wykonaj z trenerem krótką rozgrzewkę całego ciała.'],
    ['Odpoczynek', 'Rób przerwy między próbami. Powiedz trenerowi, jeśli czujesz dyskomfort.'],
    ['Kolejny pomiar', 'Powtórz próbę na tej samej nawierzchni i według tych samych zasad.'],
  ];
  const training = [...tips, ...general.slice(tips.length)]
    .map(([name, tip], i) => `<div><b><span>0${i + 1}</span> ${name}</b><p>${tip}</p></div>`)
    .join('');
  return { strengths, priorities, training };
}

function reportChart(d, aid, s, stats, selected) {
  const measured = stats.filter((x) => x.value != null);
  const choice =
    stats.find((x) => x.tid === selected && !x.outside) ||
    (selected && s.testIds.includes(selected) && athleteTestStats(d, aid, s.id, selected)) ||
    measured.find((x) => x.measurementCount >= 2 && x.canCompare) ||
    measured.find((x) => x.measurementCount >= 2) ||
    measured[0];
  const points = choice ? groupTrendFor(d, aid, s.id, choice.tid) : [];
  const label = choice
    ? reportTitle(choice) + (choice.tid === 'situpsTimed' ? ' · ' + reportProcedure(s, choice.tid) : '')
    : '';
  const trend =
    points.length >= 2
      ? groupTrendSVG(points, choice.test, 420, 163)
      : '<div class="ap-chart-empty">Wykres pojawi się po dwóch pomiarach tej samej próby wykonanych według tych samych zasad.</div>';
  const details =
    points.length < 2
      ? ''
      : choice.value == null
        ? 'Tylko wcześniejsze pomiary'
        : `Pierwszy wynik <b>${escapeHTML(fmt(choice.firstValue, choice.test))}</b> · Rekord <b>${escapeHTML(fmt(choice.record, choice.test))}</b>`;
  return `<div class="ap-trend">
    <h2>Zmiana w czasie <span>${label}</span></h2>
    ${trend}
    <p>${details}${details ? ' · ' : ''}${points.length === 2 ? 'Dwa pomiary nie wyznaczają trendu.' : points.length > 2 ? 'Wyżej oznacza lepiej.' : 'Zadbaj o porównywalne warunki prób.'}</p>
  </div>`;
}

function reportSection(d, aid, sid, selected = '') {
  const a = d.athletes.find((x) => x.id === aid),
    s = d.sessions.find((x) => x.id === sid);
  if (!a || !s || !s.participants.includes(aid)) return '';
  // Show the entire seven-test battery even if a coach measured a subset of it.
  // For a custom session keep its own tests, with the original limit of seven rows.
  const standard = TEMPLATES[0].ids;
  const custom = s.testIds.filter((id) => !standard.includes(id));
  const order = custom.length
    ? [...standard.filter((id) => s.testIds.includes(id)), ...custom]
    : standard;
  const stats = order
    .slice(0, 7)
    .map((tid) => {
      const stat = athleteTestStats(d, aid, sid, tid);
      if (stat) return { ...stat, status: getResult(s, aid, tid)?.status };
      const test = d.tests.find((t) => t.id === tid);
      return test ? { tid, test, value: null, outside: true } : null;
    })
    .filter(Boolean);
  const completed = stats.filter((x) => x.value != null);
  const compared = completed
    .filter((x) => x.canCompare && x.n >= 5 && Number.isFinite(x.relativeToMeanPct))
    .sort((a, b) => a.relativeToMeanPct - b.relativeToMeanPct);
  const comparable = completed.filter((x) => Number.isFinite(x.previousPct));
  const improved = comparable
    .filter((x) => x.previousPct > 0)
    .sort((a, b) => b.previousPct - a.previousPct);
  const best = improved[0];
  const { strengths, priorities, training } = reportInsights(completed, improved, compared);
  const rows = stats.map((stat, i) => reportRow(s, stat, i)).join('');
  const group = groupFor(a, s) || 'Bez grupy';
  const compact = a.name.length > 68 ? 'ap-long-name' : a.name.length > 35 ? 'ap-medium-name' : '';
  const qualifier =
    s.testIds.length > 7 ? 'Pierwsze 7 z ' + s.testIds.length + ' prób' : 'Ukończone próby';
  const change = comparable.length
    ? `<b>${improved.length}</b><small>z ${comparable.length}</small>`
    : '<b>—</b>';
  const top = best
    ? `<b class="ap-gain">${reportPct(best.previousPct)}</b><small>${reportTitle(best)}</small>`
    : `<b>—</b><small>${comparable.length ? 'Brak poprawy' : 'Brak porównania'}</small>`;
  return `<section class="report-page">
    <header class="ap-mast">
      <svg viewBox="0 0 36 28" width="34" height="25" aria-hidden="true">
        <path d="M2 23L13 12L19 18L32 4M21 4H32V15" stroke="#1761d8" stroke-width="4" fill="none" stroke-linejoin="round"/>
      </svg>
      <b>ATHLETE <span>PROGRESS</span></b><span>/</span> RAPORT SPRAWNOŚCI
      <strong>${d.mode === 'demo' ? 'DANE DEMONSTRACYJNE' : 'KARTA INDYWIDUALNA'}</strong>
    </header>
    <div class="ap-identity">
      <h1 class="${compact}">${escapeHTML(a.name)}</h1>
      <div><b class="${group.length > 20 ? 'ap-long-group' : ''}">${escapeHTML(group)}</b><span>Pomiar ${escapeHTML(fDate(s.date))}</span></div>
    </div>
    <div class="ap-summary">
      <div><span>${qualifier}</span><div><b>${completed.length}</b><small>z ${stats.filter((x) => !x.outside).length}</small></div></div>
      <div><span>Poprawa od ostatniego pomiaru</span><div>${change}</div></div>
      <div><span>Największa poprawa</span><div>${top}</div></div>
    </div>
    <div class="ap-heading"><h2>Wyniki na tle klasy</h2><div class="ap-key"><i></i> Uczeń <i></i> Średnia klasy <i></i> Wyniki klasy</div></div>
    <div class="ap-results" role="table" aria-label="Wyniki prób sprawnościowych">
      <div class="ap-columns" role="row">
        <span role="columnheader">PRÓBA</span><span role="columnheader">WYNIK</span><span role="columnheader">ŚR. KLASY</span>
        <span role="columnheader">VS ŚR.</span><span role="columnheader">MIEJSCE</span><span role="columnheader">OD POPRZ.</span>
        <span role="columnheader">OD 1.</span><span role="columnheader">ROZKŁAD · LEPIEJ →</span>
      </div>
      ${rows}
    </div>
    <div class="ap-notes">
      <div><b>+</b> lepszy wynik, także krótszy czas biegu. Zmiany liczymy od poprzedniego i pierwszego porównywalnego pomiaru.</div>
      <div>Ranking i rozkład od <b>5 wyników</b> tej samej klasy i sesji. <b>*</b> remis. <b>—</b> brak porównania lub zerowa podstawa procentu.</div>
    </div>
    <div class="ap-analysis">
      ${reportChart(d, aid, s, stats, selected)}
      <div class="ap-insights"><div><h2>Mocne strony</h2>${strengths}</div><div><h2>Priorytety</h2>${priorities}</div></div>
    </div>
    <div class="ap-training">
      <div class="ap-heading"><h2>Kierunki dalszej pracy</h2><p>Ćwicz pod opieką trenera.</p></div>
      <div class="training-cols">${training}</div>
    </div>
    <footer class="ap-foot">
      <div><b>Wygenerowano ${escapeHTML(fDate(TODAY()))}</b><p>Porównanie do średniej tej klasy. Nie jest to norma populacyjna.</p></div>
      <span>Podpis trenera</span>
    </footer>
  </section>`;
}

// Keep the physical page rules independent of the app shell and browser viewport.
function reportDocument(d, ids, selected = '') {
  const sheets = ids.map(([aid, sid]) => reportSection(d, aid, sid, selected)).filter(Boolean);
  return `<!doctype html><html lang="pl" class="ap-preview"><head>
    <meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
    <title>Athlete Progress · Raport sprawności</title>
    <style>
      @page{size:A4;margin:0}
      html.ap-preview body > :not(.ap-report){display:none!important}
      html.ap-preview,html.ap-preview body{margin:0;padding:0;min-width:0;scroll-behavior:auto}
      .report-page{width:210mm;height:297mm;page-break-after:always;break-after:page;page-break-inside:avoid;break-inside:avoid}
      .report-page:last-child{page-break-after:auto;break-after:auto}
      @media print{.ap-printbar{display:none!important}.report-page{height:296mm}}
    </style>
    <link rel="stylesheet" href="./dist/report.css?v=1.1.0">
    </head><body><div class="ap-report" role="dialog" aria-modal="true" aria-label="Podgląd raportu A4">
      <div class="ap-printbar">
        <button type="button" data-action="back">Wróć</button>
        <span role="status">${sheets.length > 1 ? 'Raport grupowy · ' + sheets.length + ' × A4 · Tylko dla trenera' : 'Raport indywidualny · 1 strona A4'}</span>
        <button type="button" data-action="zoom" aria-pressed="false">Powiększ</button>
        <button type="button" data-action="print" disabled>Drukuj / Zapisz jako PDF</button>
      </div>
      <div class="ap-sheets">${sheets.join('')}</div>
    </div></body></html>`;
}

// Print from the top-level document. No pop-ups, page reloads, child-frame printing
// or network transfer of personal information. The React tree stays mounted.
function showReport(html: string) {
  if (document.querySelector('.ap-report')) return;
  const parsed = new DOMParser().parseFromString(html, 'text/html');
  const box = document.importNode(parsed.querySelector<HTMLElement>('.ap-report'), true);
  const style = document.importNode(parsed.querySelector('style'), true);
  const link = document.createElement('link');
  const leave = box.querySelector<HTMLButtonElement>('[data-action=back]');
  const zoom = box.querySelector<HTMLButtonElement>('[data-action=zoom]');
  const print = box.querySelector<HTMLButtonElement>('[data-action=print]');
  const status = box.querySelector<HTMLElement>('[role=status]');
  const sheets = box.querySelector<HTMLElement>('.ap-sheets');
  const toolbar = box.querySelector<HTMLElement>('.ap-printbar');
  const saved = { y: window.scrollY, focus: document.activeElement as HTMLElement };
  function resize() {
    const ratio = Math.min(1, (document.documentElement.clientWidth - 16) / ((210 * 96) / 25.4));
    box.style.setProperty('--sheet-zoom', String(ratio));
    zoom.hidden = ratio === 1;
    if (zoom.hidden) sheets.scrollLeft = 0;
  }
  function close() {
    document.removeEventListener('keydown', escape);
    window.removeEventListener('resize', resize);
    box.remove();
    style.remove();
    link.remove();
    document.documentElement.classList.remove('ap-preview');
    saved.focus?.focus({ preventScroll: true });
    window.scrollTo(0, saved.y);
  }
  function escape(event: KeyboardEvent) {
    if (event.key === 'Escape') close();
  }
  leave.onclick = close;
  zoom.onclick = () => {
    // Keep the same athlete in view after zooming a multi-page report.
    const top = toolbar.getBoundingClientRect().bottom + 14;
    const current = Array.from(sheets.children).find(
      (page) => page.getBoundingClientRect().bottom > top,
    );
    const before = current?.getBoundingClientRect();
    const expanded = box.classList.toggle('ap-expanded');
    zoom.setAttribute('aria-pressed', String(expanded));
    zoom.textContent = expanded ? 'Dopasuj' : 'Powiększ';
    sheets.scrollLeft = 0;
    if (before && before.height) {
      const after = current.getBoundingClientRect();
      const fraction = Math.max(0, top - before.top) / before.height;
      window.scrollBy(0, after.top + fraction * after.height - top);
    }
  };
  print.onclick = () => window.print();
  link.rel = 'stylesheet';
  link.href = parsed.querySelector('link').getAttribute('href');
  link.onload = () => {
    if (!box.isConnected) return;
    resize();
    print.disabled = !box.querySelector('.report-page');
  };
  link.onerror = () => {
    status.textContent =
      'Nie udało się załadować układu A4. Wróć i otwórz raport ponownie z dostępem do sieci.';
  };
  document.documentElement.classList.add('ap-preview');
  document.body.append(box);
  document.head.append(style, link);
  document.addEventListener('keydown', escape);
  window.addEventListener('resize', resize);
  window.scrollTo(0, 0);
  leave.focus({ preventScroll: true });
}
