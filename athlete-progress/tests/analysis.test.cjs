const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const ts = require('typescript');

const source = ts.transpileModule(fs.readFileSync(path.join(__dirname, '../src/logic.ts'), 'utf8'), {
  compilerOptions: { target: ts.ScriptTarget.ES2019, module: ts.ModuleKind.None },
}).outputText;
const api = vm.runInNewContext(
  source +
    `
  ;({ makeEmpty, durationVal, parseTrial, bestOf, fmt, fmtPct, fmtDiff, progress, normScore,
    groupTestComparison, athleteTestStats, groupTrendFor, historyFor, recordFor, latestSession, lastMeasurement, measurementDue, progressLeaders, resultsTable, csvCell,
    sessionRanking, sessionRadar, historyRanking, groupChanges, groupCoachAnalysis, describeAthlete,
    ageAt, lineSVG, groupTrendSVG, groupDistributionSVG, radarSVG, DEFAULT_TESTS })
`,
);
const trial = (id) => api.DEFAULT_TESTS.find((t) => t.id === id);
const members = ['a', 'b', 'c', 'd', 'e', 'f'];
const group = 'Klasa 5';
const ok = (...trials) => ({ status: 'ok', trials });

function fixture(...sessions) {
  const d = api.makeEmpty();
  d.athletes = members.map((id) => ({ id, name: 'Test ' + id, group }));
  d.sessions = sessions;
  return d;
}

function session(id, date, tid, values, durationSec) {
  return {
    id,
    date,
    group: 'Wszystkie',
    testIds: [tid],
    participants: members.slice(0, values.length),
    testConfig: durationSec == null ? {} : { situpsTimed: { durationSec } },
    results: Object.fromEntries(values.map((value, i) => [members[i], { [tid]: ok(value) }])),
  };
}

test('clock inputs accept decimal separators and reject incomplete or malformed values', () => {
  assert.equal(api.durationVal(' 1:02:03,50 '), 3723.5);
  assert.equal(api.durationVal('65:00.4'), 3900.4);
  assert.equal(api.durationVal('0:00.05'), 0.05);
  assert.equal(api.fmt(3723.5, trial('run5000')), '1:02:03.50');
  assert.equal(api.fmt(59.999, trial('s30')), '1:00.00');
  for (const raw of [
    null,
    undefined,
    true,
    false,
    NaN,
    Infinity,
    [],
    {},
    '',
    ' ',
    '1e2',
    '0x10',
    '1.',
    '1:2',
    '1:60',
    ':30',
    '2::10',
    '1.2:03',
    '1:60:00',
    '1:01:60',
    '-4',
    '4,0,3',
  ]) {
    assert.equal(api.durationVal(raw), null, String(raw));
  }
});

test('only completed valid trials count, in their own units', () => {
  for (const id of ['s30', 'run5000', 'hangTime', 'jump']) {
    assert.equal(api.parseTrial('0', trial(id)), null);
  }
  for (const id of ['situpsTimed', 'benchEmpty30', 'rowEmpty30']) {
    assert.equal(api.parseTrial('0', trial(id)), 0);
    assert.equal(api.parseTrial('11.5', trial(id)), null);
    assert.equal(api.parseTrial('1:02', trial(id)), null);
  }
  assert.equal(api.bestOf(ok('', '5,13', '0', '4:88', '5,22'), trial('s30')), 5.13);
  assert.equal(api.bestOf(ok('1:02', '140,5', '145'), trial('jump')), 145);
  assert.equal(api.bestOf(ok('0:12', '0:13'), trial('hangTime')), 13);
  for (const status of ['absent', 'dnf', 'invalid', undefined]) {
    assert.equal(api.bestOf({ status, trials: [5] }, trial('s30')), null);
  }
});

test('class time comparison uses the best trial per child, competition ranks and signed changes', () => {
  const s = session('s', '2026-03-10', 's30', [5, 5, 6, 7, 8, 3]);
  s.results.f.s30.status = 'dnf';
  s.results.a.s30.trials.push(5.5);
  const data = fixture(s);
  const rows = api.sessionRanking(data, 's', 's30', group);
  assert.deepEqual(
    Array.from(rows, (x) => x.rank),
    [1, 1, 3, 4, 5],
  );
  assert.equal(rows[1].tied, true);
  assert.equal(rows[0].mean, 6.2);
  assert.equal(api.fmtDiff(rows[0].diffToMean, rows[0].test), '+1,2 s');
  assert.equal(api.fmtPct(rows[0].relativeToMeanPct), '+19,4%');
  assert.equal(api.groupTestComparison(data, 'f', 's', 's30').mean, null);
});

test('clock and decimal representations of one time get the same rank', () => {
  const s = session('s', '2026-03-10', 'hangTime', ['1:08.04', '68.04', 68.04, '1:08,04', '68,04']);
  const ranking = api.sessionRanking(fixture(s), 's', 'hangTime', group);
  assert.equal(ranking.length, 5);
  assert.ok(ranking.every((x) => x.rank === 1 && x.tied && x.diffToMean === 0));
});

test('zero averages and equal times cannot fabricate positive or negative differences', () => {
  const s = session('s', '2026-01-10', 'benchEmpty30', [0, 0, 0, 0, 0]);
  const stat = api.athleteTestStats(fixture(s), 'a', 's', 'benchEmpty30');
  assert.equal(stat.mean, 0);
  assert.equal(stat.relativeToMeanPct, null);
  assert.equal(stat.tied, true);
  assert.equal(stat.rank, 1);
  assert.equal(stat.percentile, 50);
  assert.match(api.groupDistributionSVG(stat), /Wszystkie wyniki są równe/);
  const equal = session('s', '2026-01-10', 's30', [5.1, 5.1, 5.1, 5.1, 5.1, 5.1]);
  assert.equal(api.groupTestComparison(fixture(equal), 'a', 's', 's30').relativeToMeanPct, 0);
  assert.equal(api.progress(0, 1, trial('benchEmpty30')), null);
  assert.equal(api.progress(undefined, 4, trial('s30')), null);
});

test('four valid finishes hide all class metrics, including plots, while preserving personal data', () => {
  const s = session('s', '2026-05-01', 's30', [4, 5, 6, 7, '1:70', 8]);
  s.results.f.s30.status = 'absent';
  const d = fixture(s);
  const stat = api.athleteTestStats(d, 'a', 's', 's30');
  assert.equal(stat.value, 4);
  assert.equal(stat.n, 4);
  assert.equal(stat.canCompare, false);
  for (const field of [
    'rank',
    'mean',
    'median',
    'diffToMean',
    'diffToMedian',
    'percentile',
    'relativeToMeanPct',
  ]) {
    assert.equal(stat[field], null);
  }
  assert.equal(stat.values.length, 0);
  assert.equal(api.sessionRanking(d, 's', 's30', group).length, 0);
  assert.equal(api.historyRanking(d, 'a', 's', 's30').length, 0);
  assert.equal(api.sessionRadar(d, 'a', 's').done, 0);
  assert.equal(api.groupDistributionSVG(stat), '');
  assert.equal(api.groupCoachAnalysis(d, 'a', 's').best, null);
});

test('group snapshots preserve historical class membership through a transfer', () => {
  const s1 = session('a', '2026-01-01', 's30', [5, 6, 7, 8, 9, 2]);
  const s2 = session('b', '2026-02-01', 's30', [4, 5, 6, 7, 8, 9]);
  s1.participantGroups = Object.fromEntries(members.map((id) => [id, id === 'f' ? 'Klasa 6' : group]));
  s2.group = 'Klasa 6';
  const data = fixture(s1, s2);
  data.athletes[0].group = 'Klasa 6';
  assert.equal(api.groupTestComparison(data, 'a', 'a', 's30').mean, 7);
  assert.equal(api.groupTestComparison(data, 'f', 'a', 's30').mean, null);
  assert.equal(api.groupTestComparison(data, 'a', 'b', 's30').mean, 6.5);
  const trend = api.groupTrendFor(data, 'a', 'b', 's30');
  assert.deepEqual(
    Array.from(trend, (p) => p.mean),
    [null, 6.5],
  );
  assert.deepEqual(
    Array.from(trend, (p) => p.value),
    [5, 4],
  );
  assert.equal(api.historyRanking(data, 'a', 'b', 's30').length, 1);
  assert.equal(api.groupChanges(data, 'b', 'Klasa 6').length, 0);
});

test('same-day chronology follows insertion order and never leaks future results or records', () => {
  const first = session('z', '2026-05-03', 'jump', [150, 140, 180, 160, 170]);
  const second = session('a', '2026-05-03', 'jump', [155, 140, 180, 160, 170]);
  const earlier = session('y', '2026-04-03', 'jump', [125, 140, 180, 160, 170]);
  const data = fixture(first, second, earlier);
  const stat = api.athleteTestStats(data, 'a', 'z', 'jump');
  assert.equal(stat.record, 150);
  assert.equal(stat.isRecord, true);
  assert.equal(stat.previousPct, 20);
  assert.equal(api.latestSession(data, 'a').id, 'a');
  assert.equal(api.recordFor(data, 'a', trial('jump'), earlier), 125);
  const latest = api.athleteTestStats(data, 'a', 'a', 'jump');
  assert.equal(latest.firstPct, 24);
  assert.equal(latest.previousValue, 150);
  assert.equal(api.groupTrendFor(data, 'a', 'z', 'jump').length, 2);
  assert.deepEqual(
    Array.from(api.historyRanking(data, 'a', 'a', 'jump'), (p) => p.sid),
    ['y', 'z', 'a'],
  );
});

test('sit-ups use the preceding comparable completed trial and skip incompatible or missing protocols', () => {
  const make = (id, value, limit) =>
    session(id, '2026-01-0' + id, 'situpsTimed', [value, 25, 30, 35, 40], limit);
  const data = fixture(
    make('1', 20, 30),
    make('2', 30, 60),
    make('3', 40),
    make('4', null, 30),
    make('5', 25, '30'),
  );
  const prior = api.athleteTestStats(data, 'a', '1', 'situpsTimed');
  assert.equal(prior.isRecord, false);
  assert.equal(prior.firstPct, null);
  const missing = api.athleteTestStats(data, 'a', '3', 'situpsTimed');
  assert.equal(missing.value, 40);
  assert.equal(missing.mean, null);
  assert.equal(missing.previousPct, null);
  const current = api.athleteTestStats(data, 'a', '5', 'situpsTimed');
  assert.equal(current.previousDate, '2026-01-01');
  assert.equal(current.previousPct, 25);
  assert.equal(current.record, 25);
  assert.equal(current.measurementCount, 2);
  assert.equal(api.describeAthlete(data, 'a', '5').improvements[0].pct, 25);
  assert.deepEqual(
    Array.from(api.historyRanking(data, 'a', '5', 'situpsTimed'), (p) => p.sid),
    ['1', '5'],
  );
});

test('group progress averages paired changes from a single pair of sessions, with a privacy threshold', () => {
  const prev = session('p', '2026-01-01', 'benchEmpty30', [0, 10, 10, 20, 10, 10]);
  const next = session('n', '2026-02-01', 'benchEmpty30', [5, 15, 10, 10, 20, 10]);
  const d = fixture(prev, next);
  const stats = api.groupChanges(d, 'n', group);
  assert.equal(stats.length, 1);
  assert.equal(stats[0].count, 5);
  assert.equal(stats[0].avg, 20);
  assert.equal(stats[0].fromSid, 'p');
  prev.results.f.benchEmpty30.status = 'absent';
  assert.equal(api.groupChanges(d, 'n', group).length, 0);
});

test('missing class means do not erase personal points or connect the class line across gaps', () => {
  const make = (id) => session(id, '2026-02-0' + id, 'hangTime', [10 + Number(id), 20, 25, 30, 35]);
  const data = fixture(make('1'), make('2'), make('3'));
  data.sessions[1].results.e.hangTime.status = 'dnf';
  const points = api.groupTrendFor(data, 'a', '3', 'hangTime');
  assert.equal(points.length, 3);
  assert.equal(points[1].mean, null);
  const svg = api.groupTrendSVG(points, trial('hangTime'));
  assert.equal((svg.match(/<rect /g) || []).length, 2);
  assert.equal((svg.match(/<circle /g) || []).length, 3);
  assert.match(svg, /<path d="M[\d. ]+M[\d. ]+" fill="none" stroke="#087e70"/);
  assert.doesNotMatch(svg, /NaN|Infinity|undefined/);
});

test('chart direction and labels remain readable across a long series, while user text stays escaped', () => {
  const points = Array.from({ length: 60 }, (_, i) => ({
    date: '2026-09-10',
    value: 10 - i * 0.01,
    mean: 999,
    n: 1,
  }));
  const svg = api.groupTrendSVG(points, { ...trial('s30'), name: '<img onerror=alert()>' });
  assert.doesNotMatch(svg, /<img|999|#087e70|NaN|Infinity/);
  assert.ok(svg.match(/10\.09\.26<\/text>/g).length <= 6);
  const coords = /<polyline points="([^"]+)"/
    .exec(svg)[1]
    .split(' ')
    .map((p) => Number(p.split(',')[1]));
  assert.ok(coords[0] > coords[coords.length - 1]);
  assert.doesNotMatch(
    api.lineSVG([{ value: 0, date: '2026-09-10' }], trial('rowEmpty30')),
    /NaN|Infinity/,
  );
});

test('missing data never generates a class conclusion or a fictitious score', () => {
  const s = session('s', '2026-02-01', 's30', [null, '', null, null, null]);
  const d = fixture(s);
  const analysis = api.groupCoachAnalysis(d, 'a', 's');
  assert.equal(analysis.best, null);
  assert.equal(analysis.recommendations.length, 3);
  assert.equal(analysis.isPreliminary, true);
  assert.equal(api.athleteTestStats(d, 'a', 's', 'jump'), null);
  assert.equal(api.athleteTestStats(d, 'f', 's', 's30'), null);
  assert.equal(api.describeAthlete(d, 'a', 's').scores.overall, null);
});

test('invalid or unknown birth dates do not produce ages or point-based evaluations', () => {
  for (const birth of [null, '', '2020-02-30', '2030-01-01', '2020-01-00']) {
    assert.equal(api.ageAt(birth, '2026-03-01'), null);
  }
  assert.equal(api.ageAt('2015-03-02', '2026-03-01'), 10);
  assert.equal(api.ageAt('2015-03-02', '2026-03-02'), 11);
  const d = fixture();
  d.athletes[0].birth = '2015-03-02';
  d.norms = [{ tid: 's30', source: 'SYMULACJA', sex: 'all', minAge: 8, maxAge: 18, points: [] }];
  assert.equal(api.normScore(d, 'a', 's30', 5, '2026-03-02'), null);
  assert.equal(api.radarSVG({ speed: 10, power: 50 }), '');
});

test('endurance uses seconds internally and a faster 5 km time is a positive improvement', () => {
  const d = fixture(
    session('1', '2026-02-01', 'run5000', ['30:00', '31:00', '32:00', '33:00', '34:00']),
    session('2', '2026-04-01', 'run5000', ['27:00', '28:00', '29:00', '30:00', '31:00']),
  );
  const current = api.athleteTestStats(d, 'a', '2', 'run5000');
  assert.equal(current.value, 1620);
  assert.equal(current.diffToMean, 120);
  assert.equal(current.previousPct, 10);
  assert.equal(current.rank, 1);
  const analysis = api.groupCoachAnalysis(d, 'a', '2');
  assert.equal(analysis.isPreliminary, true);
  assert.match(analysis.notes.join(' '), /Dwa pomiary/);
  assert.match(analysis.recommendations[0], /równe tempo/);
});

test('empty, invalid, absent and DNF rows do not restart the retest clock', () => {
  const d = fixture(
    session('s1', '2025-01-02', 's30', [5, 6, 7]),
    session('s2', '2026-03-01', 's30', [0, 4, 4]),
  );
  d.sessions[1].results.b.s30.status = 'absent';
  d.sessions[1].results.c.s30.status = 'dnf';
  for (const id of ['a', 'b', 'c']) {
    assert.equal(api.lastMeasurement(d, id).id, 's1');
    assert.equal(api.measurementDue(d, id, Date.parse('2026-03-02')), true);
  }
  assert.equal(api.lastMeasurement(d, 'd'), null);
});
test('paired progress leaders are hidden under five and never cross groups', () => {
  const d = fixture(
    session('s1', '2026-01-01', 's30', [6, 6, 6, 6, 6, 6]),
    session('s2', '2026-02-01', 's30', [5, 5, 5, 4, 4, 3]),
  );
  d.athletes[5].group = 'Klasa 6';
  const list = api.progressLeaders(d, d.sessions[1], group);
  assert.equal(list.length, 5);
  assert.equal(list[0].athlete.id, 'd');
  d.sessions[0].results.b.s30.status = 'absent';
  assert.equal(api.progressLeaders(d, d.sessions[1], group).length, 0);
});
test('spreadsheet exports retain the session protocol and neutralize formula cells', () => {
  const d = fixture(session('s1', '2026-01-01', 'situpsTimed', [9], 45));
  d.sessions[0].participantGroups = { a: '5B' };
  const row = api.resultsTable(d)[1];
  assert.equal(row[2], '5B');
  assert.equal(row[11], 's1');
  assert.equal(row[13], 45);
  assert.equal(api.csvCell('=2+2'), "'=2+2");
  assert.equal(api.csvCell('a;b'), '"a;b"');
});
