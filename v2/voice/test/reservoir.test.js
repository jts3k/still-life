// node test/reservoir.test.js  (no models, no Max)
'use strict';
const fs = require('fs'), path = require('path'), assert = require('assert');
const { Reservoir, clean } = require('../lib/reservoir');
const P = Object.fromEntries(require('../lib/params.json').map(p => [p.name, p.init]));
const time = (label, f) => { const t = performance.now(), r = f(); console.log(`${label}: ${(performance.now() - t).toFixed(0)} ms`); return r; };

const r = time('build', () => new Reservoir());
time('learn source', () => r.setSource(fs.readFileSync(path.join(__dirname, '../source.txt'), 'utf8')));
const phrase = "We stood in the cold room and nobody's shadow moved, until the light came back.";

assert.equal(r.mutate(phrase, { ...P, mutate: 0 }, [[1, 1, 1]]).text, clean(phrase), 'mutate 0 must be verbatim even when loud');
for (const m of [.1, .35, .6, 1]) {
  let ch = 0, w = 0; for (let i = 0; i < 60; i++) { const o = r.mutate(phrase, { ...P, mutate: m }); ch += o.changed; w += o.words; }
  console.log(`mutate ${m}: ${(100 * ch / w).toFixed(0)}% of words · ${r.mutate(phrase, { ...P, mutate: m }).text}`);
}
const loud = Array.from({ length: 80 }, (_, i) => i < 40 ? [0, 0, 0] : [1, .7, .6]);
console.log('loud second half:', r.mutate(phrase, P, loud).text);

const known = () => { let n = 0; for (let i = 0; i < 40; i++) n += (r.dream(12, P).text.match(/purple|elephant|dancing/g) || []).length; return n; };
assert.equal(known(), 0);
for (let i = 0; i < 3; i++) time('learn phrase', () => r.learn('the purple elephant keeps dancing on the roof', P));
const after = known(); console.log(`learned words in 40 dreams after 3 hearings: ${after}`, '·', r.dream(12, P).text);
assert(after > 10, 'phrases must enter its vocabulary');
const said = Array.from({ length: 200 }, () => r.utter({ ...P, mutate: 0 }).text), source = clean(fs.readFileSync(path.join(__dirname, '../source.txt'), 'utf8'));
assert(said.every(t => source.includes(t) || t === 'the purple elephant keeps dancing on the roof'), 'mutate 0 must repeat what it knows');
assert(said.includes('the purple elephant keeps dancing on the roof') && said.some(t => source.includes(t)));
for (let i = 0; i < 5; i++) console.log('utter:', r.utter(P).text);
{ const e = new Reservoir({ n: 50 }); assert(e.empty && !e.utter(P).text, 'an empty memory is silent'); e.learn('one phrase is enough', P); assert.equal(e.utter({ ...P, mutate: 0 }).text, 'one phrase is enough'); e.setSource('A file.'); e.setSource(''); assert(e.empty && e.W.every(w => w === 0), 'forgets all'); }
time('relearn', () => r.relearn({ feedback: 1.1, leak: .5 }));
assert.equal(r.mutate('', P).text, '');
for (let i = 0; i < 300; i++) { const o = r.mutate('a b c', { ...P, mutate: 1, temp: .3 }, [[1, 1, 1]]); assert(o.text.split(' ').every(Boolean)); }
for (const f of [.5, 1.4]) { const t = r.dream(10, { ...P, feedback: f }).text; assert(t.length > 5); console.log(`feedback ${f}: ${t}`); }
console.log('ok');
