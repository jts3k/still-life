// Fetches the speech library and the listening model into runtime/, once per computer. Versions and checksums are pinned in
// downloads.json. Needs no npm, Python or compiler: only fetch() and the system's own tar.
'use strict';
const fs = require('fs'), path = require('path'), crypto = require('crypto');
const { execFile } = require('child_process');
const { Readable, Transform } = require('stream'), { pipeline } = require('stream/promises');
const D = require('./downloads.json');

const RUNTIME = path.join(__dirname, '..', 'runtime');
const MODULES = path.join(RUNTIME, 'node_modules');
const MODELS = path.join(RUNTIME, 'models');

const platformPackage = () => `sherpa-onnx-${process.platform === 'win32' ? 'win' : process.platform}-${process.arch}`;

function items() {
  const npm = (label, name, version, integrity) => ({
    label, dest: path.join(MODULES, name), inner: 'package',
    url: `https://registry.npmjs.org/${name}/-/${name}-${version}.tgz`,
    algo: 'sha512', digest: integrity.replace('sha512-', ''), encoding: 'base64',
  });
  const lib = name => npm('speech library', name, D.library.version, D.library.packages[name]);
  const plat = platformPackage();
  if (!D.library.packages[plat]) throw new Error(`no speech library for ${process.platform} ${process.arch}`);
  const model = (key, label) => {
    const m = D.models[key];
    return { label, dest: path.join(MODELS, m.dir), inner: m.dir, url: m.url, algo: 'sha256', digest: m.sha256, encoding: 'hex' };
  };
  return [npm('voice', D.phonemes.name, D.phonemes.version, D.phonemes.integrity),       // first: small, and enough to start speaking
    lib('sherpa-onnx-node'), lib(plat), model('ears', 'listening model')];
}

const isReady = () => items().every(i => fs.existsSync(i.dest));

async function download(item, file, onProgress) {
  const res = await fetch(item.url);
  if (!res.ok) throw new Error(`${item.label}: server said ${res.status}`);
  const size = +res.headers.get('content-length') || 0, hash = crypto.createHash(item.algo);
  let got = 0;
  const count = new Transform({ transform(chunk, _, next) { hash.update(chunk); got += chunk.length; onProgress(got, size); next(null, chunk); } });
  await pipeline(Readable.fromWeb(res.body), count, fs.createWriteStream(file));
  if (hash.digest(item.encoding) !== item.digest) throw new Error(`${item.label}: checksum mismatch`);
}

function untar(file, dir) {
  const tar = process.platform === 'win32' ? path.join(process.env.SystemRoot || 'C:\\Windows', 'System32', 'tar.exe') : '/usr/bin/tar';
  return new Promise((ok, bad) => execFile(tar, ['-xf', file, '-C', dir], { windowsHide: true }, e => e ? bad(e) : ok()));
}

async function setup(status) {
  for (const item of items()) {
    if (fs.existsSync(item.dest)) continue;
    const tmp = path.join(RUNTIME, `tmp-${process.pid}-` + path.basename(item.dest)), file = path.join(tmp, 'archive');
    fs.rmSync(tmp, { recursive: true, force: true });
    fs.mkdirSync(tmp, { recursive: true });
    try {
      let last = 0;
      await download(item, file, (got, size) => {
        if (Date.now() - last < 300) return; last = Date.now();
        status(`downloading ${item.label} ${size ? Math.round(100 * got / size) + '%' : Math.round(got / 1e6) + ' MB'}`);
      });
      status(`unpacking ${item.label}`);
      await untar(file, tmp);
      fs.mkdirSync(path.dirname(item.dest), { recursive: true });
      if (!fs.existsSync(item.dest)) fs.renameSync(path.join(tmp, item.inner), item.dest);     // appears only when complete; another copy may have been first
    } finally { fs.rmSync(tmp, { recursive: true, force: true }); }
  }
}

module.exports = { setup, isReady, MODULES, MODELS, models: D.models };
