// Text -> phonemes (espeak-ng) -> a track of mouth positions, one frame per millisecond.
// lib/formant.genexpr plays the track inside Max. Formant targets are for an adult male vocal
// tract, after Peterson & Barney (1952) and Klatt (1980); the synth scales them live.
'use strict';
const fs = require('fs'), path = require('path');
const { pathToFileURL } = require('url');
const { MODULES } = require('./setup');

const CHANNELS = 10;           // melody, voicing, breath, friction, F1, F2, F3, nasality, friction pitch, friction width
const HZ = 8000, SEMI = 48;    // frequencies are stored / HZ, melody as semitones / SEMI, so all stay within -1..1

const VOWELS = {               // F1, F2, F3
  i: [280, 2250, 2950], ɪ: [400, 1950, 2550], ᵻ: [410, 1800, 2500], e: [470, 1950, 2550], ɛ: [540, 1820, 2480], æ: [670, 1720, 2410],
  a: [740, 1250, 2450], ɑ: [730, 1100, 2440], ɒ: [650, 950, 2420], ɔ: [570, 860, 2410], o: [490, 930, 2400], ʊ: [440, 1050, 2240], u: [310, 900, 2240],
  ʌ: [640, 1200, 2400], ə: [500, 1450, 2450], ɐ: [600, 1350, 2450], ɜ: [490, 1350, 1700], ɚ: [480, 1340, 1680], ɝ: [490, 1350, 1700],
};
const V = 1, N = 0;
const CONSONANTS = {           // f: formants, ms, v voicing, b breath, s friction [level, pitch, width], n nasality
  w: { f: [300, 650, 2150], ms: 65, v: .75 }, j: { f: [270, 2150, 2950], ms: 60, v: .75 }, ɹ: { f: [330, 1100, 1420], ms: 70, v: .75 }, r: { f: [330, 1100, 1420], ms: 70, v: .75 },
  l: { f: [350, 1050, 2750], ms: 65, v: .7 }, ɾ: { f: [330, 1700, 2600], ms: 25, v: .4 },
  m: { f: [270, 1000, 2200], ms: 75, v: .6, n: 1 }, n: { f: [270, 1650, 2550], ms: 65, v: .6, n: 1 }, ŋ: { f: [270, 2150, 2700], ms: 75, v: .6, n: 1 },
  s: { f: [320, 1400, 2530], ms: 100, v: N, s: [.5, 6300, 2200] }, z: { f: [300, 1400, 2530], ms: 75, v: .35, s: [.3, 6300, 2200] },
  ʃ: { f: [300, 1840, 2750], ms: 105, v: N, s: [.55, 2900, 1100] }, ʒ: { f: [300, 1840, 2750], ms: 75, v: .35, s: [.3, 2900, 1100] },
  f: { f: [340, 1100, 2080], ms: 90, v: N, s: [.14, 5500, 6000] }, v: { f: [300, 1100, 2080], ms: 60, v: .45, s: [.06, 5500, 6000] },
  θ: { f: [320, 1290, 2540], ms: 85, v: N, s: [.12, 6000, 4500] }, ð: { f: [290, 1290, 2540], ms: 45, v: .5, s: [.04, 6000, 4500] },
  h: { ms: 60, v: N, b: .6 }, x: { ms: 80, v: N, s: [.2, 1800, 900] },
};
const STOPS = {                // place: formants, burst [level, pitch, width]
  p: { f: [250, 900, 2150], s: [.3, 1200, 2000], v: N }, b: { f: [250, 900, 2150], s: [.2, 1000, 2000], v: V },
  t: { f: [250, 1750, 2600], s: [.55, 4600, 2200], v: N }, d: { f: [250, 1750, 2600], s: [.35, 4200, 2200], v: V },
  k: { f: [250, 1950, 2450], s: [.5, 2100, 900], v: N }, ɡ: { f: [250, 1950, 2450], s: [.35, 2000, 900], v: V }, g: { f: [250, 1950, 2450], s: [.35, 2000, 900], v: V },
};

let Espeak = null;
async function phonemes(text) {
  if (!Espeak) Espeak = (await import(pathToFileURL(path.join(MODULES, 'espeak-ng', 'dist', 'espeak-ng.js')).href)).default;
  const quiet = () => {};
  const e = await Espeak({ arguments: ['--phonout', 'out', '-q', '-b=1', '--ipa=3', '--sep=_', '-v', 'en-us', '--', text], print: quiet, printErr: quiet });
  return e.FS.readFile('out', { encoding: 'utf8' }).trim().replace(/_/g, '');
}

// IPA of one clause -> segments {ms, f, v, b, s, n, stress, vowel}
function segments(ipa) {
  const out = [], chars = [...ipa]; let stress = 0;
  for (let i = 0; i < chars.length; i++) {
    const c = chars[i], last = out[out.length - 1];
    if (c === 'ˈ') stress = 2; else if (c === 'ˌ') stress = 1;
    else if (c === ' ') { stress = 0; if (last) last.wordEnd = true; }
    else if (c === 'ː' || c === '\u0329') { if (last) last.ms *= c === 'ː' ? 1.35 : 1.6; }
    else if (VOWELS[c]) {
      const glideOff = last && last.vowel && !last.wordEnd && 'ɪʊ'.includes(c) && !stress;          // aɪ, oʊ, ...
      if (glideOff) last.ms *= .75;
      out.push({ vowel: true, f: VOWELS[c], v: 1, stress: glideOff ? last.stress : stress, ms: glideOff ? 70 : stress === 2 ? 135 : stress ? 110 : 'əɐᵻ'.includes(c) ? 60 : 85 });
      stress = 0;
    }
    else if (CONSONANTS[c]) out.push({ ...CONSONANTS[c] });
    else if (c === 'ʔ') out.push({ ms: 45, v: 0 });
    else if (STOPS[c]) {
      const p = STOPS[c], affricate = !p.v === (chars[i + 1] === 'ʃ') && 'ʃʒ'.includes(chars[i + 1] || ' ');
      out.push({ ms: p.v ? 50 : 60, f: p.f, v: p.v ? .12 : 0 });
      if (!affricate) {
        out.push({ ms: 12, f: p.f, v: p.v ? .3 : 0, s: p.s, sharp: true });
        if (!p.v && !(last && last.s && !last.v && !last.wordEnd)) out.push({ ms: 38, v: 0, b: .45 });   // no puff after s: "stop"
      }
    }
  }
  // sounds without a mouth shape of their own borrow the next one (h, aspiration), or the previous
  for (let i = out.length - 2; i >= 0; i--) if (!out[i].f && out[i + 1].f) out[i].f = out[i + 1].f;
  for (let i = 0; i < out.length; i++) if (!out[i].f) out[i].f = i ? out[i - 1].f : VOWELS['ə'];
  for (let i = out.length - 1, k = 0; i >= 0 && k < 3; i--, k++) out[i].ms *= out[i].vowel ? 1.4 : 1.1;        // clauses slow down at the end
  return out;
}

function smooth(track, ch, ms) {            // two passes of a moving average: an S-shaped glide between targets
  const n = track.length / CHANNELS, r = Math.max(1, ms >> 1), a = new Float64Array(n + 1);
  for (let pass = 0; pass < 2; pass++) {
    for (let i = 0; i < n; i++) a[i + 1] = a[i] + track[i * CHANNELS + ch];
    for (let i = 0; i < n; i++) { const lo = Math.max(0, i - r), hi = Math.min(n, i + r + 1); track[i * CHANNELS + ch] = (a[hi] - a[lo]) / (hi - lo); }
  }
}

function track(clauses) {                   // [{ipa, end}] -> Float32Array of frames
  const frames = [];
  const push = (ms, seg, semis) => {
    const s = seg.s || [0, seg.ff || 4000, 2000];
    for (let i = 0; i < Math.round(ms); i++) frames.push([semis(i / ms) / SEMI, seg.v || 0, seg.b || 0, s[0], seg.f[0] / HZ, seg.f[1] / HZ, seg.f[2] / HZ, seg.n || 0, s[1] / HZ, s[2] / HZ]);
  };
  for (const { ipa, end } of clauses) {
    const segs = segments(ipa); if (!segs.length) continue;
    const total = segs.reduce((t, s) => t + s.ms, 0); let t = 0;
    const lastVowel = segs.map(s => !!s.vowel).lastIndexOf(true);
    push(30, { f: segs[0].f }, () => 2);
    segs.forEach((s, i) => {
      const t0 = t; t += s.ms;
      push(s.ms, s, u => {
        let m = 2 - 4 * (t0 + u * s.ms) / total + (s.vowel ? 1.6 * (s.stress || 0) : 0);
        if (i >= lastVowel) m += end === '?' ? 7 * (i > lastVowel ? 1 : u) : end === ',' ? 2 : -3 * (i > lastVowel ? 1 : u);
        return m;
      });
    });
    push(end === ',' ? 180 : 320, { f: segs[segs.length - 1].f }, () => 0);
  }
  const out = new Float32Array(frames.length * CHANNELS); frames.forEach((f, i) => out.set(f, i * CHANNELS));
  smooth(out, 0, 70); for (const c of [1, 2, 7]) smooth(out, c, 14); smooth(out, 3, 6);
  for (const c of [4, 5, 6]) smooth(out, c, 46);
  return out;
}

async function toTrack(text) {
  const parts = text.match(/[^.,?!]+[.,?!]*/g) || [], clauses = [];
  const lines = (await phonemes(parts.map(p => p.replace(/[.,?!]+$/, '').trim()).filter(Boolean).join('.\n'))).split('\n').filter(l => l.trim());
  const ends = parts.filter(p => p.replace(/[.,?!]/g, '').trim()).map(p => (p.match(/[.,?!]/) || ['.'])[0]);
  lines.forEach((ipa, i) => clauses.push({ ipa, end: ends[i] || '.' }));
  return track(clauses);
}

const available = () => fs.existsSync(path.join(MODULES, 'espeak-ng'));

module.exports = { toTrack, phonemes, available, CHANNELS };
