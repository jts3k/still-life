// node test/pipeline.test.js file.wav   The whole chain on a wav, without Max. Downloads the models if needed.
'use strict';
const Module = require('module'), path = require('path'), dgram = require('dgram'), assert = require('assert');
const handlers = {}, log = [], t0 = Date.now();
let onOut = () => {};
const fake = { POST_LEVELS: { ERROR: 'error' }, post: console.error, addHandler: (n, f) => { handlers[n] = f; }, outlet: async (...a) => { log.push(a); onOut(a); } };
const orig = Module._load; Module._load = (r, ...x) => r === 'max-api' ? fake : orig(r, ...x);
const osc = require('../lib/osc');
const sleep = ms => new Promise(r => setTimeout(r, ms));
const wait = async (f, ms) => { const end = Date.now() + ms; while (!f()) { if (Date.now() > end) throw new Error('timed out: ' + f); await sleep(20); } };
const got = n => log.filter(a => a[0] === n);

(async () => {
  let speed = 1, playing = null, ended = 0;
  onOut = a => {                            // plays the part of the patch
    if (a[0] === 'ui' && a[1] === 'speed' && a[2] !== 'outputvalue') speed = a[2];
    if (a[0] === 'mouth') {
      if (a[1] === 'track') return assert(a.length <= 1004 && a.slice(2).every(Number.isFinite));
      if (ended) console.log(`        gap ${Date.now() - ended} ms`);
      playing = { left: a[2] };
    }
    if (a[0] !== 'partial' && a[2] !== 'outputvalue') console.log(((Date.now() - t0) / 1000).toFixed(2).padStart(7), ...a);
  };
  setInterval(() => { if (playing && (playing.left -= 10 * speed) <= 0) { playing = null; ended = Date.now(); handlers.done(); } }, 10);
  require('../still-voice.js');
  await wait(() => got('status').some(a => a[1].startsWith('ready')), 600000);
  await sleep(1500); assert.equal(got('said').length, 0, 'it starts empty, so silent');
  const wav = require(path.join(require('../lib/setup').MODULES, 'sherpa-onnx-node')).readWave(process.argv[2], false);
  const step = wav.sampleRate / 16000, n = Math.floor(wav.samples.length / step), s = new Array(n + 32000).fill(0);
  for (let i = 0; i < n; i++) s[i] = Math.round(wav.samples[Math.floor(i * step)] * 32767);
  console.log('--- speech starts,', (n / 16000).toFixed(1), 's');
  const t = Date.now(); let i = 0;
  while (i * 640 < s.length) { handlers.audio(...s.slice(i * 640, ++i * 640)); await sleep(Math.max(0, t + i * 40 - Date.now())); }
  await wait(() => got('heard').length, 5000);
  console.log('--- OSC');
  handlers.oscin(9520);
  const rx = dgram.createSocket('udp4'), seen = []; rx.on('message', b => seen.push(osc.decode(b)[0])); await new Promise(r => rx.bind(9521, '127.0.0.1', r));
  handlers.oscout('127.0.0.1', 9521); await sleep(100);
  const tx = dgram.createSocket('udp4'), send = (...m) => tx.send(osc.encode(...m), 9520, '127.0.0.1');
  send('/voice/mutate', 0); send('/stt/ch0/final', 'the body remembers'); send('/voice/say', 'this is spoken unchanged'); send('/voice/toString'); tx.send(Buffer.from('junk'), 9520, '127.0.0.1');
  await wait(() => seen.some(m => m[0] === '/voice/said' && m[1][0] === 'this is spoken unchanged'), 40000);
  assert(seen.some(m => m[0] === '/voice/heard' && m[1][0] === 'the body remembers'));
  assert(got('ui').some(a => a[1] === 'mutate' && a[2] === 0), 'OSC must move the dial');
  console.log('--- speed 0');
  send('/voice/speed', 0); await sleep(300);
  assert.equal(seen.filter(m => m[0] === '/voice/speaking').pop()[1][0], 0);
  const before = got('said').length; await sleep(4000); assert.equal(got('said').length, before, 'speed 0 must be silent');
  send('/voice/speed', 2); await wait(() => got('said').length > before + 1, 30000);
  console.log('--- forget all, then a text file');
  handlers.source(path.join(__dirname, '../source.txt')); handlers.text('something heard'); send('/voice/reset'); await sleep(300);
  const last = got('said').length; await sleep(9000); assert.equal(got('said').length, last, 'an empty memory is silent');
  handlers.source(path.join(__dirname, '../source.txt')); await wait(() => got('said').length > last, 5000);
  console.log('ok'); process.exit(0);
})().catch(e => { console.error(e); process.exit(1); });
