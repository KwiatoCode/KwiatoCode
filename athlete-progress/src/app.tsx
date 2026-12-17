// @ts-nocheck
/* Athlete Progress — offline-first React interface. */
const React = window.React;
const ReactDOM = window.ReactDOM;
const pages = [
  ['dashboard', 'Pulpit'],
  ['athletes', 'Zawodnicy'],
  ['tests', 'Testy'],
  ['analysis', 'Analiza'],
  ['reports', 'Raporty'],
  ['settings', 'Ustawienia'],
];
const fDate = (v) => (v ? new Date(v + 'T12:00:00').toLocaleDateString('pl-PL') : '—');
function Pill({ children, tone = 'gray' }) {
  return <span className={'pill ' + tone}>{children}</span>;
}
function Button({
  children,
  onClick,
  variant = 'primary',
  type = 'button',
  disabled = false,
  title = '',
}) {
  return (
    <button title={title} type={type} disabled={disabled} onClick={onClick} className={'btn ' + variant}>
      {children}
    </button>
  );
}
function Empty({ icon = '◌', title, subtitle, action }) {
  return (
    <div className="empty">
      <span className="empty-icon">{icon}</span>
      <h3>{title}</h3>
      <p>{subtitle}</p>
      {action}
    </div>
  );
}
function Stat({ label, value, icon, sub, tone = 'blue' }) {
  return (
    <div className="stat card">
      <div className="stat-head">
        <span>{label}</span>
        <span className={'stat-icon ' + tone}>{icon}</span>
      </div>
      <div className="stat-value">{value}</div>
      <div className="stat-sub">{sub}</div>
    </div>
  );
}
function Spark({ a = [], lower = false }) {
  if (a.length < 2) return <span className="muted">—</span>;
  const mi = Math.min(...a),
    ma = Math.max(...a),
    w = 105,
    h = 32;
  const pts = a
    .map(
      (v, i) =>
        `${3 + (i * (w - 6)) / (a.length - 1)},${5 + ((lower ? v - mi : ma - v) / (ma - mi || 1)) * (h - 10)}`,
    )
    .join(' ');
  const improved = (a[a.length - 1] - a[0]) * (lower ? -1 : 1) > 0;
  return (
    <svg viewBox={`0 0 ${w} ${h}`} width="105" height="32">
      <polyline
        points={pts}
        stroke={improved ? '#16a34a' : '#3b82f6'}
        strokeWidth="2.5"
        fill="none"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}
class App extends React.Component {
  constructor(props) {
    super(props);
    this.state = {
      online: true,
      copies: [],
      offlineState: 'Sprawdzam pamięć…',
      loading: true,
      sessionSearch: '',
      groupReport: '',
      reportTest: '',
      analyticsSession: '',
      data: null,
      page: 'dashboard',
      mobileNav: false,
      modal: null,
      athleteId: null,
      search: '',
      groupFilter: '',
      sportFilter: '',
      sessionId: null,
      sessionTestIndex: 0,
      sessionGroup: 'Wszystkie',
      sessionDate: TODAY(),
      sessionTemplate: TEMPLATES[0].name,
      sessionTestIds: [...TEMPLATES[0].ids],
      situpsDurationSec: '',
      chartTest: 's30',
      profileSession: '',
      compareSession: '',
      comparison: [],
      analyticsTest: 's30',
      analysisGroup: 'Wszystkie',
      rankAthlete: '',
      reportAthlete: '',
      reportSession: '',
      notice: '',
      normTest: 's30',
      normSex: 'all',
      normMin: 8,
      normMax: 18,
      normSource: 'Normy trenera',
      normThresholds: '',
      cloud: { url: '', key: '', email: '', password: '', accessToken: '', userId: '' },
      cloudBusy: false,
    };
    this.saveChain = Promise.resolve();
    this.messageTimeout = null;
    this.inputBefore = {};
  }
  async componentDidMount() {
    this.onNetwork = () => {
      this.setState({ online: navigator.onLine });
      if (navigator.onLine) this.checkUpdate(false);
    };
    window.addEventListener('online', this.onNetwork);
    window.addEventListener('offline', this.onNetwork);
    window.addEventListener('beforeunload', (event) => {
      if (this.pending || this.failed || this.restoring) {
        event.preventDefault();
        event.returnValue = '';
      }
    });
    this.setupOffline();
    try {
      const data = await readDB();
      this.latest = data;
      this.setState({
        data,
        loading: false,
        reportAthlete: data.athletes[0]?.id || '',
        online: navigator.onLine,
      });
    } catch (error) {
      this.setState({ loadError: error.message || 'Nie można otworzyć bazy.', loading: false });
    }
    this.refreshCopies();
    try {
      const saved = JSON.parse(localStorage.getItem('athlete-cloud-config') || '{}'),
        lastBackup = localStorage.getItem('ap-last-export');
      this.setState((s) => ({
        lastBackup,
        cloud: { ...s.cloud, url: saved.url || '', key: saved.key || '' },
      }));
    } catch {}
  }
  async setupOffline() {
    if (!('serviceWorker' in navigator)) {
      this.setState({ offlineState: 'Brak obsługi offline' });
      return;
    }
    try {
      const reg = (this.reg = await navigator.serviceWorker.register('./sw.js', {
        updateViaCache: 'none',
      }));
      const watch = () => {
        const worker = reg.installing;
        if (worker)
          worker.addEventListener('statechange', () => {
            if (worker.state === 'installed' && navigator.serviceWorker.controller)
              this.setState({ hasUpdate: true });
            if (worker.state === 'redundant' && !reg.active)
              this.setState({ offlineState: 'Nie udało się pobrać aplikacji offline' });
          });
        if (reg.waiting) this.setState({ hasUpdate: true });
      };
      watch();
      reg.addEventListener('updatefound', watch);
      navigator.serviceWorker.addEventListener('controllerchange', () => {
        if (this.updating) {
          location.reload();
          return;
        }
        this.setState({ hasUpdate: false, offlineState: 'Sprawdzam pamięć…' });
        this.verifyOffline();
      });
      document.addEventListener('visibilitychange', () => {
        if (!document.hidden && navigator.onLine) this.checkUpdate(false);
      });
      await navigator.serviceWorker.ready;
      this.verifyOffline();
    } catch {
      this.setState({ offlineState: 'Brak potwierdzenia trybu offline' });
    }
  }
  async verifyOffline() {
    try {
      const active = this.reg.active;
      const channel = new MessageChannel();
      const id = await new Promise((resolve, reject) => {
        const timer = setTimeout(() => reject(Error()), 3500);
        channel.port1.onmessage = (e) => {
          clearTimeout(timer);
          resolve(e.data);
        };
        active.postMessage('VERSION', [channel.port2]);
      });
      if (!id.startsWith('1.1.0-') || typeof caches === 'undefined') throw Error();
      const keys = await caches.keys();
      const name = 'athlete-progress-static-' + id;
      if (!keys.includes(name) || (await (await caches.open(name)).keys()).length < 10) throw Error();
      this.setState({ offlineState: 'Gotowa do pracy offline' });
    } catch {
      this.setState({ offlineState: 'Sprawdź aktualizację i otwórz ponownie online' });
    }
  }
  async checkUpdate(manual = true) {
    try {
      if (!this.reg || !navigator.onLine) throw Error();
      await this.reg.update();
      if (this.reg.waiting) this.setState({ hasUpdate: true });
      else if (manual)
        this.notify(this.reg.installing ? 'Pobieranie aktualizacji…' : 'Brak nowych aktualizacji.');
      this.verifyOffline();
    } catch {
      if (manual) this.notify('Nie można sprawdzić aktualizacji. Sprawdź połączenie.');
    }
  }
  async activateUpdate() {
    if (this.pending || this.failed || this.restoring || this.previewReal || this.state.modal)
      return this.notify('Najpierw zakończ edycję i sprawdź zapis.');
    if (
      !window.confirm(
        'Przeładować aplikację? Zamknij inne karty Athlete Progress i sprawdź, czy masz aktualną kopię JSON.',
      )
    )
      return;
    if (!this.reg?.waiting) {
      location.reload();
      return;
    }
    this.updating = true;
    this.setState({ busy: true });
    this.reg.waiting.postMessage('ACTIVATE');
    setTimeout(() => location.reload(), 6000);
  }
  async refreshCopies() {
    try {
      this.setState({ copies: await recoveryKeys() });
    } catch {}
  }
  async exportRecovery(key) {
    try {
      const raw = await readRecovery(key);
      if (raw == null) throw Error();
      downloadBlob(
        new Blob([JSON.stringify(raw, null, 2)], { type: 'application/json' }),
        'athlete-progress-' + key + '-' + TODAY() + '.json',
      );
    } catch {
      this.notify('Nie udało się odczytać kopii.');
    }
  }
  backup() {
    exportJSON(this.latest || this.state.data);
    if (this.previewReal || this.failed || this.latest.mode === 'demo') return;
    const now = new Date().toISOString();
    try {
      localStorage.setItem('ap-last-export', now);
    } catch {}
    this.setState({ lastBackup: now });
    this.notify('Rozpoczęto eksport. Sprawdź zapis pliku JSON w aplikacji Pliki.');
  }
  // Keep the latest in-memory revision, including within a single batched React event.
  commit(mut) {
    if (this.restoring || this.updating) throw Error('Poczekaj na zapis.');
    const d = clone(this.latest || this.state.data);
    mut(d);
    d.updatedAt = new Date().toISOString();
    this.latest = d;
    this.setState({ data: d });
    if (!this.previewReal) this.enqueueSave(d);
    return d;
  }
  enqueueSave(d) {
    this.pending = true;
    this.setState({ saving: true });
    // Coalesce rapid keystrokes while a full IndexedDB transaction is in flight.
    this.saveChain = this.saveChain.then(async () => {
      if (this.latest !== d) return;
      try {
        await writeDB(d);
        this.failed = false;
        this.setState({ saveError: '', conflict: false });
      } catch (error) {
        this.failed = true;
        const conflict = error.name === 'ConflictError';
        this.setState({
          conflict,
          saveError: conflict
            ? 'W innej karcie zapisano zmiany. Pobierz bieżące wpisy przed ponownym otwarciem.'
            : 'Zmiany pozostały w pamięci. Pobierz kopię JSON i ponów zapis. ' + error.message,
        });
      } finally {
        if (this.latest === d) {
          this.pending = false;
          this.setState({ saving: false });
        }
      }
    });
  }
  async restore(candidate, label) {
    if (this.previewReal || this.restoring || this.failed || this.updating)
      throw Error('Zakończ podgląd lub zabezpiecz niezapisane zmiany.');
    const d = safeData(candidate),
      old = this.latest;
    if (d.mode === 'demo')
      label += ' — uwaga, jest to kopia demonstracyjna. Zostanie oznaczona jako demo.';
    const info = (x) =>
      x
        ? x.athletes.length +
          ' profili, ' +
          x.sessions.length +
          ' sesji (' +
          (x.updatedAt ? new Date(x.updatedAt).toLocaleString('pl-PL') : 'bez daty') +
          ')'
        : 'odczyt niemożliwy';
    if (
      !window.confirm(
        label +
          '\nObecna baza — ' +
          info(old) +
          '\nPo zmianie — ' +
          info(d) +
          '\n\nZastąpić całą bazę? Dane nie zostaną połączone. Zachowamy jedną lokalną kopię poprzedniego stanu.',
      )
    )
      return;
    this.restoring = true;
    this.setState({ busy: true });
    try {
      await this.saveChain;
      if (this.failed) throw Error('Nie udało się zachować ostatnich zmian.');
      await writeDB(d, true);
      this.latest = d;
      this.inputBefore = {};
      try {
        localStorage.removeItem('ap-last-export');
      } catch {}
      this.setState({
        data: d,
        loadError: '',
        modal: null,
        page: 'dashboard',
        lastBackup: null,
        athleteId: null,
        reportAthlete: d.athletes[0]?.id || '',
        sessionId: null,
        comparison: [],
        analyticsSession: '',
        reportSession: '',
        groupReport: '',
        search: '',
        sportFilter: '',
        groupFilter: '',
        analysisGroup: '',
        sessionGroup: 'Wszystkie',
        sessionTemplate: TEMPLATES[0].name,
        sessionTestIds: TEMPLATES[0].ids,
      });
      this.refreshCopies();
      this.notify('Zapisano bazę na urządzeniu.');
    } finally {
      this.restoring = false;
      this.setState({ busy: false });
    }
  }
  async previewDemo() {
    if (this.previewReal) {
      this.latest = this.previewReal;
      this.previewReal = null;
    } else {
      if (this.pending || this.failed || this.restoring || this.state.cloudBusy)
        return this.notify('Zaczekaj na zakończenie zapisu.');
      this.previewReal = this.latest;
      this.latest = demoData();
    }
    this.setState({
      data: this.latest,
      page: 'dashboard',
      modal: null,
      reportAthlete: this.latest.athletes[0]?.id || '',
      comparison: [],
      search: '',
      sportFilter: '',
      groupFilter: '',
      sessionTemplate: TEMPLATES[0].name,
      sessionTestIds: TEMPLATES[0].ids,
      sessionGroup: 'Wszystkie',
    });
    window.scrollTo(0, 0);
  }
  async importFile(event, kind) {
    const input = event.currentTarget,
      f = input.files?.[0];
    if (!f) return;
    input.value = '';
    try {
      const text = await f.text();
      if (kind === 'backup')
        await this.restore(JSON.parse(text.replace(/^\ufeff/, '')), 'Przywrócenie kopii JSON');
      else {
        const added = parseNormsCSV(text, this.latest);
        safeData({ ...this.latest, norms: [...this.latest.norms, ...added] });
        this.commit((d) => d.norms.push(...added));
        this.notify('Zaimportowano zestawy norm (' + added.length + ').');
      }
    } catch (err) {
      this.notify(
        'Nie udało się wczytać pliku. ' +
          (err instanceof SyntaxError ? 'Sprawdź format JSON.' : err.message),
      );
    }
  }
  renderRecovery() {
    return (
      <main className="recovery card" role="alert">
        <h2>Nie udało się otworzyć bazy</h2>
        <p>{this.state.loadError}</p>
        <p>
          Nie zapisano pustej bazy. Pobierz dane do odzyskania. Nie usuwaj aplikacji ani danych
          przeglądarki.
        </p>
        <div className="action-row wrap">
          <Button onClick={() => location.reload()}>Spróbuj ponownie</Button>
          <Button variant="secondary" onClick={() => this.exportRecovery('data')}>
            Pobierz dane źródłowe
          </Button>
          {this.copyLinks()}
          <label className="file-button">
            Przywróć kopię JSON
            <input
              type="file"
              accept=".json,application/json"
              onChange={(e) => this.importFile(e, 'backup')}
            />
          </label>
        </div>
        <p>{this.state.notice}</p>
        {this.state.hasUpdate && (
          <Button onClick={() => this.activateUpdate()}>Aktualizuj aplikację</Button>
        )}
      </main>
    );
  }
  copyLinks() {
    const names = {
      migration: 'sprzed migracji',
      restore: 'sprzed zastąpienia',
      fallback: 'ze starszego zapisu awaryjnego',
    };
    return this.state.copies.map((k) => (
      <Button key={k} variant="secondary" onClick={() => this.exportRecovery(k)}>
        Pobierz dane {names[k]}
      </Button>
    ));
  }

  notify(s) {
    this.setState({ notice: s });
    clearTimeout(this.messageTimeout);
    this.messageTimeout = setTimeout(() => this.setState({ notice: '' }), 4500);
  }
  changePage(page) {
    this.setState({
      page,
      modal: null,
      mobileNav: false,
      ...(page === 'athletes' ? {} : { dueOnly: false }),
    });
    window.scrollTo(0, 0);
  }
  getAthlete() {
    return this.state.data.athletes.find((a) => a.id === this.state.athleteId);
  }
  openAthlete(id) {
    this.setState({
      athleteId: id,
      page: 'profile',
      chartTest: 's30',
      profileSession: '',
      compareSession: '',
    });
    window.scrollTo(0, 0);
  }
  gotoSession(id) {
    this.setState({ sessionId: id, sessionSearch: '', page: 'session', sessionTestIndex: 0 });
    window.scrollTo(0, 0);
  }
  auditKey(aid, tid, i) {
    return [this.state.sessionId, aid, tid, i].join('|');
  }
  updateSessionVal(aid, tid, field, value, i) {
    const sid = this.state.sessionId;
    this.commit((d) => {
      const s = d.sessions.find((s) => s.id === sid);
      if (!s) return;
      s.results[aid] ||= {};
      const r = (s.results[aid][tid] ||= { status: 'ok', trials: [], note: '' });
      if (field !== 'trial') {
        r[field] = value;
        return;
      }
      const focus = this.inputBefore[this.auditKey(aid, tid, i)];
      if (focus && focus.value.trim()) {
        const changes = (r.changes ||= []);
        if (changes[changes.length - 1]?.edit === focus.id) changes.pop();
        if (focus.value !== value)
          changes.push({
            edit: focus.id,
            at: new Date().toISOString(),
            trial: i + 1,
            from: focus.value,
            to: value,
          });
      }
      r.trials[i] = value;
    });
  }
  moveInput(aid, i) {
    const fields = Array.from(document.querySelectorAll('.entry input[data-trial]:not(:disabled)'));
    const here = fields.findIndex((f) => f.dataset.athlete === aid && Number(f.dataset.trial) === i);
    if (here < 0) return;
    const next = fields
      .slice(here + 1)
      .find((f) => f.dataset.athlete !== aid && Number(f.dataset.trial) === i);
    if (next) {
      next.focus({ preventScroll: true });
      next.select();
      next.closest('.entry').scrollIntoView({ block: 'center', behavior: 'instant' });
    } else {
      fields[here].blur();
      this.notify('Koniec listy dla tej próby.');
    }
  }
  renderSession() {
    const { data: d, sessionId, sessionSearch, sessionTestIndex: index } = this.state,
      s = d.sessions.find((x) => x.id === sessionId);
    if (!s)
      return (
        <Empty
          title="Nie znaleziono sesji"
          subtitle="Sprawdź historię testów."
          action={<Button onClick={() => this.changePage('tests')}>Do testów</Button>}
        />
      );
    const tid = s.testIds[index],
      t = d.tests.find((t) => t.id === tid);
    if (!t) return <Empty title="Brak definicji testu" subtitle="Sprawdź zestaw prób." />;
    const person = (id) => d.athletes.find((a) => a.id === id);
    const people = s.participants
      .map(person)
      .filter(
        (a) =>
          a && a.name.toLocaleLowerCase('pl').includes(sessionSearch.trim().toLocaleLowerCase('pl')),
      );
    const complete = (id) =>
      s.participants.filter(
        (aid) =>
          bestOf(
            getResult(s, aid, id),
            d.tests.find((t) => t.id === id),
          ) !== null,
      ).length;
    const count = complete(tid),
      unit = t.unit,
      timed = unit === 's',
      reps = unit === 'powt.';
    const selectTest = (i) => {
      this.setState({ sessionTestIndex: i, sessionSearch: '' });
      window.scrollTo(0, 0);
    };
    return (
      <div className="page-content session">
        <div className="session-head">
          <button className="back-button" onClick={() => this.changePage('tests')}>
            ← Sesje
          </button>
          <span>
            {fDate(s.date)} · {s.group}
          </span>
          <button
            className="text-button"
            onClick={() => this.setState({ modal: { type: 'sessionInfo' } })}
          >
            Edytuj sesję
          </button>
        </div>
        <div className="card section-card measure-tools">
          <div className="section-head">
            <h3>{s.name}</h3>
            <span className="small muted">
              Test {index + 1} z {s.testIds.length}
            </span>
          </div>
          <div className="measure-select">
            <select
              aria-label="Aktualny test"
              value={tid}
              onChange={(e) => selectTest(s.testIds.indexOf(e.target.value))}
            >
              {s.testIds.map((id, i) => (
                <option value={id} key={id}>
                  {i + 1}. {d.tests.find((t) => t.id === id).name}
                  {getTestDuration(s, id) ? ' · ' + getTestDuration(s, id) + ' s' : ''} ({complete(id)}/
                  {s.participants.length})
                </option>
              ))}
            </select>
            <button
              className="btn primary"
              aria-label="Następny test"
              disabled={index === s.testIds.length - 1}
              onClick={() => selectTest(index + 1)}
            >
              <Icon name="right" />
            </button>
          </div>
          <div className="progress-track">
            <i style={{ width: (100 * count) / Math.max(1, s.participants.length) + '%' }} />
          </div>
          <details>
            <summary>
              {count}/{s.participants.length} wyników · {unit} · zasady próby
            </summary>
            <p>{t.desc}</p>
          </details>
          <input
            type="search"
            aria-label="Szukaj w sesji"
            placeholder="Szukaj zawodnika…"
            value={sessionSearch}
            onChange={(e) => this.setState({ sessionSearch: e.target.value })}
          />
        </div>
        {people.map((a, j) => {
          const aid = a.id,
            r = getResult(s, aid, tid) || { trials: [], status: 'ok', note: '' };
          const best = bestOf(r, t),
            history = historyFor(d, aid, tid, s).filter((h) => h.sid !== s.id);
          const delta = progress(history[history.length - 1]?.value ?? null, best, t);
          const record =
            best !== null &&
            history.length > 0 &&
            history.every((h) => (t.lower ? best < h.value : best > h.value));
          const qty = Math.max(t.trials, r.trials.length);
          return (
            <article className="entry card" key={aid + '|' + tid}>
              <div className="entry-head">
                <span className="position">{String(j + 1).padStart(2, '0')}</span>
                <b>{a.name}</b>
                <select
                  aria-label={'Status ' + a.name}
                  value={r.status}
                  onChange={(e) => this.updateSessionVal(aid, tid, 'status', e.target.value)}
                >
                  <option value="ok">Obecny</option>
                  <option value="absent">Nieobecny</option>
                  <option value="dnf">Nieukończony</option>
                </select>
              </div>
              <div className="attempts">
                {Array.from({ length: qty }, (_, i) => {
                  const value = r.trials[i] ?? '',
                    bad = !!String(value).trim() && parseTrial(value, t) === null,
                    key = this.auditKey(aid, tid, i);
                  return (
                    <div key={i} className="attempt">
                      <label>
                        Próba {i + 1} · {unit}
                        <input
                          aria-label={a.name + ' próba ' + (i + 1)}
                          data-athlete={aid}
                          data-trial={i}
                          type="text"
                          inputMode={reps ? 'numeric' : 'decimal'}
                          enterKeyHint="next"
                          autoComplete="off"
                          autoCorrect="off"
                          spellCheck={false}
                          placeholder={
                            timed ? (tid === 'run5000' ? 'mm:ss,xx' : '0,00') : reps ? '0' : unit
                          }
                          disabled={r.status !== 'ok'}
                          aria-invalid={bad}
                          value={value}
                          onFocus={(e) => {
                            this.inputBefore[key] = { id: uid(), value: e.target.value };
                            this.lastTrial = i;
                          }}
                          onBlur={() => {
                            delete this.inputBefore[key];
                          }}
                          onChange={(e) => this.updateSessionVal(aid, tid, 'trial', e.target.value, i)}
                          onKeyDown={(e) => {
                            if (e.key === 'Enter') {
                              e.preventDefault();
                              this.moveInput(aid, i);
                            }
                          }}
                        />
                      </label>
                      {bad && r.status === 'ok' && (
                        <small className="negative">
                          {timed
                            ? 'Użyj sekund, mm:ss lub h:mm:ss'
                            : reps
                              ? 'Podaj liczbę całkowitą'
                              : 'Sprawdź liczbę'}{' '}
                          · pominięto
                        </small>
                      )}
                    </div>
                  );
                })}
                {r.status === 'ok' && timed && (
                  <button
                    className="colon"
                    aria-label="Wstaw dwukropek czasu"
                    onMouseDown={(e) => e.preventDefault()}
                    onClick={(e) => {
                      const i = Math.min(qty - 1, this.lastTrial || 0),
                        el = e.currentTarget.parentElement.querySelectorAll('input')[i];
                      el.focus();
                      const pos = el.selectionStart ?? el.value.length;
                      this.updateSessionVal(
                        aid,
                        tid,
                        'trial',
                        el.value.slice(0, pos) + ':' + el.value.slice(el.selectionEnd ?? pos),
                        i,
                      );
                      requestAnimationFrame(() => el.setSelectionRange(pos + 1, pos + 1));
                    }}
                  >
                    ∶
                  </button>
                )}
                {r.status === 'ok' && (
                  <button
                    className="next-person"
                    aria-label={'Następny zawodnik po ' + a.name}
                    onMouseDown={(e) => e.preventDefault()}
                    onClick={() => this.moveInput(aid, Math.min(qty - 1, this.lastTrial || 0))}
                  >
                    <Icon name="arrow" />
                  </button>
                )}
              </div>
              <div className="entry-result">
                <span>
                  Najlepszy <b>{fmt(best, t)}</b> {delta !== null && <Delta value={delta} />}{' '}
                  {record && <Pill tone="green">Rekord</Pill>}
                </span>
              </div>
              <details>
                <summary>
                  {r.note ? 'Uwagi' : 'Dodaj uwagę'}
                  {r.changes?.length ? ' · Korekty (' + r.changes.length + ')' : ''}
                </summary>
                <input
                  placeholder="Uwagi do pomiaru"
                  aria-label={'Uwagi ' + a.name}
                  value={r.note || ''}
                  onChange={(e) => this.updateSessionVal(aid, tid, 'note', e.target.value)}
                />
                {r.changes
                  ?.slice()
                  .reverse()
                  .map((c, k) => (
                    <p key={k}>
                      {new Date(c.at).toLocaleString('pl-PL')} · próba {c.trial} · {c.from} →{' '}
                      {c.to || 'usunięto'}
                    </p>
                  ))}
              </details>
            </article>
          );
        })}
        {!people.length && <p>Brak zawodników na liście.</p>}
        <div className="session-footer">
          <Button variant="secondary" disabled={!index} onClick={() => selectTest(index - 1)}>
            ← Poprzedni
          </Button>
          {index === s.testIds.length - 1 ? (
            <Button
              onClick={() => {
                this.setState({ analyticsSession: s.id, analyticsTest: tid, comparison: [] });
                this.changePage('analysis');
              }}
            >
              Zobacz analizę →
            </Button>
          ) : (
            <Button onClick={() => selectTest(index + 1)}>Następny test →</Button>
          )}
        </div>
        <div className="danger-zone">
          <Button variant="danger" onClick={() => this.removeSession(s.id)}>
            Usuń sesję
          </Button>
        </div>
      </div>
    );
  }

  newSession() {
    if (!isCalendarDate(this.state.sessionDate)) return this.notify('Wpisz datę pomiaru.');
    const d = this.state.data;
    const members = d.athletes.filter(
      (a) => this.state.sessionGroup === 'Wszystkie' || a.group === this.state.sessionGroup,
    );
    if (!members.length) {
      this.notify('Brak zawodników w wybranej grupie.');
      return;
    }
    if (!this.state.sessionTestIds.length) {
      this.notify('Wybierz przynajmniej jeden test.');
      return;
    }
    if (
      this.state.sessionTestIds.includes('situpsTimed') &&
      !(
        Number.isInteger(Number(this.state.situpsDurationSec)) &&
        Number(this.state.situpsDurationSec) > 0 &&
        Number(this.state.situpsDurationSec) <= 3600
      )
    ) {
      this.notify('Ustaw czas brzuszków w sekundach (np. 30 lub 60), aby wyniki były porównywalne.');
      return;
    }
    const id = uid();
    this.commit((d) =>
      d.sessions.push({
        id,
        name: 'Test kontrolny',
        date: this.state.sessionDate,
        group: this.state.sessionGroup,
        participants: members.map((a) => a.id),
        participantGroups: Object.fromEntries(members.map((a) => [a.id, a.group])),
        testIds: [...this.state.sessionTestIds],
        testConfig: this.state.sessionTestIds.includes('situpsTimed')
          ? { situpsTimed: { durationSec: Number(this.state.situpsDurationSec) } }
          : {},
        results: {},
        notes: '',
      }),
    );
    this.gotoSession(id);
    this.setState({ modal: null });
  }
  saveAthlete(event) {
    event.preventDefault();
    const form = new FormData(event.currentTarget),
      id = this.state.modal?.id || uid(),
      name = String(form.get('name') || '').trim();
    if (!name) {
      this.notify('Wpisz imię i nazwisko.');
      return;
    }
    if (this.state.data.mode === 'demo' && !this.state.modal?.id)
      return this.notify('Wróć do własnej bazy przed dodawaniem profili.');
    if (
      this.state.data.athletes.some(
        (a) => a.id !== id && a.name.trim().toLocaleLowerCase('pl') === name.toLocaleLowerCase('pl'),
      ) &&
      !window.confirm('Istnieje profil o tej nazwie. Zapisać osobny profil?')
    )
      return;
    const obj = {
      id,
      name,
      birth: String(form.get('birth') || ''),
      sex: String(form.get('sex') || 'all'),
      height: Number(form.get('height') || 0) || null,
      weight: Number(form.get('weight') || 0) || null,
      measured: String(form.get('measured') || TODAY()),
      sport: String(form.get('sport') || ''),
      group: String(form.get('group') || '').trim() || 'Bez grupy',
      started: String(form.get('started') || ''),
      notes: String(form.get('notes') || ''),
    };
    this.commit((d) => {
      const index = d.athletes.findIndex((x) => x.id === id);
      if (index === -1) d.athletes.push(obj);
      else d.athletes[index] = { ...d.athletes[index], ...obj };
    });
    const start = this.state.modal.start;
    this.setState({ modal: null, reportAthlete: id }, () => {
      if (start) this.startSession();
    });
    this.notify('Profil jest na liście.');
  }
  saveTest(event) {
    event.preventDefault();
    const f = new FormData(event.currentTarget),
      id = this.state.modal?.id || 'custom_' + uid().slice(0, 12),
      name = String(f.get('name') || '').trim();
    if (!name) return;
    const t = {
      id,
      name,
      cat: String(f.get('cat')),
      unit: String(f.get('unit') || 'powt.'),
      lower: f.get('lower') === 'true',
      trials: Math.min(5, Math.max(1, Number(f.get('trials')) || 1)),
      desc: String(f.get('desc') || ''),
      custom: true,
    };
    const old = this.state.data.tests.find((x) => x.id === id);
    if (
      old &&
      this.state.data.sessions.some((s) => s.testIds.includes(id)) &&
      (old.unit !== t.unit || old.lower !== t.lower || old.trials !== t.trials || old.desc !== t.desc)
    )
      return this.notify('Ten test ma już historię. Dla innej procedury dodaj nowy test.');
    this.commit((d) => {
      const i = d.tests.findIndex((x) => x.id === id);
      if (i >= 0) d.tests[i] = t;
      else d.tests.push(t);
    });
    this.setState({ modal: null });
    this.notify('Test został zapisany.');
  }
  saveNorm(event) {
    event.preventDefault();
    const f = new FormData(event.currentTarget),
      tid = String(f.get('tid')),
      minAge = Number(f.get('minAge')),
      maxAge = Number(f.get('maxAge')),
      sex = String(f.get('sex')),
      source = String(f.get('source') || 'Normy trenera'),
      raw = String(f.get('thresholds') || '');
    let pts = [];
    try {
      pts = raw
        .trim()
        .split(/[\n;]+/)
        .filter(Boolean)
        .map((row) => {
          let pair = row.split(/[:=]/);
          if (pair.length !== 2 || pair.some((v) => !v.trim()))
            throw Error('Każda linia musi mieć format wynik:punkty.');
          const v = Number(pair[0].trim().replace(',', '.')),
            p = Number(pair[1].trim().replace(',', '.'));
          if (!Number.isFinite(v) || !Number.isFinite(p) || p < 0 || p > 100)
            throw Error('Nieprawidłowe wartości norm.');
          return { v, p };
        });
      if (
        pts.length < 2 ||
        new Set(pts.map((x) => x.v)).size !== pts.length ||
        minAge > maxAge ||
        !source.trim()
      )
        throw Error('Wprowadź przynajmniej dwa progi i prawidłowy zakres wieku.');
    } catch (err) {
      this.notify(err.message);
      return;
    }
    this.commit((d) => d.norms.push({ id: uid(), tid, minAge, maxAge, sex, source, points: pts }));
    this.setState({ modal: null });
    this.notify('Dodano skalę punktową.');
  }
  async importRoster(event) {
    const input = event.currentTarget,
      file = input.files?.[0];
    if (!file) return;
    try {
      if (this.state.data.mode === 'demo') return this.notify('Wróć do własnej bazy przed importem.');
      const roster = parseRoster(await file.text(), file.name);
      const existing = new Set(
        this.state.data.athletes.map((a) =>
          a.name.normalize('NFC').replace(/\s+/g, ' ').trim().toLocaleLowerCase('pl-PL'),
        ),
      );
      const fresh = roster.filter((a) => !existing.has(a.name.toLocaleLowerCase('pl-PL')));
      if (!fresh.length) {
        this.notify('Wszyscy zawodnicy z pliku są już w bazie.');
        return;
      }
      if (
        !window.confirm(
          `Wczytać ${fresh.length} zawodników z pliku „${file.name}”?\n\nIstniejący zawodnicy i ich wyniki pozostaną bez zmian. ${roster.length - fresh.length} powtórzeń zostanie pominiętych.`,
        )
      )
        return;
      const updated = this.commit((d) => {
        for (const a of fresh) d.athletes.push({ id: uid(), ...a });
        d.mode = 'real';
      });
      this.setState({
        page: 'athletes',
        groupFilter: '',
        sportFilter: '',
        search: '',
        reportAthlete: updated.athletes[0]?.id || '',
      });
      this.notify(`Zaimportowano ${fresh.length} zawodników. Możesz rozpocząć pomiary.`);
    } catch (err) {
      this.notify('Nie udało się wczytać listy: ' + err.message);
    } finally {
      input.value = '';
    }
  }
  removeAthlete(id) {
    const a = this.state.data.athletes.find((x) => x.id === id);
    if (
      !window.confirm(
        `Usunąć zawodnika „${a?.name}” i wszystkie jego wyniki? Tej operacji nie można cofnąć.`,
      )
    )
      return;
    this.commit((d) => {
      d.athletes = d.athletes.filter((a) => a.id !== id);
      for (const s of d.sessions) {
        s.participants = s.participants.filter((x) => x !== id);
        delete s.results[id];
        delete s.participantGroups?.[id];
      }
      delete d.chartComments?.[id];
    });
    this.setState({ page: 'athletes', athleteId: null });
    this.notify('Usunięto zawodnika i jego wyniki.');
  }
  removeSession(id) {
    if (!window.confirm('Usunąć całą sesję wraz z wynikami?')) return;
    this.commit((d) => (d.sessions = d.sessions.filter((s) => s.id !== id)));
    this.changePage('tests');
    this.notify('Sesja została usunięta.');
  }
  navItem([id, label]) {
    const active =
      this.state.page === id ||
      (id === 'athletes' && this.state.page === 'profile') ||
      (id === 'tests' && this.state.page === 'session');
    return (
      <button
        key={id}
        className={'nav-item ' + (active ? 'active' : '')}
        aria-current={active ? 'page' : undefined}
        onClick={() => this.changePage(id)}
      >
        <Icon name={id} />
        {label}
      </button>
    );
  }
  renderNav() {
    return (
      <>
        <Brand />
        <nav aria-label="Menu" className="sidebar-nav">
          {pages.map((p) => this.navItem(p))}
        </nav>
        <div className="sidebar-footer">
          <div className="sidebar-footer-card">
            <Icon name="check" size={18} />
            {this.state.offlineState}
          </div>
          <p className="small muted">Athlete Progress · 1.1.0</p>
        </div>
      </>
    );
  }
  renderHeader() {
    const { data, page, saving, saveError, online } = this.state;
    const name =
      page === 'profile'
        ? 'Profil zawodnika'
        : page === 'session'
          ? 'Sesja testowa'
          : pages.find((p) => p[0] === page)?.[1];
    return (
      <header className="topbar">
        <div className="topbar-left">
          <Brand />
          <h1>{name}</h1>
        </div>
        <div className="topbar-right">
          {!online && <Pill tone="amber">Offline</Pill>}
          <span
            role="status"
            className={'save-label ' + (saveError ? 'negative' : saving ? 'saving' : 'positive')}
          >
            <Icon name="check" size={17} />
            {saveError
              ? 'Błąd zapisu'
              : data.mode === 'demo'
                ? 'Demo'
                : saving
                  ? 'Zapisuję…'
                  : 'Zapisano'}
          </span>
          <button
            className="plain-btn"
            aria-label="Ustawienia"
            onClick={() => this.changePage('settings')}
          >
            <Icon name="settings" />
          </button>
        </div>
      </header>
    );
  }
  startSession(group = '') {
    const d = this.state.data;
    if (!d.athletes.length) {
      this.setState({ modal: { type: 'athlete', start: true } });
      return;
    }
    this.setState({
      sessionDate: TODAY(),
      sessionGroup: group || (d.athletes.some((a) => a.group === 'Klasa 5') ? 'Klasa 5' : 'Wszystkie'),
      sessionTemplate: TEMPLATES[0].name,
      sessionTestIds: TEMPLATES[0].ids,
      situpsDurationSec: '',
      modal: { type: 'newSession' },
    });
  }
  renderDashboard() {
    const { data: d, lastBackup } = this.state;
    const allSessions = latestFirst(d.sessions),
      last = allSessions[0],
      athletes = d.athletes.length;
    const late = d.athletes.filter((a) => measurementDue(d, a.id));
    const groups = last
      ? [
          ...new Set(
            d.athletes.filter((a) => last.participants.includes(a.id)).map((a) => groupFor(a, last)),
          ),
        ]
      : [];
    const leaders = groups.length === 1 ? progressLeaders(d, last, groups[0]) : [];
    const improved = leaders.filter((x) => x.improved).length;
    const due =
      athletes > 0 &&
      d.mode === 'real' &&
      (!lastBackup || Date.now() - Date.parse(lastBackup) > 7 * 86400000) &&
      (!lastBackup || d.updatedAt > lastBackup);
    const items = [
      ['athletes', 'Zawodnicy', athletes, 'athletes'],
      ['calendar', 'Sesje', d.sessions.length, 'tests'],
      ['analysis', 'Z poprawą', leaders.length ? improved + '/' + leaders.length : '—', 'analysis'],
      ['tests', 'Do testu', late.length, 'due'],
    ];
    return (
      <div className="page-content home">
        <div className="today">
          <h2>Pulpit</h2>
          <span>
            <Icon name="calendar" size={17} />
            {new Date().toLocaleDateString('pl-PL', { weekday: 'long', day: 'numeric', month: 'long' })}
          </span>
        </div>
        <section className="hero">
          <Track />
          <div className="hero-content">
            <div className="eyebrow light">
              <i />{' '}
              {athletes && new Set(d.athletes.map((a) => a.group)).size === 1
                ? d.athletes[0].group
                : 'Panel trenera'}
            </div>
            <h2>Testy sprawnościowe</h2>
            <p>7 prób w zestawie podstawowym</p>
            <Button onClick={() => this.startSession()}>
              <Icon name="tests" size={19} />
              Rozpocznij testy
              <Icon name="arrow" size={17} />
            </Button>
          </div>
        </section>
        <div className="kpis card">
          {items.map(([ico, label, n, to]) => (
            <button
              key={label}
              onClick={() => {
                if (to === 'due') {
                  this.setState({ dueOnly: true, search: '', sportFilter: '', groupFilter: '' });
                  this.changePage('athletes');
                } else this.changePage(to);
              }}
            >
              <Icon name={ico} size={21} />
              <b>{n}</b>
              <span>{label}</span>
            </button>
          ))}
        </div>
        {leaders.length > 0 && (
          <p className="small muted">
            Poprawa w co najmniej jednej próbie ostatniej sesji względem poprzedniego porównywalnego
            pomiaru.
          </p>
        )}
        {due && (
          <div className="backup-line">
            <span>Warto zapisać kopię poza telefonem.</span>
            <button className="text-button" onClick={() => this.backup()}>
              Pobierz JSON
            </button>
          </div>
        )}
        <div className="two-cols overview">
          <div>
            {!athletes ? (
              <section className="section-card card setup">
                <div className="block-heading">
                  <span>
                    <Icon name="athletes" size={24} />
                  </span>
                  <h3>Dodaj zawodników</h3>
                </div>
                <p>Wczytaj listę klasy z pliku CSV lub JSON albo dodaj pierwszy profil.</p>
                <div className="action-row wrap">
                  <Button onClick={() => this.setState({ modal: { type: 'athlete' } })}>
                    <Icon name="plus" size={18} />
                    Dodaj zawodnika
                  </Button>
                  <label className="file-button">
                    <Icon name="upload" size={17} /> Wczytaj listę
                    <input
                      type="file"
                      accept=".json,.csv,application/json,text/csv"
                      onChange={(e) => this.importRoster(e)}
                    />
                  </label>
                </div>
                <button
                  className="text-button restore-start"
                  onClick={() => this.changePage('settings')}
                >
                  Przywróć kopię danych →
                </button>
              </section>
            ) : (
              <section className="section-card card">
                <div className="section-head">
                  <h3>Ostatnie sesje</h3>
                  <button className="text-button" onClick={() => this.changePage('tests')}>
                    Wszystkie →
                  </button>
                </div>
                {allSessions.slice(0, 5).map((s) => (
                  <button key={s.id} className="home-session" onClick={() => this.gotoSession(s.id)}>
                    <div className="session-date">
                      <strong>{s.date.slice(8)}</strong>
                      <small>
                        {s.date.slice(5, 7)}.{s.date.slice(0, 4)}
                      </small>
                    </div>
                    <div className="leader-details">
                      <b>{s.name}</b>
                      <span>
                        {s.group} · {s.participants.length} os. · {s.testIds.length} prób
                      </span>
                    </div>
                    <Icon name="right" />
                  </button>
                ))}
                {!last && (
                  <p className="muted">Lista zawodników jest gotowa. Rozpocznij pierwszą sesję.</p>
                )}
                <div className="action-row wrap">
                  <Button
                    variant="secondary"
                    onClick={() => this.setState({ modal: { type: 'athlete' } })}
                  >
                    <Icon name="plus" /> Dodaj zawodnika
                  </Button>
                  {last && <Button onClick={() => this.gotoSession(last.id)}>Wznów sesję</Button>}
                </div>
              </section>
            )}
            <section className="card section-card activity">
              <div className="section-head">
                <h3>Postępy klasy</h3>
                <button className="text-button" onClick={() => this.changePage('analysis')}>
                  Analiza →
                </button>
              </div>
              {this.classProgress(last)}
              {leaders.length > 0 && (
                <>
                  <h4>Największy progres</h4>
                  <p className="small muted">
                    Średnia zmian z dostępnych prób ostatniej sesji względem sesji porównawczych. Liczba
                    prób może się różnić.
                  </p>
                  {leaders.slice(0, 4).map(({ athlete: a, avg, count }) => (
                    <button key={a.id} onClick={() => this.openAthlete(a.id)} className="rank-row">
                      <span className="leader-details">
                        <b>{a.name}</b>
                      </span>
                      <span className="small muted">Próby {count}</span>
                      <Delta value={avg} />
                      <Icon name="right" size={16} />
                    </button>
                  ))}
                </>
              )}
            </section>
          </div>
          <section className="card section-card battery">
            <div className="section-head">
              <h3>Zestaw podstawowy</h3>
              <button className="text-button" onClick={() => this.changePage('tests')}>
                Biblioteka →
              </button>
            </div>
            {TEMPLATES[0].ids.map((id) => {
              const t = d.tests.find((z) => z.id === id);
              return (
                <div className="battery-row" key={id}>
                  <span>
                    <Icon name={id} size={20} />
                  </span>
                  <b>{t.name}</b>
                  <small>{t.unit}</small>
                </div>
              );
            })}
          </section>
        </div>
      </div>
    );
  }
  classProgress(s) {
    const d = this.state.data,
      groups = s
        ? [
            ...new Set(
              d.athletes.filter((a) => s.participants.includes(a.id)).map((a) => groupFor(a, s)),
            ),
          ]
        : [];
    const rows = groups.flatMap((g) => groupChanges(d, s.id, g).map((x) => ({ ...x, g })));
    if (!rows.length)
      return (
        <p className="muted">
          Wykres pojawi się po dwóch porównywalnych sesjach z wynikami co najmniej 5 tych samych osób w
          próbie.
        </p>
      );
    const max = Math.max(1, ...rows.map((x) => Math.abs(x.avg)));
    return (
      <>
        <p className="small muted">Średnia zmiana względem poprzedniej porównywalnej sesji</p>
        {rows.map((x) => (
          <div key={x.g + '|' + x.t.id} className="change-row">
            <span>
              {x.t.name} · {x.g}
            </span>
            <Delta value={x.avg} />
            <div>
              <i
                style={{
                  width: (Math.abs(x.avg) / max) * 50 + '%',
                  left: (x.avg >= 0 ? 50 : 50 - (Math.abs(x.avg) / max) * 50) + '%',
                  background: x.avg < 0 ? '#bd3343' : '#087e70',
                }}
              />
            </div>
          </div>
        ))}
      </>
    );
  }

  renderAthletes() {
    const d = this.state.data,
      groups = [...new Set(d.athletes.map((a) => a.group))].sort(),
      sports = [...new Set(d.athletes.map((a) => a.sport).filter(Boolean))].sort(),
      arr = d.athletes.filter(
        (a) =>
          (!this.state.dueOnly || measurementDue(d, a.id)) &&
          (a.name.toLowerCase().includes(this.state.search.toLowerCase()) ||
            a.group.toLowerCase().includes(this.state.search.toLowerCase())) &&
          (!this.state.groupFilter || a.group === this.state.groupFilter) &&
          (!this.state.sportFilter || a.sport === this.state.sportFilter),
      );
    return (
      <div className="page-content">
        <div className="page-actions">
          <div>
            <h2>Baza zawodników</h2>
            <p>{d.athletes.length} profili • historia postępów przez kolejne sezony</p>
          </div>
          <div className="action-row wrap">
            <label className="file-button">
              ↑ Wczytaj listę
              <input
                type="file"
                accept=".json,.csv,application/json,text/csv"
                onChange={(e) => this.importRoster(e)}
              />
            </label>
            <Button onClick={() => this.setState({ modal: { type: 'athlete' } })}>
              ＋ Dodaj zawodnika
            </Button>
          </div>
        </div>
        <div className="card section-card">
          {this.state.dueOnly && (
            <button className="text-button" onClick={() => this.setState({ dueOnly: false })}>
              Do testu · Usuń filtr ×
            </button>
          )}
          <div className="filters">
            <div className="search-wrap">
              <span>
                <Icon name="search" size={18} />
              </span>
              <input
                aria-label="Szukaj zawodnika"
                placeholder="Szukaj zawodnika lub grupy…"
                value={this.state.search}
                onChange={(e) => this.setState({ search: e.target.value })}
              />
            </div>
            <select
              aria-label="Grupa"
              value={this.state.groupFilter}
              onChange={(e) => this.setState({ groupFilter: e.target.value })}
            >
              <option value="">Wszystkie grupy</option>
              {groups.map((g) => (
                <option key={g}>{g}</option>
              ))}
            </select>
            <select
              aria-label="Dyscyplina"
              value={this.state.sportFilter}
              onChange={(e) => this.setState({ sportFilter: e.target.value })}
            >
              <option value="">Wszystkie dyscypliny</option>
              {sports.map((s) => (
                <option key={s}>{s}</option>
              ))}
            </select>
          </div>
          <div className="table-scroll roster-table">
            <table className="data-table">
              <thead>
                <tr>
                  <th>ZAWODNIK</th>
                  <th>WIEK</th>
                  <th>GRUPA</th>
                  <th>DYSCYPLINA</th>
                  <th>TESTY</th>
                  <th>OSTATNI POMIAR</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {arr.map((a) => {
                  const s = lastMeasurement(d, a.id);
                  return (
                    <tr key={a.id} onClick={() => this.openAthlete(a.id)} className="click-row">
                      <td>
                        <div className="person-cell">
                          <div className="person-circle">{initials(a)}</div>
                          <button
                            className="roster-link"
                            onClick={(e) => {
                              e.stopPropagation();
                              this.openAthlete(a.id);
                            }}
                          >
                            {a.name}
                          </button>
                        </div>
                      </td>
                      <td>{ageAt(a.birth) ?? '—'}</td>
                      <td>
                        <Pill>{a.group}</Pill>
                      </td>
                      <td>{a.sport || '—'}</td>
                      <td>{d.sessions.filter((s) => s.participants.includes(a.id)).length}</td>
                      <td>{s ? fDate(s.date) : 'Brak'}</td>
                      <td className="chevron">›</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          {!arr.length && (
            <Empty
              icon={<Icon name="athletes" size={30} />}
              title="Brak zawodników"
              subtitle="Zmień filtry lub dodaj nowy profil."
            />
          )}
        </div>
      </div>
    );
  }
  renderProfile() {
    const d = this.state.data,
      a = this.getAthlete();
    if (!a)
      return (
        <Empty
          title="Nie znaleziono zawodnika"
          subtitle="Wróć do listy zawodników."
          action={<Button onClick={() => this.changePage('athletes')}>Powrót</Button>}
        />
      );
    const all = latestFirst(d.sessions.filter((x) => x.participants.includes(a.id))),
      s = all.find((x) => x.id === this.state.profileSession) || all[0] || null,
      scores = s ? sessionScores(d, a.id, s) : null,
      prev = all.find((x) => x.id === this.state.compareSession && x !== s) || null,
      previousScores = prev ? sessionScores(d, a.id, prev) : null,
      summary = s ? describeAthlete(d, a.id, s.id) : null,
      classBench = s ? groupCoachAnalysis(d, a.id, s.id) : null;
    return (
      <div className="page-content">
        <button className="back-button" onClick={() => this.changePage('athletes')}>
          ← Wróć do zawodników
        </button>
        <div className="profile-banner card">
          <div className="profile-avatar">{initials(a)}</div>
          <div className="profile-info">
            <div className="eyebrow">KARTA ZAWODNIKA</div>
            <h2>{a.name}</h2>
            <div className="profile-meta">
              <span>{ageAt(a.birth) ?? '—'} lat</span>
              <span>{a.group}</span>
              <span>{a.sport || 'Brak dyscypliny'}</span>
            </div>
          </div>
          <div className="profile-actions">
            <Button
              variant="secondary"
              onClick={() => this.setState({ modal: { type: 'athlete', id: a.id } })}
            >
              Edytuj
            </Button>
            <Button onClick={() => this.printReport(a.id, s?.id)}>Raport PDF</Button>
          </div>
        </div>
        <div className="stats-grid profile-stats">
          <Stat
            label="Powyżej średniej klasy"
            value={
              classBench?.comparedTests ? `${classBench.aboveMean} / ${classBench.comparedTests}` : '—'
            }
            icon={<Icon name="analysis" />}
            sub="Zaliczone próby z min. 5 wynikami"
          />
          <Stat
            label="Sesje"
            value={all.length}
            icon={<Icon name="tests" />}
            sub="Cała historia"
            tone="violet"
          />
          <Stat
            label="Wykonane testy"
            value={scores?.done ?? 0}
            icon="✓"
            sub="Wybrana sesja"
            tone="green"
          />
          <Stat
            label="Data sesji"
            value={s ? fDate(s.date) : '—'}
            icon={<Icon name="calendar" />}
            sub={s?.name || 'Brak testów'}
            tone="orange"
          />
        </div>
        <div className="profile-selectors card">
          <div className="field">
            <label>Analizowana sesja</label>
            <select
              value={s?.id || ''}
              onChange={(e) => this.setState({ profileSession: e.target.value, compareSession: '' })}
            >
              {all.map(sessionOption)}
            </select>
          </div>
          <div className="field">
            <label>Dodatkowo porównaj z</label>
            <select
              value={prev?.id || ''}
              onChange={(e) => this.setState({ compareSession: e.target.value })}
            >
              <option value="">Bez porównania</option>
              {all.map((ss, i) => (ss.id !== s?.id ? sessionOption(ss, i) : null))}
            </select>
          </div>
        </div>
        {this.renderAthleteGroupComparison(a, s, prev)}
        {d.norms.length > 0 && (
          <details className="card section-card">
            <summary>Skale punktowe trenera</summary>
            {summary && <p>{summary.summary}</p>}
            {scores?.complete && (
              <>
                <div
                  className="radar-chart"
                  dangerouslySetInnerHTML={{
                    __html: radarSVG(
                      scores.cats,
                      previousScores?.complete &&
                        s.testIds.every((id) => compatibleForComparison(id, s, prev))
                        ? previousScores.cats
                        : null,
                    ),
                  }}
                />
                <p className="muted small">
                  Niebieski obrys oznacza wybraną sesję. Szary obrys pojawia się przy kompletnych skalach
                  dla porównywanej sesji.
                </p>
              </>
            )}
          </details>
        )}
        <section className="card section-card">
          <div className="section-head">
            <div>
              <h3>Historia sesji</h3>
              <p>Pomiary zapisane dla tego zawodnika</p>
            </div>
            <Button variant="secondary" onClick={() => this.startSession(a.group)}>
              ＋ Nowa sesja
            </Button>
          </div>
          {all.length ? (
            all.map((v) => (
              <div className="recent-row" key={v.id}>
                <div className="recent-icon">◷</div>
                <div className="leader-details">
                  <b>
                    {v.name} · {fDate(v.date)}
                  </b>
                  <span>
                    {v.testIds.length} testów · {v.group}
                  </span>
                </div>
                <button className="text-button" onClick={() => this.gotoSession(v.id)}>
                  Otwórz →
                </button>
              </div>
            ))
          ) : (
            <Empty title="Brak historii" subtitle="Pierwszy pomiar rozpocznie historię rozwoju." />
          )}
        </section>
        <div className="danger-zone">
          <Button variant="danger" onClick={() => this.removeAthlete(a.id)}>
            Usuń zawodnika i jego dane
          </Button>
        </div>
      </div>
    );
  }
  renderAthleteGroupComparison(a, s, prev) {
    const d = this.state.data;
    if (!s)
      return (
        <section className="card section-card">
          <h3>Wyniki na tle klasy</h3>
          <p className="muted">Rozpocznij sesję testową, aby zobaczyć wyniki.</p>
        </section>
      );
    const analysis = groupCoachAnalysis(d, a.id, s.id),
      stats = analysis.all;
    const other = d.tests.filter(
      (t) =>
        !s.testIds.includes(t.id) &&
        d.sessions.some((v) => v.participants.includes(a.id) && v.testIds.includes(t.id)),
    );
    const focus =
      stats.find((x) => x.tid === this.state.chartTest) ||
      stats.find((x) => x.value !== null) ||
      stats[0];
    const trend = focus ? groupTrendFor(d, a.id, s.id, focus.tid) : [];
    return (
      <>
        <div className="two-cols athlete-analysis">
          <section className="card section-card">
            <div className="section-head">
              <h3>Progres zawodnika</h3>
              <Pill tone="blue">{groupFor(a, s)}</Pill>
            </div>
            <select
              aria-label="Test na wykresie"
              value={focus?.tid}
              onChange={(e) => {
                const chartTest = e.target.value;
                const target = s.testIds.includes(chartTest)
                  ? s
                  : latestFirst(d.sessions).find(
                      (v) => v.participants.includes(a.id) && v.testIds.includes(chartTest),
                    );
                this.setState({
                  chartTest,
                  profileSession: target.id,
                  ...(target.id !== s.id ? { compareSession: '' } : {}),
                });
                if (target.id !== s.id)
                  this.notify('Wybrano ostatnią sesję tej próby z dnia ' + fDate(target.date));
              }}
            >
              {stats.map((x) => (
                <option key={x.tid} value={x.tid}>
                  {x.test.name}
                  {getTestDuration(s, x.tid) ? ' · ' + getTestDuration(s, x.tid) + ' s' : ''}
                </option>
              ))}
              {other.length > 0 && (
                <optgroup label="Przejdź do ostatniej sesji z próbą">
                  {other.map((t) => (
                    <option key={t.id} value={t.id}>
                      {t.name}
                    </option>
                  ))}
                </optgroup>
              )}
            </select>
            {trend.length >= 2 ? (
              <>
                <div
                  className="profile-plot"
                  dangerouslySetInnerHTML={{ __html: groupTrendSVG(trend, focus.test) }}
                />
                <div className="group-legend">
                  <span>
                    <i className="group-color blue" />
                    Zawodnik
                  </span>
                  {trend.some((v) => v.mean !== null) && (
                    <span>
                      <i className="group-color green" />
                      Średnia klasy
                    </span>
                  )}
                </div>
                <p className="small muted">
                  Wyżej oznacza lepiej. {trend.length === 2 ? 'Dwa pomiary pokazują jedną zmianę.' : ''}
                </p>
              </>
            ) : (
              <p className="muted">Wykres wymaga dwóch porównywalnych pomiarów tej próby.</p>
            )}
            {focus && (
              <div className="facts">
                <div>
                  Pierwszy wynik<b>{fmt(trend[0]?.value, focus.test)}</b>
                </div>
                <div>
                  Rekord<b>{fmt(focus.record, focus.test)}</b>
                </div>
                <div>
                  Od początku
                  <Delta value={focus.firstPct} />
                </div>
                <div>
                  Od poprzedniej
                  <Delta value={focus.previousPct} />
                </div>
              </div>
            )}
            {focus && (
              <div className="field chart-comment">
                <label>Komentarz trenera do wykresu</label>
                <textarea
                  rows={2}
                  placeholder="Zapisz obserwacje…"
                  value={d.chartComments?.[a.id]?.[focus.tid] || ''}
                  onChange={(e) => {
                    const val = e.target.value;
                    this.commit((dd) => {
                      dd.chartComments ||= {};
                      dd.chartComments[a.id] ||= {};
                      dd.chartComments[a.id][focus.tid] = val;
                    });
                  }}
                />
              </div>
            )}
          </section>
          <section className="card section-card">
            <h3>Mocne strony i kierunki pracy</h3>
            {analysis.notes.map((v, i) => (
              <p key={i}>{v}</p>
            ))}
            <ol className="suggestions">
              {analysis.recommendations.map((v, i) => (
                <li key={i}>{v}</li>
              ))}
            </ol>
          </section>
        </div>
        <section className="card section-card" id="comparison-group">
          <div className="section-head">
            <h3>Wyniki na tle klasy</h3>
            <Pill tone="blue">{fDate(s.date)}</Pill>
          </div>
          <div className="group-help">
            Niebieski punkt oznacza wynik zawodnika, turkusowy znacznik to średnia arytmetyczna jego
            grupy w tej sesji. Znak + oznacza lepszy wynik, także krótszy czas biegu. Różnicę dzielimy
            przez wartość bezwzględną punktu odniesienia i mnożymy przez 100%. Przy zerze pomijamy
            procent.
          </div>
          <div className="group-test-cards">
            {stats.map((x) => {
              const prior =
                prev && prev.testIds.includes(x.tid) && compatibleForComparison(x.tid, s, prev)
                  ? bestOf(getResult(prev, a.id, x.tid), x.test)
                  : null;
              return (
                <div className="group-test-card" key={x.tid}>
                  <div className="group-test-head">
                    <div>
                      <b>
                        {x.test.name}
                        {getTestDuration(s, x.tid) ? ' · ' + getTestDuration(s, x.tid) + ' s' : ''}
                      </b>
                      <small>
                        Wynik <strong>{fmt(x.value, x.test)}</strong>{' '}
                        {x.isRecord && <Pill tone="green">Rekord</Pill>}
                      </small>
                    </div>
                    {x.canCompare && (
                      <div className="group-test-rank">
                        {x.rank}. z {x.n}
                        {x.tied ? ' · remis' : ''}
                      </div>
                    )}
                  </div>
                  {x.canCompare ? (
                    <>
                      <div
                        className="group-mini-plot"
                        dangerouslySetInnerHTML={{ __html: groupDistributionSVG(x) }}
                      />
                      <div className="facts">
                        <div>
                          Średnia klasy<b>{fmt(x.mean, x.test)}</b>
                        </div>
                        <div>
                          Różnica<b>{fmtDiff(x.diffToMean, x.test)}</b>
                        </div>
                        <div>
                          Względem klasy
                          <Delta value={x.relativeToMeanPct} />
                        </div>
                        <div>
                          Pozycja centylowa<b>{Math.round(x.percentile)}%</b>
                        </div>
                      </div>
                    </>
                  ) : (
                    <p className="muted small">
                      {x.value === null
                        ? 'Brak ukończonego wyniku.'
                        : 'Porównanie wymaga 5 poprawnych wyników i zgodnej procedury.'}
                    </p>
                  )}
                  <div className="facts">
                    <div>
                      Od początku
                      <Delta value={x.firstPct} />
                    </div>
                    <div>
                      Od poprzedniej
                      <Delta value={x.previousPct} />
                    </div>
                    {prev && (
                      <>
                        <div>
                          {fDate(prev.date)}
                          <b>{fmt(prior, x.test)}</b>
                        </div>
                        <div>
                          Od wybranej sesji
                          <Delta value={progress(prior, x.value, x.test)} />
                        </div>
                      </>
                    )}
                  </div>
                  <button
                    className="text-button"
                    onClick={() => {
                      this.setState({ chartTest: x.tid });
                      document.querySelector('.athlete-analysis')?.scrollIntoView();
                    }}
                  >
                    Pokaż na wykresie ↑
                  </button>
                </div>
              );
            })}
          </div>
        </section>
      </>
    );
  }
  renderAnalysis() {
    const { data: d, analyticsTest, analyticsSession, analysisGroup, comparison } = this.state;
    const sessions = latestFirst(d.sessions),
      s = sessions.find((x) => x.id === analyticsSession) || sessions[0];
    if (!s)
      return (
        <div className="page-content">
          <Empty
            title="Brak pomiarów"
            subtitle="Po pierwszej sesji zobaczysz tu porównania i postępy klasy."
            action={<Button onClick={() => this.startSession()}>Rozpocznij testy</Button>}
          />
        </div>
      );
    const members = d.athletes.filter((a) => s.participants.includes(a.id));
    const groups = [...new Set(members.map((a) => groupFor(a, s)))],
      group = groups.includes(analysisGroup) ? analysisGroup : groups[0] || '';
    const tests = s.testIds.map((id) => d.tests.find((t) => t.id === id)),
      t = tests.find((x) => x.id === analyticsTest) || tests[0];
    const list = sessionRanking(d, s.id, t.id, group);
    const stats = groupChanges(d, s.id, group);
    const rankId =
      list.find((x) => x.athlete.id === this.state.rankAthlete)?.athlete.id || list[0]?.athlete.id;
    const ranks = rankId ? historyRanking(d, rankId, s.id, t.id) : [];
    const selected = list.filter((o) => comparison.includes(o.athlete.id)).map((o) => o.athlete);
    const sc = selected.map((a) => ({ a, score: sessionRadar(d, a.id, s.id) }));
    const choose = (values) => this.setState({ ...values, comparison: [], rankAthlete: '' });
    return (
      <div className="page-content">
        <div className="page-actions">
          <div>
            <h2>Analiza klasy</h2>
            <p>Wyniki z jednej sesji i grupy. Porównania od 5 poprawnych wyników.</p>
          </div>
          <Button variant="secondary" onClick={() => exportXLSX(d)}>
            ↓ Eksport XLSX
          </Button>
        </div>
        <div className="card profile-selectors">
          <div className="field">
            <label>Sesja</label>
            <select value={s.id} onChange={(e) => choose({ analyticsSession: e.target.value })}>
              {sessions.map(sessionOption)}
            </select>
          </div>
          <div className="field">
            <label>Grupa</label>
            <select value={group} onChange={(e) => choose({ analysisGroup: e.target.value })}>
              {groups.map((g) => (
                <option key={g}>{g}</option>
              ))}
            </select>
          </div>
          <div className="field">
            <label>Próba</label>
            <select value={t.id} onChange={(e) => choose({ analyticsTest: e.target.value })}>
              {tests.map((v) => (
                <option key={v.id} value={v.id}>
                  {v.name}
                  {getTestDuration(s, v.id) ? ' · ' + getTestDuration(s, v.id) + ' s' : ''}
                </option>
              ))}
            </select>
          </div>
        </div>
        <div className="two-cols">
          <section className="card section-card">
            <div className="section-head">
              <h3>Ranking testu</h3>
              {list.length > 0 && <Pill tone="blue">Średnia {fmt(list[0].mean, t)}</Pill>}
            </div>
            {list.length ? (
              <>
                <p className="muted small">
                  Zmiana od pierwszego porównywalnego pomiaru. Remisy zajmują to samo miejsce.
                </p>
                {list.map((x) => (
                  <button
                    className="rank-row"
                    key={x.athlete.id}
                    onClick={() => {
                      this.openAthlete(x.athlete.id);
                      this.setState({ profileSession: s.id, chartTest: t.id });
                    }}
                  >
                    <span className="rank-num">{x.rank}</span>
                    <div className="leader-details">
                      <b>{x.athlete.name}</b>
                      {x.tied && <small>Remis</small>}
                    </div>
                    <Spark
                      a={historyFor(d, x.athlete.id, t.id, s).map((i) => i.value)}
                      lower={t.lower}
                    />
                    <div className="rank-result">
                      <b>{fmt(x.value, t)}</b>
                      <small>
                        <Delta value={x.firstPct} />
                      </small>
                    </div>
                  </button>
                ))}
              </>
            ) : (
              <Empty
                title="Ranking niedostępny"
                subtitle="Potrzeba co najmniej 5 poprawnych wyników w tej samej próbie i grupie. Brzuszki wymagają też ustalonego limitu."
              />
            )}
          </section>
          <section className="card section-card">
            <h3>Progres grupy</h3>
            <p className="muted">
              Średnia zmian u tych samych osób od ostatniej porównywalnej sesji z co najmniej 5 parami
              wyników.
            </p>
            {stats.length ? (
              <div className="table-scroll">
                <table className="data-table compact">
                  <thead>
                    <tr>
                      <th>Próba</th>
                      <th>Od sesji</th>
                      <th>Zmiana</th>
                      <th>Osoby</th>
                    </tr>
                  </thead>
                  <tbody>
                    {stats.map((x) => (
                      <tr key={x.t.id}>
                        <td>{x.t.name}</td>
                        <td>{fDate(x.fromDate)}</td>
                        <td>
                          <Delta value={x.avg} />
                        </td>
                        <td>{x.count}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="muted">Brak porównywalnych sesji.</p>
            )}
            {!!list.length && (
              <>
                <div className="divider" />
                <h3>Historia miejsc w tej próbie</h3>
                <select
                  aria-label="Historia miejsc zawodnika"
                  value={rankId}
                  onChange={(e) => this.setState({ rankAthlete: e.target.value })}
                >
                  {list.map(({ athlete: a }) => (
                    <option key={a.id} value={a.id}>
                      {a.name}
                    </option>
                  ))}
                </select>
                {ranks.length > 1 ? (
                  <div
                    className="profile-plot"
                    dangerouslySetInnerHTML={{
                      __html: lineSVG(ranks, { lower: true, unit: 'miejsce' }),
                    }}
                  />
                ) : (
                  <p className="muted">Brak dwóch porównywalnych rankingów.</p>
                )}
              </>
            )}
          </section>
        </div>
        {!!list.length && (
          <section className="card section-card">
            <div className="section-head">
              <div>
                <h3>Porównaj zawodników</h3>
                <p>Wybierz od 2 do 5 profili z bieżącego rankingu.</p>
              </div>
              <Pill tone="blue">{selected.length}/5</Pill>
            </div>
            <div className="compare-selector">
              {list.map(({ athlete: a }) => (
                <label className="compare-row" key={a.id}>
                  <input
                    type="checkbox"
                    checked={comparison.includes(a.id)}
                    disabled={!comparison.includes(a.id) && comparison.length >= 5}
                    onChange={(e) =>
                      this.setState({
                        comparison: e.target.checked
                          ? [...comparison, a.id]
                          : comparison.filter((x) => x !== a.id),
                      })
                    }
                  />
                  {a.name}
                </label>
              ))}
            </div>
            {selected.length >= 2 && (
              <>
                <div className="table-scroll">
                  <table className="data-table compact">
                    <thead>
                      <tr>
                        <th>Test</th>
                        {selected.map((a) => (
                          <th key={a.id}>{a.name}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {tests.map((v) => {
                        const row = selected.map((a) => athleteTestStats(d, a.id, s.id, v.id));
                        return row.some((x) => x.canCompare) ? (
                          <tr key={v.id}>
                            <td>{v.name}</td>
                            {row.map((x, i) => (
                              <td key={i}>{x.canCompare ? fmt(x.value, v) : '—'}</td>
                            ))}
                          </tr>
                        ) : null;
                      })}
                    </tbody>
                  </table>
                </div>
                {sc.every((x) => x.score?.complete) && (
                  <details>
                    <summary>Radar według własnych skal trenera</summary>
                    <div className="compare-radars">
                      {sc.map((x) => (
                        <div key={x.a.id}>
                          <b>{x.a.name}</b>
                          <div
                            dangerouslySetInnerHTML={{ __html: radarSVG(x.score.cats, null, 360, 280) }}
                          />
                        </div>
                      ))}
                    </div>
                  </details>
                )}
              </>
            )}
          </section>
        )}
      </div>
    );
  }

  renderTests() {
    const d = this.state.data,
      ss = latestFirst(d.sessions);
    return (
      <div className="page-content">
        <div className="page-actions">
          <div>
            <h2>Testy i sesje</h2>
            <p>Twój zestaw 7 prób oraz dodatkowe testy sprawnościowe</p>
          </div>
          <Button onClick={() => this.startSession()}>＋ Nowa sesja testowa</Button>
        </div>
        <section className="card section-card">
          <div className="section-head">
            <div>
              <h3>Sesje testowe</h3>
              <p>Wyniki zostają zapisane wraz z datą pomiaru</p>
            </div>
            <Pill tone="blue">{ss.length} sesji</Pill>
          </div>
          {ss.length ? (
            ss.map((s) => (
              <div className="session-list-row" key={s.id}>
                <div className="session-date">
                  <strong>{s.date.slice(8, 10)}</strong>
                  <small>
                    {s.date.slice(5, 7)}.{s.date.slice(0, 4)}
                  </small>
                </div>
                <div className="leader-details">
                  <b>{s.name}</b>
                  <span>
                    {s.group} · {s.participants.length} zawodników · {s.testIds.length} testów
                  </span>
                </div>
                <Button variant="secondary" onClick={() => this.gotoSession(s.id)}>
                  Otwórz →
                </Button>
              </div>
            ))
          ) : (
            <Empty
              title="Nie ma jeszcze sesji"
              subtitle="Rozpocznij test, wybierz grupę i zestaw prób."
            />
          )}
        </section>
        <section className="card section-card">
          <div className="section-head">
            <div>
              <h3>Biblioteka testów</h3>
              <p>Wszystkie próby wraz z jednostkami i kierunkiem poprawy</p>
            </div>
            <Button variant="secondary" onClick={() => this.setState({ modal: { type: 'test' } })}>
              ＋ Własny test
            </Button>
          </div>
          <div className="callout">
            <div className="callout-icon">✓</div>
            <div>
              <b>Domyślny zestaw: Moje testy – 7 prób</b>
              <p>
                30 m, 5 km, brzuszki na ustalony czas, wyciskanie i dociąg gryfu po 30 s, skok w dal z
                miejsca oraz zwis do utraty chwytu. Inne testy pozostają dostępne, aby nie usuwać
                historii.
              </p>
            </div>
          </div>
          {CATS.map(([key, label]) => {
            const ts = d.tests.filter((t) => t.cat === key);
            return (
              <div key={key} className="test-category">
                <div className="test-group-title">
                  <span className="cat-dot" />
                  {label}
                  <Pill>{ts.length}</Pill>
                </div>
                <div className="test-grid">
                  {ts.map((t) => (
                    <div key={t.id} className="test-card">
                      <div>
                        <b>{t.name}</b>
                        <p>{t.desc}</p>
                      </div>
                      <div className="test-card-bottom">
                        <Pill>{t.unit}</Pill>
                        <span className="muted">
                          {t.lower ? '↓ Mniej = lepiej' : '↑ Więcej = lepiej'}
                        </span>
                        {t.custom && (
                          <button
                            className="tiny-button"
                            onClick={() => this.setState({ modal: { type: 'test', id: t.id } })}
                          >
                            Edytuj
                          </button>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            );
          })}
        </section>
      </div>
    );
  }
  renderReports() {
    const d = this.state.data,
      a = d.athletes.find((a) => a.id === this.state.reportAthlete),
      all = a ? latestFirst(d.sessions.filter((s) => s.participants.includes(a.id))) : [],
      sid = all.some((s) => s.id === this.state.reportSession)
        ? this.state.reportSession
        : all[0]?.id || '';
    return (
      <div className="page-content">
        <div className="page-actions">
          <div>
            <h2>Raporty i eksport danych</h2>
            <p>Arkusze do analizy oraz raporty do wydruku dla rodziców</p>
          </div>
        </div>
        <div className="card section-card">
          <div className="field">
            <label>Próba na wykresie w obu raportach</label>
            <select
              value={this.state.reportTest}
              onChange={(e) => this.setState({ reportTest: e.target.value })}
            >
              <option value="">Automatyczny wybór próby</option>
              {d.tests.map((t) => (
                <option key={t.id} value={t.id}>
                  {t.name}
                </option>
              ))}
            </select>
            <small>
              Jeśli sesja nie zawiera wybranej próby, aplikacja dobierze inną. Raport obejmuje do 7 prób
              na stronę.
            </small>
          </div>
        </div>
        <div className="two-cols">
          <section className="card section-card">
            <div className="section-head">
              <div>
                <h3>Raport indywidualny PDF</h3>
                <p>Jedna profesjonalna strona A4: 7 prób, diagramy i analiza</p>
              </div>
              <div className="report-icon">
                <Icon name="reports" />
              </div>
            </div>
            <div className="field">
              <label>Zawodnik</label>
              <select
                value={a?.id || ''}
                onChange={(e) => this.setState({ reportAthlete: e.target.value, reportSession: '' })}
              >
                <option value="">Wybierz zawodnika</option>
                {d.athletes.map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.name}
                  </option>
                ))}
              </select>
            </div>
            <div className="field">
              <label>Sesja testowa</label>
              <select value={sid} onChange={(e) => this.setState({ reportSession: e.target.value })}>
                <option value="">Wybierz sesję</option>
                {all.map(sessionOption)}
              </select>
            </div>
            <p className="muted small">
              Każde dziecko otrzymuje własną stronę A4: wyniki, średnią klasy, miniwykresy, progres i
              trzy wskazówki treningowe. W Safari wybierz Drukuj i zapisz jako PDF.
            </p>
            <Button disabled={!a || !sid} onClick={() => this.printReport(a.id, sid)}>
              Generuj raport PDF
            </Button>
          </section>
          <section className="card section-card">
            <div className="section-head">
              <div>
                <h3>Raport grupowy</h3>
                <p>Jedna strona A4 dla każdego dziecka</p>
              </div>
              <div className="report-icon">
                <Icon name="athletes" />
              </div>
            </div>
            <div className="field">
              <label>Zakres raportu grupowego</label>
              <select
                value={this.state.groupReport}
                onChange={(e) => this.setState({ groupReport: e.target.value })}
              >
                <option value="">Ostatnia sesja każdego zawodnika</option>
                {latestFirst(d.sessions).map(sessionOption)}
              </select>
            </div>
            <p>
              Raport trenerski obejmuje osobne karty dzieci i anonimowe wykresy porównujące z grupą.
              Zbiorczy dokument zawiera nazwiska wszystkich zawodników — nie wysyłaj go rodzicom.
            </p>
            <Button
              variant="secondary"
              disabled={!d.athletes.length}
              onClick={() => this.printGroupReport()}
            >
              Generuj raport zbiorczy
            </Button>
            <div className="divider" />
            <h4>Eksport wyników</h4>
            <div className="export-buttons">
              <Button variant="secondary" onClick={() => exportXLSX(d)}>
                ↓ Excel (XLSX)
              </Button>
              <Button variant="secondary" onClick={() => exportCSV(d)}>
                ↓ CSV
              </Button>
              <Button variant="secondary" onClick={() => this.backup()}>
                ↓ Kopia JSON
              </Button>
            </div>
          </section>
        </div>
        <div className="callout">
          <div className="callout-icon">
            <Icon name="reports" />
          </div>
          <div>
            <b>Raporty zawierają dane osobowe.</b>
            <p>
              Nie udostępniaj ich publicznie. Udostępniaj pliki wyłącznie uprawnionym rodzicom i
              trenerom.
            </p>
          </div>
        </div>
      </div>
    );
  }
  reportSection(aid, sid) {
    return reportSection(this.state.data, aid, sid, this.state.reportTest);
  }
  reportDocument(ids) {
    return reportDocument(this.state.data, ids, this.state.reportTest);
  }
  printReport(aid, sid) {
    if (!aid || !sid) return this.notify('Wybierz zawodnika i sesję.');
    showReport(this.reportDocument([[aid, sid]]));
  }
  printGroupReport() {
    const { data: d, groupReport } = this.state,
      s = d.sessions.find((v) => v.id === groupReport);
    const ids = s
      ? s.participants.map((id) => [id, s.id])
      : d.athletes.map((a) => [a.id, latestSession(d, a.id)?.id]).filter((pair) => pair[1]);
    if (!ids.length) return this.notify('Brak sesji z zawodnikami do wydruku.');
    showReport(this.reportDocument(ids));
  }
  dataPanel() {
    const { data: d, offlineState, online, lastBackup } = this.state;
    return (
      <>
        <section className="card section-card">
          <div className="section-head">
            <h3>Kopie zapasowe</h3>
            <Pill tone="blue">Na urządzeniu</Pill>
          </div>
          <p>
            Plik JSON zawiera profile, sesje, wyniki, korekty i ustawienia. Przechowuj go w chronionym
            miejscu poza telefonem.
          </p>
          <div className="action-row wrap">
            <Button onClick={() => this.backup()}>Pobierz kopię JSON</Button>
            {!this.previewReal && (
              <label className="file-button">
                Przywróć kopię
                <input
                  type="file"
                  accept=".json,application/json"
                  onChange={(e) => this.importFile(e, 'backup')}
                />
              </label>
            )}
          </div>
          <p className="small muted">
            {lastBackup
              ? 'Ostatnie rozpoczęcie eksportu — ' + new Date(lastBackup).toLocaleString('pl-PL')
              : 'Brak informacji o ostatnim eksporcie.'}{' '}
            Sprawdź plik po pobraniu.
          </p>
          {!!this.state.copies.length && (
            <details>
              <summary>Kopie odzyskiwania</summary>
              <p>
                Tu znajdziesz poprzedni stan po ostatniej migracji lub zastąpieniu. Pobierz wybraną kopię
                i sprawdź ją przed przywróceniem.
              </p>
              <div className="action-row wrap">{this.copyLinks()}</div>
            </details>
          )}
          <div className="divider" />
          <h4>Lista zawodników</h4>
          <label className="file-button">
            <Icon name="upload" size={18} />
            Wczytaj listę zawodników (.json / .csv)
            <input
              type="file"
              accept=".json,.csv,application/json,text/csv"
              onChange={(e) => this.importRoster(e)}
            />
          </label>
        </section>
        <section className="card section-card">
          <div className="section-head">
            <h3>Athlete Progress 1.1.0</h3>
            <Pill tone={online ? 'green' : 'amber'}>{online ? 'Online' : 'Offline'}</Pill>
          </div>
          <p>{offlineState}</p>
          <div className="action-row wrap">
            <Button variant="secondary" onClick={() => this.checkUpdate()}>
              Sprawdź aktualizacje
            </Button>
          </div>
          <details>
            <summary>Instalacja na iPhonie</summary>
            <p>
              W Safari wybierz Udostępnij → Dodaj do ekranu początkowego i włącz otwieranie jako
              aplikację www. Uruchom z ikony online, sprawdź status offline i otwórz ponownie w trybie
              samolotowym.
            </p>
            <p>
              Jeśli masz już aplikację, zachowaj ikonę i domenę. Przed aktualizacją pobierz JSON. Safari
              i aplikacja z ikony mogą mieć osobne dane.
            </p>
          </details>
        </section>
        <section className="card section-card">
          <h3>Baza danych</h3>
          <p>Podgląd demonstracyjny działa w pamięci. Zmiany w podglądzie znikają po wyjściu.</p>
          <div className="action-row wrap">
            {(d.mode === 'real' || this.previewReal) && (
              <Button variant="secondary" onClick={() => this.previewDemo()}>
                {this.previewReal ? 'Wróć do mojej bazy' : 'Otwórz demo'}
              </Button>
            )}
            {!this.previewReal && (
              <Button
                variant="danger"
                onClick={() =>
                  this.restore(makeEmpty(), 'Nowa pusta baza').catch((e) => this.notify(e.message))
                }
              >
                Utwórz pustą bazę
              </Button>
            )}
          </div>
        </section>
      </>
    );
  }
  async cloudUpload() {
    const c = this.state.cloud;
    if (this.state.data.mode === 'demo') return this.notify('Nie można przesłać demonstracji.');
    this.setState({ cloudBusy: true });
    try {
      const { url, key } = cloudConfig(c);
      const endpoint = url + '/rest/v1/athlete_progress_backups';
      const headers = {
        apikey: key,
        Authorization: 'Bearer ' + c.accessToken,
        'Content-Type': 'application/json',
        Prefer: 'return=representation',
      };
      const query = '?user_id=eq.' + encodeURIComponent(c.userId);
      const check = await fetch(endpoint + query + '&select=updated_at', { headers, cache: 'no-store' });
      if (!check.ok) throw Error('Nie można sprawdzić stanu kopii.');
      const previous = (await check.json())[0]?.updated_at;
      if (
        !window.confirm(
          previous
            ? 'Zastąpić kopię na serwerze z ' +
                new Date(previous).toLocaleString('pl-PL') +
                '? Sprawdź, czy nie zawiera nowszych wyników.'
            : 'Utworzyć kopię danych na Twoim serwerze Supabase?',
        )
      )
        return;
      const response = await fetch(
        endpoint + (previous ? query + '&updated_at=eq.' + encodeURIComponent(previous) : ''),
        {
          method: previous ? 'PATCH' : 'POST',
          headers,
          body: JSON.stringify({
            user_id: c.userId,
            payload: this.latest,
            updated_at: new Date().toISOString(),
          }),
        },
      );
      if (!response.ok || (await response.json()).length !== 1)
        throw Error('Stan na serwerze mógł się zmienić. Sprawdź kopię i uprawnienia.');
      this.notify('Przesłano kopię na serwer.');
    } catch (err) {
      this.notify('Błąd wysyłania. ' + err.message);
    } finally {
      this.setState({ cloudBusy: false });
    }
  }
  async cloudDownload() {
    const c = this.state.cloud;
    this.setState({ cloudBusy: true });
    try {
      const { url, key } = cloudConfig(c);
      const res = await fetch(
        url +
          '/rest/v1/athlete_progress_backups?select=payload,updated_at&user_id=eq.' +
          encodeURIComponent(c.userId),
        { headers: { apikey: key, Authorization: 'Bearer ' + c.accessToken }, cache: 'no-store' },
      );
      if (!res.ok) throw Error('Nie można pobrać kopii.');
      const row = (await res.json())[0];
      if (!row) throw Error('Brak kopii na serwerze.');
      await this.restore(
        row.payload,
        'Kopia z serwera z ' + new Date(row.updated_at).toLocaleString('pl-PL'),
      );
    } catch (err) {
      this.notify('Błąd pobierania. ' + err.message);
    } finally {
      this.setState({ cloudBusy: false });
    }
  }

  renderSettings() {
    const d = this.state.data;
    const cloud = this.state.cloud;
    return (
      <div className="page-content">
        <div className="page-actions">
          <div>
            <h2>Ustawienia</h2>
          </div>
        </div>
        {this.dataPanel()}
        <section className="card section-card">
          <div className="section-head">
            <div>
              <h3>Normy punktowe</h3>
              <p>Oceny 0–100 pojawiają się wyłącznie tam, gdzie wprowadzone zostały normy</p>
            </div>
            <Button onClick={() => this.setState({ modal: { type: 'norm' } })}>＋ Dodaj normę</Button>
          </div>
          <div className="inline-forms">
            <label className="file-button">
              ↑ Import norm CSV
              <input type="file" accept=".csv,text/csv" onChange={(e) => this.importFile(e, 'norms')} />
            </label>
            <button
              className="text-button"
              onClick={() => {
                const v = 'testId;ageMin;ageMax;sex;value;points;source';
                downloadBlob(
                  new Blob(['\ufeff' + v], { type: 'text/csv;charset=utf-8' }),
                  'szablon-norm.csv',
                );
              }}
            >
              ↓ Pobierz szablon CSV
            </button>
          </div>
          <div className="table-scroll">
            <table className="data-table">
              <thead>
                <tr>
                  <th>TEST</th>
                  <th>WIEK</th>
                  <th>PŁEĆ</th>
                  <th>ŹRÓDŁO</th>
                  <th>PROGI</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {d.norms.map((n) => (
                  <tr key={n.id}>
                    <td>{d.tests.find((t) => t.id === n.tid)?.name || n.tid}</td>
                    <td>
                      {n.minAge}–{n.maxAge}
                    </td>
                    <td>{n.sex === 'all' ? 'Wszyscy' : n.sex}</td>
                    <td>{n.source}</td>
                    <td>{n.points.length}</td>
                    <td>
                      <button
                        className="text-button danger-text"
                        onClick={() => {
                          if (window.confirm('Usunąć normę?'))
                            this.commit((d) => (d.norms = d.norms.filter((x) => x.id !== n.id)));
                        }}
                      >
                        Usuń
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {!d.norms.length && (
            <Empty
              title="Brak norm"
              subtitle="Bez norm aplikacja pokazuje wyniki i progres, ale nie przyznaje punktów."
            />
          )}
          {d.mode === 'demo' && (
            <p className="demo-warning">⚠ W demonstracji używaj tylko danych testowych.</p>
          )}
        </section>
        <section className="card section-card">
          <div className="section-head">
            <div>
              <h3>Wagi kategorii</h3>
              <p>Wpływ obszaru sprawności na ocenę ogólną</p>
            </div>
          </div>
          <div className="weights-grid">
            {CATS.slice(0, 5).map(([key, label]) => (
              <label key={key} className="weight-row">
                <span>{label}</span>
                <input
                  type="number"
                  min="0"
                  step="0.25"
                  max="10"
                  value={d.settings.weights?.[key] ?? 1}
                  onChange={(e) => {
                    const value = e.target.value;
                    this.commit((d) => (d.settings.weights[key] = Math.max(0, Number(value) || 0)));
                  }}
                />
              </label>
            ))}
          </div>
          <div className="field short">
            <label>Przypomnienie o ponownych testach (tygodnie)</label>
            <input
              type="number"
              min="1"
              max="52"
              value={d.settings.remindWeeks}
              onChange={(e) =>
                this.commit(
                  (d) =>
                    (d.settings.remindWeeks = Math.min(52, Math.max(1, Number(e.target.value) || 8))),
                )
              }
            />
          </div>
        </section>
        <section className="card section-card">
          <div className="section-head">
            <div>
              <h3>Opcjonalna synchronizacja z Supabase</h3>
              <p>Logowanie i ręczne kopiowanie zaszyfrowanym połączeniem HTTPS do własnej bazy z RLS</p>
            </div>
            <Pill tone="gray">OPCJONALNE</Pill>
          </div>
          <p className="small muted">
            Aplikacja działa bez serwera. Aby synchronizować własne dane między urządzeniami, skonfiguruj
            projekt Supabase zgodnie z plikiem <code>backend/supabase.sql</code>. Dane nie są
            automatycznie wysyłane w chmurę.
          </p>
          <div className="cloud-grid">
            <div className="field">
              <label>Supabase URL (https://…)</label>
              <input
                disabled={this.state.cloudBusy || !!cloud.accessToken}
                placeholder="https://projekt.supabase.co"
                value={cloud.url}
                onChange={(e) => this.setState({ cloud: { ...cloud, url: e.target.value } })}
              />
            </div>
            <div className="field">
              <label>Anon/publishable key (publiczny)</label>
              <input
                disabled={this.state.cloudBusy || !!cloud.accessToken}
                placeholder="Klucz publiczny"
                value={cloud.key}
                onChange={(e) => this.setState({ cloud: { ...cloud, key: e.target.value } })}
              />
            </div>
            <div className="field">
              <label>E-mail trenera</label>
              <input
                type="email"
                placeholder="trener@example.com"
                value={cloud.email}
                onChange={(e) => this.setState({ cloud: { ...cloud, email: e.target.value } })}
              />
            </div>
            <div className="field">
              <label>Hasło</label>
              <input
                type="password"
                autoComplete="off"
                value={cloud.password}
                onChange={(e) => this.setState({ cloud: { ...cloud, password: e.target.value } })}
              />
            </div>
          </div>
          <div className="action-row wrap">
            <Button
              variant="secondary"
              onClick={() => {
                try {
                  localStorage.setItem('athlete-cloud-config', JSON.stringify(cloudConfig(cloud)));
                  this.notify('Zapisano konfigurację.');
                } catch (err) {
                  this.notify(err.message);
                }
              }}
            >
              Zapisz konfigurację
            </Button>
            <Button onClick={() => this.cloudLogin()} disabled={this.state.cloudBusy}>
              {this.state.cloudBusy
                ? 'Łączenie…'
                : cloud.accessToken
                  ? '✓ Zalogowano'
                  : 'Zaloguj do Supabase'}
            </Button>
            {cloud.accessToken && (
              <>
                <Button
                  variant="secondary"
                  onClick={() => this.cloudUpload()}
                  disabled={this.state.cloudBusy}
                >
                  ↑ Wyślij kopię na serwer
                </Button>
                <Button
                  variant="secondary"
                  onClick={() => this.cloudDownload()}
                  disabled={this.state.cloudBusy}
                >
                  ↓ Pobierz kopię z serwera
                </Button>
                <button
                  className="text-button"
                  onClick={() =>
                    this.setState((s) => ({
                      cloud: { ...s.cloud, accessToken: '', userId: '', password: '' },
                    }))
                  }
                >
                  Wyloguj
                </button>
              </>
            )}
          </div>
          <p className="small muted">
            Synchronizacja wymaga połączenia z internetem. Przywrócenie kopii z serwera zastępuje lokalną
            bazę po potwierdzeniu. Sesja logowania nie jest trwale zapisywana.
          </p>
        </section>
      </div>
    );
  }
  async cloudLogin() {
    const c = this.state.cloud,
      url = c.url.replace(/\/$/, '');
    if (!/^https:\/\//.test(url) || !c.key || !c.email || !c.password) {
      this.notify('Wpisz prawidłowy adres HTTPS, publiczny klucz, e-mail i hasło.');
      return;
    }
    this.setState({ cloudBusy: true });
    try {
      cloudConfig(c);
      const res = await fetch(url + '/auth/v1/token?grant_type=password', {
        method: 'POST',
        headers: { apikey: c.key, 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: c.email, password: c.password }),
      });
      const json = await res.json();
      if (!res.ok) throw Error(json.error_description || json.msg || json.error || 'Błąd logowania');
      const user = await fetch(url + '/auth/v1/user', {
        headers: { apikey: c.key, Authorization: 'Bearer ' + json.access_token },
      });
      if (!user.ok) throw Error('Nie udało się potwierdzić użytkownika');
      const uj = await user.json();
      this.setState((s) => ({
        cloud: { ...s.cloud, accessToken: json.access_token, userId: uj.id, password: '' },
      }));
      this.notify('Połączono z kontem trenera.');
    } catch (err) {
      this.notify('Błąd chmury: ' + err.message);
    } finally {
      this.setState({ cloudBusy: false });
    }
  }
  renderModal() {
    const m = this.state.modal;
    if (!m) return null;
    const d = this.state.data;
    const existing =
      m.id &&
      (m.type === 'athlete'
        ? d.athletes.find((x) => x.id === m.id)
        : d.tests.find((x) => x.id === m.id));
    const groups = [...new Set(d.athletes.map((a) => a.group))].filter(Boolean);
    const close = () => this.setState({ modal: null });
    return (
      <div
        className="modal-backdrop"
        onMouseDown={(e) => {
          if (e.target === e.currentTarget) close();
        }}
      >
        <div
          className="modal-card"
          role="dialog"
          aria-modal="true"
          aria-label="Formularz"
          onKeyDown={(e) => {
            if (e.key === 'Escape') close();
          }}
        >
          <div className="modal-head">
            <div>
              <div className="eyebrow">ATHLETE PROGRESS</div>
              <h2>
                {m.type === 'athlete'
                  ? existing
                    ? 'Edytuj zawodnika'
                    : m.start
                      ? 'Dodaj zawodnika do sesji'
                      : 'Nowy zawodnik'
                  : m.type === 'test'
                    ? existing
                      ? 'Edytuj test'
                      : 'Nowy test sprawnościowy'
                    : m.type === 'newSession'
                      ? 'Nowa sesja testowa'
                      : m.type === 'norm'
                        ? 'Dodaj normę punktową'
                        : 'Informacje o sesji'}
              </h2>
            </div>
            <button className="close-button" aria-label="Zamknij" onClick={close}>
              ×
            </button>
          </div>
          {m.type === 'athlete' && (
            <form onSubmit={(e) => this.saveAthlete(e)} className="modal-form">
              {d.mode === 'demo' && (
                <p className="demo-warning">
                  Uwaga: pracujesz w bazie demonstracyjnej. Aby wprowadzać rzeczywiste dane, utwórz pustą
                  bazę w Ustawieniach.
                </p>
              )}
              <div className="field">
                <label>Imię i nazwisko *</label>
                <input
                  required
                  autoFocus
                  name="name"
                  defaultValue={existing?.name || ''}
                  placeholder="Imię i nazwisko"
                />
              </div>
              <div className="field-grid">
                <div className="field">
                  <label>Data urodzenia</label>
                  <input name="birth" type="date" defaultValue={existing?.birth || ''} />
                </div>
                <div className="field">
                  <label>Płeć dla norm</label>
                  <select name="sex" defaultValue={existing?.sex || 'all'}>
                    <option value="all">Nie podano</option>
                    <option value="K">Kobieta</option>
                    <option value="M">Mężczyzna</option>
                  </select>
                </div>
                <div className="field">
                  <label>Grupa / klasa</label>
                  <input name="group" list="group-hints" defaultValue={existing?.group || 'Klasa 5'} />
                  <datalist id="group-hints">
                    {groups.map((g) => (
                      <option key={g} value={g} />
                    ))}
                  </datalist>
                </div>
                <div className="field">
                  <label>Dyscyplina</label>
                  <input name="sport" defaultValue={existing?.sport || ''} />
                </div>
                <div className="field">
                  <label>Wzrost (cm)</label>
                  <input
                    name="height"
                    type="number"
                    step="0.1"
                    min="0"
                    defaultValue={existing?.height || ''}
                  />
                </div>
                <div className="field">
                  <label>Masa ciała (kg)</label>
                  <input
                    name="weight"
                    type="number"
                    step="0.1"
                    min="0"
                    defaultValue={existing?.weight || ''}
                  />
                </div>
                <div className="field">
                  <label>Data pomiaru ciała</label>
                  <input name="measured" type="date" defaultValue={existing?.measured || TODAY()} />
                </div>
                <div className="field">
                  <label>Początek treningów</label>
                  <input name="started" type="date" defaultValue={existing?.started || ''} />
                </div>
              </div>
              <div className="field">
                <label>Uwagi trenera</label>
                <textarea name="notes" rows={3} defaultValue={existing?.notes || ''} />
              </div>
              <div className="modal-footer">
                <Button variant="secondary" onClick={close}>
                  Anuluj
                </Button>
                <Button type="submit">Zapisz zawodnika</Button>
              </div>
            </form>
          )}
          {m.type === 'test' && (
            <form className="modal-form" onSubmit={(e) => this.saveTest(e)}>
              <div className="field">
                <label>Nazwa testu *</label>
                <input required name="name" defaultValue={existing?.name || ''} />
              </div>
              <div className="field-grid">
                <div className="field">
                  <label>Kategoria</label>
                  <select name="cat" defaultValue={existing?.cat || 'power'}>
                    {CATS.map(([id, label]) => (
                      <option key={id} value={id}>
                        {label}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="field">
                  <label>Jednostka</label>
                  <select name="unit" defaultValue={existing?.unit || 's'}>
                    {['s', 'cm', 'm', 'kg', 'powt.', 'poziom', 'pkt'].map((u) => (
                      <option key={u}>{u}</option>
                    ))}
                  </select>
                </div>
                <div className="field">
                  <label>Lepszy wynik to</label>
                  <select name="lower" defaultValue={String(existing?.lower ?? true)}>
                    <option value="true">Niższa wartość</option>
                    <option value="false">Wyższa wartość</option>
                  </select>
                </div>
                <div className="field">
                  <label>Liczba prób</label>
                  <input
                    name="trials"
                    type="number"
                    min="1"
                    max="5"
                    defaultValue={existing?.trials || 2}
                  />
                </div>
              </div>
              <div className="field">
                <label>Procedura wykonania</label>
                <textarea name="desc" rows={4} defaultValue={existing?.desc || ''} />
              </div>
              <div className="modal-footer">
                <Button variant="secondary" onClick={close}>
                  Anuluj
                </Button>
                <Button type="submit">Zapisz test</Button>
              </div>
            </form>
          )}
          {m.type === 'newSession' && (
            <div className="modal-form">
              <div className="field-grid">
                <div className="field">
                  <label>Data pomiaru</label>
                  <input
                    type="date"
                    value={this.state.sessionDate}
                    onChange={(e) => this.setState({ sessionDate: e.target.value })}
                  />
                </div>
                <div className="field">
                  <label>Grupa</label>
                  <select
                    value={this.state.sessionGroup}
                    onChange={(e) => this.setState({ sessionGroup: e.target.value })}
                  >
                    <option>Wszystkie</option>
                    {groups.map((g) => (
                      <option key={g}>{g}</option>
                    ))}
                  </select>
                </div>
              </div>
              <div className="field">
                <label>Gotowy zestaw testów</label>
                <select
                  value={this.state.sessionTemplate}
                  onChange={(e) => {
                    const tmp = d.templates.find((t) => t.name === e.target.value);
                    this.setState({
                      sessionTemplate: e.target.value,
                      sessionTestIds: [...(tmp?.ids || [])],
                    });
                  }}
                >
                  {d.templates.map((t) => (
                    <option key={t.name}>{t.name}</option>
                  ))}
                </select>
              </div>
              <button
                className="text-button"
                onClick={() => {
                  if (!this.state.sessionTestIds.length)
                    return this.notify('Wybierz przynajmniej jedną próbę.');
                  const name = window.prompt('Nazwa nowego zestawu testów:');
                  if (!name?.trim()) return;
                  if (d.templates.some((t) => t.name.toLowerCase() === name.trim().toLowerCase())) {
                    this.notify('Taki zestaw już istnieje.');
                    return;
                  }
                  this.commit((dd) =>
                    dd.templates.push({ name: name.trim(), ids: [...this.state.sessionTestIds] }),
                  );
                  this.setState({ sessionTemplate: name.trim() });
                  this.notify('Zapisano nowy zestaw testów.');
                }}
              >
                ＋ Zapisz bieżący wybór jako własny zestaw
              </button>
              <div
                className="field"
                style={{ display: this.state.sessionTestIds.includes('situpsTimed') ? 'block' : 'none' }}
              >
                <label>Czas próby brzuszków (sekundy) *</label>
                <input
                  type="number"
                  min="1"
                  max="3600"
                  step="1"
                  inputMode="numeric"
                  placeholder="np. 30 lub 60"
                  value={this.state.situpsDurationSec}
                  onChange={(e) => this.setState({ situpsDurationSec: e.target.value })}
                />
                <small>Porównujemy tylko próby z takim samym limitem.</small>
              </div>
              <div className="field">
                <label>Wybrane testy ({this.state.sessionTestIds.length})</label>
                <div className="modal-test-list">
                  {d.tests.map((t) => (
                    <label className="check-row" key={t.id}>
                      <input
                        type="checkbox"
                        checked={this.state.sessionTestIds.includes(t.id)}
                        onChange={(e) =>
                          this.setState({
                            sessionTestIds: e.target.checked
                              ? [...this.state.sessionTestIds, t.id]
                              : this.state.sessionTestIds.filter((x) => x !== t.id),
                          })
                        }
                      />
                      <span>{t.name}</span>
                      <small>{t.unit}</small>
                    </label>
                  ))}
                </div>
              </div>
              <div className="modal-footer">
                <Button variant="secondary" onClick={close}>
                  Anuluj
                </Button>
                <Button onClick={() => this.newSession()}>Utwórz sesję →</Button>
              </div>
            </div>
          )}
          {m.type === 'norm' && (
            <form className="modal-form" onSubmit={(e) => this.saveNorm(e)}>
              <p className="warning-text">
                Wpisuj tylko własne, zweryfikowane normy wraz z ich źródłem. Nie wpływają na porównanie
                ze średnią klasy.
              </p>
              <div className="field">
                <label>Test</label>
                <select name="tid" defaultValue="s30">
                  {d.tests.map((t) => (
                    <option value={t.id} key={t.id}>
                      {t.name} ({t.id})
                    </option>
                  ))}
                </select>
              </div>
              <div className="field-grid">
                <div className="field">
                  <label>Wiek od</label>
                  <input type="number" min="1" max="100" name="minAge" defaultValue="10" />
                </div>
                <div className="field">
                  <label>Wiek do</label>
                  <input type="number" min="1" max="100" name="maxAge" defaultValue="18" />
                </div>
                <div className="field">
                  <label>Płeć</label>
                  <select name="sex">
                    <option value="all">Wszyscy</option>
                    <option value="K">Kobieta</option>
                    <option value="M">Mężczyzna</option>
                  </select>
                </div>
                <div className="field">
                  <label>Źródło norm</label>
                  <input name="source" required placeholder="Źródło skali" />
                </div>
              </div>
              <div className="field">
                <label>Progi: wynik:punkty (każdy w nowym wierszu)</label>
                <textarea
                  name="thresholds"
                  rows={6}
                  placeholder={'Wpisz własne progi, np.\nwartość:punkty\nwartość:punkty'}
                  required
                />
                <small>Wpisz co najmniej dwa progi. Punkty 0–100.</small>
              </div>
              <div className="modal-footer">
                <Button variant="secondary" onClick={close}>
                  Anuluj
                </Button>
                <Button type="submit">Dodaj normy</Button>
              </div>
            </form>
          )}
          {m.type === 'sessionInfo' && (
            <form
              className="modal-form"
              onSubmit={(e) => {
                e.preventDefault();
                const f = new FormData(e.currentTarget);
                this.commit((d) => {
                  const s = d.sessions.find((x) => x.id === this.state.sessionId);
                  s.name = String(f.get('name') || '');
                  s.notes = String(f.get('notes') || '');
                });
                close();
              }}
            >
              <div className="field">
                <label>Nazwa sesji</label>
                <input
                  name="name"
                  defaultValue={d.sessions.find((s) => s.id === this.state.sessionId)?.name || ''}
                />
              </div>
              <div className="field">
                <label>Uwagi / warunki pomiaru</label>
                <textarea
                  name="notes"
                  rows={4}
                  defaultValue={d.sessions.find((s) => s.id === this.state.sessionId)?.notes || ''}
                />
              </div>
              <div className="modal-footer">
                <Button variant="secondary" onClick={close}>
                  Anuluj
                </Button>
                <Button type="submit">Zapisz</Button>
              </div>
            </form>
          )}
        </div>
      </div>
    );
  }
  render() {
    if (this.state.loadError) return this.renderRecovery();
    if (this.state.loading || !this.state.data)
      return (
        <div className="loading-screen">
          <div className="loading-logo">AP↗</div>
          <p>Ładowanie Athlete Progress…</p>
        </div>
      );
    let content;
    switch (this.state.page) {
      case 'athletes':
        content = this.renderAthletes();
        break;
      case 'profile':
        content = this.renderProfile();
        break;
      case 'tests':
        content = this.renderTests();
        break;
      case 'session':
        content = this.renderSession();
        break;
      case 'analysis':
        content = this.renderAnalysis();
        break;
      case 'reports':
        content = this.renderReports();
        break;
      case 'settings':
        content = this.renderSettings();
        break;
      default:
        content = this.renderDashboard();
    }
    return (
      <FormLabels>
        <div className="app-layout">
          <aside inert={this.state.modal ? '' : undefined} className="sidebar">
            {this.renderNav()}
          </aside>
          <main inert={this.state.modal ? '' : undefined} className="main-shell">
            {this.renderHeader()}
            {this.state.data.mode === 'demo' && (
              <div className="demo-strip">
                <span>Demonstracja · dane przykładowe</span>
                <button
                  onClick={() => (this.previewReal ? this.previewDemo() : this.changePage('settings'))}
                >
                  {this.previewReal ? 'Wróć do mojej bazy' : 'Ustawienia'}
                </button>
              </div>
            )}
            {this.state.hasUpdate && (
              <div className="backup-line">
                <span>Dostępna aktualizacja</span>
                <button className="text-button" onClick={() => this.activateUpdate()}>
                  Aktualizuj aplikację
                </button>
              </div>
            )}
            {this.state.saveError && (
              <section role="alert" className="save-error">
                {this.state.saveError}
                <div className="action-row wrap">
                  <Button variant="secondary" onClick={() => this.backup()}>
                    Pobierz kopię wpisów
                  </Button>
                  {this.state.conflict ? (
                    <Button
                      onClick={() => {
                        if (window.confirm('Odrzucić niezapisane wpisy i wczytać stan z bazy?')) {
                          this.failed = false;
                          location.reload();
                        }
                      }}
                    >
                      Wczytaj bazę
                    </Button>
                  ) : (
                    <Button onClick={() => this.enqueueSave(this.latest)}>Ponów zapis</Button>
                  )}
                </div>
              </section>
            )}
            {content}
            <footer className="app-footer">
              Athlete Progress · 1.1.0<span>{this.state.offlineState}</span>
            </footer>
          </main>
          <nav
            inert={this.state.modal ? '' : undefined}
            className="phone-nav"
            aria-label="Nawigacja mobilna"
          >
            {pages.slice(0, 5).map((p) => this.navItem(p))}
          </nav>
          {this.renderModal()}
          {this.state.notice && (
            <div className="toast" role="status">
              {this.state.notice}
            </div>
          )}
          {this.state.busy && (
            <div className="modal-backdrop" role="status">
              <Pill>Trwa aktualizacja…</Pill>
            </div>
          )}
        </div>
      </FormLabels>
    );
  }
}
class AppBoundary extends React.Component {
  state = { error: false };
  static getDerivedStateFromError() {
    return { error: true };
  }
  render() {
    if (!this.state.error) return this.props.children;
    return (
      <main className="recovery card">
        <h1>Nie można wyświetlić widoku</h1>
        <p>Wróć do pulpitu, aby otworzyć zapisane dane. Nie usuwaj aplikacji.</p>
        <Button onClick={() => location.reload()}>Otwórz ponownie</Button>
        <Button
          variant="secondary"
          onClick={async () => {
            try {
              const d = await readRecovery('data');
              if (d) exportJSON(d);
              else alert('Brak dostępnej kopii.');
            } catch {
              alert('Nie udało się odczytać danych.');
            }
          }}
        >
          Pobierz zapisany stan
        </Button>
      </main>
    );
  }
}
const rootNode = document.getElementById('root');
const tree = (
  <AppBoundary>
    <App />
  </AppBoundary>
);
if (ReactDOM.createRoot) ReactDOM.createRoot(rootNode).render(tree);
else ReactDOM.render(tree, rootNode);
