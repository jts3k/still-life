"""Build (or rebuild) the still, life v2 network. One component per step under /project1.

Usage: save an empty project as v2/td/still_life_v2.toe, then in the Textport:

    exec(open(project.folder + '/../scripts/td/build.py').read())

Re-running rebuilds only the components listed in STEPS and keeps their custom-parameter
values (and anything in KEEP_PARS) so your tweaks survive. Parameter writes go through setp(),
which records a problem instead of crashing if a name differs in this TD build. Any problems
are printed at the end.

Paths: v2 code lives in v2/scripts (package `sl2`); v1 code stays importable from scripts/
(`from shared import esn`) for when we want to borrow something.
"""
import os
import sys

PROBLEMS = []


def find_v2():
    d = os.path.abspath(project.folder)  # noqa: F821
    for _ in range(4):
        if os.path.isfile(os.path.join(d, "scripts", "td", "build.py")) and os.path.isdir(os.path.join(d, "scripts", "sl2")):
            return d
        d = os.path.dirname(d)
    raise RuntimeError("could not find v2/ (with scripts/sl2) above " + project.folder)  # noqa: F821


V2 = find_v2()
REPO = os.path.dirname(V2)
for _p in (os.path.join(V2, "scripts"), os.path.join(REPO, "scripts")):
    if _p not in sys.path:
        sys.path.insert(0, _p)
for _m in [m for m in sys.modules if m.startswith("sl2.") and m != "sl2.launcher"]:
    del sys.modules[_m]          # pick up edits on rebuild (launcher stays: it holds the running process)


# --- helpers (same idea as v1's build_network.py) -------------------------------------------

def setp(o, name, value, expr=False):
    try:
        p = getattr(o.par, name)
        if p is None:
            raise AttributeError(name)
        if expr:
            p.expr = value
        else:
            p.val = value
    except Exception as e:  # noqa: BLE001
        PROBLEMS.append(f"{o.path}.par.{name} = {value!r}: {e}")


def setp_any(o, names, value, label_hint=None, expr=False):
    """Set the first parameter that exists among `names`, else one whose label contains label_hint."""
    cands = [getattr(o.par, n, None) for n in names]
    if label_hint:
        cands += [p for p in o.pars() if label_hint.lower() in p.label.lower() and not p.isPulse]
    for p in cands:
        if p is None:
            continue
        try:
            if expr:
                p.expr = value
            else:
                p.val = value
            return p.name
        except Exception:  # noqa: BLE001
            pass
    PROBLEMS.append(f"{o.path}: none of {names} (label ~{label_hint!r}) took {value!r}; "
                    f"pars: {', '.join(p.name for p in o.pars())}")
    return None


def make(parent, optype, name, x=0, y=0, comment=None):
    o = parent.create(optype, name)
    o.nodeX, o.nodeY = x, y
    if comment:
        o.comment = comment
    return o


def fresh_comp(name, x=0, y=0):
    """Destroy and recreate /project1/<name>, returning (comp, saved custom-par values)."""
    proj = op("/project1")  # noqa: F821
    old = proj.op(name)
    keep = {}
    if old is not None:
        keep = {p.name: p.eval() for p in old.customPars if not p.isPulse}
        x, y = old.nodeX, old.nodeY
        old.destroy()
    c = make(proj, baseCOMP, name, x, y)  # noqa: F821
    return c, keep


def restore(comp, keep):
    for n, v in keep.items():
        p = getattr(comp.par, n, None)
        if p is not None:
            try:
                p.val = v
            except Exception:  # noqa: BLE001
                pass


# --- step 1: FourEyes input -----------------------------------------------------------------

def build_foureyes():
    """NDI from FourEyes -> rotated upright -> clean outputs, plus a depth 'near slice'.

    Outputs (what later steps read):  main_out (colour/effect),  depth_out (grey, white = near),
    near_out (white where something is closer than the Nearslice level).
    """
    c, keep = fresh_comp("foureyes", 0, 0)
    c.comment = "Step 1: FourEyes NDI input. Custom pars: Rotate, Nearslice, Softness."

    pg = c.appendCustomPage("FourEyes")
    rot = pg.appendMenu("Rotate", label="Rotate (deg)")[0]
    rot.menuNames = ["0", "90", "180", "270"]
    rot.menuLabels = ["0", "90", "180", "270"]
    rot.default = "0"
    rot.val = "0"
    ns = pg.appendFloat("Nearslice", label="Near slice level")[0]
    ns.normMin, ns.normMax, ns.default, ns.val = 0, 1, 0.6, 0.6
    so = pg.appendFloat("Softness", label="Slice softness")[0]
    so.normMin, so.normMax, so.default, so.val = 0, 0.3, 0.05, 0.05
    restore(c, keep)

    # Flip TOP: flop transposes x/y; with one flip that is a 90-degree rotation.
    R = "int(parent().par.Rotate.eval())"
    flop_e = f"1 if {R} in (90, 270) else 0"
    flipx_e = f"1 if {R} in (90, 180) else 0"
    flipy_e = f"1 if {R} in (180, 270) else 0"

    outs = {}
    for i, stream in enumerate(("main", "depth")):
        y = -200 * i
        nin = make(c, ndiinTOP, f"ndi_{stream}", 0, y,  # noqa: F821
                   comment=f"FOUREYES ({stream}). 1152x648, about 8-10 fps from the Pi.")
        setp_any(nin, ["name", "sourcename", "source"], f"FOUREYES ({stream})", label_hint="source")
        flip = make(c, flipTOP, f"rot_{stream}", 200, y)  # noqa: F821
        flip.inputConnectors[0].connect(nin)
        setp_any(flip, ["flop"], flop_e, expr=True)
        setp_any(flip, ["flipx"], flipx_e, expr=True)
        setp_any(flip, ["flipy"], flipy_e, expr=True)
        out = make(c, nullTOP, f"{stream}_out", 400, y)  # noqa: F821
        out.inputConnectors[0].connect(flip)
        out.viewer = True
        outs[stream] = out
        info = make(c, infoCHOP, f"info_{stream}", 0, y - 100,  # noqa: F821
                    comment="Look at what NDI In reports (resolution, frame counts...).")
        setp(info, "op", nin.name)

    # Depth near slice: depth is white = near, so 'greater than level' keeps what is close.
    th = make(c, thresholdTOP, "near_slice", 600, -200,  # noqa: F821
              comment="White where depth > Nearslice (i.e. nearer). This is a crude body mask.")
    th.inputConnectors[0].connect(outs["depth"])
    setp_any(th, ["comparator"], "greater")
    setp_any(th, ["threshold"], "parent().par.Nearslice", expr=True)
    setp_any(th, ["soften"], "1", expr=True)
    setp_any(th, ["softenwidth", "softness"], "parent().par.Softness", expr=True, label_hint="soft")
    near = make(c, nullTOP, "near_out", 800, -200)  # noqa: F821
    near.inputConnectors[0].connect(th)
    near.viewer = True

    # Quad: the four rectified views (TL TR / BL BR, each 576x324). NOT rotated: refocus works
    # in the rig's own coordinates, so rotate after refocusing.
    nq = make(c, ndiinTOP, "ndi_quad", 0, -450,  # noqa: F821
              comment="FOUREYES (quad): 4 rectified views, physical layout TL TR / BL BR.")
    setp_any(nq, ["name", "sourcename", "source"], "FOUREYES (quad)", label_hint="source")
    qout = make(c, nullTOP, "quad_out", 400, -450)  # noqa: F821
    qout.inputConnectors[0].connect(nq)
    qout.viewer = True

    for name, o, x in (("main", outs["main"], 600), ("depth", outs["depth"], 1000),
                       ("near", near, 1000), ("quad", qout, 600)):
        oo = make(c, outTOP, name, x, o.nodeY)  # noqa: F821
        oo.inputConnectors[0].connect(o)

    # Make sure the camera is actually sending (its NDI senders default to off).
    try:
        from sl2 import foureyes as fe
        turned = fe.ensure_streams(STREAMS)
        print("FourEyes:", fe.summary(), f"(switched on: {turned})" if turned else "")
    except Exception as e:  # noqa: BLE001
        PROBLEMS.append(f"FourEyes API not reachable ({e}); NDI may be off. Check the camera/network.")
    return c


# --- step 2: refocus (synthetic aperture from the 4 views) -----------------------------------

def build_refocus():
    """quad -> 4 crops -> each shifted by offset/Focus -> averaged. Things at Focus metres line up.

    Built from plain TOPs so every stage is visible: crop_XX is the raw view, shift_XX is that
    view moved so the focus plane lines up with TL. ghost_out is the result, already rotated.
    """
    from sl2 import rig
    off = rig.offsets_frac()   # fractions of a tile, OpenCV axes (y down)

    c, keep = fresh_comp("refocus", 0, -300)
    c.comment = "Step 2: synthetic-aperture refocus. Custom pars: Focus (m), Auto, Ghost, Rotate."
    pg = c.appendCustomPage("Refocus")
    fo = pg.appendFloat("Focus", label="Focus distance (m)")[0]
    fo.min, fo.clampMin = 0.3, True
    fo.normMin, fo.normMax, fo.default, fo.val = 0.3, 8, 2.0, 2.0
    au = pg.appendToggle("Auto", label="Autofocus (step 3)")[0]
    au.default, au.val = False, False
    gh = pg.appendFloat("Ghost", label="Ghost (0 = TL only, 1 = all 4)")[0]
    gh.normMin, gh.normMax, gh.default, gh.val = 0, 1, 1.0, 1.0
    rot = pg.appendMenu("Rotate", label="Rotate (deg)")[0]
    rot.menuNames = rot.menuLabels = ["0", "90", "180", "270"]
    rot.default, rot.val = "0", "0"
    restore(c, keep)

    # focus distance in metres: the Focus knob, or step 3's tracked distance when Auto is on
    man = make(c, constantCHOP, "focus_manual", 0, -400)  # noqa: F821
    setp_any(man, ["const0name", "name0"], "focus")
    setp_any(man, ["const0value", "value0"], "parent().par.Focus.eval()", expr=True)
    aut = make(c, selectCHOP, "focus_auto", 0, -500)  # noqa: F821
    setp(aut, "chops", "../autofocus/focus_out")
    sw = make(c, switchCHOP, "focus_switch", 200, -450)  # noqa: F821
    sw.inputConnectors[0].connect(man)
    sw.inputConnectors[1].connect(aut)
    setp(sw, "index", "int(parent().par.Auto.eval())", expr=True)
    fnull = make(c, nullCHOP, "focus", 400, -450, comment="the focus distance in use (m)")  # noqa: F821
    fnull.inputConnectors[0].connect(sw)
    fnull.viewer = True
    F = "max(0.3, float(op('focus')['focus'] or 2))"     # 2 m if the channel is missing

    src = make(c, selectTOP, "quad_in", 0, 0, comment="the quad stream from step 1")  # noqa: F821
    setp(src, "top", "../foureyes/quad_out")

    # tile position in the quad (TD crop is fractions, bottom-left origin)
    boxes = {"TL": (0, .5, .5, 1), "TR": (.5, 1, .5, 1), "BL": (0, .5, 0, .5), "BR": (.5, 1, 0, .5)}
    shifted = {}
    for i, cam in enumerate(rig.CAMS):
        y = 150 - 100 * i
        cr = make(c, cropTOP, f"crop_{cam}", 200, y)  # noqa: F821
        cr.inputConnectors[0].connect(src)
        for par, v in zip(("cropleft", "cropright", "cropbottom", "croptop"), boxes[cam]):
            setp(cr, par, v)
        sh = make(c, transformTOP, f"shift_{cam}", 400, y)  # noqa: F821
        sh.inputConnectors[0].connect(cr)
        ox, oy = off[cam]
        # TD's y axis points up, OpenCV's down, hence -oy
        setp_any(sh, ["tx"], f"{ox:.6f} / {F}", expr=True)
        setp_any(sh, ["ty"], f"{-oy:.6f} / {F}", expr=True)
        setp_any(sh, ["extend"], "mirror")
        sh.comment = f"{cam}: shift = ({ox * rig.TILE[0]:.1f}, {oy * rig.TILE[1]:.1f}) px / Focus"
        shifted[cam] = sh

    def cross(name, a, b, amount, x, y):
        x_ = make(c, crossTOP, name, x, y)  # noqa: F821
        x_.inputConnectors[0].connect(a)
        x_.inputConnectors[1].connect(b)
        if isinstance(amount, str):
            setp(x_, "cross", amount, expr=True)
        else:
            setp(x_, "cross", amount)
        return x_

    top = cross("mean_top", shifted["TL"], shifted["TR"], 0.5, 600, 100)
    bot = cross("mean_bot", shifted["BL"], shifted["BR"], 0.5, 600, -100)
    mean = cross("mean4", top, bot, 0.5, 800, 0)
    mean.comment = "average of the 4 aligned views"
    ghost = cross("ghost", shifted["TL"], mean, "parent().par.Ghost.eval()", 1000, 0)

    R = "int(parent().par.Rotate.eval())"
    flip = make(c, flipTOP, "rot", 1200, 0)  # noqa: F821
    flip.inputConnectors[0].connect(ghost)
    setp_any(flip, ["flop"], f"1 if {R} in (90, 270) else 0", expr=True)
    setp_any(flip, ["flipx"], f"1 if {R} in (90, 180) else 0", expr=True)
    setp_any(flip, ["flipy"], f"1 if {R} in (180, 270) else 0", expr=True)
    out = make(c, nullTOP, "ghost_out", 1400, 0)  # noqa: F821
    out.inputConnectors[0].connect(flip)
    out.viewer = True
    o = make(c, outTOP, "out", 1600, 0)  # noqa: F821
    o.inputConnectors[0].connect(out)
    return c


# --- step 3: autofocus (distance of a tracked body) -------------------------------------------

AF_PORT = 9010      # scripts/services/pose_stereo.py sends here


def build_autofocus():
    """OSC from pose_stereo.py -> choose whose distance -> offset -> smooth -> focus_out (m).

    Turn on refocus's Auto toggle to use it.
    """
    c, keep = fresh_comp("autofocus", 0, -600)
    c.comment = "Step 3: focus follows a body. Needs the tracker running (step 4)."
    pg = c.appendCustomPage("Autofocus")
    ta = pg.appendMenu("Target", label="Focus on")[0]
    ta.menuNames = ["near", "z0", "z1"]
    ta.menuLabels = ["Nearest person", "Person 0", "Person 1"]
    ta.default, ta.val = "near", "near"
    sm = pg.appendFloat("Smooth", label="Smoothing (s)")[0]
    sm.min, sm.clampMin = 0, True
    sm.normMin, sm.normMax, sm.default, sm.val = 0, 3, 0.4, 0.4
    of = pg.appendFloat("Offset", label="Focus offset (m)")[0]
    of.normMin, of.normMax, of.default, of.val = -2, 2, 0.0, 0.0
    restore(c, keep)

    osc = make(c, oscinCHOP, "osc_in", 0, 0,  # noqa: F821
               comment="af/near, af/z0, af/z1 (m), af/seen0-1, af/x0-1, af/err (px), af/fps")
    setp(osc, "port", AF_PORT)
    osc.viewer = True
    sel = make(c, selectCHOP, "target", 200, 0, comment="whose distance we follow")  # noqa: F821
    sel.inputConnectors[0].connect(osc)
    setp(sel, "channames", "'*' + parent().par.Target.eval()", expr=True)
    setp(sel, "renamefrom", "*")
    setp(sel, "renameto", "focus")
    mt = make(c, mathCHOP, "offset", 400, 0,  # noqa: F821
              comment="+ focuses behind the body, - in front of it")
    mt.inputConnectors[0].connect(sel)
    setp(mt, "postoff", "parent().par.Offset.eval()", expr=True)
    lag = make(c, lagCHOP, "smooth", 600, 0, comment="hides landmark jitter; more = lazier focus")  # noqa: F821
    lag.inputConnectors[0].connect(mt)
    setp(lag, "lag1", "parent().par.Smooth.eval()", expr=True)
    setp(lag, "lag2", "parent().par.Smooth.eval()", expr=True)
    out = make(c, nullCHOP, "focus_out", 800, 0)  # noqa: F821
    out.inputConnectors[0].connect(lag)
    out.viewer = True
    return c


# --- step 4: tracker (starts pose_stereo.py; skeletons to the Regressor) ----------------------

SHIM_TRACKER = '''# generated by v2/scripts/td/build.py - do not edit; code lives in v2/scripts/td/tracker.py
def onPulse(par):
    op('tracker_py').module.on_pulse(par)
    return
'''


def build_tracker():
    """Start/stop buttons for scripts/services/pose_stereo.py, run from v2/.venv."""
    c, keep = fresh_comp("tracker", 0, -900)
    c.comment = "Step 4: runs the body tracker. Distances -> autofocus, skeletons -> Regressor."
    pg = c.appendCustomPage("Tracker")
    pg.appendPulse("Start", label="Start / restart")
    pg.appendPulse("Stop", label="Stop")
    st = pg.appendStr("Status", label="Status")[0]
    sh = pg.appendToggle("Show", label="Show camera window")[0]
    sh.default, sh.val = False, False
    mo = pg.appendMenu("Model", label="Model")[0]
    mo.menuNames, mo.menuLabels = ["full", "heavy"], ["Full (faster)", "Heavy (steadier)"]
    mo.default, mo.val = "full", "full"
    sk = pg.appendToggle("Skeleton", label="Send skeletons")[0]
    sk.default, sk.val = True, True
    ho = pg.appendStr("Skelhost", label="Skeleton host")[0]
    ho.default, ho.val = "127.0.0.1", "127.0.0.1"
    po = pg.appendInt("Skelport", label="Skeleton port")[0]
    po.default, po.val, po.normMin, po.normMax = 9999, 9999, 1024, 65535
    keep.pop("Status", None)
    restore(c, keep)

    code = make(c, textDAT, "tracker_py", 0, 0)  # noqa: F821
    setp(code, "file", os.path.relpath(os.path.join(V2, "scripts", "td", "tracker.py"),
                                       project.folder).replace("\\", "/"))  # noqa: F821
    setp(code, "syncfile", True)
    pe = make(c, parameterexecuteDAT, "tracker_exec", 200, 0)  # noqa: F821
    pe.text = SHIM_TRACKER
    setp(pe, "op", c)
    setp(pe, "pars", "Start Stop")
    setp(pe, "custom", True)
    setp(pe, "builtin", False)
    setp(pe, "valuechange", False)
    setp(pe, "onpulse", True)
    # absTime makes the status refresh about once a second while the parameters are visible
    st.expr = "me.op('tracker_py').module.status(int(absTime.seconds))"
    st.readOnly = True
    return c


# --- run ------------------------------------------------------------------------------------

STREAMS = ("quad",)          # FourEyes NDI senders the build makes sure are on
STEPS = [build_foureyes, build_refocus, build_autofocus, build_tracker]

for _step in STEPS:
    _step()
print(f"v2 build done ({', '.join(s.__name__ for s in STEPS)}).")
if PROBLEMS:
    print(f"{len(PROBLEMS)} problem(s):")
    for _p in PROBLEMS:
        print("  -", _p)
