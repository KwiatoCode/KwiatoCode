const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const source = fs.readFileSync(path.join(__dirname, '../dist/app.js'), 'utf8');
const c = {
  console,
  window: { React: { Component: class {}, createElement: (...x) => x }, ReactDOM: { render() {} } },
  document: { getElementById: () => ({}) },
  Date,
  Math,
  crypto: require('node:crypto').webcrypto,
  Blob,
  TextEncoder,
  URL,
  setTimeout,
  clearTimeout,
};
vm.createContext(c);
vm.runInContext(source, c);
const run = (s) => vm.runInContext(s, c);
test('29 definitions across 6 test categories', () => {
  assert.equal(run('DEFAULT_TESTS.length'), 29);
  assert.equal(run('CATS.length'), 6);
});
test('demo isolated: ten fictional athletes, three sessions', () => {
  assert.equal(run('demoData().mode'), 'demo');
  assert.equal(run('demoData().athletes.length'), 10);
  assert.equal(run('demoData().sessions.length'), 3);
});
test('new real database contains no fictional data and no norms', () => {
  assert.equal(run('makeEmpty().athletes.length'), 0);
  assert.equal(run('makeEmpty().norms.length'), 0);
});
test('best time is lower', () => {
  assert.equal(run("bestOf({status:'ok',trials:['5.7','5.2']},{lower:true})"), 5.2);
});
test('best strength test is higher', () => {
  assert.equal(run("bestOf({status:'ok',trials:['130','135']},{lower:false})"), 135);
});
test('absent test is ignored', () => {
  assert.equal(run("bestOf({status:'absent',trials:['5.0']},{lower:true})"), null);
});
test('duration 1:30.55 converts to seconds', () => {
  assert.equal(run("durationVal('1:30.55')"), 90.55);
});
test('lower time improves by +20 percent', () => {
  assert.equal(run('progress(5,4,{lower:true})'), 20);
});
test('more distance improves by +20 percent', () => {
  assert.equal(run('progress(100,120,{lower:false})'), 20);
});
test('zero baseline cannot produce a percentage', () => {
  assert.equal(run('progress(0,120,{lower:false})'), null);
});
test('demo never supplies invented norms and radar remains available', () => {
  const s = run('sessionScores(demoData(),"demo-a1",demoData().sessions[0])');
  assert.equal(s.complete, false);
  assert.equal(s.overall, null);
  assert.equal(run('demoData().norms.length'), 0);
  assert.match(run('radarSVG({speed:1,power:1,endurance:1,agility:1,stability:1})'), /<polygon/);
});
test('no real norms means no numeric score', () => {
  assert.equal(run('sessionScores(makeEmpty(),"x",{results:{},date:"2026-01-01"}).overall'), null);
});
test('each demo athlete has exactly three measurements in standard speed test', () => {
  assert.equal(run('historyFor(demoData(),"demo-a1","s30").length'), 3);
});
test('descriptive assessment has three tailored recommendations', () => {
  const d = run('demoData()');
  c.__test = d;
  assert.equal(run('describeAthlete(__test,"demo-a1","demo-s2").recommendations.length'), 3);
});
test('report generates printable SVG graphics and header', () => {
  const a = run('new App()');
  a.state.data = run('demoData()');
  const r = a.reportDocument([['demo-a1', 'demo-s2']]);
  assert.match(r, /Drukuj \/ Zapisz jako PDF/);
  assert.match(r, /<svg/);
  assert.match(r, /DANE DEMONSTRACYJNE/);
});

test('demo migration discards fictional records while retaining real custom entries', () => {
  const d = run('demoData()');
  d.athletes.push({
    id: 'real1',
    name: 'Zawodnik Rzeczywisty',
    group: 'Grupa',
    sex: 'all',
    birth: '',
    sport: '',
  });
  c.__demom = d;
  const migrated = run('stripDemoSeed(__demom)');
  assert.equal(migrated.mode, 'real');
  assert.equal(migrated.athletes.length, 1);
  assert.equal(migrated.sessions.length, 0);
  assert.equal(migrated.norms.length, 0);
});
test('local roster import accepts 20 names and never fills missing ages', () => {
  const r = run(
    'parseRoster(JSON.stringify({athletes:Array.from({length:20},(_,i)=>({name:"Zawodnik " +(i+1),group:"Grupa"}))}),"lista.json")',
  );
  assert.equal(r.length, 20);
  assert.equal(r[0].birth, '');
  assert.equal(r[0].sex, 'all');
});
test('roster import rejects duplicate names', () => {
  assert.throws(() =>
    run(
      'parseRoster(JSON.stringify({athletes:[{name:"Kowalski Jan"},{name:"Kowalski Jan"}]}),"lista.json")',
    ),
  );
});

test('the default battery uses exactly seven specified tests and correct measurement directions', () => {
  const v = run('TEMPLATES[0]');
  assert.equal(v.name, 'Moje testy – 7 prób');
  assert.equal(v.ids.length, 7);
  const wanted = {
    s30: ['s', true],
    run5000: ['s', true],
    situpsTimed: ['powt.', false],
    benchEmpty30: ['powt.', false],
    rowEmpty30: ['powt.', false],
    jump: ['cm', false],
    hangTime: ['s', false],
  };
  assert.deepEqual(Array.from(v.ids), Object.keys(wanted));
  for (const id of v.ids) {
    const z = run('DEFAULT_TESTS.find(t=>t.id===' + JSON.stringify(id) + ')');
    assert.equal(z.unit, wanted[id][0]);
    assert.equal(z.lower, wanted[id][1]);
  }
});
test('migration adds tests without touching user athletes, sessions, norms or custom templates', () => {
  const d = run('makeEmpty()');
  d.tests = d.tests.filter(
    (t) => !['run5000', 'situpsTimed', 'benchEmpty30', 'rowEmpty30', 'hangTime'].includes(t.id),
  );
  d.templates = d.templates.filter((t) => t.name !== 'Moje testy – 7 prób');
  d.athletes = [{ id: 'a7', name: 'Zawodnik' }];
  d.sessions = [
    {
      id: 'z1',
      date: '2026-01-01',
      participants: ['a7'],
      testIds: ['s30'],
      results: { a7: { s30: { status: 'ok', trials: ['5.3'] } } },
    },
  ];
  d.norms = [
    {
      id: 'n7',
      tid: 's30',
      minAge: 0,
      maxAge: 0,
      sex: 'all',
      source: 'TEST',
      points: [
        { v: 0, p: 0 },
        { v: 1, p: 0 },
      ],
    },
  ];
  c.__old = d;
  const migrated = run('safeData(__old)');
  assert.equal(migrated.tests.length, 29);
  assert.equal(migrated.athletes.length, 1);
  assert.equal(migrated.sessions[0].results.a7.s30.trials[0], '5.3');
  assert.equal(migrated.norms[0].id, 'n7');
  c.__migrated = migrated;
  const again = run('safeData(__migrated)');
  assert.equal(again.tests.length, 29);
  assert.equal(again.templates.filter((t) => t.name === 'Moje testy – 7 prób').length, 1);
});
test('sit-up sessions with different timed limits are not compared', () => {
  const d = run('makeEmpty()');
  d.athletes = [{ id: 'a1', name: 'Próba' }];
  const mk = (id, date, duration, value) => ({
    id,
    date,
    participants: ['a1'],
    testIds: ['situpsTimed'],
    testConfig: { situpsTimed: { durationSec: duration } },
    results: { a1: { situpsTimed: { status: 'ok', trials: [String(value)] } } },
  });
  d.sessions = [
    mk('x1', '2026-01-01', 30, 20),
    mk('x2', '2026-02-01', 60, 42),
    mk('x3', '2026-03-01', 30, 24),
  ];
  c.__timed = d;
  const hist = run('historyFor(__timed,"a1","situpsTimed")');
  assert.equal(hist.length, 2);
  assert.equal(hist[0].value, 20);
  assert.equal(hist[1].value, 24);
  assert.equal(
    run('compatibleForComparison("situpsTimed",__timed.sessions[0],__timed.sessions[1])'),
    false,
  );
  assert.equal(
    run('compatibleForComparison("rowEmpty30",__timed.sessions[0],__timed.sessions[1])'),
    true,
  );
});

test('individual cohort rankings use same session and group, excluding absent children', () => {
  const d = run('makeEmpty()');
  d.athletes = [
    { id: 'a', name: 'A', group: 'G' },
    { id: 'b', name: 'B', group: 'G' },
    { id: 'c', name: 'C', group: 'G' },
    { id: 'd', name: 'D', group: 'G' },
    { id: 'e', name: 'E', group: 'H' },
    { id: 'f', name: 'F', group: 'G' },
  ];
  d.sessions = [
    {
      id: 's',
      date: '2026-01-01',
      group: 'Wszystkie',
      testIds: ['s30'],
      participants: ['a', 'b', 'c', 'd', 'e', 'f'],
      results: {
        a: { s30: { status: 'ok', trials: ['5.0'] } },
        b: { s30: { status: 'ok', trials: ['4.8'] } },
        c: { s30: { status: 'ok', trials: ['5.0'] } },
        d: { s30: { status: 'ok', trials: ['5.4'] } },
        e: { s30: { status: 'ok', trials: ['3.8'] } },
        f: { s30: { status: 'absent', trials: ['4.1'] } },
      },
    },
  ];
  c.__rank = d;
  const a = run('groupTestComparison(__rank,"a","s","s30")');
  assert.equal(a.n, 4);
  assert.equal(a.rank, null);
  assert.equal(a.tied, false);
  assert.equal(a.median, null);
  assert.equal(a.percentile, null);
  assert.equal(a.mean, null);
  assert.equal(a.values.length, 0);
  assert.equal(run('groupTestComparison(__rank,"f","s","s30").value'), null);
  assert.equal(run('groupTestComparison(__rank,"e","s","s30").n'), 1);
});

test('repetition counts also respect the same anonymity threshold', () => {
  const d = run('makeEmpty()');
  d.athletes = [
    { id: 'a', group: 'G' },
    { id: 'b', group: 'G' },
    { id: 'c', group: 'G' },
  ];
  d.sessions = [
    {
      id: 's',
      date: '2026-01-01',
      testIds: ['benchEmpty30'],
      participants: ['a', 'b', 'c'],
      results: {
        a: { benchEmpty30: { status: 'ok', trials: ['28'] } },
        b: { benchEmpty30: { status: 'ok', trials: ['30'] } },
        c: { benchEmpty30: { status: 'ok', trials: ['20'] } },
      },
    },
  ];
  c.__strength = d;
  assert.equal(run('groupTestComparison(__strength,"b","s","benchEmpty30").rank'), null);
  assert.equal(run('groupTestComparison(__strength,"b","s","benchEmpty30").median'), null);
});

test('trend uses same timed situps protocol and filters incompatible sessions', () => {
  const d = run('makeEmpty()');
  d.athletes = ['a', 'b', 'c', 'd', 'e'].map((id) => ({ id, group: 'G' }));
  const mk = (id, date, dur, v) => ({
    id,
    date,
    testIds: ['situpsTimed'],
    participants: ['a', 'b', 'c', 'd', 'e'],
    testConfig: { situpsTimed: { durationSec: dur } },
    results: {
      a: { situpsTimed: { status: 'ok', trials: [String(v)] } },
      b: { situpsTimed: { status: 'ok', trials: [String(v + 10)] } },
      c: { situpsTimed: { status: 'ok', trials: [String(v + 4)] } },
      d: { situpsTimed: { status: 'ok', trials: [String(v + 6)] } },
      e: { situpsTimed: { status: 'ok', trials: [String(v + 8)] } },
    },
  });
  d.sessions = [
    mk('s1', '2026-01-01', 30, 20),
    mk('s2', '2026-02-01', 60, 44),
    mk('s3', '2026-03-01', 30, 25),
  ];
  c.__proto = d;
  const trend = run('groupTrendFor(__proto,"a","s3","situpsTimed")');
  assert.equal(trend.length, 2);
  assert.equal(trend[0].median, 26);
  assert.equal(trend[1].median, 31);
});

test('single-athlete report has anonymous group distribution and personalized recommendations', () => {
  const d = run('makeEmpty()');
  d.athletes = Array.from({ length: 6 }, (_, i) => ({
    id: 'a' + i,
    name: 'Dziecko ' + i,
    group: 'Klasa 4',
    birth: '',
  }));
  const tests = ['s30', 'run5000', 'situpsTimed', 'benchEmpty30', 'rowEmpty30', 'jump', 'hangTime'];
  d.sessions = [
    {
      id: 's1',
      date: '2026-01-01',
      testIds: tests,
      participants: d.athletes.map((x) => x.id),
      testConfig: { situpsTimed: { durationSec: 30 } },
      results: {},
    },
  ];
  d.athletes.forEach((a, i) => {
    d.sessions[0].results[a.id] = {};
    for (const tid of tests)
      d.sessions[0].results[a.id][tid] = {
        status: 'ok',
        trials: [
          String(
            (tid === 's30'
              ? 5
              : tid === 'run5000'
                ? 1500
                : tid === 'jump'
                  ? 180
                  : tid === 'hangTime'
                    ? 45
                    : 25) + i,
          ),
        ],
      };
  });
  c.__private = d;
  const app = run('new App()');
  app.state.data = d;
  const html = app.reportSection('a0', 's1');
  assert.match(html, /Wyniki na tle klasy/);
  assert.match(html, /ŚR. KLASY/);
  assert.match(html, /Kierunki dalszej pracy/);
  assert.match(html, /Dziecko 0/);
  assert.doesNotMatch(html, /Dziecko [1-5]/);
  assert.match(html, /circle/);
  assert.equal((html.match(/class="test-row"/g) || []).length, 7);
  assert.equal((html.match(/class="test-mini"/g) || []).length, 7);
});

test('individual report hides statistics of groups smaller than 5', () => {
  const d = run('makeEmpty()');
  d.athletes = ['a', 'b'].map((id) => ({ id, name: id, group: 'G' }));
  d.sessions = [
    {
      id: 's',
      date: '2026-01-01',
      participants: ['a', 'b'],
      testIds: ['s30'],
      results: {
        a: { s30: { status: 'ok', trials: ['5'] } },
        b: { s30: { status: 'ok', trials: ['6'] } },
      },
    },
  ];
  const app = run('new App()');
  app.state.data = d;
  const html = app.reportSection('a', 's');
  assert.match(html, /Ranking i rozkład od <b>5 wyników/);
  assert.doesNotMatch(html, /6,00 s/);
  assert.doesNotMatch(html, /Miejsce 1 z 2/);
});

test('class mean is arithmetic average of valid 30m results and a faster time is better', () => {
  const d = run('makeEmpty()');
  d.athletes = Array.from({ length: 6 }, (_, i) => ({ id: 'a' + i, group: 'Klasa 5' }));
  d.athletes.push({ id: 'other', group: 'Klasa 6' });
  const participants = d.athletes.map((a) => a.id);
  const results = Object.fromEntries(
    participants.map((id, i) => [id, { s30: { status: 'ok', trials: [String(i === 6 ? 1 : 4 + i)] } }]),
  );
  results.a5.s30.status = 'absent';
  d.sessions = [{ id: 's1', date: '2026-11-06', testIds: ['s30'], participants, results }];
  c.__classRun = d;
  const x = run('groupTestComparison(__classRun,"a0","s1","s30")');
  assert.equal(x.n, 5);
  assert.equal(x.mean, 6);
  assert.equal(x.rank, 1);
  assert.equal(x.relativeToMeanPct, (100 * (6 - 4)) / 6);
  assert.equal(run('groupTestComparison(__classRun,"other","s1","s30").n'), 1);
});
test('the class mean for repetitions uses larger-is-better and excludes unfinished attempts', () => {
  const d = run('makeEmpty()');
  d.athletes = Array.from({ length: 5 }, (_, i) => ({ id: 'a' + i, group: 'Klasa 5' }));
  d.sessions = [
    {
      id: 's',
      date: '2026-11-06',
      testIds: ['benchEmpty30'],
      participants: d.athletes.map((a) => a.id),
      results: {},
    },
  ];
  [20, 25, 30, 35, 40].forEach(
    (v, i) => (d.sessions[0].results['a' + i] = { benchEmpty30: { status: 'ok', trials: [String(v)] } }),
  );
  c.__classStrength = d;
  const x = run('groupTestComparison(__classStrength,"a4","s","benchEmpty30")');
  assert.equal(x.mean, 30);
  assert.equal(x.relativeToMeanPct, 100 / 3);
  assert.equal(x.diffToMean, 10);
});
test('there is no percent difference when all class test results are zero', () => {
  const d = run('makeEmpty()');
  d.athletes = Array.from({ length: 5 }, (_, i) => ({ id: 'a' + i, group: 'Klasa 5' }));
  d.sessions = [
    {
      id: 's',
      date: '2026-11-06',
      testIds: ['push'],
      participants: d.athletes.map((a) => a.id),
      results: {},
    },
  ];
  for (const a of d.athletes) d.sessions[0].results[a.id] = { push: { status: 'ok', trials: ['0'] } };
  c.__classZeros = d;
  const x = run('groupTestComparison(__classZeros,"a0","s","push")');
  assert.equal(x.mean, 0);
  assert.equal(x.relativeToMeanPct, null);
});
test('imported 2026 November group migrates to class 5 without deleting recorded tests', () => {
  const d = run('makeEmpty()');
  d.athletes = [
    { id: 'a', name: 'Przykładowy uczeń', group: 'Lista listopad 2026' },
    { id: 'b', name: 'Inna grupa', group: 'Klasa 6' },
  ];
  d.sessions = [
    {
      id: 's',
      date: '2026-11-01',
      testIds: ['s30'],
      participants: ['a'],
      results: { a: { s30: { status: 'ok', trials: ['5.5'] } } },
    },
  ];
  c.__previousRoster = d;
  const after = run('safeData(__previousRoster)');
  assert.equal(after.athletes[0].group, 'Klasa 5');
  assert.equal(after.athletes[1].group, 'Klasa 6');
  assert.equal(after.sessions[0].results.a.s30.trials[0], '5.5');
});
test('report uses class mean for each exercise but contains no other child names', () => {
  const d = run('makeEmpty()');
  d.athletes = Array.from({ length: 5 }, (_, i) => ({
    id: 'a' + i,
    name: 'Uczeń ' + i,
    group: 'Klasa 5',
  }));
  const ids = ['s30', 'run5000', 'situpsTimed', 'benchEmpty30', 'rowEmpty30', 'jump', 'hangTime'];
  d.sessions = [
    {
      id: 's',
      date: '2026-11-06',
      testIds: ids,
      participants: d.athletes.map((a) => a.id),
      testConfig: { situpsTimed: { durationSec: 30 } },
      results: {},
    },
  ];
  d.athletes.forEach((a, i) => {
    d.sessions[0].results[a.id] = {};
    ids.forEach(
      (tid) =>
        (d.sessions[0].results[a.id][tid] = {
          status: 'ok',
          trials: [
            String((tid === 's30' ? 5 : tid === 'run5000' ? 1200 : tid === 'jump' ? 140 : 20) + i),
          ],
        }),
    );
  });
  const a = run('new App()');
  a.state.data = d;
  const html = a.reportSection('a0', 's');
  assert.match(html, /ŚR. KLASY/);
  assert.match(html, /VS ŚR./);
  assert.match(html, /średnia klasy/i);
  for (let i = 1; i < 5; i++) assert.doesNotMatch(html, new RegExp('Uczeń ' + i));
});

test('every child report uses one fixed A4 print sheet and seven mini-charts', () => {
  const d = run('makeEmpty()');
  d.athletes = Array.from({ length: 7 }, (_, i) => ({
    id: 'k' + i,
    name: 'Testowy Uczeń ' + i,
    group: 'Klasa 5',
  }));
  const ids = ['s30', 'run5000', 'situpsTimed', 'benchEmpty30', 'rowEmpty30', 'jump', 'hangTime'];
  d.sessions = [
    {
      id: 's',
      date: '2026-11-06',
      testIds: ids,
      participants: d.athletes.map((a) => a.id),
      testConfig: { situpsTimed: { durationSec: 30 } },
      results: {},
    },
  ];
  for (const [i, a] of d.athletes.entries()) {
    d.sessions[0].results[a.id] = {};
    for (const tid of ids)
      d.sessions[0].results[a.id][tid] = {
        status: 'ok',
        trials: [String((tid === 's30' ? 5 : tid === 'run5000' ? 1200 : tid === 'jump' ? 140 : 20) + i)],
      };
  }
  const app = run('new App()');
  app.state.data = d;
  const html = app.reportDocument(d.athletes.map((a) => [a.id, 's']));
  assert.match(html, /@page\{size:A4;margin:0\}/);
  assert.match(html, /height:297mm/);
  assert.match(html, /page-break-after:always/);
  assert.equal((html.match(/class="report-page"/g) || []).length, 7);
  assert.equal((html.match(/class="test-mini"/g) || []).length, 49);
  assert.equal((html.match(/class="training-cols"/g) || []).length, 7);
  assert.doesNotMatch(app.reportSection('k0', 's'), /Testowy Uczeń [1-6]/);
});
