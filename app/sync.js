// Agregado local: envía cada examen guardado a la Mac. Reenvía al cargar por si algo no llegó.
var L = function (es, en) { return window.VF_LANG === 'en' ? en : es; };
function syncResults() {
  var el = document.getElementById('syncState'), h = loadHist();
  if (!h.length) { el.textContent = L('Conectado a la Mac. Sin exámenes todavía.', 'Connected to the Mac. No tests yet.'); return; }
  fetch('results', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(h) })
    .then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
    .then(function (r) { el.textContent = L('Guardado en la Mac: ' + r.total + ' examen(es).', 'Saved to the Mac: ' + r.total + ' test(s).'); })
    .catch(function (e) { el.textContent = L('No se pudo enviar a la Mac: ' + e.message + '. Quedó guardado en el visor.', 'Could not send to the Mac: ' + e.message + '. It is stored in the headset.'); });
}

// En vivo: manda a la Mac lo que se está mostrando y cada respuesta, y recibe órdenes del operador
// (anular un estímulo, pausar). Corre desde el bucle de cuadros de VR, porque los temporizadores normales
// pueden frenarse dentro del visor. Un fallo de red no afecta al examen.
VF.Session = class extends VF.Session {
  constructor(settings) {
    super(Object.assign({ lang: window.VF_LANG || 'en' }, settings));
    this._sent = []; this._busy = false; this._want = false; this._at = 0; this._sig = ''; this._out = {}; this._now = 0;
    this._cmds = new Set(); this._acks = []; this._ended = false;
  }
  frame(t) {
    const out = super.frame(t);
    this._out = out; this._now = t;
    const st = this.stage, n = st && st.type === 'test' ? st.test.log.length : 0;
    const sig = [this.i, n, out.trialId, !!out.stim, this.userPaused, this.hidden, this.done].join();
    if (sig !== this._sig || t - this._at >= 300) { this._sig = sig; this._at = t; this._live(); }
    return out;
  }
  results() { this._ended = true; this._live(); return super.results(); }
  _snap() {
    const st = this.stage, o = this._out;
    // en los carteles se muestra el mapa del último ojo medido
    let k = Math.min(this.i, this.stages.length - 1); while (k > 0 && this.stages[k].type !== 'test') k--;
    const T = this.stages[k].type === 'test' ? this.stages[k].test : null, tr = T && st && st.type === 'test' ? T.trial : null;
    return {
      ended: this._ended, message: o.message || null, paused: this.userPaused || this.hidden,
      inTest: !!(st && st.type === 'test'), fixation: !!o.fixation, eye: T ? T.o.eye : null, practice: T ? T.practice : false,
      trial: tr ? { stage: k, id: tr.id, type: tr.type, x: tr.x, y: tr.y, db: tr.db, size: T.sizeDeg, on: !!o.stim, off: !!tr.void } : null,
      points: T ? T.points.map(p => [p.x, p.y, p.done ? 1 : p.n ? 2 : 0, p.cat || null, p.est === null ? null : Math.round(p.est), p.flag, p.nearBlindSpot ? 1 : 0]) : [],
      floorDb: T ? T.lo : null, c: T ? T.c : null, bs: T ? { state: T.bs.state, x: T.bs.x, y: T.bs.y } : null
    };
  }
  _live() {
    if (this._busy) { this._want = true; return; }
    const all = [], rows = [], state = e => (e.void ? 'v' : '') + (e.moved ? 'm' : '') + 'x';
    this.stages.forEach((s, k) => { if (s.type === 'test') s.test.log.forEach(e => all.push(Object.assign({ i: all.length, stage: k, eye: s.test.o.eye, practice: s.test.practice }, e))); });
    all.forEach(e => { if (this._sent[e.i] !== state(e)) rows.push(e); });   // filas nuevas o que cambiaron por una anulación
    const acks = this._acks.slice();
    this._busy = true; this._want = false;
    fetch('live', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ session: this.id, person: this.s.person || null, pattern: this.s.pattern, strategy: this.s.screen ? 'screen' : this.s.fast ? 'fast' : 'standard', rows, acks, snap: this._snap() }) })
      .then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
      .then(r => {
        rows.forEach(e => { this._sent[e.i] = state(e); });
        this._acks = this._acks.filter(a => !acks.includes(a));
        (r.commands || []).forEach(c => this._command(c));
        return true;
      }, () => false)
      .then(ok => {
        this._busy = false;
        if (ok && (this._want || this._acks.length)) this._live();
        else if (!ok && this._ended) setTimeout(() => this._live(), 2000);
      });
  }
  _command(c) {
    if (this._cmds.has(c.id)) return;   // el servidor repite la orden hasta recibir la confirmación
    this._cmds.add(c.id);
    let result = 'tarde: el examen terminó';
    if (!this._ended && !this.done) {
      if (c.kind === 'annul') result = this.annul(c.stage, c.trial, this._now);
      else if (this.stage.type !== 'test') result = 'no hay un examen en curso';
      else if (this.hidden) result = 'el visor no está puesto';
      else { if (this.userPaused !== (c.kind === 'pause')) this.squeeze(this._now); result = this.userPaused ? 'en pausa' : 'sigue'; }
    }
    this._acks.push({ id: c.id, result });
  }
};
