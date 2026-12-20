// The mutating reservoir: an echo state network character model, after prototypes/reservoir-speaking.
// Two things differ from the prototype:
//   * mutate() is led by a transcript and lets the reservoir take over some of its words;
//   * learn() adds one phrase to running ridge-regression sums and re-solves the readout (~0.1 s),
//     so it learns as people speak instead of retraining from scratch.
'use strict';

const ALPHABET = " abcdefghijklmnopqrstuvwxyz'.,?!-";   // fixed, so new phrases never change the model's shape
const V = ALPHABET.length, SPACE = 0;
const INDEX = new Map([...ALPHABET].map((c, i) => [c, i]));
const isStop = c => c >= ALPHABET.indexOf('.') && c <= ALPHABET.indexOf('!');

const K = 10;                  // incoming connections per neuron
const RIDGE = 1e-4;
const SEED_CHARS = 4000;       // the source text is repeated to at least this length
const MAX_SEED = 12000;
const MAX_WORD = 14;           // longest word the reservoir may invent
const MAX_HISTORY = 150;       // phrases kept for relearn() and recall()
const MAX_PHRASE = 16;         // words in one recalled phrase

const clamp = (v, a, b) => Math.min(b, Math.max(a, v));

function clean(text) {
  return String(text).toLowerCase()
    .replace(/[‘’]/g, "'").replace(/[–—]/g, '-')
    .normalize('NFD').replace(/[\u0300-\u036f]/g, '')
    .replace(/[^a-z'.,?!\- ]+/g, ' ').replace(/\s+/g, ' ')
    .replace(/ ([.,?!])/g, '$1').trim();
}
const chunks = text => (text.match(new RegExp(`(?:\\S+\\s*){1,${MAX_PHRASE}}`, 'g')) || []).map(s => s.trim());     // long text in speakable pieces
const encode = text => Array.from(text, c => INDEX.get(c));

function makeRng(seed) {
  let s = seed >>> 0 || 1;
  return () => { s ^= s << 13; s >>>= 0; s ^= s >> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; };
}
function gauss(r) { let u = 0; while (!u) u = r(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * r()); }

class Reservoir {
  constructor({ n = 800, seed = 7, random = Math.random } = {}) {
    this.n = n; this.F = n + V + 1; this.random = random;
    const r = makeRng(seed);
    this.Wj = new Int32Array(n * K); this.Ww = new Float32Array(n * K);
    for (let i = 0; i < n * K; i++) { this.Wj[i] = Math.floor(r() * n); this.Ww[i] = gauss(r); }
    this._normalise(r);
    this.Win = new Float32Array(V * n).map(() => (r() < .5 ? -1 : 1) * (.3 + .7 * r()));
    this.Wa = new Float32Array(3 * n).map(() => gauss(r));
    this.b = new Float32Array(n).map(() => gauss(r) * .2);
    this.x = new Float32Array(n);           // the speaking state; its echo carries over between phrases
    this.y = new Float64Array(V);
    this.trained = { feedback: .95, leak: .6 };
    this.history = [];
    this.setSource('');
  }

  _normalise(r) {                           // spectral radius 1, by power iteration
    const { n, Ww, Wj } = this;
    let v = new Float32Array(n).map(() => r() - .5), acc = 0;
    for (let it = 0; it < 100; it++) {
      const w = new Float32Array(n); let m = 0;
      for (let i = 0; i < n; i++) { let s = 0; for (let k = 0; k < K; k++) s += Ww[i * K + k] * v[Wj[i * K + k]]; w[i] = s; m += s * s; }
      m = Math.sqrt(m) || 1; if (it >= 80) acc += m;
      for (let i = 0; i < n; i++) v[i] = w[i] / m;
    }
    for (let i = 0; i < n * K; i++) Ww[i] /= acc / 20;
  }

  // p = {feedback, leak, gain, noise}; a = [level, brightness, onset]. Silence must inject exactly zero.
  _step(x, c, p, a) {
    const { n, Wj, Ww, Win, Wa, b } = this, nx = new Float32Array(n);
    for (let i = 0; i < n; i++) {
      let s = 0; for (let k = 0; k < K; k++) s += Ww[i * K + k] * x[Wj[i * K + k]];
      let pre = p.feedback * s + Win[c * n + i] + b[i];
      if (a && p.gain) pre += p.gain * (Wa[i] * a[0] + Wa[n + i] * a[1] + Wa[2 * n + i] * a[2]);
      if (p.noise) pre += p.noise * (this.random() * 2 - 1);
      nx[i] = (1 - p.leak) * x[i] + p.leak * Math.tanh(pre);
    }
    return nx;
  }

  /* ---------- learning ---------- */

  // Replaces everything it knows. '' = empty.
  setSource(text) {
    this.source = clean(text).slice(0, MAX_SEED); this.x.fill(0);
    this.sentences = this.source.split(/(?<=[.?!]) /).flatMap(chunks).filter(s => /[a-z]/.test(s));
    this.history = []; this.relearn();
  }

  // Rebuild everything at the given feedback/leak: source text, then each remembered phrase in order.
  relearn(settings) {
    if (settings) this.trained = { feedback: settings.feedback, leak: settings.leak };
    const F = this.F;
    this.A = new Float64Array(F * F); this.B = new Float64Array(F * V); this.total = 0;
    this.lx = new Float32Array(this.n);     // the learning state, separate from the speaking state
    if (this.source) {
      let s = this.source + ' '; while (s.length < SEED_CHARS) s += this.source + ' ';
      this._accumulate(encode(s), 1);
    }
    for (const h of this.history) this._add(h);
    this._solve();
  }

  learn(text, { learn = .6, forget = .05 } = {}) {
    const t = clean(text); if (!t || learn <= 0) return false;
    const h = { text: t, ids: encode(' ' + t + (/[.?!]$/.test(t) ? ' ' : '. ')), weight: 40 * learn * learn, forget };
    this.history.push(h); if (this.history.length > MAX_HISTORY) this.history.shift();
    this._add(h); this._solve();
    return true;
  }

  _add(h) {
    const keep = 1 - h.forget;
    if (keep < 1) { for (let i = 0; i < this.A.length; i++) this.A[i] *= keep; for (let i = 0; i < this.B.length; i++) this.B[i] *= keep; this.total *= keep; }
    this._accumulate(h.ids, h.weight);
  }

  _accumulate(ids, w) {
    const { n, F, A, B } = this, nz = new Int32Array(n + 2), phi = new Float64Array(n + 2);
    for (let i = 0; i < n; i++) nz[i] = i;
    nz[n + 1] = F - 1; phi[n] = phi[n + 1] = 1;
    for (let t = 0; t < ids.length - 1; t++) {
      this.lx = this._step(this.lx, ids[t], this.trained);
      for (let i = 0; i < n; i++) phi[i] = this.lx[i];
      nz[n] = n + ids[t];
      for (let i = 0; i < n + 2; i++) {     // upper triangle only
        const row = nz[i] * F, pw = phi[i] * w;
        for (let j = i; j < n + 2; j++) A[row + nz[j]] += pw * phi[j];
        B[nz[i] * V + ids[t + 1]] += pw;
      }
      this.total += w;
    }
  }

  _solve() {                                // Cholesky solve of (A + ridge) W = B
    const { F, A, B } = this, L = new Float64Array(F * F), lam = RIDGE * Math.max(this.total, 1);
    for (let i = 0; i < F; i++) for (let j = 0; j <= i; j++) {
      let s = A[j * F + i] + (i === j ? lam : 0);
      for (let k = 0; k < j; k++) s -= L[i * F + k] * L[j * F + k];
      L[i * F + j] = i === j ? Math.sqrt(Math.max(s, 1e-12)) : s / L[j * F + j];
    }
    const W = new Float32Array(F * V), y = new Float64Array(F);
    for (let v = 0; v < V; v++) {
      for (let i = 0; i < F; i++) { let s = B[i * V + v]; for (let k = 0; k < i; k++) s -= L[i * F + k] * y[k]; y[i] = s / L[i * F + i]; }
      for (let i = F - 1; i >= 0; i--) { let s = y[i]; for (let k = i + 1; k < F; k++) s -= L[k * F + i] * y[k]; y[i] = s / L[i * F + i]; }
      for (let i = 0; i < F; i++) W[i * V + v] = y[i];
    }
    this.W = W;
  }

  /* ---------- speaking ---------- */

  _sample(c, tau, banned) {
    const { n, F, W, x, y } = this;
    for (let v = 0; v < V; v++) y[v] = W[(n + c) * V + v] + W[(F - 1) * V + v];
    for (let i = 0; i < n; i++) { const xi = x[i], row = i * V; for (let v = 0; v < V; v++) y[v] += xi * W[row + v]; }
    let mx = -Infinity; for (let v = 0; v < V; v++) if (!banned(v) && y[v] > mx) mx = y[v];
    let sum = 0; const p = new Float64Array(V);
    for (let v = 0; v < V; v++) if (!banned(v)) sum += p[v] = Math.exp((y[v] - mx) / tau);
    let u = this.random() * sum, last = SPACE;
    for (let v = 0; v < V; v++) if (p[v] > 0) { last = v; u -= p[v]; if (u <= 0) return v; }
    return last;
  }

  /* Retell `text`. The reservoir hears every letter. At each letter it may slip; from there it
     continues the word out of its own memory, and at the next space it either returns to the
     transcript or wanders on. `mutate` is the share of words that slip.
     envelope: [[level, brightness, onset], ...] over the phrase, so loud words are hit harder. */
  mutate(text, p, envelope = []) {
    const words = clean(text).split(' ').filter(Boolean).map(encode);
    const total = words.reduce((s, w) => s + w.length + 1, 0) || 1;
    const out = []; let pos = 0, c = SPACE, wandering = false, changed = 0;

    const heardAt = () => envelope.length ? envelope[Math.min(envelope.length - 1, Math.floor(pos / total * envelope.length))] : [0, 0, 0];
    const put = (ch, a) => {
      const level = a[0]; c = ch; out.push(ALPHABET[ch]);
      this.x = this._step(this.x, ch, { feedback: p.feedback, leak: p.leak, gain: p.disturb * .4, noise: p.disturb * .8 * level }, a);
    };

    for (const word of words) {
      const start = out.length, from = pos;
      let slipped = wandering;
      const m = () => clamp(p.mutate * (1 + 2 * p.disturb * heardAt()[0]), 0, 1);
      if (!slipped) {
        const hazard = 1 - Math.pow(1 - m(), 1 / word.length);
        for (const ch of word) {
          if (this.random() < hazard) { slipped = true; break; }
          put(ch, heardAt()); pos++;
        }
      }
      if (slipped) {
        const intended = word[out.length - start];
        for (let first = true; ; first = false) {
          const len = out.length - start, a = heardAt();
          if (len >= MAX_WORD || (len > 0 && isStop(c))) break;
          const run = len >= 3 && out[out.length - 1] === out[out.length - 2] && out[out.length - 2] === out[out.length - 3];
          const last = c;
          const ch = this._sample(c, p.temp + p.chaos * a[0], v =>
            (len === 0 && (v === SPACE || v > 26)) ||       // a word starts with a letter
            (first && !wandering && v === intended) ||      // a slip must be a slip
            (run && v === last));                           // no endless "eeee"
          if (ch === SPACE) break;
          put(ch, a); pos = Math.min(from + word.length, pos + 1);
        }
        changed++;
      }
      pos = from + word.length;
      wandering = slipped && this.random() < m() ** 2;      // keep going without the transcript?
      put(SPACE, heardAt()); pos++;
    }
    return { text: out.join('').trim(), words: words.length, changed };
  }

  // A phrase to start from, heard or from the source text. The odds follow what it has learned:
  // Learn makes a heard phrase more likely, Forget makes older ones fade.
  recall() {
    const pool = this.sentences.map(text => ({ text, w: Math.max(1, SEED_CHARS / this.source.length) }));
    for (const h of this.history) { for (const q of pool) q.w *= 1 - h.forget; for (const text of chunks(h.text)) pool.push({ text, w: h.weight }); }
    const fresh = pool.filter(q => q.text !== this.last), from = fresh.length ? fresh : pool;
    let u = this.random() * from.reduce((s, q) => s + q.w, 0), pick = from[from.length - 1];
    for (const q of from) { u -= q.w; if (u <= 0) { pick = q; break; } }
    return this.last = pick ? pick.text : '';
  }
  get empty() { return !this.sentences.length && !this.history.length; }
  // The next thing to say, with nobody asking. Nothing, if it knows nothing.
  utter(p, envelope) { const from = this.recall(); return from ? this.mutate(from, p, envelope) : { text: '', words: 0, changed: 0 }; }

  // Speech with no transcript: the reservoir alone.
  dream(nWords, p, envelope) { return this.mutate(Array(nWords).fill('still').join(' '), { ...p, mutate: 1 }, envelope); }
}

module.exports = { Reservoir, clean, chunks, MAX_SEED, ALPHABET };
