"""Builds StillVoice.maxpat (Max) and StillVoice.amxd (Max for Live audio effect),
and StillVoice.zip, which holds everything a collaborator needs.

    python tools/build.py            # after changing lib/params.json or this layout
    python tools/build.py --test DIR # also writes selftest.maxpat: plays DIR/in.wav, records DIR/out.wav, no mic or speakers,
                                     # and selftest.amxd: the Live device with the volume down

Only needed to change the patch. Using it needs no Python. Edits made in Max are lost on a rebuild.
"""
import json
import struct
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PARAMS = json.loads((ROOT / "lib/params.json").read_text(encoding="utf-8"))
W, H = 858, 168
BUF, MOUTH = "---stillvoice", "---stillmouth"          # Live makes '---' unique per device
GEN = (ROOT / "lib/formant.genexpr").read_text(encoding="utf-8")


class Patch:
    def __init__(self):
        self.boxes, self.lines, self.n = [], [], 0

    def box(self, cls, at, size=(60, 22), ins=1, outs=1, show=None, **kw):
        self.n += 1
        b = {"id": f"obj-{self.n}", "maxclass": cls, "numinlets": ins, "numoutlets": outs,
             "outlettype": kw.pop("types", [""] * outs), "patching_rect": [*at, *size], **kw}
        if show:
            b |= {"presentation": 1, "presentation_rect": list(show)}
        self.boxes.append({"box": b})
        return b["id"]

    def obj(self, text, at, ins=1, outs=1, types=None, w=None):
        return self.box("newobj", at, (w or max(40, 7 * len(text) + 12), 22), ins, outs, text=text, types=types or [""] * outs)

    def msg(self, text, at):
        return self.box("message", at, (max(40, 6 * len(text) + 16), 22), 2, 1, text=text)

    def wire(self, a, b, out=0, inn=0):
        self.lines.append({"patchline": {"source": [a, out], "destination": [b, inn]}})

    def chain(self, *ids):
        for a, b in zip(ids, ids[1:]):
            self.wire(a, b)

    def section(self, title, text, at, size):
        """A titled panel behind one part of the patch."""
        self.box("comment", (at[0] + 12, at[1] + 8), (size[0] - 24, 24), 1, 0, text=title, fontsize=15., fontface=1, types=[])
        self.box("comment", (at[0] + 12, at[1] + 32), (size[0] - 24, 20), 1, 0, text=text, types=[])
        self.box("panel", at, size, 1, 0, types=[], background=1, mode=0, bgcolor=[.86, .87, .84, 1], rounded=8, ignoreclick=1)

    def param(self, cls, at, show, name, label, ptype, lo=0, hi=1, init=0, unit=1, enum=None, hint="", curve=1, **kw):
        v = {"parameter_longname": name, "parameter_shortname": label, "parameter_type": ptype, "parameter_mmin": lo, "parameter_mmax": hi,
             "parameter_initial_enable": 1, "parameter_initial": [init], "parameter_modmode": 0, "parameter_unitstyle": unit, "parameter_exponent": float(curve)}
        if enum:
            v["parameter_enum"] = enum
        outs = {"live.menu": 3, "live.dial": 2, "live.numbox": 2, "live.text": 2, "live.toggle": 1}[cls]
        return self.box(cls, at, show[2:], 1, outs, show, parameter_enable=1, varname=name, annotation=hint, annotation_name=label,
                        saved_attribute_attributes={"valueof": v}, **kw)

    def gen(self, code, at):
        g = Patch()
        start = g.obj("in 1", (30, 10), 0)
        box = g.box("codebox", (30, 50), (760, 700), 1, 2, code=code.replace("\n", "\r\n"), fontface=0, fontname="<Monospaced>", fontsize=12.)
        g.wire(start, box)
        for i in (0, 1):
            g.wire(box, g.obj(f"out {i + 1}", (30 + 742 * i, 770), 1, 0), i)
        sub = json.loads(g.dump(False))["patcher"] | {"classnamespace": "dsp.gen", "openinpresentation": 0, "rect": [100., 100., 850., 850.]}
        return self.box("newobj", at, (200, 22), 1, 2, text="gen~", types=["signal", "signal"], patcher=sub)

    def button(self, at, show, name, label, hint=""):
        b = {"parameter_longname": name, "parameter_shortname": label, "parameter_type": 2, "parameter_mmax": 1,
             "parameter_enum": ["off", "on"], "parameter_modmode": 0, "parameter_invisible": 2}
        return self.box("live.text", at, (100, 18), 1, 2, show, text=label, texton=label, mode=0, parameter_enable=1, varname=name,
                        annotation=hint, annotation_name=label, saved_attribute_attributes={"valueof": b})

    def label(self, text, show, at, size=10., face=0, lines=1):
        return self.box("live.comment", at, (min(show[2], 160), show[3]), 1, 0, show, text=text, textjustification=0, fontsize=size, fontface=face, types=[])

    def dump(self, device):
        p = {"fileversion": 1, "appversion": {"major": 8, "minor": 6, "revision": 0, "architecture": "x64", "modernui": 1},
             "classnamespace": "box", "rect": [60., 80., 1460., 900.], "openinpresentation": 1, "default_fontsize": 12., "default_fontface": 0,
             "default_fontname": "Arial", "gridonopen": 1, "gridsize": [15., 15.], "boxes": self.boxes, "lines": self.lines,
             "dependency_cache": [], "autosave": 0}
        if device:
            p |= {"devicewidth": float(W), "openrect": [0., 0., float(W), float(H)]}
        else:
            p["rect"] = [80., 100., W + 110., H + 130.]
        return json.dumps({"patcher": p}, indent=1, ensure_ascii=False)


def build(kind, test=None, volume=0):
    """kind: 'max' | 'live' | 'test'

    Boxes sit under the outlet that feeds them, so cables run straight down. Anything that leaves its section
    travels by send and receive:
      ---node    messages for the script          ---mouth   the script's mouth track, for the synth
      ---param   dials only the script needs      ---synth   dials the synth needs too
      ---ui      what the script asks of the dials ---heard, ---said, ---status   text to show
      ---ready   the script has started
    """
    p = Patch()
    live = kind == "live"

    # ---- 1 listen ----
    p.section("1  Listen", "Audio in, to 16 kHz chunks for the script", (20, 20), (350, 560))
    if live:
        src = p.obj("plugin~", (40, 90), 2, 2, ["signal", "signal"])
    elif kind == "max":
        src = p.obj("adc~ 1", (40, 90), 1, 1, ["signal"])
        p.box("comment", (110, 90), (200, 20), 1, 0, text="change the 1 for another input", types=[])
    else:
        src = p.obj("sfplay~ 1", (40, 90), 2, 2, ["signal", "bang"])
    gain = p.obj("*~ 0.5" if live else "*~ 1.", (40, 130), 2, 1, ["signal"])
    p.wire(src, gain)
    if live:
        p.wire(src, gain, 1)
    meter = p.box("live.meter~", (180, 160), (10, 60), 1, 1, (134, 30, 8, 130), types=["float"])
    p.wire(gain, meter)
    lp1, lp2 = (p.obj("lores~ 6500 0.3", (40, y), 3, 1, ["signal"]) for y in (180, 220))
    ring = p.obj(f"record~ {BUF} @loop 1", (40, 290), 3, 1, ["signal"])
    p.wire(p.obj("loadmess 1", (180, 250)), ring)
    snap = p.obj("snapshot~ 40", (40, 330), 2, 1, ["float"])
    p.chain(gain, lp1, lp2, ring, snap, p.obj(f"js still-voice-ear.js {BUF}", (40, 370)), p.obj("s ---node", (40, 410), 1, 0))
    p.obj(f"buffer~ {BUF} 4000", (40, 480), 1, 2, ["float", "bang"])

    # ---- 2 mind ----
    p.section("2  Mind", "The script transcribes, learns and decides what to say. The gate opens once it has started", (390, 20), (690, 560))
    gate = p.obj("gate", (410, 220), 2, 1, w=138)
    p.chain(p.obj("r ---ready", (410, 90), 0), p.obj("t 1", (410, 130), 1, 1, ["int"]), gate)
    pre = p.obj("prepend param", (530, 130))
    for name, x in (("param", 530), ("synth", 640)):
        p.wire(p.obj(f"r ---{name}", (x, 90), 0), pre)
    p.wire(pre, gate, 0, 1)
    p.wire(p.obj("r ---node", (660, 160), 0), gate, 0, 1)
    script = p.obj("node.script still-voice.js @autostart 1 @watch 0", (410, 290), 1, 2)
    outs = ["mouth", "heard", "partial", "said", "status", "ui", "ready"]
    route = p.obj("route " + " ".join(outs), (410, 360), 1, 8, w=648)
    p.chain(gate, script, route)
    for i, name in enumerate(outs):
        if name != "partial":
            s = p.obj(f"s ---{name}", (410 + 90 * i, 430), 1, 0)
        p.wire(route, s, i)                                   # partial joins heard

    # ---- 3 speak ----
    p.section("3  Speak", "The formant synth, live in gen~. Double-click it for the code", (1100, 20), (340, 560))
    mouth = p.obj(f"js still-voice-mouth.js {MOUTH}", (1120, 130), 1, 2)
    p.wire(p.obj("r ---mouth", (1120, 90), 0), mouth)
    start = p.obj("click~", (1120, 180), 1, 1, ["signal"])
    synth = p.gen(GEN, (1120, 290))
    p.chain(mouth, start, synth)
    p.wire(mouth, synth, 1)
    p.wire(p.obj("r ---synth", (1260, 245), 0), synth)
    edge = p.obj("edge~", (1302, 330), 1, 2, ["bang", "bang"], w=60)
    done = p.msg("done", (1344, 370))
    p.wire(synth, edge, 1); p.wire(edge, done, 1); p.wire(done, p.obj("s ---node", (1344, 410), 1, 0))
    if kind != "test":
        dst = p.obj("plugout~" if live else "dac~", (1120, 430), 2, 2 if live else 0, ["signal", "signal"] if live else [], w=68)
        p.wire(synth, dst); p.wire(synth, dst, 0, 1)
    p.obj(f"buffer~ {MOUTH} 1000 10", (1120, 480), 1, 2, ["float", "bang"], w=205)
    if kind == "max":
        p.box("ezdac~", (1380, 480), (45, 45), 2, 0, (832, 3, 18, 18), types=[])

    # ---- 4 controls: one column each, from the script (OSC) through the dial to the script or the synth ----
    p.section("4  Controls", "One column per dial. The script answers /voice/... OSC here and asks for every value when it starts", (20, 600), (1420, 570))
    place = {"listen": (8, 30, 118, 18), "hearself": (8, 52, 118, 18), "speak": (764, 30, 86, 18), "freeze": (764, 52, 86, 18), "volume": (764, 86, 44, 48)}
    count = {386: 0, 580: 0}; column = [0, 0]
    for d in PARAMS:
        gen = "gen" in d                                      # upper row for the script, lower row for the synth
        x, y = 35 + 128 * column[gen], 670 + 250 * gen; column[gen] += 1
        init = volume if d["name"] == "volume" else d["init"]
        if d.get("toggle"):
            box = p.param("live.text", (x, y + 90), place[d["name"]], d["label"], d["label"], 2, init=d["init"], enum=["off", "on"], hint=d["hint"],
                          text=d["label"], texton=d["label"], mode=1)
        else:
            if d["name"] in place:
                show = place[d["name"]]
            else:
                left = 580 if gen else 386
                show = (left + 44 * (count[left] % 4), 24 + 62 * (count[left] // 4), 44, 48); count[left] += 1
            box = p.param("live.dial", (x, y + 75), show, d["label"], d["label"], 0, d["min"], d["max"], init,
                          d.get("unit", 1), hint=d["hint"], curve=d.get("curve", 1))
        p.chain(p.obj("r ---ui", (x, y), 0), p.obj(f"route {d['name']}", (x, y + 35), 1, 2), box,
                p.obj(f"prepend {d['name']}", (x, y + 140)), p.obj("s ---synth" if gen else "s ---param", (x, y + 175), 1, 0))

    # ---- 5 text ----
    p.section("5  Text", "What it heard, what it says, and a box to type in", (20, 1190), (790, 250))
    for name, x, show, color in (("heard", 40, (150, 24, 222, 38), [.1, .1, .1, 1]), ("said", 240, (150, 82, 222, 54), [.75, .16, .08, 1])):
        c = p.box("comment", (x, 1340), (190, 54), 1, 0, show, text="", linecount=3, fontsize=10.5, types=[], bgcolor=[.93, .94, .92, 1], textcolor=color)
        p.chain(p.obj(f"r ---{name}", (x, 1260), 0), p.obj("prepend set", (x, 1300)), c)
    p.chain(p.obj("r ---status", (440, 1260), 0), p.obj("prepend set", (440, 1300)), p.label("starting…", (386, 148, 464, 16), (440, 1340)))
    entry = p.box("textedit", (620, 1260), (168, 20), 1, 4, (150, 142, 222, 20), text="type here + Enter", keymode=1, fontsize=10.5, lines=1,
                  types=["", "int", "", ""], parameter_enable=0)
    p.chain(entry, p.obj("route text", (620, 1300), 1, 2), p.obj("prepend text", (620, 1340)), p.obj("s ---node", (620, 1380), 1, 0))

    # ---- 6 buttons and OSC ----
    p.section("6  Buttons", "Messages to the script", (830, 1190), (330, 250))
    for i, (label, text, hint) in enumerate((("Relearn", "relearn", "Rebuild the memory at the current Feedback and Leak."),
                                             ("Forget all", "reset", "Empty the memory: the text file and everything it has heard."))):
        x = 840 + 106 * i
        p.chain(p.button((x, 1260), (8, 96 + 22 * i, 118, 18), {"reset": "Reset"}.get(text, label), label, hint), p.msg(text, (x, 1300)), p.obj("s ---node", (x, 1340), 1, 0))
    p.chain(p.button((1052, 1260), (8, 140, 118, 18), "Source", "Source text…", "Learn from another .txt file."), p.obj("opendialog TEXT", (1052, 1300), 1, 2, ["", "bang"], w=102),
            p.obj("prepend source", (1052, 1340), w=100), p.obj("s ---node", (1052, 1380), 1, 0))
    p.section("7  OSC", "The script asks for the ports. 0 = off", (1175, 1190), (265, 250))
    port = 9530 if kind == "test" else 9020                   # so a test never talks to a device in use
    for text, x in ((f"oscin {port}", 1187), (f"oscout 127.0.0.1 {port + 1}", 1285)):
        p.chain(p.obj("r ---ui", (x, 1260), 0), p.obj("route osc", (x, 1295), 1, 2), p.msg(text, (x, 1330)), p.obj("s ---node", (x, 1370), 1, 0))

    # ---- words on the front ----
    for i, (text, show, size, face) in enumerate((("still, voice", (8, 6, 90, 18), 11., 1), ("Heard", (150, 8, 60, 16), 10., 0), ("Said", (150, 66, 60, 16), 10., 0),
                                                  ("Memory", (386, 5, 80, 16), 10., 1), ("Voice", (580, 5, 80, 16), 10., 1), *([("audio on/off", (764, 5, 66, 16), 10., 0)] if kind == "max" else []))):
        p.label(text, show, (40 + 110 * i, 1460), size, face)

    if kind == "test":
        lb, dl = p.obj("loadbang", (40, 1520)), p.obj("delay 12000", (40, 1550), 2)
        p.wire(lb, dl); p.wire(lb, p.msg("; dsp setdriver ad_directsound, ; dsp start", (200, 1550)))
        go, ro = p.msg(f'open "{test}/in.wav", 1', (40, 1600)), p.msg(f'open "{test}/out.wav", 1', (40, 1630))
        rec, sd, stop = p.obj("sfrecord~ 1", (600, 1630), 1, 1, ["signal"]), p.obj("delay 30000", (500, 1550), 2), p.msg("0", (500, 1600))
        p.chain(dl, go, src); p.chain(dl, ro, rec); p.chain(dl, sd, stop, rec); p.wire(synth, rec)
    return p


def amxd(text):
    body = text.encode("utf-8") + b"\n\0"
    return b"ampf" + struct.pack("<I", 4) + b"aaaa" + b"meta" + struct.pack("<II", 4, 0) + b"ptch" + struct.pack("<I", len(body)) + body


if __name__ == "__main__":
    (ROOT / "StillVoice.maxpat").write_text(build("max").dump(False), encoding="utf-8", newline="\n")
    (ROOT / "StillVoice.amxd").write_bytes(amxd(build("live").dump(True)))
    with zipfile.ZipFile(ROOT / "StillVoice.zip", "w", zipfile.ZIP_DEFLATED) as z:     # what to send to collaborators
        for f in ["StillVoice.maxpat", "StillVoice.amxd", "still-voice.js", "still-voice-ear.js", "still-voice-mouth.js", "source.txt", "README.md",
                  *(f"lib/{q.name}" for q in sorted((ROOT / "lib").iterdir()))]:
            z.write(ROOT / f, f"StillVoice/{f}")
    if "--test" in sys.argv:
        d = Path(sys.argv[sys.argv.index("--test") + 1]).resolve()
        (ROOT / "selftest.maxpat").write_text(build("test", d.as_posix()).dump(False), encoding="utf-8", newline="\n")
        (ROOT / "selftest.amxd").write_bytes(amxd(build("live", volume=-60).dump(True)))
    print("built")
