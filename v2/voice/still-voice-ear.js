// Runs in Max's [js]. Reads the ring buffer that [record~] fills, resamples to 16 kHz and
// hands int16 chunks to node.script, which has no audio access of its own.
// Input: record~'s sync position (0..1), sampled by [snapshot~ 40].
autowatch = 1;
outlets = 1;

var name = jsarguments[1], buf = null, last = -1, carry = 0, phase = 0, pending = [];
var CHUNK = 640; // 40 ms at 16 kHz

function msg_float(p) {
  if (!buf) buf = new Buffer(name);
  var frames = buf.framecount();
  if (frames < 1) { buf = null; return; }
  var rate = frames / buf.length() * 1000, step = rate / 16000;
  var now = Math.floor(p * frames) % frames;
  if (last < 0) { last = now; return; }
  var n = (now - last + frames) % frames;
  if (n < 64) return;
  if (n > frames / 2) { last = now; return; }            // fell far behind (Max was busy): skip ahead
  var first = Math.min(n, frames - last);
  var s = [carry].concat(buf.peek(1, last, first));       // carry: the previous block's last sample
  if (first < n) s = s.concat(buf.peek(1, 0, n - first));
  last = now; carry = s[n];
  while (phase < n) {
    var i = Math.floor(phase), f = phase - i, v = s[i] * (1 - f) + s[i + 1] * f;
    pending.push(Math.round(Math.max(-1, Math.min(1, v)) * 32767));
    phase += step;
  }
  phase -= n;
  while (pending.length >= CHUNK) outlet(0, ["audio"].concat(pending.splice(0, CHUNK)));
}
function msg_int(p) { msg_float(p); }
