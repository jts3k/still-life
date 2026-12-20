// Runs in Max's [js]. Writes the mouth track that node.script sends into the buffer~ that gen~ reads,
// then tells gen~ how long it is and sets it off.
autowatch = 1;
outlets = 2;                                  // 0: start, 1: message for gen~

var name = jsarguments[1], buf = null;

function loadbang() { outlet(1, "ctl", name); }      // tells gen~ which buffer~ to read; the name is different in every Live device

function track(channel, frame) {              // then the values, for that channel from that frame on
  if (!buf) buf = new Buffer(name);
  buf.poke(channel, frame, arrayfromargs(arguments).slice(2));
}
function start(frames) { outlet(1, "frames", frames); outlet(0, "bang"); }
