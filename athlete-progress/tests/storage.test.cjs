const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const ts = require('typescript');
const { IDBFactory, IDBObjectStore } = require('fake-indexeddb');

// Separate VM realms model tabs with independent memory and one browser database.
const source = ['logic.ts', 'storage.ts']
  .map(
    (name) =>
      ts.transpileModule(fs.readFileSync(path.join(__dirname, '../src', name), 'utf8'), {
        compilerOptions: { target: ts.ScriptTarget.ES2019, module: ts.ModuleKind.None },
      }).outputText,
  )
  .join('\n');

function tab(indexedDB = new IDBFactory(), fallback = null) {
  const localStorage = {
    getItem: (key) => (key === 'athlete-progress-fallback' ? fallback : null),
    setItem() {
      throw Error('Legacy fallback must not be changed');
    },
  };
  return vm.runInNewContext(
    source +
      '\n;({readDB, writeDB, readRecovery, recoveryKeys, safeData, makeEmpty, demoData, parseRoster})',
    { indexedDB, localStorage },
  );
}

const plain = (value) => JSON.parse(JSON.stringify(value));
function fixture(app, version = 4) {
  const d = plain(app.makeEmpty());
  d.version = version;
  d.athletes.push(
    { id: 'a', name: 'Profil 01', group: 'Lista listopad 2026' },
    { id: 'b', name: 'Profil 02', group: 'Inna grupa' },
  );
  d.tests.push({
    id: 'custom_x',
    name: 'Próba własna',
    unit: 'cm',
    cat: 'power',
    lower: false,
    trials: 3,
    custom: true,
  });
  d.templates.push({ name: 'Własny', ids: ['custom_x', 's30'] });
  d.sessions.push({
    id: 's',
    name: 'Sesja 01',
    date: '2026-03-01',
    group: 'Wszystkie',
    participants: ['a', 'b'],
    testIds: ['s30', 'situpsTimed', 'custom_x'],
    testConfig: { situpsTimed: { durationSec: 45 } },
    results: {
      a: {
        s30: {
          status: 'ok',
          trials: [null, '5,42'],
          note: 'Korekta',
          changes: [{ at: '2026-03-01T10:00:00Z', trial: 2, from: '5,24', to: '5,42' }],
        },
        situpsTimed: { status: 'ok', trials: ['0'] },
        custom_x: { status: 'dnf', trials: [''] },
      },
      b: { s30: { status: 'absent', trials: [] } },
    },
  });
  d.chartComments = { a: { s30: 'Łódź' }, former: { jump: 'Zapis z wcześniejszej wersji' } };
  d.settings.extra = { retained: true };
  return d;
}

// Seed the exact native IndexedDB layout used in 1.0.6, without the new helpers.
function seed(idb, raw, key = 'data') {
  return new Promise((resolve, reject) => {
    const req = idb.open('athlete-progress-v2', 1);
    req.onerror = () => reject(req.error);
    req.onupgradeneeded = () => req.result.createObjectStore('kv');
    req.onsuccess = () => {
      const db = req.result;
      const tx = db.transaction('kv', 'readwrite');
      tx.objectStore('kv').put(raw, key);
      tx.oncomplete = () => {
        db.close();
        resolve();
      };
      tx.onabort = () => reject(tx.error);
    };
  });
}

test('migration of versions 1–4 retains custom data, sparse trials, statuses and individual groups', () => {
  const app = tab();
  for (const version of [1, 2, 3, 4]) {
    const input = fixture(app, version);
    delete input.sessions[0].results.a.s30.status;
    input.tests = input.tests.filter((t) => t.id !== 'run5000');
    input.templates[0].ids = ['s30', 'custom_x'];
    const original = plain(input);
    const output = app.safeData(input);
    assert.deepEqual(input, original);
    assert.equal(output.version, 5);
    assert.equal(output.tests.length, 30);
    assert.equal(output.templates[0].ids.length, 7);
    assert(output.templates.some((t) => t.ids.join() === 's30,custom_x'));
    assert.equal(output.sessions[0].results.a.s30.status, 'ok');
    assert.deepEqual(plain(output.sessions[0].participantGroups), { a: 'Klasa 5', b: 'Inna grupa' });
    assert.deepEqual(plain(output.sessions[0].results.a.s30.trials), [null, '5,42']);
    assert.deepEqual(plain(output.chartComments), input.chartComments);
    const copy = plain(output);
    assert.deepEqual(plain(app.safeData(copy)), copy);
  }
});

test('historic groups remain fixed after a transfer and sessions without participants are retained', () => {
  const app = tab(),
    d = fixture(app);
  d.sessions[0].group = 'Lista listopad 2026';
  d.sessions.push({ id: 's2', date: '2026-04-15', testIds: ['jump'], participants: [], results: {} });
  const first = app.safeData(d);
  first.athletes[0].group = 'Klasa 6';
  const after = app.safeData(plain(first));
  assert.equal(after.sessions[0].group, 'Klasa 5');
  assert.deepEqual(plain(after.sessions[0].participantGroups), { a: 'Klasa 5', b: 'Klasa 5' });
  assert.equal(after.sessions.length, 2);
});

test('import rejects corrupt nested fields, unknown versions, duplicate IDs and invalid references', () => {
  const app = tab();
  for (const change of [
    (d) => delete d.version,
    (d) => (d.version = '4'),
    (d) => (d.version = 9),
    (d) => (d.version = 0),
    (d) => (d.version = 1.5),
    (d) => d.athletes.push(d.athletes[0]),
    (d) => d.tests.push(d.tests[0]),
    (d) => d.sessions.push(d.sessions[0]),
    (d) => d.templates.push(d.templates[0]),
    (d) => d.templates[0].ids.push('s30'),
    (d) => (d.tests.find((t) => t.id === 's30').lower = false),
    (d) => (d.tests[0].trials = 999999),
    (d) => d.sessions[0].participants.push('a'),
    (d) => d.sessions[0].testIds.push('s30'),
    (d) => d.sessions[0].participants.push('unknown'),
    (d) => d.sessions[0].testIds.push('unknown'),
    (d) => (d.athletes[0].id = '__proto__'),
    (d) => (d.athletes[0].name = {}),
    (d) => (d.sessions[0].testConfig.situpsTimed.durationSec = -30),
    (d) => (d.sessions[0].results.a.s30.status = 'unknown'),
    (d) => (d.sessions[0].results.a.s30.trials = [{}]),
    (d) => (d.sessions[0].results.a.s30.trials = 123),
    (d) => (d.sessions[0].results.a.s30.changes = [null]),
    (d) => (d.sessions[0].results.a.jump = { status: 'ok', trials: ['55'] }),
    (d) => (d.sessions[0].results.missing = {}),
    (d) => (d.sessions[0].date = '2026-02-31'),
    (d) => (d.sessions[0].participantGroups = { a: 123 }),
    (d) => (d.chartComments.a.s30 = []),
    (d) => (d.norms = [{ id: 'm' }]),
    (d) => (d.settings.weights.speed = 'a'),
    (d) => (d.settings = false),
  ]) {
    const d = fixture(app);
    change(d);
    assert.throws(() => app.safeData(d), undefined, change.toString());
  }
});

test('roster import handles BOM, quoted delimiters and equivalent names without filling missing ages', () => {
  const app = tab();
  const rows = app.parseRoster(
    '\ufeffImię i nazwisko;Grupa;Data urodzenia\r\n"Profil; 01";"5 ""A""";\r\n',
    'lista.csv',
  );
  assert.equal(rows[0].name, 'Profil; 01');
  assert.equal(rows[0].group, '5 "A"');
  assert.equal(rows[0].birth, '');
  assert.equal(rows[0].sex, 'all');
  assert.throws(() => app.parseRoster('\ufeff[" PÓŁ   A ","po\u0301ł a"]', 'lista.json'));
  assert.throws(() => app.parseRoster('name,birth\nTest,2025-02-29', 'lista.csv'));
  assert.throws(() => app.parseRoster('name,group\n"Test,5', 'lista.csv'));
});

test('fresh install initializes empty real data only once, demo survives restart without artificial norms', async () => {
  const idb = new IDBFactory(),
    a = tab(idb);
  const empty = await a.readDB();
  assert.equal(empty.mode, 'real');
  assert.equal(empty.athletes.length, 0);
  assert.deepEqual(plain(await tab(idb).readDB()), plain(empty));
  assert.deepEqual(plain(await a.recoveryKeys()), []);
  const demo = plain(a.demoData());
  assert.equal(demo.norms.length, 0);
  await a.writeDB(demo, true);
  assert.deepEqual(plain(await tab(idb).readDB()), demo);
  assert.deepEqual(plain(await a.readRecovery('restore')), plain(empty));
});

test('IndexedDB migration keeps a raw copy in kv before the first upgrade, never on a normal edit', async () => {
  const idb = new IDBFactory(),
    a = tab(idb);
  const old = fixture(a, 3);
  await seed(idb, old);
  const d = await a.readDB();
  assert.equal(d.version, 5);
  assert.deepEqual(plain(await a.readRecovery('migration')), old);
  d.athletes[0].notes = 'Nowa notatka';
  await a.writeDB(d);
  const b = tab(idb);
  assert.deepEqual(plain(await b.readDB()), plain(d));
  assert.deepEqual(plain(await b.readRecovery('migration')), old);
  assert.deepEqual(plain(await b.recoveryKeys()), ['migration']);
});

test('JSON export, restore and recovery round trip preserves results, audit trail and settings', async () => {
  const idb = new IDBFactory(),
    a = tab(idb);
  const empty = await a.readDB();
  const saved = a.safeData(fixture(a));
  const file = JSON.stringify(saved, null, 2);
  await a.writeDB(a.safeData(JSON.parse(file)), true);
  assert.deepEqual(plain(await a.readRecovery('restore')), plain(empty));
  assert.deepEqual(plain(await tab(idb).readDB()), plain(saved));
  await a.writeDB(empty, true);
  assert.deepEqual(plain(await a.readRecovery('restore')), plain(saved));
  await a.writeDB(await a.readRecovery('restore'), true);
  assert.deepEqual(plain(await tab(idb).readDB()), plain(saved));
  assert.equal(await a.readRecovery('migration'), null);
});

test('a corrupt active record is exportable; failed startup never initializes over it', async () => {
  const idb = new IDBFactory(),
    a = tab(idb);
  const broken = fixture(a);
  broken.sessions[0].results = null;
  await seed(idb, broken);
  await assert.rejects(a.readDB());
  await assert.rejects(a.writeDB(a.makeEmpty()));
  assert.deepEqual(plain(await a.readRecovery('data')), broken);
  await assert.rejects(a.writeDB(broken, true));
  assert.equal(await a.readRecovery('restore'), null);
  const repaired = a.safeData(fixture(a));
  await a.writeDB(repaired, true);
  assert.deepEqual(plain(await a.readRecovery('restore')), broken);
  assert.deepEqual(plain(await tab(idb).readDB()), plain(repaired));
});

test('a future schema blocks accidental downgrade even after a restore request', async () => {
  const idb = new IDBFactory(),
    a = tab(idb);
  const future = fixture(a, 6);
  await seed(idb, future);
  await assert.rejects(a.readDB(), { name: 'UnsupportedVersionError' });
  await assert.rejects(a.writeDB(a.makeEmpty(), true), { name: 'UnsupportedVersionError' });
  assert.deepEqual(plain(await a.readRecovery('data')), future);
});

test('the legacy fallback is used only when kv.data is missing and it remains exportable', async () => {
  const idb = new IDBFactory();
  const fallback = fixture(tab());
  const a = tab(idb, JSON.stringify(fallback));
  assert.deepEqual(plain(await a.readDB()), plain(a.safeData(fallback)));
  assert.deepEqual(plain(await a.readRecovery('fallback')), fallback);
  assert.deepEqual(plain(await a.recoveryKeys()), ['migration', 'fallback']);
  const b = tab(idb, '{');
  assert.deepEqual(plain(await b.readDB()), plain(a.safeData(fallback)));
  const c = tab(new IDBFactory(), '{');
  await assert.rejects(c.readDB());
  assert.equal(await c.readRecovery('data'), null);
  assert.equal(await c.readRecovery('fallback'), '{');
});

test('loss of IndexedDB access is visible and does not redirect writes to localStorage', async () => {
  const app = tab(
    {
      open() {
        throw new Error('Storage disabled');
      },
    },
    '{"saved":true}',
  );
  await assert.rejects(app.readDB(), /Storage disabled/);
  await assert.rejects(app.writeDB(app.makeEmpty(), true));
  assert.deepEqual(plain(await app.recoveryKeys()), ['fallback']);
  assert.deepEqual(plain(await app.readRecovery('fallback')), { saved: true });
});

test('two tabs editing at the same timestamp cannot silently replace each other', async () => {
  const idb = new IDBFactory(),
    a = tab(idb),
    b = tab(idb);
  const d1 = await a.readDB(),
    d2 = await b.readDB();
  assert.equal(d1.updatedAt, d2.updatedAt);
  d1.settings.remindWeeks = 3;
  d2.settings.remindWeeks = 4;
  const results = await Promise.allSettled([a.writeDB(d1), b.writeDB(d2)]);
  const failed = results.findIndex((r) => r.status === 'rejected');
  assert.equal(results.filter((r) => r.status === 'fulfilled').length, 1);
  assert.equal(results[failed].reason.name, 'ConflictError');
  await assert.rejects([a, b][failed].writeDB([d1, d2][failed], true), { name: 'ConflictError' });
  assert.deepEqual(plain(await tab(idb).readDB()), plain([d1, d2][1 - failed]));
  assert.equal(await a.readRecovery('restore'), null);
});

test('aborted IndexedDB transaction rolls back both puts and permits retry', async () => {
  const idb = new IDBFactory(),
    app = tab(idb),
    old = fixture(app);
  await seed(idb, old);
  const original = IDBObjectStore.prototype.put;
  IDBObjectStore.prototype.put = function (value, key) {
    const req = original.call(this, value, key);
    if (key === 'data') req.onsuccess = () => this.transaction.abort();
    return req;
  };
  try {
    await assert.rejects(app.readDB());
    assert.deepEqual(plain(await app.readRecovery('data')), old);
    assert.equal(await app.readRecovery('migration'), null);
    await assert.rejects(app.writeDB(app.makeEmpty(), true));
    assert.deepEqual(plain(await app.readRecovery('data')), old);
    assert.equal(await app.readRecovery('restore'), null);
  } finally {
    IDBObjectStore.prototype.put = original;
  }
  const migrated = await app.readDB();
  assert.deepEqual(plain(migrated), plain(app.safeData(old)));
  assert.deepEqual(plain(await app.readRecovery('migration')), old);
});
