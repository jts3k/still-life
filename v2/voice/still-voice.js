// still, life: voice. Runs inside [node.script]. Listens and learns; speaks on its own, at the pace of Speed.
//   in:  audio (16 kHz int16 chunks from still-voice-ear.js), param, text, say, done, relearn, reset, source, oscin, oscout
//   out: mouth track|start ... (for still-voice-mouth.js), heard, partial, said, status, ui <param> <value>, ready
'use strict';
const path = require('path'), fs = require('fs'), dgram = require('dgram');
const Max = require('max-api');
const { Reservoir, chunks, MAX_SEED } = require('./lib/reservoir');
const { setup, isReady } = require('./lib/setup');
const { Ears } = require('./lib/speech');
const mouth = require('./lib/mouth');
const osc = require('./lib/osc');

const DEFS = require('./lib/params.json'), PARAMS = new Map(DEFS.map(d => [d.name, d]));
const P = Object.fromEntries(DEFS.map(d => [d.name, d.init]));
const MAX_FRAMES = 40000;                   // 40 s at Speed 1; has to fit the patch's buffer~
const EMPTY = 'memory is empty: talk, type or load a text';
const TICK = 100, RETRY = 30000;            // ms

/* ---------- output ---------- */
const out = (...a) => Max.outlet(...a).catch(() => {});
const udp = dgram.createSocket('udp4');
let target = { host: '127.0.0.1', port: 9021 };
const send = (address, ...args) => { if (target.port) udp.send(osc.encode('/voice/' + address, ...args), target.port, target.host, () => {}); };
const status = s => { out('status', s); send('status', s); };
const fail = (what, e) => { Max.post(`still-voice: ${what}: ${e && e.stack || e}`, Max.POST_LEVELS.ERROR); status(`${what}: ${e && e.message || e}`); };

/* ---------- speaking: one phrase after another for as long as Speed is above 0 ---------- */
const mind = new Reservoir();
let current = null, preparing = false, waitUntil = 0, deafUntil = 0, sounding = false;
const requests = [];                        // text to speak unchanged, before anything else

async function next() {                     // made at the last moment, so every dial counts from the next phrase on
  if (current || preparing || !P.speed || Date.now() < waitUntil || !mouth.available() || (mind.empty && !requests.length)) return;
  preparing = true;
  try {
    const text = requests.shift() || mind.utter(P, disturbance()).text, track = await mouth.toTrack(text);
    const frames = Math.min(MAX_FRAMES, track.length / mouth.CHANNELS);
    if (!frames) throw new Error(`nothing to pronounce in "${text}"`);
    for (let ch = 0; ch < mouth.CHANNELS; ch++) for (let at = 0; at < frames; at += 1000)
      out('mouth', 'track', ch + 1, at, ...Array.from({ length: Math.min(1000, frames - at) }, (_, i) => track[(at + i) * mouth.CHANNELS + ch]));
    out('mouth', 'start', frames);
    current = { frames, at: 0 };
    out('said', text); send('said', text);
  } catch (e) { waitUntil = Date.now() + 1000; fail('voice', e); }
  preparing = false; audible();
}
function finished() { current = null; audible(); next(); }
function audible() {                        // tells OSC and the ears when the voice starts and stops
  const now = !!(current && P.speed && P.speak); if (now === sounding) return;
  sounding = now; send('speaking', +now);
  if (!now) deafUntil = Date.now() + 300; else if (!P.hearself && ears) { ears.restart(); ears.recent = []; }
}
setInterval(() => {                         // gen~ says when a phrase is done; this moves on by itself if audio is off in Max
  if (current && !P.freeze) current.at += TICK * P.speed;
  if (current && current.at > current.frames + 1500) finished(); else next();
}, TICK);

/* ---------- hearing and learning ---------- */
let ears = null, override = null;           // override: disturbance sent over OSC, lasts 1 s

function disturbance() {                    // what the last seconds sounded like, spread over the next phrase
  const recent = ears && ears.recent.length ? ears.recent : [[0, 0, 0]];
  if (!override || Date.now() - override.t > 1000) return recent;
  return recent.map(e => e.map((v, i) => Math.max(v, override.a[i])));
}
function heard(text) {
  if (!text) return;
  out('heard', text); send('heard', text, 1);
  mind.learn(text, P);
}
function partial(text) { out('partial', text); send('heard', text, 0); }

/* ---------- control ---------- */
function param(name, value) {
  const d = PARAMS.get(name); value = Number(value);
  if (!d || !Number.isFinite(value)) return false;
  P[name] = d.toggle ? +(value > 0) : Math.min(d.max, Math.max(d.min, value));
  if (name === 'listen' && ears) { ears.restart(); ears.recent = []; out('partial', ''); }
  audible();
  return true;
}
const fromOutside = (name, value) => { if (param(name, value)) out('ui', name, P[name]); };    // moves the dial, which moves the synth

function readSource(file) {
  const text = fs.readFileSync(file, 'utf8'); mind.setSource(text);
  status(mind.empty ? `nothing to learn in ${path.basename(file)}` : `learned ${mind.source.length} characters from ${path.basename(file)}${mind.source.length === MAX_SEED ? ' (the limit)' : ''}`);
}
function forget() {                         // everything: text file and heard phrases
  mind.setSource(''); if (ears) ears.restart(); out('partial', ''); status(EMPTY);
}
const relearn = () => { mind.relearn(P); status(`relearned at feedback ${P.feedback.toFixed(2)}, leak ${P.leak.toFixed(2)}`); };

async function load() {                     // the first time on a computer this downloads; speaking starts before the ears are in
  while (!isReady()) {
    try { await setup(status); } catch (e) { fail('download', e); status(`download failed (${e.message}), trying again in ${RETRY / 1000} s`); await new Promise(r => setTimeout(r, RETRY)); }
  }
  try {
    status('loading ears…'); await new Promise(r => setTimeout(r, 50));
    ears = new Ears({ onPartial: partial, onPhrase: heard });
    status(mind.empty ? `ready, ${EMPTY}` : 'ready');
  } catch (e) { fail('listening', e); }
}

/* ---------- Max and OSC ---------- */
const guard = (name, f) => (...a) => { try { return f(...a); } catch (e) { fail(name, e); } };
const words = a => a.join(' ').trim();
const commands = {
  text: (...a) => heard(words(a)),          // treat as if it had been heard
  say: (...a) => requests.push(...chunks(words(a))),       // speak unchanged, next
  relearn,
  reset: forget,
  disturb3: (...a) => { override = { t: Date.now(), a: [0, 1, 2].map(i => Math.min(1, Math.max(0, +a[i] || 0))) }; },
};
for (const [name, f] of Object.entries(commands)) Max.addHandler(name, guard(name, f));
Max.addHandler('param', guard('param', param));
Max.addHandler('done', guard('done', () => { if (current) finished(); }));
Max.addHandler('source', guard('source', f => readSource(String(f).replace(/^[^/\\]{2,}:(?=\/)/, ''))));   // strips "Macintosh HD:"
Max.addHandler('audio', guard('listening', (...s) => {
  if (!ears || !P.listen || (!P.hearself && (sounding || Date.now() < deafUntil))) return;
  ears.hear(Float32Array.from(s, v => v / 32768));
}));
Max.addHandler('oscout', (host, port) => { target = { host: String(host), port: port | 0 }; });

let server = null;
Max.addHandler('oscin', port => {
  if (server) { server.close(); server = null; }
  if (!port) return;
  const s = server = dgram.createSocket('udp4');
  s.on('error', e => { if (server === s) server = null; status(e.code === 'EADDRINUSE' ? `OSC port ${port} is already in use` : `OSC: ${e.message}`); });
  s.on('message', buf => { let list; try { list = osc.decode(buf); } catch (e) { return; } for (const [a, args] of list) guard('osc', route)(a, args); });
  s.bind(port, '127.0.0.1');
});
function route(address, args) {
  const [, root, name, kind] = address.split('/');
  if (root === 'voice') {
    if (name === 'disturb' && args.length >= 3) commands.disturb3(...args);
    else if (PARAMS.has(name)) fromOutside(name, args[0]);
    else if (Object.hasOwn(commands, name)) commands[name](...args);
  } else if (root === 'stt') {              // win_stt2osc: /stt/<label>/partial|final
    if (kind === 'partial') partial(String(args[0] || '')); else if (kind === 'final') heard(String(args[0] || ''));
  }
}

process.on('unhandledRejection', e => fail('error', e));

waitUntil = Date.now() + 1000;              // the dials answer first
out('ready');
for (const d of DEFS) out('ui', d.name, 'outputvalue');     // asks every dial for its value,
out('ui', 'osc', 'bang');                   // and the patch for its OSC ports
load();
