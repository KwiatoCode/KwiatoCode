// @ts-nocheck
// Domain logic: validation, scoring, histories, import/export. React-independent.
const CATS = [
  ['speed', 'Szybkość'],
  ['power', 'Siła i moc'],
  ['endurance', 'Wytrzymałość'],
  ['agility', 'Zwinność i koordynacja'],
  ['stability', 'Stabilizacja i mobilność'],
  ['kayak', 'Kajakarstwo'],
];
const mkTest = (
  id,
  name,
  cat,
  unit,
  lower = false,
  trials = 2,
  desc = 'Wykonaj próbę w standardowych warunkach i zapisz wynik.',
) => ({ id, name, cat, unit, lower, trials, desc, custom: false });
const DEFAULT_TESTS = [
  mkTest(
    's20',
    'Sprint 20 m',
    'speed',
    's',
    true,
    2,
    'Start wysoki, bieg 20 m, pomiar od sygnału startu do przecięcia linii mety.',
  ),
  mkTest(
    's30',
    'Sprint 30 m',
    'speed',
    's',
    true,
    2,
    'Start wysoki, próba na płaskim podłożu, pomiar w sekundach.',
  ),
  mkTest('s50', 'Sprint 50 m', 'speed', 's', true, 2),
  mkTest(
    'run5000',
    'Bieg na 5 km',
    'endurance',
    's',
    true,
    1,
    'Bieg na dokładnie 5 km. Zapisz czas w formacie mm:ss.xx lub hh:mm:ss. Powtarzaj na możliwie porównywalnej trasie.',
  ),
  mkTest(
    'situpsTimed',
    'Brzuszki na czas',
    'stability',
    'powt.',
    false,
    1,
    'Maksymalna liczba poprawnych brzuszków w zadanym czasie. Przed utworzeniem sesji ustaw limit sekund; dla porównywania progresu zachowaj ten sam czas.',
  ),
  mkTest(
    'benchEmpty30',
    'Wyciskanie pustego gryfu – 30 s',
    'power',
    'powt.',
    false,
    1,
    'Maksymalna liczba poprawnych wyciśnięć samego gryfu w 30 sekund. Ustal technikę, tor ruchu i masę gryfu, bez dodatkowych talerzy.',
  ),
  mkTest(
    'rowEmpty30',
    'Dociąg pustego gryfu – 30 s',
    'power',
    'powt.',
    false,
    1,
    'Maksymalna liczba poprawnych dociągnięć samego gryfu w 30 sekund, bez dodatkowych talerzy. Ustal ten sam zakres ruchu i technikę.',
  ),
  mkTest(
    'hangTime',
    'Zwis na drążku do utraty chwytu',
    'power',
    's',
    false,
    1,
    'Zwis na drążku mierzony w sekundach od oderwania nóg od podłoża do utraty chwytu/konieczności zejścia. Bez szarpania i z asekuracją.',
  ),

  mkTest(
    'jump',
    'Skok w dal z miejsca',
    'power',
    'cm',
    false,
    3,
    'Odbicie obunóż zza linii, pomiar od linii do najbliższego śladu lądowania.',
  ),
  mkTest(
    'push',
    'Pompki',
    'power',
    'powt.',
    false,
    1,
    'Policz poprawne technicznie powtórzenia w jednej próbie.',
  ),
  mkTest('pull', 'Podciąganie na drążku', 'power', 'powt.', false, 1),
  mkTest(
    'grip',
    'Siła chwytu',
    'power',
    'kg',
    false,
    3,
    'Dynamometr ustawiony zgodnie z instrukcją urządzenia.',
  ),
  mkTest(
    'throw',
    'Rzut piłką lekarską',
    'power',
    'm',
    false,
    3,
    'Zapisz masę piłki i sposób wykonania w uwagach.',
  ),
  mkTest('run600', 'Bieg 600 m', 'endurance', 's', true, 1),
  mkTest('run1000', 'Bieg 1000 m', 'endurance', 's', true, 1),
  mkTest(
    'cooper',
    'Test Coopera – 12 minut',
    'endurance',
    'm',
    false,
    1,
    'Zmierz dystans pokonany w dokładnie 12 minut.',
  ),
  mkTest('beep', 'Beep test 20 m', 'endurance', 'poziom', false, 1, 'Zapisz ukończony poziom testu.'),
  mkTest('shuttle', 'Bieg wahadłowy 4×10 m', 'agility', 's', true, 2),
  mkTest('ttest', 'Test T', 'agility', 's', true, 2),
  mkTest(
    'balance',
    'Próba równowagi',
    'agility',
    's',
    false,
    2,
    'Ustal niezmienną procedurę i limit czasu.',
  ),
  mkTest('plank', 'Deska – plank', 'stability', 's', false, 1, 'Pomiar do utraty poprawnej pozycji.'),
  mkTest('situps', 'Siady z leżenia', 'stability', 'powt.', false, 1),
  mkTest(
    'sitreach',
    'Skłon w przód w siadzie',
    'stability',
    'cm',
    false,
    2,
    'Stosuj identyczny punkt zerowy i przyrząd.',
  ),
  mkTest('erg200', 'Ergometr kajakowy 200 m', 'kayak', 's', true, 2),
  mkTest('erg500', 'Ergometr kajakowy 500 m', 'kayak', 's', true, 1),
  mkTest('erg1000', 'Ergometr kajakowy 1000 m', 'kayak', 's', true, 1),
  mkTest('k1200', 'K1 na wodzie 200 m', 'kayak', 's', true, 2, 'Zapisz warunki wiatrowe i wodne.'),
  mkTest('k1500', 'K1 na wodzie 500 m', 'kayak', 's', true, 1, 'Zapisz warunki wiatrowe i wodne.'),
  mkTest('k11000', 'K1 na wodzie 1000 m', 'kayak', 's', true, 1, 'Zapisz warunki wiatrowe i wodne.'),
];
const TEMPLATES = [
  {
    name: 'Moje testy – 7 prób',
    ids: ['s30', 'run5000', 'situpsTimed', 'benchEmpty30', 'rowEmpty30', 'jump', 'hangTime'],
  },
  { name: 'Sprawność ogólna', ids: ['s30', 'jump', 'run600', 'shuttle', 'plank'] },
  { name: 'Szkoła – test podstawowy', ids: ['s20', 'jump', 'push', 'cooper', 'shuttle', 'sitreach'] },
  { name: 'Kajakarstwo – przygotowanie', ids: ['s30', 'jump', 'pull', 'run1000', 'plank', 'erg500'] },
  { name: 'Kajakarstwo – na wodzie', ids: ['k1200', 'k1500', 'k11000'] },
];
const TODAY = () => {
  const d = new Date();
  return [
    d.getFullYear(),
    String(d.getMonth() + 1).padStart(2, '0'),
    String(d.getDate()).padStart(2, '0'),
  ].join('-');
};
const uid = () =>
  typeof crypto !== 'undefined' && crypto.randomUUID
    ? crypto.randomUUID()
    : 'id_' + Date.now().toString(36) + '_' + Math.random().toString(36).slice(2);
const clone = (x) => JSON.parse(JSON.stringify(x));
const escapeHTML = (x) =>
  String(x ?? '').replace(
    /[&<>"']/g,
    (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c],
  );
function ageAt(birth, date = TODAY()) {
  const valid = (iso) => {
    if (typeof iso !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(iso)) return false;
    const time = Date.parse(iso + 'T00:00:00Z');
    return Number.isFinite(time) && new Date(time).toISOString().slice(0, 10) === iso;
  };
  if (!valid(birth) || !valid(date) || birth > date) return null;
  return Number(date.slice(0, 4)) - Number(birth.slice(0, 4)) - Number(date.slice(5) < birth.slice(5));
}
// Input can be a plain quantity or, for time tests only, m:ss / h:mm:ss.
// Never coerce an empty field, malformed clock component or boolean to a result.
function durationVal(raw) {
  if (typeof raw !== 'number' && typeof raw !== 'string') return null;
  const text = String(raw).trim().replace(',', '.');
  if (!/^\d+(?::[0-5]\d){0,2}(?:\.\d+)?$/.test(text)) return null;
  // Compose the fractional part once. Adding 60 to 8.04 in binary floats can
  // otherwise rank "1:08.04" ahead of exactly the same result typed as "68.04".
  const [whole, fraction] = text.split('.');
  const seconds = whole.split(':').reduce((total, part) => total * 60 + Number(part), 0);
  const value = fraction ? Number(seconds + '.' + fraction) : seconds;
  return Number.isFinite(value) && value <= Number.MAX_SAFE_INTEGER ? value : null;
}

function parseTrial(raw, test) {
  if (!test || (test.unit !== 's' && typeof raw === 'string' && raw.includes(':'))) return null;
  const value = durationVal(raw);
  if (value === null) return null;
  if (test.unit === 'powt.' && !Number.isSafeInteger(value)) return null;
  if (value === 0 && (test.unit === 's' || test.id === 'jump')) return null;
  return value;
}

function fmt(value, test) {
  if (!Number.isFinite(value)) return '—';
  if (test?.unit === 's') {
    const ticks = Math.round(value * 100);
    if (ticks >= 6000) {
      const minutes = Math.floor(ticks / 6000);
      const time =
        minutes < 60
          ? String(minutes)
          : Math.floor(minutes / 60) + ':' + String(minutes % 60).padStart(2, '0');
      return time + ':' + ((ticks % 6000) / 100).toFixed(2).padStart(5, '0');
    }
    return (ticks / 100).toFixed(2).replace('.', ',') + ' s';
  }
  return Number(value.toFixed(2)).toLocaleString('pl-PL') + (test?.unit ? ' ' + test.unit : '');
}
const nfmt = (value) =>
  Number.isFinite(value) ? Number(value.toFixed(1)).toLocaleString('pl-PL') : '—';

function signedMeasure(value, digits) {
  const magnitude = Math.abs(value);
  const amount = Number(magnitude.toFixed(digits));
  if (value === 0) return '0';
  const rounded =
    amount === 0 ? '<' + (10 ** -digits).toLocaleString('pl-PL') : amount.toLocaleString('pl-PL');
  return (value > 0 ? '+' : '−') + rounded;
}
const fmtDiff = (delta, test) =>
  Number.isFinite(delta) ? signedMeasure(delta, 2) + (test?.unit ? ' ' + test.unit : '') : '—';
const fmtPct = (pct) => (Number.isFinite(pct) ? signedMeasure(pct, 1) + '%' : '—');

function bestOf(result, test) {
  if (!test || result?.status !== 'ok' || !Array.isArray(result.trials)) return null;
  let best = null;
  for (const raw of result.trials) {
    const value = parseTrial(raw, test);
    if (value !== null && (best === null || (test.lower ? value < best : value > best))) best = value;
  }
  return best;
}
const getResult = (session, aid, tid) => session?.results?.[aid]?.[tid];

function getTestDuration(session, tid) {
  if (tid !== 'situpsTimed') return null;
  const raw = session?.testConfig?.situpsTimed?.durationSec;
  if (typeof raw === 'string' && raw.includes(':')) return null;
  const seconds = durationVal(raw);
  return seconds > 0 && seconds <= 3600 ? seconds : null;
}

function compatibleForComparison(tid, left, right) {
  if (!left || !right) return false;
  if (tid !== 'situpsTimed') return true;
  const duration = getTestDuration(left, tid);
  return duration !== null && duration === getTestDuration(right, tid);
}

// Sessions are appended to the database. A stable sort preserves this order on
// the same day. UUIDs carry no temporal information. Never include a later test.
function sessionsThrough(data, base = null) {
  const end = base ? data.sessions.findIndex((s) => s.id === base.id) : -1;
  return data.sessions
    .filter((s, i) => !base || s.date < base.date || (s.date === base.date && (end < 0 || i <= end)))
    .sort((a, b) => a.date.localeCompare(b.date));
}

function historyFor(data, aid, tid, forSession = null) {
  const test = data.tests.find((t) => t.id === tid);
  if (!test) return [];
  const all = sessionsThrough(data, forSession)
    .filter((s) => s.participants.includes(aid) && s.testIds.includes(tid))
    .map((session) => ({
      date: session.date,
      sid: session.id,
      value: bestOf(getResult(session, aid, tid), test),
      session,
    }))
    .filter((x) => x.value !== null);
  const base = forSession || all[all.length - 1]?.session;
  return all.filter((x) => compatibleForComparison(tid, base, x.session));
}

function directionalDifference(oldV, newV, test) {
  if (!Number.isFinite(oldV) || !Number.isFinite(newV)) return null;
  const difference = test.lower ? oldV - newV : newV - oldV;
  // Suppress noise from floating-point summation, e.g. a class of equal times.
  return Math.abs(difference) <= Number.EPSILON * 8 * Math.max(Math.abs(oldV), Math.abs(newV))
    ? 0
    : difference;
}
function progress(oldV, newV, test) {
  const difference = directionalDifference(oldV, newV, test);
  if (difference === null || oldV === 0) return null;
  const pct = (100 * difference) / Math.abs(oldV);
  return Number.isFinite(pct) ? pct : null;
}
const normScore = (data, aid, tid, val, atDate) => {
  if (!Number.isFinite(val)) return null;
  const a = data.athletes.find((x) => x.id === aid),
    age = a ? ageAt(a.birth, atDate) : null;
  const options = data.norms.filter(
    (n) =>
      n.tid === tid &&
      !/^SYMULACJA/i.test(String(n.source || '').trim()) &&
      Array.isArray(n.points) &&
      age !== null &&
      age >= n.minAge &&
      age <= n.maxAge &&
      (n.sex === 'all' || n.sex === a.sex),
  );
  if (!options.length) return null;
  // Pick the most specific applicable group; never silently mix distinct scales.
  options.sort(
    (x, y) =>
      x.maxAge - x.minAge - (y.maxAge - y.minAge) || data.norms.indexOf(y) - data.norms.indexOf(x),
  );
  const n = options[0];
  const pts = [...n.points]
    .map((x) => ({ v: Number(x.v), p: Number(x.p) }))
    .filter((x) => Number.isFinite(x.v) && Number.isFinite(x.p))
    .sort((x, y) => x.v - y.v);
  if (pts.length < 2) return null;
  let p = pts[0].p;
  if (val >= pts[pts.length - 1].v) p = pts[pts.length - 1].p;
  else if (val > pts[0].v) {
    for (let i = 1; i < pts.length; i++) {
      if (val <= pts[i].v) {
        const d = pts[i].v - pts[i - 1].v;
        p = pts[i - 1].p + (pts[i].p - pts[i - 1].p) * (d ? (val - pts[i - 1].v) / d : 0);
        break;
      }
    }
  }
  return { score: Math.max(0, Math.min(100, p)), source: n.source || 'Normy trenera', id: n.id };
};
const sessionScores = (data, aid, s) => {
  const grouped = {};
  const sources = new Set();
  let scored = 0,
    done = 0;
  for (const t of data.tests) {
    if (!s.testIds?.includes(t.id)) continue;
    const v = bestOf(getResult(s, aid, t.id), t);
    if (v === null) continue;
    done++;
    const n = normScore(data, aid, t.id, v, s.date);
    if (n) {
      (grouped[t.cat] ||= []).push(n.score);
      sources.add(n.source);
      scored++;
    }
  }
  const cats = {};
  for (const [key] of CATS) {
    const points = grouped[key];
    cats[key] = points?.length ? points.reduce((a, b) => a + b, 0) / points.length : null;
  }
  const weight = data.settings?.weights || {};
  const eligible = CATS.slice(0, 5).filter(([k]) => cats[k] !== null && Number(weight[k] ?? 1) > 0);
  const sw = eligible.reduce((a, [k]) => a + Number(weight[k] ?? 1), 0);
  const overall = sw ? eligible.reduce((a, [k]) => a + cats[k] * Number(weight[k] ?? 1), 0) / sw : null;
  return { cats, overall, done, scored, sources: [...sources], complete: eligible.length === 5 };
};
const overallHistory = (data, aid) =>
  data.sessions
    .filter((s) => s.participants.includes(aid))
    .sort((a, b) => a.date.localeCompare(b.date))
    .map((s) => ({ date: s.date, sid: s.id, ...sessionScores(data, aid, s) }));
function latestSession(data, aid) {
  return data.sessions.reduce(
    (latest, s) => (s.participants.includes(aid) && (!latest || s.date >= latest.date) ? s : latest),
    null,
  );
}
function lastMeasurement(data, aid) {
  const tests = new Map(data.tests.map((t) => [t.id, t]));
  return data.sessions.reduce((latest, s) => {
    if ((latest && latest.date > s.date) || !s.participants.includes(aid)) return latest;
    return s.testIds.some((tid) => bestOf(getResult(s, aid, tid), tests.get(tid)) !== null) ? s : latest;
  }, null);
}
function measurementDue(data, aid, now = Date.now()) {
  const s = lastMeasurement(data, aid);
  return (
    !s ||
    now - new Date(s.date + 'T12:00:00').getTime() > (data.settings.remindWeeks || 8) * 7 * 86400000
  );
}
// Only rank athletes in a single group. Require a common pair of sessions
// per test, so a newly added athlete cannot affect an unrelated comparison.
function progressLeaders(data, session, group) {
  if (!session || !group) return [];
  const comparisons = groupChanges(data, session.id, group);
  const rows = [];
  for (const a of data.athletes) {
    if (!session.participants.includes(a.id) || groupFor(a, session) !== group) continue;
    const changes = [];
    for (const { t, fromSid } of comparisons) {
      const earlier = data.sessions.find((s) => s.id === fromSid);
      if (!earlier.participants.includes(a.id) || groupFor(a, earlier) !== group) continue;
      const delta = progress(
        bestOf(getResult(earlier, a.id, t.id), t),
        bestOf(getResult(session, a.id, t.id), t),
        t,
      );
      if (Number.isFinite(delta)) changes.push(delta);
    }
    if (changes.length)
      rows.push({
        athlete: a,
        avg: changes.reduce((x, y) => x + y, 0) / changes.length,
        count: changes.length,
        improved: changes.some((x) => x > 0),
      });
  }
  return rows.length < MIN_CLASS_RESULTS ? [] : rows.sort((a, b) => b.avg - a.avg);
}
function bestInHistory(points, test) {
  return points.reduce(
    (best, point) =>
      best === null || (test.lower ? point.value < best : point.value > best) ? point.value : best,
    null,
  );
}
function recordFor(data, aid, test, session = null) {
  return bestInHistory(historyFor(data, aid, test.id, session), test);
}

// A transfer between classes must not rewrite earlier comparisons. Legacy
// sessions without snapshots use the recorded class first, then the profile.
function groupFor(athlete, session) {
  const snapshot = session?.participantGroups?.[athlete?.id];
  const sessionGroup = session?.group && session.group !== 'Wszystkie' ? session.group : '';
  return snapshot ?? (sessionGroup || athlete?.group || '');
}
const MIN_CLASS_RESULTS = 5;

function cohortFor(data, session, test, group) {
  const ids = new Set(session.participants);
  const members = data.athletes.filter((a) => ids.has(a.id) && groupFor(a, session) === group);
  const rows = members
    .map((athlete) => ({ athlete, value: bestOf(getResult(session, athlete.id, test.id), test) }))
    .filter((row) => row.value !== null)
    .sort((a, b) => (test.lower ? a.value - b.value : b.value - a.value));
  const n = rows.length;
  const cohort = { session, test, group, cohortSize: members.length, n, rows };
  if (n < MIN_CLASS_RESULTS || !group || !compatibleForComparison(test.id, session, session))
    return cohort;
  const values = rows.map((r) => r.value);
  // Centre the arithmetic mean to preserve identical results in large groups.
  const mean = values[0] + values.reduce((total, x) => total + (x - values[0]), 0) / n;
  const median = n % 2 ? values[(n - 1) / 2] : (values[n / 2 - 1] + values[n / 2]) / 2;
  const positions = new Map();
  values.forEach((value, i) => {
    if (!positions.has(value)) positions.set(value, { rank: i + 1, count: 0 });
    positions.get(value).count++;
  });
  return { ...cohort, mean, median, values, positions };
}

// Privacy is enforced before stats reach the UI, charts and printable reports.
// The output never contains a classmate's id, notes or name.
function comparisonFor(cohort, value) {
  const { session, test, group, cohortSize, n, positions, mean, median, values } = cohort;
  const base = { tid: test.id, test, date: session.date, group, cohortSize, n, value };
  if (value === null || !positions?.has(value)) {
    return {
      ...base,
      canCompare: false,
      rank: null,
      tied: false,
      mean: null,
      median: null,
      percentile: null,
      values: [],
      relativeToMeanPct: null,
      diffToMean: null,
      diffToMedian: null,
    };
  }
  const { rank, count } = positions.get(value);
  const worse = n - (rank - 1) - count;
  return {
    ...base,
    canCompare: true,
    rank,
    tied: count > 1,
    mean,
    median,
    values,
    percentile: (100 * (worse + (count - 1) / 2)) / (n - 1),
    relativeToMeanPct: progress(mean, value, test),
    diffToMean: directionalDifference(mean, value, test),
    diffToMedian: directionalDifference(median, value, test),
  };
}
function groupTestComparison(data, aid, sid, tid) {
  const athlete = data.athletes.find((a) => a.id === aid);
  const session = data.sessions.find((s) => s.id === sid);
  const test = data.tests.find((t) => t.id === tid);
  if (
    !athlete ||
    !session ||
    !test ||
    !session.participants.includes(aid) ||
    !session.testIds.includes(tid)
  )
    return null;
  const cohort = cohortFor(data, session, test, groupFor(athlete, session));
  return comparisonFor(cohort, bestOf(getResult(session, aid, tid), test));
}

function withPersonalHistory(data, aid, session, stat) {
  const history = historyFor(data, aid, stat.tid, session);
  const earlier = history.filter((p) => p.sid !== session.id);
  const first = history[0];
  const previous = earlier[earlier.length - 1];
  const previousRecord = bestInHistory(earlier, stat.test);
  const record = bestInHistory(history, stat.test);
  const isRecord =
    previousRecord !== null && directionalDifference(previousRecord, stat.value, stat.test) > 0;
  return {
    ...stat,
    record,
    isRecord,
    measurementCount: history.length,
    previousDate: previous?.date ?? null,
    firstDate: first?.date ?? null,
    previousValue: previous?.value ?? null,
    firstValue: first?.value ?? null,
    previousPct: progress(previous?.value, stat.value, stat.test),
    firstPct: earlier.length ? progress(first.value, stat.value, stat.test) : null,
  };
}
function athleteTestStats(data, aid, sid, tid) {
  const stat = groupTestComparison(data, aid, sid, tid);
  if (!stat) return null;
  return withPersonalHistory(
    data,
    aid,
    data.sessions.find((s) => s.id === sid),
    stat,
  );
}

function groupTrendFor(data, aid, sid, tid) {
  const base = data.sessions.find((s) => s.id === sid);
  const athlete = data.athletes.find((a) => a.id === aid);
  if (!athlete || !base?.participants.includes(aid) || !base.testIds.includes(tid)) return [];
  const group = groupFor(athlete, base);
  return historyFor(data, aid, tid, base).map(({ date, value, sid, session }) => {
    const stat = groupFor(athlete, session) === group ? groupTestComparison(data, aid, sid, tid) : null;
    return { date, value, sid, mean: stat?.mean ?? null, median: stat?.median ?? null, n: stat?.n ?? 0 };
  });
}

// Teacher views are scoped to a single session, class and protocol. A table
// never combines "most recent" results from different days or training groups.
function sessionRanking(data, sid, tid, group) {
  const session = data.sessions.find((s) => s.id === sid);
  const test = data.tests.find((t) => t.id === tid);
  if (!test || !session?.testIds.includes(tid)) return [];
  const cohort = cohortFor(data, session, test, group);
  if (!cohort.positions) return [];
  return cohort.rows.map(({ athlete, value }) => ({
    athlete,
    ...withPersonalHistory(data, athlete.id, session, comparisonFor(cohort, value)),
  }));
}

function sessionRadar(data, aid, sid) {
  const session = data.sessions.find((s) => s.id === sid);
  if (!session?.participants.includes(aid)) return null;
  const testIds = session.testIds.filter((tid) => groupTestComparison(data, aid, sid, tid)?.canCompare);
  return sessionScores(data, aid, { ...session, testIds });
}

function historyRanking(data, aid, sid, tid) {
  const base = data.sessions.find((s) => s.id === sid);
  const athlete = data.athletes.find((a) => a.id === aid);
  if (!athlete || !base?.participants.includes(aid) || !base.testIds.includes(tid)) return [];
  const group = groupFor(athlete, base);
  return historyFor(data, aid, tid, base)
    .filter((p) => groupFor(athlete, p.session) === group)
    .map((p) => ({ ...p, stat: groupTestComparison(data, aid, p.sid, tid) }))
    .filter((p) => p.stat?.canCompare)
    .map(({ date, sid, stat }) => ({ date, sid, value: stat.rank, n: stat.n }));
}

// For each trial, compare the same athletes in two sessions. A valid
// denominator is required for every change included in the paired mean.
function groupChanges(data, sid, group) {
  const session = data.sessions.find((s) => s.id === sid);
  if (!session || !group) return [];
  const prior = sessionsThrough(data, session)
    .filter((s) => s.id !== sid)
    .reverse();
  const stats = [];
  for (const tid of session.testIds) {
    const t = data.tests.find((t) => t.id === tid);
    if (!t) continue;
    const current = cohortFor(data, session, t, group);
    if (!current.positions) continue;
    for (const earlier of prior) {
      if (!earlier.testIds.includes(tid) || !compatibleForComparison(tid, session, earlier)) continue;
      const participants = new Set(earlier.participants);
      const deltas = current.rows
        .filter(({ athlete }) => participants.has(athlete.id) && groupFor(athlete, earlier) === group)
        .map(({ athlete, value }) => progress(bestOf(getResult(earlier, athlete.id, tid), t), value, t))
        .filter(Number.isFinite);
      if (deltas.length < MIN_CLASS_RESULTS) continue;
      stats.push({
        t,
        count: deltas.length,
        avg: deltas.reduce((a, b) => a + b, 0) / deltas.length,
        fromDate: earlier.date,
        fromSid: earlier.id,
      });
      break;
    }
  }
  return stats;
}
function testTrainingAdvice(tid) {
  return (
    {
      s30: 'Poćwicz pierwsze kroki sprintu z przerwą po każdym starcie.',
      run5000: 'Podczas spokojnego biegu utrzymuj równe tempo na okrążeniach.',
      situpsTimed: 'Ćwicz brzuszki powoli i utrzymuj ten sam zakres ruchu.',
      benchEmpty30: 'Z trenerem przećwicz płynne wyciskanie samego gryfu.',
      rowEmpty30: 'Pod okiem trenera ćwicz dociąg gryfu w stałym zakresie ruchu.',
      jump: 'Połącz zamach ramion z odbiciem obunóż i miękkim lądowaniem.',
      hangTime: 'Z asekuracją trenera ćwicz krótkie zwisy z przerwami.',
    }[tid] || 'Przećwicz technikę z trenerem przed kolejnym pomiarem.'
  );
}

function groupCoachAnalysis(data, aid, sid) {
  const session = data.sessions.find((s) => s.id === sid);
  const athlete = data.athletes.find((a) => a.id === aid);
  if (!session?.participants.includes(aid) || !athlete) return null;
  const all = session.testIds.map((tid) => athleteTestStats(data, aid, sid, tid)).filter(Boolean);
  const completed = all.filter((x) => x.value !== null);
  const valid = all.filter((x) => x.canCompare);
  const ranked = valid
    .filter((x) => x.relativeToMeanPct !== null)
    .sort((a, b) => a.relativeToMeanPct - b.relativeToMeanPct);
  const improves = completed
    .filter((x) => x.previousPct > 0)
    .sort((a, b) => b.previousPct - a.previousPct);
  const declines = completed
    .filter((x) => x.previousPct < 0)
    .sort((a, b) => a.previousPct - b.previousPct);
  const best = ranked[ranked.length - 1] || null;
  const weakest = ranked[0] || null;
  const notes = [];
  if (best?.relativeToMeanPct > 0) {
    const place = best.tied ? 'miejsce ex aequo' : 'miejsce';
    notes.push(
      `Mocna strona to ${best.test.name.toLowerCase()} (${fmtPct(best.relativeToMeanPct)} względem średniej klasy, ${place} ${best.rank} z ${best.n}).`,
    );
  }
  if (weakest?.relativeToMeanPct < 0) {
    notes.push(
      `Największa różnica na korzyść klasy dotyczy próby „${weakest.test.name}” (${fmtPct(weakest.relativeToMeanPct)}).`,
    );
  } else if (ranked.length) {
    notes.push('We wszystkich porównanych próbach wynik dorównuje średniej klasy lub ją przewyższa.');
  } else if (!completed.length) {
    notes.push('Do analizy potrzebny jest co najmniej jeden ukończony pomiar zawodnika.');
  } else if (valid.length) {
    notes.push('Średnia klasy wynosi zero. Nie można obliczyć różnicy procentowej.');
  } else {
    notes.push(
      'Porównanie z klasą wymaga co najmniej pięciu ukończonych wyników tej samej próby w jednej sesji.',
    );
  }
  if (improves.length) {
    const x = improves[0];
    notes.push(
      `Największa poprawa od poprzedniego porównywalnego pomiaru to ${fmtPct(x.previousPct)} w próbie „${x.test.name}”.`,
    );
  }
  if (completed.some((x) => x.measurementCount === 2)) {
    notes.push('Dwa pomiary pokazują zmianę wyniku. Potrzeba więcej sesji, by ocenić jej trwałość.');
  }

  const priorities = [];
  for (const x of [...ranked.filter((x) => x.relativeToMeanPct < 0), ...declines]) {
    if (priorities.length < 3 && !priorities.includes(x)) priorities.push(x);
  }
  const suggestions = [...new Set([...priorities, ...ranked, ...completed])];
  const recommendations = [];
  for (const x of suggestions) {
    if (recommendations.length === 3) break;
    recommendations.push(`${x.test.name} — ${testTrainingAdvice(x.tid)}`);
  }
  for (const fallback of [
    'Przy kolejnym pomiarze powtórz tę samą rozgrzewkę i kolejność prób.',
    'Zaplanuj z trenerem odpoczynek pomiędzy próbami.',
    'Zapisz warunki pomiaru, aby łatwiej odtworzyć je na kolejnych zajęciach.',
  ]) {
    if (recommendations.length < 3) recommendations.push(fallback);
  }
  return {
    all,
    valid,
    best,
    weakest,
    notes,
    priorities,
    recommendations,
    aboveMean: ranked.filter((x) => x.relativeToMeanPct > 0).length,
    comparedTests: ranked.length,
    isPreliminary: !completed.length || completed.some((x) => x.measurementCount < 3),
    groupSize: all[0]?.cohortSize ?? 0,
  };
}
// Vector charts share the same color and shape conventions on screen and paper.
const plotColors = {
  ink: '#102b4e',
  blue: '#1761d8',
  teal: '#087e70',
  label: '#415976',
  grid: '#d9e3ef',
};
const coord = (value) => Number(value.toFixed(2));
function svgStart(width, height, label, extraClass = '') {
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${width} ${height}" class="chart-svg${extraClass}" font-family="Arial,sans-serif" role="img" aria-label="${escapeHTML(label)}">`;
}

function groupDistributionSVG(stat, width = 330, height = 104) {
  if (
    !stat?.canCompare ||
    stat.n < MIN_CLASS_RESULTS ||
    !stat.values?.length ||
    !Number.isFinite(stat.value) ||
    !Number.isFinite(stat.mean)
  )
    return '';
  const c = plotColors,
    test = stat.test;
  const lo = Math.min(...stat.values),
    hi = Math.max(...stat.values);
  const left = 14,
    right = width - 14,
    cy = height / 2;
  const x = (value) =>
    lo === hi
      ? width / 2
      : coord(left + ((test.lower ? hi - value : value - lo) * (right - left)) / (hi - lo));
  const size = Math.min(16, Math.max(12, width / 28));
  const label = `${test.name}. Wynik ${fmt(stat.value, test)}, średnia klasy ${fmt(stat.mean, test)}. Lepsze wyniki po prawej.`;
  const dots = [];
  let omitOwn = true;
  const occupied = new Map();
  for (const value of stat.values) {
    if (omitOwn && value === stat.value) {
      omitOwn = false;
      continue;
    }
    const cx = x(value);
    const cell = Math.round(cx / 9);
    const row = occupied.get(cell) || 0;
    occupied.set(cell, row + 1);
    const dy = [0, -9, 9, -18, 18][row % 5];
    dots.push(`<circle cx="${cx}" cy="${cy + dy}" r="4" fill="#8496ac" fill-opacity=".85"/>`);
  }
  const ends =
    lo === hi
      ? `<text x="${width / 2}" text-anchor="middle" y="${height - 6}">Wszystkie wyniki są równe</text>`
      : `<text x="${left}" y="${height - 6}">${escapeHTML(fmt(test.lower ? hi : lo, test))}</text>
       <text x="${right}" y="${height - 6}" text-anchor="end">${escapeHTML(fmt(test.lower ? lo : hi, test))}</text>`;
  return (
    svgStart(width, height, label, ' group-chart-svg') +
    `
    <g fill="${c.label}" font-size="${size}">
      <text x="${right}" y="${size + 2}" text-anchor="end" font-weight="bold">Lepszy wynik →</text>${ends}
    </g>
    <path d="M${left} ${cy}H${right}" stroke="${c.grid}" stroke-width="5" stroke-linecap="round"/>
    ${dots.join('')}
    <path d="M${x(stat.mean)} ${cy - 22}v44" stroke="${c.teal}" stroke-width="2.5" stroke-dasharray="5 3"/>
    <circle cx="${x(stat.value)}" cy="${cy}" r="7.5" fill="${c.blue}" stroke="white" stroke-width="2"/>
  </svg>`
  );
}

function plotDate(iso) {
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso);
  return match ? match[3] + '.' + match[2] + '.' + match[1].slice(2) : '—';
}

function historySVG(points, test, width, height, compare) {
  const c = plotColors,
    count = points.length;
  const means = points.map((p) =>
    compare && p.n >= MIN_CLASS_RESULTS && Number.isFinite(p.mean) ? p.mean : null,
  );
  const values = points.map((p) => p.value).concat(means.filter(Number.isFinite));
  const min = Math.min(...values),
    max = Math.max(...values);
  const font = Math.max(12, Math.min(16, width / 34));
  const ticks = min === max ? [min] : [min, (min + max) / 2, max];
  const format = (value) => (test.unit === 'miejsce' ? String(value) + '.' : fmt(value, test));
  const labels = ticks.map(format);
  const left = Math.max(31, Math.max(...labels.map((s) => s.length)) * font * 0.55 + 12);
  const top = 14,
    bottom = height - font - 17,
    right = width - font * 2.2;
  const x = (i) => coord(count === 1 ? (left + right) / 2 : left + (i * (right - left)) / (count - 1));
  const y = (v) =>
    coord(
      min === max
        ? (top + bottom) / 2
        : top + ((test.lower ? v - min : max - v) * (bottom - top)) / (max - min),
    );
  const last = points[count - 1];
  const label =
    `${test.name || 'Historia wyników'}. Wyżej oznacza lepiej. Ostatni pomiar ${fmt(last.value, test)}.` +
    (means[count - 1] === null ? '' : ` Średnia klasy ${fmt(means[count - 1], test)}.`);
  const out = [svgStart(width, height, label)];
  ticks.forEach((value, i) => {
    if (
      i === 1 &&
      (labels[0] === labels[1] ||
        labels[1] === labels[2] ||
        (test.unit === 'miejsce' && !Number.isInteger(value)))
    )
      return;
    out.push(`<path d="M${left - 3} ${y(value)}H${right + 5}" stroke="${c.grid}" stroke-width="1"/>
      <text x="${left - 9}" y="${y(value) + font / 3}" fill="${c.label}" font-size="${font}" text-anchor="end">${escapeHTML(labels[i])}</text>`);
  });
  // Each position is a separate measurement, including sessions on the same day.
  // Limit date labels independently of sample count to avoid overlap on iPhone.
  const labelCount = Math.min(count, Math.max(2, 1 + Math.floor((right - left) / (font * 5))));
  for (let j = 0; j < labelCount; j++) {
    const i = count === 1 ? 0 : Math.round((j * (count - 1)) / (labelCount - 1));
    out.push(
      `<text x="${x(i)}" y="${height - 4}" fill="${c.label}" font-size="${font}" text-anchor="middle">${plotDate(points[i].date)}</text>`,
    );
  }
  // Start a new path segment after a suppressed class average. A connecting
  // line across a privacy gap would imply information we cannot show.
  if (means.some(Number.isFinite)) {
    const path = means
      .map((mean, i) =>
        mean === null ? '' : `${i && means[i - 1] !== null ? 'L' : 'M'}${x(i)} ${y(mean)}`,
      )
      .join(' ');
    out.push(
      `<path d="${path}" fill="none" stroke="${c.teal}" stroke-width="2.5" stroke-dasharray="6 4" stroke-linejoin="round"/>`,
    );
  }
  if (count > 1) {
    if (!compare) {
      const best = test.lower ? min : max;
      out.push(`<path d="M${left} ${y(best)}H${right}" fill="none" stroke="${c.teal}" stroke-dasharray="4 4">
        <title>Najlepszy wynik · ${escapeHTML(format(best))}</title></path>`);
    }
    const coords = points.map((p, i) => `${x(i)},${y(p.value)}`).join(' ');
    out.push(
      `<polyline points="${coords}" fill="none" stroke="${c.blue}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>`,
    );
  }
  points.forEach((p, i) => {
    if (count > 46 && i && i !== count - 1 && means[i] === null) return;
    const date = plotDate(p.date);
    const r = count < 24 || i === count - 1 ? 4.5 : 2.5;
    if (means[i] !== null) {
      const side = r * 2 + 2;
      out.push(
        `<rect x="${x(i) - side / 2}" y="${y(means[i]) - side / 2}" width="${side}" height="${side}" fill="white" stroke="${c.teal}" stroke-width="2"><title>${date} · średnia klasy ${escapeHTML(fmt(means[i], test))}</title></rect>`,
      );
    }
    out.push(
      `<circle cx="${x(i)}" cy="${y(p.value)}" r="${r}" fill="${c.blue}" stroke="white" stroke-width="1.5"><title>${date} · wynik ${escapeHTML(fmt(p.value, test))}</title></circle>`,
    );
  });
  out.push('</svg>');
  return out.join('');
}

function groupTrendSVG(points, test, width = 370, height = 190) {
  const valid = (points || []).filter((p) => Number.isFinite(p?.value));
  return valid.length < 2 ? '' : historySVG(valid, test, width, height, true);
}
function describeAthlete(data, aid, sessionId) {
  const session = data.sessions.find((s) => s.id === sessionId);
  const analysis = groupCoachAnalysis(data, aid, sessionId);
  if (!analysis) return null;
  const scores = sessionScores(data, aid, session);
  const pairs = analysis.all.filter((x) => x.previousValue !== null && x.value !== null);
  const changes = pairs.map((x) => ({
    test: x.test,
    old: x.previousValue,
    now: x.value,
    pct: x.previousPct,
    diff: Math.abs(x.value - x.previousValue),
    date: x.previousDate,
  }));
  const improvements = changes.filter((x) => x.pct > 0).sort((a, b) => b.pct - a.pct);
  const declines = changes.filter((x) => x.pct < 0).sort((a, b) => a.pct - b.pct);
  const best = analysis.best?.relativeToMeanPct > 0 ? analysis.best : null;
  const weak = analysis.weakest?.relativeToMeanPct < 0 ? analysis.weakest : null;
  const title = (x) =>
    x ? x.test.name + ' (' + fmtPct(x.relativeToMeanPct) + ' względem klasy)' : null;
  const measured = changes.filter((x) => x.pct !== null).length;
  return {
    summary: `Ukończono ${scores.done} z ${session.testIds.length} prób.`,
    changes: measured
      ? `W porównaniu z poprzednimi pomiarami poprawa wystąpiła w ${improvements.length} z ${measured} prób, a pogorszenie w ${declines.length}.`
      : pairs.length
        ? 'Przy zerowym wyniku wyjściowym zmiana procentowa jest nieokreślona.'
        : 'Do obliczenia zmiany potrzeba dwóch porównywalnych wyników tej samej próby.',
    best: title(best),
    weak: title(weak),
    improvements,
    declines,
    recommendations: analysis.recommendations,
    limited: analysis.isPreliminary,
    scores,
  };
}
const DATA_VERSION = 5;
function makeEmpty(mode = 'real') {
  return {
    version: DATA_VERSION,
    mode,
    athletes: [],
    tests: clone(DEFAULT_TESTS),
    sessions: [],
    norms: [],
    templates: clone(TEMPLATES),
    chartComments: {},
    settings: {
      weights: { speed: 1, power: 1, endurance: 1, agility: 1, stability: 1 },
      remindWeeks: 8,
    },
    updatedAt: new Date().toISOString(),
  };
}

// Legacy utility for an explicit, offline conversion of a copy only.
// Never run this when opening a database or restoring a backup.
function stripDemoSeed(original) {
  const d = safeData(original);
  if (d.mode !== 'demo') return d;
  d.athletes = d.athletes.filter((a) => !/^demo-a\d+$/.test(String(a.id || '')));
  const allowed = new Set(d.athletes.map((a) => a.id));
  d.sessions = d.sessions
    .filter((s) => !/^demo-s\d+$/.test(String(s.id || '')))
    .map((s) => ({
      ...s,
      participants: s.participants.filter((id) => allowed.has(id)),
      results: Object.fromEntries(Object.entries(s.results || {}).filter(([id]) => allowed.has(id))),
    }));
  d.norms = d.norms.filter((n) => !String(n.source || '').startsWith('SYMULACJA'));
  d.mode = 'real';
  d.updatedAt = new Date().toISOString();
  return d;
}
// Import only name and optional metadata from a user-selected local file.
// The file never needs to be published on the public hosting server.
function parseRoster(text, filename = 'lista.json') {
  text = text.replace(/^\ufeff/, '');
  const cleanName = (x) => {
    if (x != null && typeof x !== 'string') throw Error('Dane zawodnika muszą być tekstem.');
    return (x || '').normalize('NFC').replace(/\s+/g, ' ').trim();
  };
  let rows = [];
  if (
    /\.json$/i.test(filename) ||
    text.trimStart().startsWith('{') ||
    text.trimStart().startsWith('[')
  ) {
    const parsed = JSON.parse(text);
    rows = Array.isArray(parsed) ? parsed : parsed?.athletes;
    if (!Array.isArray(rows)) throw Error('Plik JSON musi zawierać listę zawodników.');
  } else {
    const normalized = text.split(/\r?\n/).filter((line) => line.trim());
    if (normalized.length < 2) throw Error('Brak wierszy w CSV.');
    const sep = normalized[0].includes(';') ? ';' : ',';
    const parseLine = (l) => {
      let out = [],
        buf = '',
        quoted = false;
      for (let i = 0; i < l.length; i++) {
        const c = l[i];
        if (c === '"') {
          if (quoted && l[i + 1] === '"') {
            buf += '"';
            i++;
          } else quoted = !quoted;
        } else if (c === sep && !quoted) {
          out.push(buf);
          buf = '';
        } else buf += c;
      }
      if (quoted) throw Error('Niedomknięty cudzysłów w pliku CSV.');
      out.push(buf.trim());
      return out;
    };
    const head = parseLine(normalized.shift()).map((x) => cleanName(x).toLowerCase());
    if (new Set(head).size !== head.length) throw Error('Powtórzona kolumna w pliku CSV.');
    const pick = (row, ...aliases) => {
      const i = head.findIndex((h) => aliases.includes(h));
      return i >= 0 ? row[i] || '' : '';
    };
    rows = normalized.map((line) => {
      const r = parseLine(line);
      return {
        name: pick(r, 'imię i nazwisko', 'imie i nazwisko', 'name', 'zawodnik'),
        group: pick(r, 'grupa', 'group'),
        birth: pick(r, 'data urodzenia', 'birth'),
        sex: pick(r, 'płeć', 'plec', 'sex'),
        sport: pick(r, 'dyscyplina', 'sport'),
      };
    });
  }
  if (!rows.length || rows.length > 2000) throw Error('Lista musi zawierać od 1 do 2000 zawodników.');
  const uniques = new Set();
  return rows.map((item) => {
    const v = typeof item === 'string' ? { name: item } : item || {};
    const name = cleanName(v.name);
    if (!name || name.length > 110)
      throw Error('Co najmniej jeden zawodnik nie ma prawidłowego imienia i nazwiska.');
    const key = name.toLocaleLowerCase('pl-PL');
    if (uniques.has(key)) throw Error('Powtórzone imię i nazwisko na liście.');
    uniques.add(key);
    const birth = cleanName(v.birth);
    if (birth && !isCalendarDate(birth))
      throw Error('Nieprawidłowa data urodzenia. Użyj formatu RRRR-MM-DD lub zostaw puste pole.');
    return {
      name,
      birth,
      sex: ['M', 'K'].includes(v.sex) ? v.sex : 'all',
      group: cleanName(v.group) || 'Bez grupy',
      sport: cleanName(v.sport),
      height: null,
      weight: null,
      measured: '',
      started: '',
      notes: '',
    };
  });
}
function demoData() {
  const d = makeEmpty('demo');
  const names = Array.from({ length: 10 }, (_, i) => 'Demo ' + String(i + 1).padStart(2, '0'));
  names.forEach((name, i) =>
    d.athletes.push({
      id: 'demo-a' + i,
      name,
      birth: '',
      sex: 'all',
      sport: '',
      group: 'Klasa 5',
      notes: '',
    }),
  );
  const ids = TEMPLATES[0].ids;
  ['2026-01-10', '2026-03-14', '2026-05-22'].forEach((date, ix) => {
    const session = {
      id: 'demo-s' + ix,
      date,
      group: 'Klasa 5',
      name: 'Test kontrolny ' + (ix + 1),
      testIds: [...ids],
      testConfig: { situpsTimed: { durationSec: 45 } },
      participants: d.athletes.map((a) => a.id),
      participantGroups: Object.fromEntries(d.athletes.map((a) => [a.id, a.group])),
      results: {},
      notes: 'Demonstracja',
    };
    d.athletes.forEach((a, j) => {
      const step = j % 4 === 0 && ix === 2 ? -1 : ix;
      const values = [
        (5.7 + (j % 5) * 0.15 - step * 0.12).toFixed(2),
        1650 + 27 * (j % 7) - step * 12,
        15 + j + step,
        18 + (j % 4) + step,
        16 + (j % 3) + step,
        148 + 4 * (j % 7) + step * 3,
        20 + j + step * 2,
      ];
      session.results[a.id] = Object.fromEntries(
        ids.map((tid, k) => [tid, { status: 'ok', trials: [String(values[k])], note: '' }]),
      );
    });
    d.sessions.push(session);
  });
  return d;
}
function radarSVG(scores, oldScores = null, width = 450, height = 340) {
  const keys = CATS.slice(0, 5);
  const complete = (values) =>
    values &&
    keys.every(([key]) => Number.isFinite(values[key]) && values[key] >= 0 && values[key] <= 100);
  if (!complete(scores)) return '';
  const c = plotColors,
    cx = width / 2,
    cy = height * 0.48;
  const radius = Math.min(width * 0.248, height * 0.317);
  const point = (i, percent) => {
    const angle = (2 * Math.PI * i) / keys.length - Math.PI / 2;
    const r = (radius * percent) / 100;
    return [coord(cx + r * Math.cos(angle)), coord(cy + r * Math.sin(angle))];
  };
  const corners = (values) =>
    keys.map(([key], i) => point(i, values[key] ?? values).join(',')).join(' ');
  const font = width / 30;
  const labels = [
    [cx, cy - radius - font * 1.55, ['Szybkość']],
    [width * 0.864, cy - radius * 0.31, ['Siła i moc']],
    [width * 0.705, cy + radius * 0.81 + font * 1.9, ['Wytrzymałość']],
    [width * 0.295, cy + radius * 0.81 + font * 1.9, ['Zwinność', 'i koordynacja']],
    [width * 0.136, cy - radius * 0.31 - font * 0.55, ['Stabilizacja', 'i mobilność']],
  ];
  const out = [
    svgStart(
      width,
      height,
      'Oceny według wprowadzonych norm. ' +
        keys.map(([key, title]) => title + ' ' + nfmt(scores[key])).join(', '),
    ),
  ];
  for (const percent of [25, 50, 75, 100]) {
    out.push(`<polygon points="${corners(percent)}" fill="none" stroke="${c.grid}"/>`);
  }
  labels.forEach(([x, y, lines], i) => {
    const [ex, ey] = point(i, 100);
    out.push(`<path d="M${cx} ${cy}L${ex} ${ey}" stroke="${c.grid}"/>`);
    lines.forEach((text, row) =>
      out.push(
        `<text x="${x}" y="${coord(y + row * font * 1.18)}" font-size="${font}" text-anchor="middle" fill="${c.ink}">${text}</text>`,
      ),
    );
  });
  if (complete(oldScores)) {
    out.push(
      `<polygon points="${corners(oldScores)}" fill="#8496ac" fill-opacity=".08" stroke="#64748b" stroke-width="2" stroke-dasharray="5 4"/>`,
    );
  }
  out.push(
    `<polygon points="${corners(scores)}" fill="${c.blue}" fill-opacity=".12" stroke="${c.blue}" stroke-width="2.5"/>`,
  );
  for (const percent of [25, 50, 75, 100]) {
    out.push(
      `<text x="${cx + 6}" y="${cy - (radius * percent) / 100 - 3}" fill="${c.label}" font-size="${font * 0.8}">${percent}</text>`,
    );
  }
  keys.forEach(([key, title], i) => {
    const [x, y] = point(i, scores[key]);
    out.push(
      `<circle cx="${x}" cy="${y}" r="4" fill="${c.blue}" stroke="white" stroke-width="1.5"><title>${title} · ${nfmt(scores[key])}</title></circle>`,
    );
  });
  out.push('</svg>');
  return out.join('');
}
function lineSVG(points, test, width = 370, height = 190) {
  const valid = (points || []).filter((p) => Number.isFinite(p?.value));
  return valid.length ? historySVG(valid, test, width, height, false) : '<p>Brak wyników.</p>';
}
function csvCell(x) {
  let v = String(x ?? '');
  if (typeof x === 'string' && /^(?:\s*[=+@-]|[\t\r\n])/.test(v)) v = "'" + v;
  return /[";\r\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v;
}
function resultsTable(d) {
  const rows = [
    [
      'Data',
      'Sesja',
      'Grupa',
      'Zawodnik',
      'Data urodzenia',
      'Test',
      'Kategoria',
      'Wynik liczbowy',
      'Jednostka',
      'Status',
      'Uwagi',
      'ID sesji',
      'ID testu',
      'Limit brzuszków (s)',
    ],
  ];
  for (const s of d.sessions)
    for (const aid of s.participants) {
      const a = d.athletes.find((a) => a.id === aid);
      for (const tid of s.testIds) {
        const t = d.tests.find((t) => t.id === tid);
        if (!a || !t) continue;
        const entry = getResult(s, aid, tid),
          result = bestOf(entry, t);
        const status = entry?.status === 'ok' && result === null ? 'brak' : entry?.status || 'brak';
        rows.push([
          s.date,
          s.name,
          groupFor(a, s),
          a.name,
          a.birth || '',
          t.name,
          CATS.find((c) => c[0] === t.cat)?.[1] || t.cat,
          result ?? '',
          t.unit,
          status,
          entry?.note || '',
          s.id,
          tid,
          getTestDuration(s, tid) ?? '',
        ]);
      }
    }
  return rows;
}
function downloadBlob(blob, name) {
  const url = URL.createObjectURL(blob),
    a = document.createElement('a');
  a.href = url;
  a.download = name;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1500);
}
function exportCSV(d) {
  const rows = resultsTable(d);
  const csv = '\ufeff' + rows.map((row) => row.map(csvCell).join(';')).join('\r\n');
  downloadBlob(new Blob([csv], { type: 'text/csv;charset=utf-8' }), 'athlete-progress-wyniki.csv');
}
function exportJSON(d) {
  downloadBlob(
    new Blob([JSON.stringify(d, null, 2)], { type: 'application/json' }),
    'athlete-progress-kopia-' + TODAY() + '.json',
  );
}
// Simple dependency-free XLSX writer using ZIP stored entries and Office OpenXML.
const xmlEsc = (x) => escapeHTML(x);
function crc32(bytes) {
  let c = 0xffffffff;
  for (const b of bytes) {
    c ^= b;
    for (let j = 0; j < 8; j++) c = c & 1 ? (c >>> 1) ^ 0xedb88320 : c >>> 1;
  }
  return (c ^ 0xffffffff) >>> 0;
}
function zipBytes(files) {
  const enc = new TextEncoder(),
    chunks = [],
    central = [];
  let pos = 0;
  const u16 = (n) => [n & 255, (n >>> 8) & 255],
    u32 = (n) => [n & 255, (n >>> 8) & 255, (n >>> 16) & 255, (n >>> 24) & 255];
  for (const [name, content] of files) {
    const nm = enc.encode(name),
      buf = enc.encode(content),
      crc = crc32(buf),
      local = Uint8Array.from([
        ...u32(0x04034b50),
        ...u16(20),
        ...u16(0x0800),
        ...u16(0),
        ...u16(0),
        ...u16(0),
        ...u32(crc),
        ...u32(buf.length),
        ...u32(buf.length),
        ...u16(nm.length),
        ...u16(0),
        ...nm,
      ]);
    chunks.push(local, buf);
    central.push(
      Uint8Array.from([
        ...u32(0x02014b50),
        ...u16(20),
        ...u16(20),
        ...u16(0x0800),
        ...u16(0),
        ...u16(0),
        ...u16(0),
        ...u32(crc),
        ...u32(buf.length),
        ...u32(buf.length),
        ...u16(nm.length),
        ...u16(0),
        ...u16(0),
        ...u16(0),
        ...u16(0),
        ...u32(0),
        ...u32(pos),
        ...nm,
      ]),
    );
    pos += local.length + buf.length;
  }
  const size = central.reduce((a, b) => a + b.length, 0),
    end = Uint8Array.from([
      ...u32(0x06054b50),
      ...u16(0),
      ...u16(0),
      ...u16(files.length),
      ...u16(files.length),
      ...u32(size),
      ...u32(pos),
      ...u16(0),
    ]);
  return new Blob([...chunks, ...central, end], {
    type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
  });
}
function exportXLSX(d) {
  const rows = resultsTable(d);
  const letter = (n) => {
    let s = '';
    for (n++; n; n = Math.floor((n - 1) / 26)) s = String.fromCharCode(65 + ((n - 1) % 26)) + s;
    return s;
  };
  const sheet = rows
    .map(
      (row, r) =>
        `<row r="${r + 1}">${row
          .map((v, c) => {
            const cell = letter(c) + (r + 1);
            return typeof v === 'number'
              ? `<c r="${cell}"><v>${v}</v></c>`
              : `<c r="${cell}" t="inlineStr"><is><t>${xmlEsc(v)}</t></is></c>`;
          })
          .join('')}</row>`,
    )
    .join('');
  const files = [
    [
      '[Content_Types].xml',
      '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>',
    ],
    [
      '_rels/.rels',
      '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>',
    ],
    [
      'xl/workbook.xml',
      '<?xml version="1.0" encoding="UTF-8"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Wyniki" sheetId="1" r:id="rId1"/></sheets></workbook>',
    ],
    [
      'xl/_rels/workbook.xml.rels',
      '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>',
    ],
    [
      'xl/worksheets/sheet1.xml',
      `<?xml version="1.0" encoding="UTF-8"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetViews><sheetView showGridLines="1" workbookViewId="0"/></sheetViews><sheetData>${sheet}</sheetData></worksheet>`,
    ],
  ];
  downloadBlob(zipBytes(files), 'athlete-progress-wyniki.xlsx');
}
function parseNormsCSV(text, data) {
  const lines = text
    .replace(/^\ufeff/, '')
    .split(/\r?\n/)
    .filter((x) => x.trim());
  if (lines.length < 2) throw Error('Plik norm nie zawiera danych');
  const sep = lines[0].includes(';') ? ';' : ',';
  const parseLine = (l) => {
    const arr = [];
    let v = '',
      q = false;
    for (let i = 0; i < l.length; i++) {
      const c = l[i];
      if (c === '"' && l[i + 1] === '"' && q) {
        v += '"';
        i++;
      } else if (c === '"') q = !q;
      else if (c === sep && !q) {
        arr.push(v.trim());
        v = '';
      } else v += c;
    }
    arr.push(v.trim());
    return arr;
  };
  const header = parseLine(lines[0]).map((s) => s.toLowerCase()),
    idx = (k) => header.indexOf(k),
    cols = ['testid', 'agemin', 'agemax', 'sex', 'value', 'points', 'source'];
  if (cols.some((c) => idx(c) < 0))
    throw Error('Kolumny CSV: testId;ageMin;ageMax;sex;value;points;source');
  const groups = {};
  for (let i = 1; i < lines.length; i++) {
    const row = parseLine(lines[i]),
      at = (k) => row[idx(k)];
    const tid = at('testid');
    if (!data.tests.some((t) => t.id === tid)) throw Error(`Nieznany test: ${tid}`);
    if (['agemin', 'agemax', 'value', 'points', 'source'].some((k) => !at(k)?.trim()))
      throw Error('Uzupełnij wartości i źródło w wierszu ' + (i + 1));
    const minAge = Number(at('agemin')),
      maxAge = Number(at('agemax')),
      value = Number(at('value').replace(',', '.')),
      points = Number(at('points').replace(',', '.')),
      sex = at('sex') || 'all',
      source = at('source');
    if (
      [minAge, maxAge, value, points].some((x) => !Number.isFinite(x)) ||
      minAge > maxAge ||
      points < 0 ||
      points > 100 ||
      !['M', 'K', 'all'].includes(sex)
    )
      throw Error(`Błędny wiersz: ${i + 1}`);
    const key = [tid, minAge, maxAge, sex, source].join('|');
    if (!groups[key]) groups[key] = { id: uid(), tid, minAge, maxAge, sex, source, points: [] };
    groups[key].points.push({ v: value, p: points });
  }
  const arr = Object.values(groups);
  if (arr.some((n) => n.points.length < 2 || new Set(n.points.map((p) => p.v)).size !== n.points.length))
    throw Error('Każda skala wymaga przynajmniej dwóch progów');
  return arr;
}
