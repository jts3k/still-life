// The small part of OSC this needs: messages and bundles with s, i, f, d, T and F arguments.
'use strict';
const pad = n => (n + 3) & ~3;
const str = s => { const b = Buffer.from(String(s), 'utf8'), o = Buffer.alloc(pad(b.length + 1)); b.copy(o); return o; };

function encode(address, ...args) {
  let tags = ','; const parts = [];
  for (const a of args) {
    if (typeof a === 'number') { const b = Buffer.alloc(4); if (Number.isInteger(a)) { tags += 'i'; b.writeInt32BE(a); } else { tags += 'f'; b.writeFloatBE(a); } parts.push(b); }
    else { tags += 's'; parts.push(str(a)); }
  }
  return Buffer.concat([str(address), str(tags), ...parts]);
}

function decode(buf) {                      // -> [[address, args], ...]; throws on malformed packets
  let p = 0;
  const s = () => { const e = buf.indexOf(0, p); if (e < 0) throw new Error('bad OSC string'); const v = buf.toString('utf8', p, e); p = pad(e + 1); return v; };
  const address = s();
  if (address === '#bundle') {
    const out = []; p = 16;
    while (p + 4 <= buf.length) { const n = buf.readInt32BE(p); p += 4; if (n <= 0 || p + n > buf.length) throw new Error('bad OSC bundle'); out.push(...decode(buf.subarray(p, p + n))); p += n; }
    return out;
  }
  const args = [];
  if (p < buf.length) for (const t of s().slice(1)) {
    if (t === 's' || t === 'S') args.push(s());
    else if (t === 'i') { args.push(buf.readInt32BE(p)); p += 4; }
    else if (t === 'f') { args.push(buf.readFloatBE(p)); p += 4; }
    else if (t === 'd') { args.push(buf.readDoubleBE(p)); p += 8; }
    else if (t === 'T' || t === 'F') args.push(t === 'T' ? 1 : 0);
    else throw new Error('unsupported OSC type ' + t);
  }
  return [[address, args]];
}
module.exports = { encode, decode };
