// node test/formant.test.js [out-folder]   Renders the formant voice in Node and checks that the
// speech recognizer can still read it. formant.genexpr is translated to JavaScript line by line.
'use strict';
const fs = require('fs'), path = require('path');
const mouth = require('../lib/mouth'), { Ears } = require('../lib/speech');

const src = fs.readFileSync(path.join(__dirname, '../lib/formant.genexpr'), 'utf8').replace(/\/\/.*/g, '');
const params = {}, state = {};
let body = src.replace(/^Buffer .*$/gm, '')
  .replace(/^Param (\w+)\(([-\d.]+).*$/gm, (_, n, v) => { params[n] = +v; return ''; })
  .replace(/History (\w+)\(([-\d.]+)\);/g, (_, n, v) => { state[n] = +v; return ''; })
  .replace(/peek\(ctl, p, (\d+),[^)]*\)/g, 'peek(p, $1)').replace(/, *interp=.*?\)/g, ')');
const locals = [...new Set([...body.matchAll(/(?:^|[;{]|\n)\s*(\w+) = /g)].map(m => m[1]))].filter(n => !(n in state));
const make = new Function('S', 'P', 'M', 'samplerate', `const {exp,cos,pow,floor,sqrt,tanh,min}=Math;const C=${mouth.CHANNELS},dimc=M.length/C,ctl=0,noise=()=>Math.random()*2-1;
  const peek=(p,c)=>{p=Math.max(0,Math.min(dimc-1,p));const i=Math.floor(p),j=Math.min(dimc-1,i+1),f=p-i;return M[i*C+c]*(1-f)+M[j*C+c]*f};
  let {${Object.entries(state).map(([n]) => n).join(',')}}=S;const {${Object.keys(params).join(',')}}=P;
  return in1=>{let ${locals.join(',')};${body};return [out1,out2]}`);

async function render(text, p = {}, sr = 48000) {
  const M = await mouth.toTrack(text), tick = make({ ...state }, { ...params, frames: M.length / mouth.CHANNELS, ...p }, M, sr), out = [];
  for (let i = 0, on = 1; on && i < sr * 40; i++) { const r = tick(i === 0 ? 1 : 0); out.push(r[0]); on = r[1]; }
  return Float32Array.from(out);
}
function wav(file, x, sr = 48000) {
  const b = Buffer.alloc(44 + x.length * 2); b.write('RIFF', 0); b.writeUInt32LE(36 + x.length * 2, 4); b.write('WAVEfmt ', 8); b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20); b.writeUInt16LE(1, 22);
  b.writeUInt32LE(sr, 24); b.writeUInt32LE(sr * 2, 28); b.writeUInt16LE(2, 32); b.writeUInt16LE(16, 34); b.write('data', 36); b.writeUInt32LE(x.length * 2, 40);
  x.forEach((v, i) => b.writeInt16LE(Math.round(v * 32000), 44 + i * 2)); fs.writeFileSync(file, b);
}
module.exports = { render, wav };

if (require.main === module) (async () => {
  let got = ''; const ears = new Ears({ onPartial() {}, onPhrase(t) { got += ' ' + t; } });
  const read = x => {
    got = ''; ears.restart(); const y = new Float32Array(Math.floor(x.length / 3) + 32000);
    for (let i = 0; i < x.length / 3 - 1; i++) y[i] = (x[i * 3] + x[i * 3 + 1] + x[i * 3 + 2]) / 3;
    for (let i = 0; i + 640 <= y.length; i += 640) ears.hear(y.slice(i, i + 640)); return got.trim();
  };
  const words = s => s.toLowerCase().replace(/[^a-z' ]/g, '').split(/\s+/).filter(Boolean);
  const lines = ['we stood in the cold room until the light came back', 'can you hear the building breathing tonight?', 'my grandmother kept every button she ever found', 'please turn off your mobile phones', 'the body is a shifting sculptural instrument, fusing movement and sound',
    'move slowly until the room is quiet again', 'there is a button missing from this coat', 'i think the floor is moving under my feet', 'people should say what they see', 'he took a big cup of tea to the garden'];
  let hit = 0, all = 0, i = 0;
  for (const l of lines) {
    const x = await render(l), heard = read(x), h = new Set(words(heard)); let peak = 0, e = 0; for (const v of x) { if (!Number.isFinite(v)) throw new Error('not a number'); peak = Math.max(peak, Math.abs(v)); e += v * v; }
    const w = words(l); hit += w.filter(a => h.has(a)).length; all += w.length;
    console.log(`${(x.length / 48000).toFixed(1)} s, peak ${peak.toFixed(2)}, rms ${Math.sqrt(e / x.length).toFixed(3)} | ${l}\n      -> ${heard}`);
    if (process.argv[2]) wav(path.join(process.argv[2], `formant${i++}.wav`), x);
  }
  console.log(`recognized ${hit} of ${all} words`);
  const ends = [{ formant: .5 }, { formant: 2.5 }, { ring: 0 }, { ring: 1 }, { tension: 0 }, { tension: 1 }, { breath: 1 }, { glide: 1 }, { pitch: 600, formant: 1.6 }, { speed: .3 }, { ring: 1, formant: 3, pitch: 30 }];
  for (const p of ends) { const x = await render(lines[0], p); let peak = 0, e = 0; for (const v of x) { if (!Number.isFinite(v)) throw new Error('unstable at ' + JSON.stringify(p)); peak = Math.max(peak, Math.abs(v)); e += v * v; }
    console.log(JSON.stringify(p), 'peak', peak.toFixed(2), 'rms', Math.sqrt(e / x.length).toFixed(3)); }
  { const M = await mouth.toTrack(lines[0]), tick = make({ ...state }, { ...params, frames: M.length / mouth.CHANNELS, speed: 0 }, M, 48000);
    let peak = 0, r; for (let i = 0; i < 48000; i++) { r = tick(+!i); peak = Math.max(peak, Math.abs(r[0])); }
    if (peak > 0 || !r[1]) throw new Error('speed 0 must be silent and wait'); console.log('speed 0: silent'); }
  process.exit(0);
})().catch(e => { console.error(e); process.exit(1); });
