// Ears: streaming speech to text, sherpa-onnx on the CPU.
'use strict';
const path = require('path');
const { MODULES, MODELS, models } = require('./setup');

const RATE = 16000, RECENT = 75;       // 75 blocks of 40 ms = 3 s
let lib = null;
const sherpa = () => lib || (lib = require(path.join(MODULES, 'sherpa-onnx-node')));

class Ears {
  // onPartial(text), onPhrase(text). recent: the last seconds of sound as [level, brightness, onset], 0..1
  constructor({ onPartial, onPhrase }) {
    this.onPartial = onPartial; this.onPhrase = onPhrase;
    const d = path.join(MODELS, models.ears.dir) + path.sep;
    this.rec = new (sherpa().OnlineRecognizer)({
      featConfig: { sampleRate: RATE, featureDim: 80 },
      modelConfig: {
        transducer: { encoder: d + 'encoder.onnx', decoder: d + 'decoder.onnx', joiner: d + 'joiner.onnx' },
        tokens: d + 'tokens.txt', numThreads: 2, provider: 'cpu',
      },
      decodingMethod: 'greedy_search', enableEndpoint: false,   // phrases are ended below
    });
    this.pause = .6; this.maxPhrase = 10;
    this.level = 0; this.recent = []; this.restart();
  }

  restart() {
    this.stream = this.rec.createStream();
    this.text = ''; this.quiet = 0; this.length = 0;
    this._feed(new Float32Array(RATE * .3));                    // lead-in, or the first word can be lost
  }

  _feed(samples) {
    this.stream.acceptWaveform({ samples, sampleRate: RATE });
    while (this.rec.isReady(this.stream)) this.rec.decode(this.stream);
  }

  hear(samples) {
    this._features(samples);
    this._feed(samples);
    const sec = samples.length / RATE, text = this.rec.getResult(this.stream).text.trim();
    if (text !== this.text) { this.text = text; this.quiet = 0; this.onPartial(text); } else this.quiet += sec;
    if (!text) { if (this.quiet > 20) this.restart(); return; }
    this.length += sec;
    if (this.quiet >= this.pause + .3 || this.length >= this.maxPhrase) {   // the model runs about 0.3 s behind the voice
      this._feed(new Float32Array(RATE * .5));                  // flush the last word
      const final = this.rec.getResult(this.stream).text.trim();
      this.restart(); this.onPhrase(final);
    }
  }

  // level, brightness (zero crossings), onset; each 0..1, like the prototype's three meters
  _features(s) {
    let e = 0, z = 0; for (let i = 0; i < s.length; i++) { e += s[i] * s[i]; if (i && (s[i] >= 0) !== (s[i - 1] >= 0)) z++; }
    const db = 10 * Math.log10(e / s.length + 1e-9);
    const level = Math.min(1, Math.max(0, (db + 45) / 35));     // -45 dB is silence, -10 dB is a shout
    const bright = Math.min(1, z / s.length * 4) * Math.min(1, level * 3), onset = Math.min(1, Math.max(0, level - this.level) * 3);
    this.level = level; this.recent.push([level, bright, onset]); if (this.recent.length > RECENT) this.recent.shift();
  }
}

module.exports = { Ears, RATE };
