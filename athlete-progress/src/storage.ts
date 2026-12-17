// The IndexedDB name, version and object store are shared with Athlete Progress 1.0.6.
// DATA_VERSION only versions the JSON document kept in kv.data.
type DBRecord = Record<string, any>;
type RecoveryKey = 'migration' | 'restore' | 'fallback';

function checkData(ok: unknown, field: string): asserts ok {
  if (!ok) throw new Error('Nieprawidłowe dane w kopii. Sprawdź pole „' + field + '”.');
}

function isRecord(value: unknown): value is DBRecord {
  return !!value && typeof value === 'object' && !Array.isArray(value);
}

function isCalendarDate(value: unknown): boolean {
  if (typeof value !== 'string' || !/^\d{4}-\d\d-\d\d$/.test(value)) return false;
  const time = Date.parse(value + 'T00:00:00Z');
  return Number.isFinite(time) && new Date(time).toISOString().slice(0, 10) === value;
}

function isLabel(value: unknown): value is string {
  return typeof value === 'string' && !!value.trim();
}

function checkStrings(row: DBRecord, names: string[]) {
  for (const key of names) checkData(row[key] === undefined || typeof row[key] === 'string', key);
}

function checkId(id: unknown, field: string): asserts id is string {
  checkData(isLabel(id) && !(id in Object.prototype) && id !== 'prototype', field);
}

function indexById(rows: unknown, field: string): Map<string, DBRecord> {
  checkData(Array.isArray(rows), field);
  const indexed = new Map<string, DBRecord>();
  for (const row of rows) {
    checkData(isRecord(row), field);
    checkId(row.id, field + '.id');
    checkData(!indexed.has(row.id), field + ' (powtórzony identyfikator)');
    indexed.set(row.id, row);
  }
  return indexed;
}

function checkRefs(ids: unknown, index: Map<string, DBRecord>, field: string): Set<string> {
  checkData(Array.isArray(ids), field);
  const found = new Set<string>();
  for (const id of ids) {
    checkData(index.has(id) && !found.has(id), field + ' (brak lub powtórzenie identyfikatora)');
    found.add(id);
  }
  return found;
}

function checkCatalog(d: DBRecord) {
  const tests = indexById(d.tests, 'tests');
  const required = new Set(TEMPLATES[0].ids);
  for (const original of DEFAULT_TESTS) {
    const test = tests.get(original.id);
    if (!test) {
      const added = clone(original);
      tests.set(original.id, added);
      d.tests.push(added);
    } else if (required.has(original.id)) {
      checkData(
        test.unit === original.unit && test.lower === original.lower && !test.custom,
        'procedura testu ' + original.id,
      );
    }
  }
  for (const t of tests.values()) {
    checkData(isLabel(t.name) && isLabel(t.unit) && typeof t.lower === 'boolean', 'tests');
    checkData(Number.isInteger(t.trials) && t.trials >= 1 && t.trials <= 5, 'tests.trials');
    checkData(
      CATS.some(([key]) => key === t.cat),
      'tests.cat',
    );
    checkStrings(t, ['desc']);
  }

  if (d.templates === undefined) d.templates = [];
  checkData(Array.isArray(d.templates), 'templates');
  const names = new Set<string>();
  for (const t of d.templates) {
    checkData(isRecord(t) && isLabel(t.name) && !names.has(t.name), 'templates.name');
    names.add(t.name);
    checkRefs(t.ids, tests, 'templates.ids');
  }
  // An old custom set may share the name of the seven-test set. Retain all its IDs.
  const current = TEMPLATES[0];
  const previous = d.templates.find((t) => t.name === current.name);
  if (previous && JSON.stringify(previous.ids) !== JSON.stringify(current.ids)) {
    let n = 1;
    do {
      previous.name = current.name + ' (archiwum ' + n++ + ')';
    } while (names.has(previous.name));
    names.delete(current.name);
  }
  if (!names.has(current.name)) d.templates.unshift(clone(current));
  for (const t of TEMPLATES.slice(1)) if (!names.has(t.name)) d.templates.push(clone(t));
  return tests;
}

const migratedGroup = (group: string) => (group === 'Lista listopad 2026' ? 'Klasa 5' : group);

function checkProfile(a: DBRecord) {
  checkData(isLabel(a.name), 'athletes.name');
  checkStrings(a, ['group', 'birth', 'started', 'measured', 'notes', 'sex', 'sport']);
  for (const field of ['weight', 'height']) {
    checkData(a[field] == null || Number.isFinite(a[field]), 'athletes.' + field);
  }
  a.group = migratedGroup(a.group || 'Bez grupy');
}

function checkResult(result: unknown, legacy: boolean) {
  checkData(isRecord(result), 'results');
  if (legacy && result.status === undefined) result.status = 'ok';
  checkData(['ok', 'absent', 'dnf'].includes(result.status), 'results.status');
  checkStrings(result, ['note']);
  // A sparse second/third attempt becomes null in JSON. Keep raw drafts (e.g. "1:")
  // and let the domain parser exclude invalid measurements from comparisons.
  const trial = (v: unknown) => v == null || typeof v === 'string' || Number.isFinite(v);
  checkData(
    Array.isArray(result.trials) && result.trials.length <= 5 && result.trials.every(trial),
    'results.trials',
  );
  if (result.changes !== undefined) {
    checkData(Array.isArray(result.changes), 'results.changes');
    for (const change of result.changes) {
      checkData(
        isRecord(change) && isLabel(change.at) && trial(change.from) && trial(change.to),
        'results.changes',
      );
      checkData(
        Number.isInteger(change.trial) && change.trial >= 1 && change.trial <= 5,
        'results.changes.trial',
      );
    }
  }
}

function checkSession(
  s: DBRecord,
  athletes: Map<string, DBRecord>,
  tests: Map<string, DBRecord>,
  legacy: boolean,
) {
  checkData(isCalendarDate(s.date), 'sessions.date');
  checkStrings(s, ['name', 'group', 'notes']);
  if (s.group) s.group = migratedGroup(s.group);
  const members = checkRefs(s.participants, athletes, 'sessions.participants');
  const events = checkRefs(s.testIds, tests, 'sessions.testIds');
  checkData(events.size > 0, 'sessions.testIds');
  checkData(s.testConfig === undefined || isRecord(s.testConfig), 'sessions.testConfig');
  const protocol = s.testConfig?.situpsTimed;
  if (protocol !== undefined) {
    checkData(
      isRecord(protocol) &&
        Number.isFinite(protocol.durationSec) &&
        protocol.durationSec > 0 &&
        protocol.durationSec <= 3600,
      'situpsTimed.durationSec',
    );
  }
  // Older sessions recorded the selected group but no membership snapshot.
  // When "Wszystkie" was used, the only available source is the old profile.
  if (s.participantGroups === undefined) s.participantGroups = {};
  checkData(isRecord(s.participantGroups), 'sessions.participantGroups');
  for (const [id, group] of Object.entries(s.participantGroups)) {
    checkId(id, 'sessions.participantGroups');
    checkData(typeof group === 'string', 'sessions.participantGroups');
  }
  for (const id of members) {
    const group = s.group && s.group !== 'Wszystkie' ? s.group : athletes.get(id).group;
    s.participantGroups[id] = migratedGroup(s.participantGroups[id] || group);
  }
  checkData(isRecord(s.results), 'sessions.results');
  for (const [id, row] of Object.entries(s.results)) {
    checkData(members.has(id) && isRecord(row), 'sessions.results (zawodnik spoza sesji)');
    for (const [testId, result] of Object.entries(row)) {
      checkData(events.has(testId), 'sessions.results (test spoza sesji)');
      checkResult(result, legacy);
    }
  }
}

function checkOtherData(d: DBRecord, tests: Map<string, DBRecord>) {
  for (const n of indexById(d.norms, 'norms').values()) {
    checkData(tests.has(n.tid) && Array.isArray(n.points) && n.points.length >= 2, 'norms.points');
    checkData(
      Number.isFinite(n.minAge) && Number.isFinite(n.maxAge) && n.minAge <= n.maxAge,
      'norms.minAge',
    );
    checkData(['M', 'K', 'all'].includes(n.sex), 'norms.sex');
    checkStrings(n, ['source']);
    for (const p of n.points) {
      checkData(
        isRecord(p) && Number.isFinite(p.v) && Number.isFinite(p.p) && p.p >= 0 && p.p <= 100,
        'norms.points',
      );
    }
  }
  if (d.chartComments === undefined) d.chartComments = {};
  checkData(isRecord(d.chartComments), 'chartComments');
  // 1.0.6 could leave comments after an athlete was removed. Preserve them.
  for (const [id, row] of Object.entries(d.chartComments)) {
    checkId(id, 'chartComments');
    checkData(isRecord(row) && Object.values(row).every((v) => typeof v === 'string'), 'chartComments');
  }
  const defaults = makeEmpty().settings;
  checkData(d.settings === undefined || isRecord(d.settings), 'settings');
  checkData(d.settings?.weights === undefined || isRecord(d.settings.weights), 'settings.weights');
  d.settings = { ...defaults, ...d.settings, weights: { ...defaults.weights, ...d.settings?.weights } };
  checkData(
    Object.values(d.settings.weights).every((v) => Number.isFinite(v) && Number(v) >= 0),
    'settings.weights',
  );
  checkData(
    Number.isFinite(d.settings.remindWeeks) && d.settings.remindWeeks > 0,
    'settings.remindWeeks',
  );
}

// Same pure validation/migration for local data, JSON files and Supabase snapshots.
function safeData(input: unknown): DBRecord {
  checkData(isRecord(input), 'baza');
  checkData(Number.isInteger(input.version) && input.version >= 1, 'version');
  if (input.version > DATA_VERSION) {
    const err = new Error('Ta baza wymaga nowszej wersji Athlete Progress. Zaktualizuj aplikację.');
    err.name = 'UnsupportedVersionError';
    throw err;
  }
  const d: DBRecord = clone(input);
  if (d.mode === undefined) d.mode = 'real';
  checkData(d.mode === 'real' || d.mode === 'demo', 'mode');
  checkStrings(d, ['updatedAt']);
  const tests = checkCatalog(d);
  const athletes = indexById(d.athletes, 'athletes');
  for (const athlete of athletes.values()) checkProfile(athlete);
  for (const session of indexById(d.sessions, 'sessions').values()) {
    checkSession(session, athletes, tests, d.version < 5);
  }
  checkOtherData(d, tests);
  d.version = DATA_VERSION;
  return d;
}

const DB_NAME = 'athlete-progress-v2';
const FALLBACK_KEY = 'athlete-progress-fallback';
let connection: IDBDatabase | undefined;

function dbAccess(): Promise<IDBDatabase> {
  if (connection) return Promise.resolve(connection);
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(DB_NAME, 1);
    let blocked = false;
    req.onupgradeneeded = () => req.result.createObjectStore('kv');
    req.onblocked = () => {
      blocked = true;
      reject(new Error('Zamknij inne okna Athlete Progress i spróbuj ponownie.'));
    };
    req.onerror = () => reject(req.error);
    req.onsuccess = () => {
      const db = req.result;
      if (blocked) {
        db.close();
        return;
      }
      db.onversionchange = db.onclose = () => {
        if (connection === db) connection = undefined;
        db.close();
      };
      connection = db;
      resolve(db);
    };
  });
}

// Keep all reads/puts in the same live IDB request callback for WebKit.
// A write is successful only when the transaction has committed.
async function useKV<T>(
  mode: IDBTransactionMode,
  key: string | null,
  apply: (value: any, store: IDBObjectStore) => T,
): Promise<T> {
  const db = await dbAccess();
  return new Promise((resolve, reject) => {
    let tx: IDBTransaction;
    try {
      tx =
        mode === 'readwrite'
          ? db.transaction('kv', mode, { durability: 'strict' })
          : db.transaction('kv', mode);
    } catch (error) {
      if (error instanceof TypeError) tx = db.transaction('kv', mode);
      else {
        if (connection === db) connection = undefined;
        throw error;
      }
    }
    const store = tx.objectStore('kv');
    const req = key === null ? store.getAllKeys() : store.get(key);
    let output: T, failed: unknown;
    tx.oncomplete = () => resolve(output);
    tx.onabort = () => reject(failed || tx.error || new Error('Zapis bazy został przerwany.'));
    req.onsuccess = () => {
      try {
        output = apply(req.result, store);
      } catch (error) {
        failed = error;
        tx.abort();
      }
    };
  });
}

function readFallback() {
  const raw = typeof localStorage === 'undefined' ? null : localStorage.getItem(FALLBACK_KEY);
  if (raw === null) return undefined;
  try {
    return JSON.parse(raw);
  } catch {
    return raw;
  }
}

async function readRecovery(key: RecoveryKey | 'data') {
  if (key === 'fallback') return readFallback() ?? null;
  return useKV('readonly', key, (value) => value ?? null);
}

async function recoveryKeys(): Promise<RecoveryKey[]> {
  const keys: RecoveryKey[] = [];
  try {
    const saved = await useKV('readonly', null, (value) => value);
    for (const key of ['migration', 'restore'] as const) if (saved.includes(key)) keys.push(key);
  } catch {
    /* The legacy copy can still be exported if IndexedDB is unavailable. */
  }
  try {
    if (readFallback() !== undefined) keys.push('fallback');
  } catch {
    /* localStorage may be disabled. */
  }
  return keys;
}

// Compare the full previous document, not timestamps: an older 1.0.6 tab has no
// revision counter and two trainers can save within the same millisecond.
let previousJSON: string | null | undefined;
let readyToSave = false;
const snapshotJSON = (value: any) => (value === undefined ? null : JSON.stringify(value));

async function readDB(): Promise<DBRecord> {
  readyToSave = false;
  previousJSON = undefined;
  const data = await useKV('readwrite', 'data', (raw, store) => {
    previousJSON = snapshotJSON(raw);
    const original = raw === undefined ? readFallback() : raw;
    const value = original === undefined ? makeEmpty() : safeData(original);
    if (previousJSON !== snapshotJSON(value)) {
      if (original !== undefined) store.put(original, 'migration');
      store.put(value, 'data');
    }
    return value;
  });
  previousJSON = snapshotJSON(data);
  readyToSave = true;
  return data;
}

async function writeDB(value: unknown, replacing = false): Promise<DBRecord> {
  if (previousJSON === undefined || (!readyToSave && !replacing)) {
    throw new Error('Nie udało się otworzyć bazy. Przed zapisem odczytaj dane.');
  }
  const data = safeData(value);
  await useKV('readwrite', 'data', (raw, store) => {
    if (previousJSON !== snapshotJSON(raw)) {
      const err = new Error(
        'Baza zmieniła się w innym oknie. Pobierz kopię wpisanych danych i wczytaj aplikację ponownie.',
      );
      err.name = 'ConflictError';
      throw err;
    }
    const current = raw === undefined ? readFallback() : raw;
    if (current?.version > DATA_VERSION) {
      const err = new Error('Otwórz tę bazę w nowszej wersji aplikacji.');
      err.name = 'UnsupportedVersionError';
      throw err;
    }
    if (replacing && current !== undefined) store.put(current, 'restore');
    store.put(data, 'data');
  });
  previousJSON = snapshotJSON(data);
  readyToSave = true;
  return data;
}
