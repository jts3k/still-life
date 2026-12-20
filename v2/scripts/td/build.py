"""Build (or rebuild) the still, life v2 network. One component per step under /project1.

Usage: save an empty project as v2/td/still_life_v2.toe, then in the Textport:

    exec(open(project.folder + '/../scripts/td/build.py').read())

To (re)build just some steps and leave the rest of the network untouched:

    exec(open(project.folder + '/../scripts/td/build.py').read(), {**globals(), 'ONLY': ['bodies']})

Rebuilding a step deletes its component, including anything you added inside it or wired to it.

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
    near_out (white where something is closer than the Nearslice level),
    quad_out (the four rectified views; from the raw mosaic, rectified and colour matched here).
    """
    from sl2 import rig
    c, keep = fresh_comp("foureyes", 0, 0)
    c.comment = "Step 1: FourEyes NDI input. Custom pars: Rotate, Nearslice, Softness, Views, Colourmatch."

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
    vi = pg.appendMenu("Views", label="Four views from")[0]
    vi.menuNames = ["auto", "raw", "quad"]
    vi.menuLabels = ["Whichever is sending", "Raw (rectified here)", "Quad (rectified by the Pi)"]
    vi.default = vi.val = "auto"
    cm = pg.appendToggle("Colourmatch", label="Match the cameras' colours")[0]
    cm.default = cm.val = True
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

    # Quad: the four rectified views, TL TR / BL BR. NOT rotated: refocus works in the rig's own coordinates,
    # so rotate after refocusing. Two ways to get it:
    #   raw   the untouched mosaic (1152x648 per view), rectified and colour matched here. TD STREAM sends this.
    #   quad  already done by the Pi, at 576x324 per view. CAMERA sends this if its quad sender is on.
    nr = make(c, ndiinTOP, "ndi_raw", 0, -650,  # noqa: F821
              comment="FOUREYES (raw): the mosaic as the sensors deliver it, BL TL / TR BR.")
    setp_any(nr, ["name", "sourcename", "source"], "FOUREYES (raw)", label_hint="source")
    nq = make(c, ndiinTOP, "ndi_quad", 0, -450,  # noqa: F821
              comment="FOUREYES (quad): 4 views rectified by the Pi, TL TR / BL BR.")
    setp_any(nq, ["name", "sourcename", "source"], "FOUREYES (quad)", label_hint="source")
    dats = {n: glsl_dat(c, n, 200 + 200 * i, -1000) for i, n in enumerate(("rectify", "colour_gains", "colour_match"))}
    rect = glsl_top(c, "rectify", dats["rectify"], [nr], 200, -650,
                    {f"u{cam}_{n}": v for cam, u in rig.rectify_uniforms().items() for n, v in u.items()},
                    comment="lens distortion out, all four views onto one plane, sorted TL TR / BL BR")
    blank = make(c, constantTOP, "blank", 200, -800)  # noqa: F821
    for par, v in (("colorr", 0), ("colorg", 0), ("colorb", 0), ("alpha", 0), ("outputresolution", "custom"),
                   ("resolutionw", 4), ("resolutionh", 1), ("format", "rgba32float")):
        setp(blank, par, v)
    fb = make(c, feedbackTOP, "gains_before", 400, -800)  # noqa: F821
    fb.inputConnectors[0].connect(blank)
    gains = glsl_top(c, "colour_gains", dats["colour_gains"], [rect, fb], 600, -800,
                     {"uMix": ("1 - math.exp(-1 / (me.time.rate * 2.5))", 0, 0, 0)}, size=(4, 1),
                     comment="4 pixels: what makes TL, TR, BL, BR match TL")
    setp(fb, "top", "colour_gains")
    matched = glsl_top(c, "colour_match", dats["colour_match"], [rect, gains], 800, -650,
                       {"uOn": ("1 if parent().par.Colourmatch.eval() else 0", 0, 0, 0)},
                       comment="the Pi's quad, at full resolution")
    for g in (rect, matched):
        setp(g, "format", "rgba8fixed")
    for s_, y in (("raw", -800), ("quad", -550)):
        info = make(c, infoCHOP, f"info_{s_}", 0, y, comment=f"is FOUREYES ({s_}) arriving?")  # noqa: F821
        setp(info, "op", f"ndi_{s_}")
    pick = make(c, switchTOP, "pick_views", 1000, -450, comment="0 = the Pi's quad, 1 = ours from raw")  # noqa: F821
    pick.inputConnectors[0].connect(nq)
    pick.inputConnectors[1].connect(matched)
    setp(pick, "index", "{'raw': 1, 'quad': 0}.get(parent().par.Views.eval(), "
                        "0 if op('info_quad')['connected'] and not op('info_raw')['connected'] else 1)", expr=True)
    qout = make(c, nullTOP, "quad_out", 1200, -450)  # noqa: F821
    qout.inputConnectors[0].connect(pick)
    qout.viewer = True
    # The tracker gets its picture from here, not from the Pi: a second full-size stream from the Pi (about
    # 125 Mbps each) is more than Wi-Fi carries, and then both break up.
    small = make(c, resolutionTOP, "quad_small", 1400, -650)  # noqa: F821
    small.inputConnectors[0].connect(qout)
    setp(small, "outputresolution", "custom")
    setp(small, "resolutionw", rig.TILE[0] * 2)
    setp(small, "resolutionh", rig.TILE[1] * 2)
    send = make(c, ndioutTOP, "to_tracker", 1600, -650,  # noqa: F821
                comment="the quad for pose_stereo.py, inside this computer")
    send.inputConnectors[0].connect(small)
    setp_any(send, ["name", "sourcename"], "still_life quad", label_hint="source name")
    setp(send, "active", True)

    for name, o, x in (("main", outs["main"], 600), ("depth", outs["depth"], 1000),
                       ("near", near, 1000), ("quad", qout, 1400)):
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


# --- step 5: depth (metres per pixel from the quad, and a mask that is a slice of it) ------------

def glsl_dat(c, shader, x, y):
    """Text DAT synced to v2/scripts/td/glsl/<shader>.frag."""
    d = make(c, textDAT, f"{shader}_frag", x, y)  # noqa: F821
    setp(d, "file", os.path.relpath(os.path.join(V2, "scripts", "td", "glsl", shader + ".frag"),
                                    project.folder).replace("\\", "/"))  # noqa: F821
    setp(d, "syncfile", True)
    return d


def glsl_top(c, name, dat, inputs, x, y, uniforms=None, size=None, comment=None):
    """GLSL Multi TOP. uniforms: {name: (x, y, z, w)}; a string is an expression."""
    g = make(c, glslmultiTOP, name, x, y, comment)  # noqa: F821
    for d in list(g.docked):
        if d.name.endswith(("_pixel", "_compute")):
            d.destroy()          # the shader lives in our synced DAT
    for i, t in enumerate(inputs):
        g.inputConnectors[i].connect(t)
    setp(g, "pixeldat", dat.name)
    setp(g, "format", "rgba32float")
    setp(g, "inputextenduv", "hold")
    if size:
        setp(g, "outputresolution", "custom")
        setp(g, "resolutionw", size[0])
        setp(g, "resolutionh", size[1])
    if uniforms:
        g.seq.vec.numBlocks = len(uniforms)
        for i, (u, vals) in enumerate(uniforms.items()):
            setp(g, f"vec{i}name", u)
            for ax, v in zip("xyzw", vals):
                setp(g, f"vec{i}value{ax}", v, expr=isinstance(v, str))
    return g


def build_depth():
    """quad -> match (plane sweep) -> fill -> smooth -> depth_out (m), conf_out, view_out, mask_out, cut_out.

    Everything is seen from TL, like refocus's ghost_out, and turned by refocus's Rotate, so the
    outputs line up with it.
    """
    from sl2 import rig
    off = rig.offsets_frac()

    c, keep = fresh_comp("depth", 0, -1200)
    c.comment = "Step 5: depth from the quad, and a mask that keeps one slice of distance."
    pg = c.appendCustomPage("Depth")

    def knob(name, label, default, lo, hi, floor=0.0):
        p = pg.appendFloat(name, label=label)[0]
        p.min, p.clampMin = floor, True
        p.normMin, p.normMax, p.default, p.val = lo, hi, default, default

    knob("Near", "Mask near (m)", 0.3, 0, 8)
    knob("Far", "Mask far (m)", 3.0, 0, 8)
    knob("Softness", "Mask softness (m)", 0.3, 0, 2)
    fo = pg.appendToggle("Follow", label="Mask follows the body")[0]
    fo.default, fo.val = False, False
    knob("Thickness", "Follow thickness (m)", 1.2, 0.2, 4)
    knob("Trust", "Mask min. confidence", 0.15, 0, 1)
    knob("Smooth", "Smoothing (s)", 0.1, 0, 1)
    knob("Side", "Right cameras' vote", 0.5, 0, 1)
    knob("Closest", "Closest distance searched (m)", 0.5, 0.3, 2, floor=0.3)
    st = pg.appendInt("Steps", label="Distances tried")[0]
    st.min, st.max, st.clampMin, st.clampMax = 16, 96, True, True
    st.normMin, st.normMax, st.default, st.val = 16, 96, 64, 64
    restore(c, keep)

    # which slice: the Near/Far knobs, or a band around the tracked body (step 3)
    body = make(c, selectCHOP, "body_in", 0, -500, comment="tracked distance, before refocus's offset")  # noqa: F821
    setp(body, "chops", "../autofocus/target")
    lag = make(c, lagCHOP, "body", 200, -500)  # noqa: F821
    lag.inputConnectors[0].connect(body)
    setp(lag, "lag1", 0.2)
    setp(lag, "lag2", 0.2)
    sl = make(c, constantCHOP, "slice", 400, -500, comment="the slice in use (m)")  # noqa: F821
    sl.seq.const.numBlocks = 2
    Z = "float(op('body')['focus'] or 0)"
    for i, (ch, knob_, sign) in enumerate((("near", "Near", "-"), ("far", "Far", "+"))):
        setp(sl, f"const{i}name", ch)
        setp(sl, f"const{i}value", f"{Z} {sign} parent().par.Thickness.eval() / 2 "
                                   f"if parent().par.Follow.eval() and {Z} > 0 else parent().par.{knob_}.eval()",
             expr=True)
    sl.viewer = True

    dats = {n: glsl_dat(c, "depth_" + n, 200 * i, -300)
            for i, n in enumerate(("prep", "match", "fill", "smooth", "mask"))}
    P = "parent().par."
    src = make(c, selectTOP, "quad_in", 0, 0, comment="the quad stream from step 1")  # noqa: F821
    setp(src, "top", "../foureyes/quad_out")
    # Match at a fixed size, so a bigger quad sharpens the picture without slowing this down.
    small = make(c, resolutionTOP, "quad_small", 100, -100)  # noqa: F821
    small.inputConnectors[0].connect(src)
    setp(small, "outputresolution", "custom")
    setp(small, "resolutionw", rig.TILE[0] * 2)
    setp(small, "resolutionh", rig.TILE[1] * 2)
    prep = glsl_top(c, "prep", dats["prep"], [small], 200, 0,
                    comment="local detail, so the cameras' different exposure does not matter")
    match = glsl_top(c, "match", dats["match"], [prep, small], 400, 0, {
        "uOffBL": (*off["BL"], 0, 0), "uOffTR": (*off["TR"], 0, 0), "uOffBR": (*off["BR"], 0, 0),
        "uRange": (0, f"1 / {P}Closest", f"{P}Steps", f"{P}Side")}, size=rig.TILE,
        comment="raw depth: red = 1/Z, green = confidence")
    t = match
    for i, step in enumerate((6, 3, 1)):
        t = glsl_top(c, f"fill{i + 1}", dats["fill"], [t, small], 600 + 200 * i, 0,
                     {"uStep": (step, 9, 0, 0)}, comment="doubtful pixels borrow from trusted ones")
    fb = make(c, feedbackTOP, "previous", 1200, -150)  # noqa: F821
    fb.inputConnectors[0].connect(t)
    smooth = glsl_top(c, "smooth", dats["smooth"], [t, fb], 1400, 0, {
        "uMix": (f"1 - math.exp(-1 / (me.time.rate * max({P}Smooth, 0.001)))", 0, 0, 0)},
        comment="calms flicker")
    setp(fb, "top", "smooth")
    mask = glsl_top(c, "packed", dats["mask"], [smooth], 1600, 0, {
        "uSlice": ("op('slice')['near']", "op('slice')['far']", f"{P}Softness", f"{P}Trust"),
        "uView": (0.5, 8, 0, 0)}, comment="R metres, G confidence, B grey picture, A mask")

    crop = make(c, cropTOP, "crop_TL", 1400, 200)  # noqa: F821
    crop.inputConnectors[0].connect(src)
    for par, v in zip(("cropleft", "cropright", "cropbottom", "croptop"), (0, .5, .5, 1)):
        setp(crop, par, v)

    R = "int(op('../refocus').par.Rotate.eval())"
    rotated = {}
    for name, o, y in (("rot", mask, 0), ("rot_TL", crop, 200)):
        f = make(c, flipTOP, name, 1800, y, comment="follows refocus's Rotate")  # noqa: F821
        f.inputConnectors[0].connect(o)
        setp_any(f, ["flop"], f"1 if {R} in (90, 270) else 0", expr=True)
        setp_any(f, ["flipx"], f"1 if {R} in (90, 180) else 0", expr=True)
        setp_any(f, ["flipy"], f"1 if {R} in (180, 270) else 0", expr=True)
        rotated[name] = f

    outs = {}
    for i, (name, chan, note) in enumerate((("depth", "red", "metres (looks white: values go above 1)"),
                                            ("conf", "green", "how much to trust each pixel"),
                                            ("view", "blue", "depth for looking at, white = near"),
                                            ("mask", "alpha", "white inside the slice"))):
        y = -150 * i
        ro = make(c, reorderTOP, f"pick_{name}", 2000, y)  # noqa: F821
        ro.inputConnectors[0].connect(rotated["rot"])
        for dst in ("red", "green", "blue", "alpha"):
            setp(ro, f"output{dst}", "input1")
            setp(ro, f"output{dst}chan", chan)
        outs[name] = make(c, nullTOP, f"{name}_out", 2200, y, comment=note)  # noqa: F821
        outs[name].inputConnectors[0].connect(ro)
    cut = make(c, multiplyTOP, "cut_mult", 2400, 200)  # noqa: F821
    cut.inputConnectors[0].connect(rotated["rot_TL"])
    cut.inputConnectors[1].connect(outs["mask"])
    setp(cut, "outputresolution", "custom")      # the picture's size, not the mask's
    setp(cut, "resolutionw", "me.inputs[0].width", expr=True)
    setp(cut, "resolutionh", "me.inputs[0].height", expr=True)
    outs["cut"] = make(c, nullTOP, "cut_out", 2600, 200, comment="TL with everything outside the slice removed")  # noqa: F821
    outs["cut"].inputConnectors[0].connect(cut)
    for name, o in outs.items():
        o.viewer = True
        oo = make(c, outTOP, name, 2800, o.nodeY)  # noqa: F821
        oo.inputConnectors[0].connect(o)
    return c


# --- step 6: bodies (stick figures now, and red ghosts of where they may be) -------------------

BODIES_PORT, HORIZON_PORT = 9012, 9013      # pose_stereo.py --bodies-port, --ctrl-port


def find_background():
    """The picture the figures go over: a TOP called REFOCUS_OUT if there is one, else step 2."""
    hits = op("/project1").findChildren(name="REFOCUS_OUT", type=TOP)  # noqa: F821
    return hits[0].path if hits else "/project1/refocus/ghost_out"


def build_bodies():
    """/bodies from pose_stereo.py -> drawn by a shader -> turned like refocus -> over the background.

    Project BODIES_OUT. overlay_out is the figures alone, see-through.
    """
    c, keep = fresh_comp("bodies", 300, -300)
    c.comment = "Step 6: stick figures over the picture. White = now, red = predicted. Project BODIES_OUT."
    pg = c.appendCustomPage("Bodies")

    def knob(name, label, default, hi, lo=0.0):
        p = pg.appendFloat(name, label=label)[0]
        p.min, p.clampMin = lo, True
        p.normMin, p.normMax, p.default, p.val = lo, hi, default, default

    def colour(name, label, rgb):
        for p, v in zip(pg.appendRGB(name, label=label), rgb):
            p.default = p.val = v

    bg = pg.appendTOP("Background", label="Draw over")[0]
    bg.val = find_background()
    knob("Horizon", "Predict ahead (s)", 5.0, 10)
    knob("Live", "Live opacity", 1.0, 1)
    knob("Ghost", "Ghost opacity", 0.9, 1)
    knob("Fade", "Fade unsure ghosts", 0.5, 1)
    colour("Livecolor", "Live colour", (1, 1, 1))
    colour("Ghostcolor", "Ghost colour", (1, 0.08, 0.05))
    knob("Thickness", "Line thickness", 0.008, 0.03, 0.001)
    knob("Glow", "Ghost glow", 0.5, 1)
    sc = pg.appendInt("Scale", label="Output size x background")[0]
    sc.min, sc.max, sc.clampMin, sc.clampMax = 1, 4, True, True
    sc.normMin, sc.normMax, sc.default, sc.val = 1, 4, 2, 2
    if isinstance(keep.get("Background"), str) or keep.get("Background") is None:
        keep.pop("Background", None)
    else:
        keep["Background"] = keep["Background"].path
    restore(c, keep)
    P = "parent().par."

    # numbers in
    osc = make(c, oscinCHOP, "osc_in", 0, 0, comment="161 numbers from pose_stereo.py")  # noqa: F821
    setp(osc, "port", BODIES_PORT)
    cnt = make(c, selectCHOP, "counter", 200, -150)  # noqa: F821
    cnt.inputConnectors[0].connect(osc)
    setp(cnt, "channames", "*bodies161")
    moving = make(c, slopeCHOP, "changes", 400, -150)  # noqa: F821
    moving.inputConnectors[0].connect(cnt)
    onoff = make(c, logicCHOP, "arrived", 600, -150)  # noqa: F821
    onoff.inputConnectors[0].connect(moving)
    alive = make(c, lagCHOP, "signal", 800, -150, comment="1 while the tracker is sending, then falls to 0")  # noqa: F821
    alive.inputConnectors[0].connect(onoff)
    setp(alive, "lag1", 0)
    setp(alive, "lag2", 1.5)
    tex = make(c, choptoTOP, "numbers", 200, 0, comment="one row per number, for the shader")  # noqa: F821
    setp(tex, "chop", "osc_in")
    setp(tex, "dataformat", "r")
    setp(tex, "format", "r32float")

    # time ahead out
    hz = make(c, constantCHOP, "horizon", 0, -300)  # noqa: F821
    setp(hz, "const0name", "horizon")
    setp(hz, "const0value", f"{P}Horizon", expr=True)
    oo = make(c, oscoutCHOP, "osc_out", 200, -300, comment="tells pose_stereo.py how far ahead to look")  # noqa: F821
    oo.inputConnectors[0].connect(hz)
    setp(oo, "netaddress", "127.0.0.1")
    setp(oo, "port", HORIZON_PORT)

    # picture
    back = make(c, selectTOP, "background", 0, 200)  # noqa: F821
    setp(back, "top", f"{P}Background", expr=True)
    R = "int(op('../refocus').par.Rotate.eval())"
    B = "op('background')"
    W = f"({B}.height if {R} in (90, 270) else {B}.width)"
    H = f"({B}.width if {R} in (90, 270) else {B}.height)"
    dat = glsl_dat(c, "bodies", 400, 150)
    draw = glsl_top(c, "draw", dat, [tex], 400, 0, {
        "uLive": (f"{P}Livecolorr", f"{P}Livecolorg", f"{P}Livecolorb", f"{P}Live"),
        "uGhost": (f"{P}Ghostcolorr", f"{P}Ghostcolorg", f"{P}Ghostcolorb", f"{P}Ghost"),
        "uLine": (f"{P}Thickness", f"{P}Glow", f"{P}Fade", "op('signal')[0] if op('signal').numChans else 0"),
        "uAspect": (f"{W} / max({H}, 1)", 0, 0, 0)},
        size=(1152, 648), comment="figures as TL sees them")
    setp(draw, "resolutionw", f"{W} * {P}Scale", expr=True)
    setp(draw, "resolutionh", f"{H} * {P}Scale", expr=True)
    rot = make(c, flipTOP, "rot", 600, 0, comment="follows refocus's Rotate")  # noqa: F821
    rot.inputConnectors[0].connect(draw)
    setp_any(rot, ["flop"], f"1 if {R} in (90, 270) else 0", expr=True)
    setp_any(rot, ["flipx"], f"1 if {R} in (90, 180) else 0", expr=True)
    setp_any(rot, ["flipy"], f"1 if {R} in (180, 270) else 0", expr=True)
    ov = make(c, nullTOP, "overlay_out", 800, 0)  # noqa: F821
    ov.inputConnectors[0].connect(rot)
    over = make(c, overTOP, "over", 1000, 100)  # noqa: F821
    over.inputConnectors[0].connect(ov)
    over.inputConnectors[1].connect(back)
    setp(over, "outputresolution", "custom")
    setp(over, "resolutionw", "me.inputs[0].width", expr=True)
    setp(over, "resolutionh", "me.inputs[0].height", expr=True)
    out = make(c, nullTOP, "BODIES_OUT", 1200, 100, comment="project this")  # noqa: F821
    out.inputConnectors[0].connect(over)
    out.viewer = True
    for name, o in (("out", out), ("overlay", ov)):
        x = make(c, outTOP, name, 1400, o.nodeY)  # noqa: F821
        x.inputConnectors[0].connect(o)
    setp(c, "opviewer", "./out")
    return c


# --- step 7: material (the predicted body made of whatever you type, by StreamDiffusionTD) ------

SDTD = "/project1/StreamDiffusionTD"


def get_sdtd():
    """Dotsimulate's StreamDiffusionTD: the one in the project, else loaded from where it is installed.

    Never replaced by a rebuild. A fresh one is set up for the engine that is already built here
    (sd-turbo, 512x512, TensorRT, image to image).
    """
    import json
    sd = op(SDTD)  # noqa: F821
    if sd is not None:
        return sd
    tools = os.path.join(os.environ.get("APPDATA", ""), "dotsimulate_TD_Tools")
    try:
        with open(os.path.join(tools, "streamdiffusiontd_toxes.json"), encoding="utf-8") as f:
            local = json.load(f)["branches"]["Local"]
        with open(os.path.join(tools, "streamdiffusion_config.json"), encoding="utf-8") as f:
            folder = json.load(f)["base_folder"]       # read first: a fresh component overwrites it
        sd = op("/project1").loadTox(local["versions"][local["latest"]]["tox_path"])  # noqa: F821
    except Exception as e:  # noqa: BLE001
        PROBLEMS.append(f"StreamDiffusionTD not found ({e}). Drop it into /project1, name it StreamDiffusionTD, "
                        "and build 'material' again.")
        return None
    sd.name = "StreamDiffusionTD"
    sd.nodeX, sd.nodeY = 600, -600
    for name, v in (("Basefolder", folder), ("Backend", "local"), ("Modelid", "stabilityai/sd-turbo"),
                    ("Acceleration", "tensorrt"), ("Width", 512), ("Height", 512), ("Usecontrolnet", False),
                    ("Tindexblock0step", 20)):
        setp(sd, name, v)
    return sd


def build_material():
    """bodies' numbers -> solid shaded body in a square -> StreamDiffusionTD -> back into the picture.

    Project MATERIAL_OUT: background, then the generated figure, then the stick figures.
    """
    c, keep = fresh_comp("material", 600, -300)
    c.comment = "Step 7: the predicted body made of the Prompt. Start the stream first. Project MATERIAL_OUT."
    pg = c.appendCustomPage("Material")

    def knob(name, label, default, hi, lo=0.0):
        p = pg.appendFloat(name, label=label)[0]
        p.min, p.clampMin = lo, True
        p.normMin, p.normMax, p.default, p.val = lo, hi, default, default

    def text(name, label, default):
        p = pg.appendStr(name, label=label)[0]
        p.default = p.val = default

    text("Prompt", "Made of", "colorful ethernet cables")
    text("Before", "Text before", "a dense tangle of")
    text("After", "Text after", "macro photo, black background")
    pg.appendPulse("Start", label="Start stream")
    pg.appendPulse("Stop", label="Stop stream")
    knob("Change", "How much to change (0-1)", 0.6, 1)
    # auto: the tracker's slot 1 can be empty while somebody is in slot 2
    wh = pg.appendMenu("Follow", label="Person")[0]
    wh.menuNames, wh.menuLabels = ["-1", "0", "1"], ["Auto (whoever is there)", "Only 1", "Only 2"]
    when = pg.appendMenu("Body", label="Which body")[0]
    when.menuNames, when.menuLabels = ["ghost", "live"], ["Predicted", "Now"]
    fr = pg.appendMenu("Framing", label="Framing (applies at Start)")[0]
    fr.menuNames, fr.menuLabels = ["whole", "close"], ["Whole picture (exact place)", "Close up (more detail)"]
    knob("Opacity", "Opacity", 1.0, 1)
    knob("Sticks", "Stick figures opacity", 1.0, 1)
    knob("Thickness", "Limb thickness", 1.0, 2, 0.2)
    knob("Strands", "Strands in the guide", 0.6, 1)
    knob("Colour", "Colour in the guide", 0.7, 1)
    knob("Spill", "Stray from the body", 0.25, 1)
    knob("Dark", "Remove darkness below", 0.08, 0.5)
    # measured: 0.15 s close up, 0.2 s whole picture, with the GPU busy
    de = pg.appendFloat("Lag", label="Picture delay (s)")[0]
    de.min, de.max, de.clampMin, de.clampMax, de.normMin, de.normMax, de.default, de.val = 0, 0.5, True, True, 0, 0.5, 0.2, 0.2
    restore(c, keep)
    P = "parent().par."

    # what to draw
    num = make(c, selectTOP, "numbers", 0, 0, comment="bodies' numbers: where every joint is")  # noqa: F821
    setp(num, "top", "../bodies/numbers")
    aspect = ("op('background').width / max(op('background').height, 1)"
              " if int(op('../refocus').par.Rotate.eval()) in (0, 180) else "
              "op('background').height / max(op('background').width, 1)",
              f"int({P}Follow.eval())", f"1 if {P}Body == 'live' else 0", f"1 if {P}Framing == 'whole' else 0")
    guide = glsl_top(c, "guide", glsl_dat(c, "ghost_guide", 200, 150), [num], 200, 0, {
        "uAspect": aspect, "uBody": (f"{P}Thickness", f"{P}Strands", "absTime.seconds % 10000", f"{P}Colour")},
        size=(512, 512), comment="the body StreamDiffusion is asked to turn into the prompt")
    for par, name in (("resolutionw", "Width"), ("resolutionh", "Height")):
        setp(guide, par, f"op('../StreamDiffusionTD').par.{name} if op('../StreamDiffusionTD') else 512", expr=True)
    gout = make(c, nullTOP, "guide_out", 400, 0)  # noqa: F821
    gout.inputConnectors[0].connect(guide)
    gout.viewer = True
    to_sd = make(c, outTOP, "to_sd", 600, 0, comment="wired to StreamDiffusionTD")  # noqa: F821
    to_sd.inputConnectors[0].connect(gout)

    # StreamDiffusion
    sd = get_sdtd()
    made = make(c, selectTOP, "generated", 0, -300, comment="what StreamDiffusion made of it")  # noqa: F821
    if sd is not None:
        sd.inputConnectors[0].connect(next(k for k in c.outputConnectors if k.outOP.name == "to_sd"))
        setp(made, "top", "../StreamDiffusionTD/out1")
        M = "op('/project1/material').par."
        setp(sd, "Promptdict0concept", f"' '.join(x for x in ({M}Before.eval() + ' ' + {M}Prompt.eval()).split())"
                                       f" + (', ' + {M}After.eval() if {M}After.eval() else '')", expr=True)
        # its schedule counts 1-49, high = change little
        setp(sd, "Tindexblock0step", f"int(max(1, min(49, round(50 * (1 - {M}Change)))))", expr=True)
    pe = make(c, parameterexecuteDAT, "buttons", 0, 300)  # noqa: F821
    pe.text = ("# generated by v2/scripts/td/build.py\n"
               "def onPulse(par):\n"
               "    sd = op('../StreamDiffusionTD')\n"
               "    if par.name == 'Start' and not sd.par.Serveractive:\n"
               "        whole = par.owner.par.Framing == 'whole'\n"
               "        sd.par.Width, sd.par.Height = (896, 512) if whole else (512, 512)\n"
               "    name = {'Start': 'Startstream', 'Stop': 'Stopstream'}[par.name]\n"
               "    run(f'op({sd.path!r}).par.{name}.pulse()', delayFrames=10)      # after the new size has settled\n")
    setp(pe, "op", c)
    setp(pe, "pars", "Start Stop")
    setp(pe, "custom", True)
    setp(pe, "builtin", False)
    setp(pe, "valuechange", False)
    setp(pe, "onpulse", True)

    # back into the picture. The generated frame is some frames old, so place it where the body was then
    old = []
    for i, (name, o) in enumerate((("numbers", num), ("guide", gout))):
        k = make(c, cacheTOP, f"{name}_then", 200 + 200 * i, -450)  # noqa: F821
        k.inputConnectors[0].connect(o)
        setp(k, "cachesize", 32)
        setp(k, "outputindex", f"-min(31, round({P}Lag * me.time.rate))", expr=True)
        old.append(k)
    back = make(c, selectTOP, "background", 600, 200)  # noqa: F821
    setp(back, "top", "op('../bodies').par.Background", expr=True)
    sticks = make(c, selectTOP, "sticks", 1000, 350)  # noqa: F821
    setp(sticks, "top", "../bodies/overlay_out")
    place = glsl_top(c, "place", glsl_dat(c, "ghost_place", 600, -450), [old[0], made, old[1]], 600, -300, {
        "uAspect": aspect, "uKey": (f"{P}Opacity", f"{P}Dark", f"{P}Spill",
                                    "op('../bodies/signal')[0] if op('../bodies/signal').numChans else 0")},
        size=(1152, 648), comment="cut out and put where the body is")
    setp(place, "resolutionw", "op('../bodies/draw').width", expr=True)
    setp(place, "resolutionh", "op('../bodies/draw').height", expr=True)
    R = "int(op('../refocus').par.Rotate.eval())"
    rot = make(c, flipTOP, "rot", 800, -300, comment="follows refocus's Rotate")  # noqa: F821
    rot.inputConnectors[0].connect(place)
    setp_any(rot, ["flop"], f"1 if {R} in (90, 270) else 0", expr=True)
    setp_any(rot, ["flipx"], f"1 if {R} in (90, 180) else 0", expr=True)
    setp_any(rot, ["flipy"], f"1 if {R} in (180, 270) else 0", expr=True)

    def over(name, top, under, x):
        o = make(c, overTOP, name, x, 100)  # noqa: F821
        o.inputConnectors[0].connect(top)
        o.inputConnectors[1].connect(under)
        setp(o, "outputresolution", "custom")
        setp(o, "resolutionw", "me.inputs[0].width", expr=True)
        setp(o, "resolutionh", "me.inputs[0].height", expr=True)
        return o

    dim = make(c, levelTOP, "sticks_level", 1100, 250)  # noqa: F821
    dim.inputConnectors[0].connect(sticks)
    setp(dim, "opacity", f"{P}Sticks", expr=True)
    out = make(c, nullTOP, "MATERIAL_OUT", 1400, 100, comment="project this")  # noqa: F821
    out.inputConnectors[0].connect(over("over_sticks", dim, over("over_back", rot, back, 1000), 1200))
    out.viewer = True
    o = make(c, outTOP, "out", 1600, 100)  # noqa: F821
    o.inputConnectors[0].connect(out)
    setp(c, "opviewer", "./out")
    return c


# --- step 8: collage (the four cameras, cut along the body) ------------------------------------

def build_collage():
    """bodies' numbers -> 4 masks (one per camera) -> refocus's 4 lined-up views through them -> COLLAGE_OUT.

    Needs steps 2 (refocus) and 6 (bodies). Everything is seen from TL and turned by refocus's Rotate at the end.
    """
    c, keep = fresh_comp("collage", 600, -300)
    c.comment = "Step 8: the four cameras as a collage cut along the body. Project COLLAGE_OUT."
    pg = c.appendCustomPage("Collage")
    st = pg.appendMenu("Style", label="Cut")[0]
    st.menuNames, st.menuLabels = ["limbs", "wedges"], ["Nearest limb", "Wedges from the hips"]
    wh = pg.appendMenu("Follow", label="Person")[0]
    wh.menuNames, wh.menuLabels = ["-1", "0", "1"], ["Auto (whoever is there)", "Only 1", "Only 2"]
    bo = pg.appendMenu("Body", label="Which body")[0]
    bo.menuNames, bo.menuLabels = ["live", "ghost"], ["Now", "Predicted"]
    so = pg.appendFloat("Softness", label="Seam softness")[0]
    so.min, so.clampMin, so.normMin, so.normMax, so.default, so.val = 0, True, 0, 1, 0.03, 0.03
    sc = pg.appendRGB("Seamcolor", label="Seam colour")
    for p, v in zip(sc, (1, 1, 1)):
        p.default = p.val = v
    sl = pg.appendFloat("Seam", label="Seam lines")[0]
    sl.min, sl.clampMin, sl.normMin, sl.normMax, sl.default, sl.val = 0, True, 0, 1, 0, 0
    restore(c, keep)
    P = "parent().par."

    num = make(c, selectTOP, "numbers", 0, 0, comment="bodies' numbers: where every joint is")  # noqa: F821
    setp(num, "top", "../bodies/numbers")
    views = []
    for i, cam in enumerate(("TL", "TR", "BL", "BR")):
        v = make(c, selectTOP, f"view_{cam}", 200, 300 - 100 * i,  # noqa: F821
                 comment=f"{cam}, lined up with TL at refocus's Focus")
        setp(v, "top", f"../refocus/shift_{cam}")
        views.append(v)
    V = "op('view_TL')"
    masks = glsl_top(c, "masks", glsl_dat(c, "collage_masks", 200, -150), [num], 200, 0, {
        "uPick": (f"int({P}Follow.eval())", f"1 if {P}Body == 'live' else 0", f"1 if {P}Style == 'wedges' else 0",
                  "op('../bodies/signal')[0] if op('../bodies/signal').numChans else 0"),
        "uMask": (f"{P}Softness", f"{V}.width / max({V}.height, 1)", 0, 0)},
        size=(1152, 648), comment="r TL, g TR, b BL, a BR: they add up to 1")
    setp(masks, "resolutionw", f"{V}.width", expr=True)
    setp(masks, "resolutionh", f"{V}.height", expr=True)
    lay = glsl_top(c, "layer", glsl_dat(c, "collage", 400, -150), [masks] + views, 400, 0, {
        "uSeam": (f"{P}Seamcolorr", f"{P}Seamcolorg", f"{P}Seamcolorb", f"{P}Seam")},
        comment="each camera through its mask")
    setp(lay, "format", "rgba8fixed")

    R = "int(op('../refocus').par.Rotate.eval())"
    rotated = {}
    for name, o, y in (("rot", lay, 0), ("rot_masks", masks, -300)):
        f = make(c, flipTOP, name, 600, y, comment="follows refocus's Rotate")  # noqa: F821
        f.inputConnectors[0].connect(o)
        setp_any(f, ["flop"], f"1 if {R} in (90, 270) else 0", expr=True)
        setp_any(f, ["flipx"], f"1 if {R} in (90, 180) else 0", expr=True)
        setp_any(f, ["flipy"], f"1 if {R} in (180, 270) else 0", expr=True)
        rotated[name] = f
    out = make(c, nullTOP, "COLLAGE_OUT", 800, 0, comment="project this")  # noqa: F821
    out.inputConnectors[0].connect(rotated["rot"])
    out.viewer = True
    outs = [("out", out)]
    for i, (cam, chan) in enumerate((("TL", "red"), ("TR", "green"), ("BL", "blue"), ("BR", "alpha"))):
        ro = make(c, reorderTOP, f"pick_{cam}", 800, -300 - 150 * i)  # noqa: F821
        ro.inputConnectors[0].connect(rotated["rot_masks"])
        for dst in ("red", "green", "blue", "alpha"):
            setp(ro, f"output{dst}", "input1")
            setp(ro, f"output{dst}chan", chan)
        m = make(c, nullTOP, f"mask_{cam}", 1000, ro.nodeY, comment=f"white where {cam} shows")  # noqa: F821
        m.inputConnectors[0].connect(ro)
        m.viewer = True
        outs.append((f"mask_{cam}", m))
    for i, (name, o) in enumerate(outs):
        x = make(c, outTOP, name, 1200, o.nodeY)  # noqa: F821
        x.inputConnectors[0].connect(o)
    setp(c, "opviewer", "./out")
    return c


# --- step 9: camo (the four cameras as camouflage blobs; the pose sets how the blobs look) --------

CAMO_PORT = 9014    # /camo from the Regressor: one 0..1 value per knob, in the order of sl2.camo.KNOBS

SHIM_CAMO = '''# generated by v2/scripts/td/build.py - do not edit; code lives in v2/scripts/td/camo.py
def onPulse(par):
    op('camo_py').module.on_pulse(par)
    return
'''


def build_camo():
    """bodies' numbers -> pose_to_knobs (Script CHOP: by hand, learned from examples, or the Regressor)
    -> camo masks -> refocus's 4 lined-up views through them -> CAMO_OUT. Needs steps 2 and 6."""
    from sl2 import camo

    c, keep = fresh_comp("camo", 600, -600)
    c.comment = "Step 9: the four cameras as camouflage; the pose sets how the blobs look. Project CAMO_OUT."
    lp = c.appendCustomPage("Learn")
    mo = lp.appendMenu("Mode", label="Knobs from")[0]
    mo.menuNames = ["hand", "learned", "osc"]
    mo.menuLabels = ["By hand (Look page)", "The pose, learned from examples", f"The Regressor (OSC /camo, port {CAMO_PORT})"]
    lp.appendPulse("Record", label="Record example (pose + Look knobs)")
    st = lp.appendStr("Status", label="Status")[0]
    lp.appendPulse("Forgetlast", label="Forget last recording")
    lp.appendPulse("Forgetall", label="Forget all")

    def knob(pg, name, label, default, lo, hi):
        p = pg.appendFloat(name, label=label)[0]
        p.min, p.clampMin = min(lo, 0), True
        p.normMin, p.normMax, p.default, p.val = lo, hi, default, default

    knob(lp, "Rectime", "Recording length (s)", 1.0, 0.2, 5)
    knob(lp, "Recdelay", "Recording starts after (s)", 0.0, 0, 10)
    knob(lp, "Blend", "Blend between examples", 1.0, 0.1, 4)
    knob(lp, "Posew", "Shape of the body counts", 1.0, 0, 1)
    knob(lp, "Placew", "Place in the picture counts", 0.5, 0, 1)
    knob(lp, "Speedw", "Speed counts", 0.5, 0, 1)
    knob(lp, "Smooth", "Glide (s)", 0.5, 0, 3)
    wh = lp.appendMenu("Follow", label="Person")[0]
    wh.menuNames, wh.menuLabels = ["-1", "0", "1"], ["Auto (whoever is there)", "Only 1", "Only 2"]
    bo = lp.appendMenu("Body", label="Which body")[0]
    bo.menuNames, bo.menuLabels = ["live", "ghost"], ["Now", "Predicted"]

    look = c.appendCustomPage("Look")
    for name, label, lo, hi, default in camo.KNOBS:
        p = look.appendFloat(name, label=label)[0]
        p.min, p.max, p.clampMin, p.clampMax = lo, hi, True, True
        p.normMin, p.normMax, p.default, p.val = lo, hi, default, default
    knob(look, "Ride", "Blobs ride with the body", 0.0, 0, 1)
    sc = look.appendRGB("Seamcolor", label="Seam colour")
    for p, v in zip(sc, (1, 1, 1)):
        p.default = p.val = v
    knob(look, "Seam", "Seam lines", 0.0, 0, 1)
    keep.pop("Status", None)
    restore(c, keep)
    P = "parent().par."

    # pose -> knobs
    code = make(c, textDAT, "camo_py", 0, -300)  # noqa: F821
    setp(code, "file", os.path.relpath(os.path.join(V2, "scripts", "td", "camo.py"),
                                       project.folder).replace("\\", "/"))  # noqa: F821
    setp(code, "syncfile", True)
    pose = make(c, selectCHOP, "pose_in", 0, -150, comment="bodies' 161 numbers")  # noqa: F821
    setp(pose, "chops", "../bodies/osc_in")
    reg = make(c, oscinCHOP, "regressor_in", 0, -450, comment=f"/camo, 0..1 per knob, port {CAMO_PORT}")  # noqa: F821
    setp(reg, "port", CAMO_PORT)
    sk = make(c, scriptCHOP, "pose_to_knobs", 200, -150, comment="the knobs in use")  # noqa: F821
    for d in list(sk.docked):
        d.destroy()               # the code lives in camo_py
    sk.inputConnectors[0].connect(pose)
    setp(sk, "callbacks", "camo_py")
    sk.viewer = True
    pe = make(c, parameterexecuteDAT, "camo_exec", 200, -300)  # noqa: F821
    pe.text = SHIM_CAMO
    setp(pe, "op", c)
    setp(pe, "pars", "Record Forgetlast Forgetall")
    setp(pe, "custom", True)
    setp(pe, "builtin", False)
    setp(pe, "valuechange", False)
    setp(pe, "onpulse", True)
    st.expr = "me.op('camo_py').module.status(int(absTime.seconds * 4))"
    st.readOnly = True

    # knobs -> masks -> collage
    views = []
    for i, cam in enumerate(("TL", "TR", "BL", "BR")):
        v = make(c, selectTOP, f"view_{cam}", 200, 300 - 100 * i,  # noqa: F821
                 comment=f"{cam}, lined up with TL at refocus's Focus")
        setp(v, "top", f"../refocus/shift_{cam}")
        views.append(v)
    V = "op('view_TL')"

    def k(ch):
        return f"op('pose_to_knobs')['{ch}'] or 0"

    masks = glsl_top(c, "masks", glsl_dat(c, "camo_masks", 400, -150), [], 400, 0, {
        "uShape": (k("Size"), k("Stretch"), k("Angle"), k("Warp")),
        "uLife": (k("phase"), k("Detail"), k("Edge"), f"{P}Ride"),
        "uShare": (k("Sharetl"), k("Sharetr"), k("Sharebl"), k("Sharebr")),
        "uBody": (k("hx"), k("hy"), f"{V}.width / max({V}.height, 1)", 0)},
        size=(1152, 648), comment="r TL, g TR, b BL, a BR: they add up to 1")
    setp(masks, "resolutionw", f"{V}.width", expr=True)
    setp(masks, "resolutionh", f"{V}.height", expr=True)
    lay = glsl_top(c, "layer", glsl_dat(c, "collage", 600, -150), [masks] + views, 600, 0, {
        "uSeam": (f"{P}Seamcolorr", f"{P}Seamcolorg", f"{P}Seamcolorb", f"{P}Seam")},
        comment="each camera through its mask")
    setp(lay, "format", "rgba8fixed")

    R = "int(op('../refocus').par.Rotate.eval())"
    rotated = {}
    for name, o, y in (("rot", lay, 0), ("rot_masks", masks, -300)):
        f = make(c, flipTOP, name, 800, y, comment="follows refocus's Rotate")  # noqa: F821
        f.inputConnectors[0].connect(o)
        setp_any(f, ["flop"], f"1 if {R} in (90, 270) else 0", expr=True)
        setp_any(f, ["flipx"], f"1 if {R} in (90, 180) else 0", expr=True)
        setp_any(f, ["flipy"], f"1 if {R} in (180, 270) else 0", expr=True)
        rotated[name] = f
    out = make(c, nullTOP, "CAMO_OUT", 1000, 0, comment="project this")  # noqa: F821
    out.inputConnectors[0].connect(rotated["rot"])
    out.viewer = True
    outs = [("out", out)]
    for i, (cam, chan) in enumerate((("TL", "red"), ("TR", "green"), ("BL", "blue"), ("BR", "alpha"))):
        ro = make(c, reorderTOP, f"pick_{cam}", 1000, -300 - 150 * i)  # noqa: F821
        ro.inputConnectors[0].connect(rotated["rot_masks"])
        for dst in ("red", "green", "blue", "alpha"):
            setp(ro, f"output{dst}", "input1")
            setp(ro, f"output{dst}chan", chan)
        m = make(c, nullTOP, f"mask_{cam}", 1200, ro.nodeY, comment=f"white where {cam} shows")  # noqa: F821
        m.inputConnectors[0].connect(ro)
        m.viewer = True
        outs.append((f"mask_{cam}", m))
    for name, o in outs:
        x = make(c, outTOP, name, 1400, o.nodeY)  # noqa: F821
        x.inputConnectors[0].connect(o)
    setp(c, "opviewer", "./out")
    return c


# --- step 10: sculpture (joints joined the wrong way, as steel or acrylic beams) -----------------

SCULPT_BEHIND = {"refocus": "../refocus/ghost", "collage": "../collage/layer", "camo": "../camo/layer",
                 "black": "../refocus/ghost"}       # all seen from TL, before Rotate


def build_sculpture():
    """bodies' numbers -> smoothed -> ray-marched beams between random joints, over a picture -> SCULPTURE_OUT.

    Needs steps 2 and 6 (and 8 or 9 for those backgrounds).
    """
    c, keep = fresh_comp("sculpture", 600, -900)
    c.comment = "Step 10: the body's joints joined the wrong way, as steel or acrylic beams. Project SCULPTURE_OUT."
    pg = c.appendCustomPage("Sculpture")

    def menu(name, label, names, labels):
        m = pg.appendMenu(name, label=label)[0]
        m.menuNames, m.menuLabels = names, labels
        m.default = m.val = names[0]

    def knob(name, label, default, lo, hi):
        p = pg.appendFloat(name, label=label)[0]
        p.min, p.clampMin = min(lo, 0), True
        p.normMin, p.normMax, p.default, p.val = lo, hi, default, default

    def whole(name, label, default, lo, hi):
        p = pg.appendInt(name, label=label)[0]
        p.min, p.max, p.clampMin, p.clampMax = lo, hi, True, True
        p.normMin, p.normMax, p.default, p.val = lo, hi, default, default

    menu("Material", "Material", ["steel", "chrome", "plexi", "acrylic"],
         ["Brushed steel", "Mirror chrome", "Clear plexiglass", "Tinted acrylic"])
    for p, v in zip(pg.appendRGB("Tint", label="Tint"), (1.0, 0.45, 0.15)):
        p.default = p.val = v
    menu("Profile", "Beam profile", ["0", "1", "2"], ["Round rod", "Square bar", "Flat plate"])
    whole("Beams", "Beams", 12, 1, 32)
    whole("Seed", "Which joints (seed)", 1, 0, 999)
    knob("Every", "New joints every (s, 0 = never)", 0.0, 0, 30)
    knob("Thickness", "Thickness", 0.06, 0.01, 0.3)
    knob("Overshoot", "Overshoot past the joints", 0.2, 0, 1)
    knob("Weld", "Weld (melt where beams meet)", 0.0, 0, 0.3)
    knob("Nodes", "Node size", 0.0, 0, 0.3)
    knob("Depth", "Depth (made up, in torso lengths)", 1.0, 0, 3)
    knob("Spin", "Spin (deg per s)", 0.0, -90, 90)
    menu("Behind", "Behind it", list(SCULPT_BEHIND), ["Refocus picture", "Collage (step 8)", "Camo (step 9)", "Black"])
    knob("Picture", "Picture brightness", 1.0, 0, 1)
    knob("Room", "Room in the reflections", 0.4, 0, 1)
    knob("Refraction", "Refraction", 1.0, 0, 3)
    menu("Follow", "Person", ["-1", "0", "1"], ["Auto (whoever is there)", "Only 1", "Only 2"])
    menu("Body", "Which body", ["live", "ghost"], ["Now", "Predicted"])
    both = pg.appendToggle("Both", label="Join both dancers")[0]
    both.default = both.val = False
    knob("Smooth", "Smooth the joints (s)", 0.1, 0, 1)
    knob("Fade", "Fade unsure predictions", 0.0, 0, 1)
    restore(c, keep)
    P = "parent().par."

    # joints, smoothed
    sel = make(c, selectCHOP, "pose_in", 0, 0, comment="bodies' 161 numbers")  # noqa: F821
    setp(sel, "chops", "../bodies/osc_in")
    lag = make(c, lagCHOP, "smooth", 200, 0)  # noqa: F821
    lag.inputConnectors[0].connect(sel)
    setp(lag, "lag1", f"{P}Smooth", expr=True)
    setp(lag, "lag2", f"{P}Smooth", expr=True)
    tex = make(c, choptoTOP, "numbers", 400, 0, comment="one row per number, for the shader")  # noqa: F821
    setp(tex, "chop", "smooth")
    setp(tex, "dataformat", "r")
    setp(tex, "format", "r32float")
    raw = make(c, choptoTOP, "numbers_raw", 400, -100, comment="unsmoothed: who the tracker follows")  # noqa: F821
    setp(raw, "chop", "pose_in")
    setp(raw, "dataformat", "r")
    setp(raw, "format", "r32float")

    # spin: added up, so changing the speed does not jump
    sp = make(c, constantCHOP, "spin", 0, -200)  # noqa: F821
    setp(sp, "const0name", "spin")
    setp(sp, "const0value", f"{P}Spin", expr=True)
    turn = make(c, speedCHOP, "turn", 200, -200, comment="degrees turned so far")  # noqa: F821
    turn.inputConnectors[0].connect(sp)

    back = make(c, selectTOP, "behind", 400, 200)  # noqa: F821
    setp(back, "top", f"{SCULPT_BEHIND!r}.get({P}Behind.eval(), '../refocus/ghost')", expr=True)
    seed = f"{P}Seed.eval() + (int(absTime.seconds / {P}Every.eval()) if {P}Every.eval() > 0 else 0)"
    B = "op('behind')"
    draw = glsl_top(c, "draw", glsl_dat(c, "sculpture", 600, 150), [tex, back, raw], 600, 0, {
        "uPick": (f"int({P}Follow.eval())", f"1 if {P}Body == 'live' else 0", f"1 if {P}Both.eval() else 0",
                  "op('../bodies/signal')[0] if op('../bodies/signal').numChans else 0"),
        "uBeams": (f"{P}Beams", seed, f"{P}Thickness", f"{P}Overshoot"),
        "uForm": (f"int({P}Profile.eval())", f"{P}Weld", f"{P}Depth", f"{P}Nodes"),
        "uLook": (f"['steel', 'chrome', 'plexi', 'acrylic'].index({P}Material.eval())", f"{P}Room",
                  f"{P}Refraction", f"0 if {P}Behind == 'black' else {P}Picture"),
        "uTint": (f"{P}Tintr", f"{P}Tintg", f"{P}Tintb", "math.radians(float(op('turn')[0]))"),
        "uAspect": (f"{B}.width / max({B}.height, 1)", f"{P}Fade", 0, 0)},
        size=(1152, 648), comment="the beams, ray-marched, over the picture")
    setp(draw, "resolutionw", f"{B}.width", expr=True)
    setp(draw, "resolutionh", f"{B}.height", expr=True)
    setp(draw, "format", "rgba16float")

    R = "int(op('../refocus').par.Rotate.eval())"
    rot = make(c, flipTOP, "rot", 800, 0, comment="follows refocus's Rotate")  # noqa: F821
    rot.inputConnectors[0].connect(draw)
    setp_any(rot, ["flop"], f"1 if {R} in (90, 270) else 0", expr=True)
    setp_any(rot, ["flipx"], f"1 if {R} in (90, 180) else 0", expr=True)
    setp_any(rot, ["flipy"], f"1 if {R} in (180, 270) else 0", expr=True)
    out = make(c, nullTOP, "SCULPTURE_OUT", 1000, 0, comment="project this")  # noqa: F821
    out.inputConnectors[0].connect(rot)
    out.viewer = True
    o = make(c, outTOP, "out", 1200, 0)  # noqa: F821
    o.inputConnectors[0].connect(out)
    setp(c, "opviewer", "./out")
    return c


# --- run ------------------------------------------------------------------------------------

STREAMS = ("quad",)          # FourEyes NDI senders the build makes sure are on
STEPS = [build_foureyes, build_refocus, build_autofocus, build_tracker, build_depth, build_bodies, build_material, build_collage, build_camo, build_sculpture]

if globals().get("ONLY"):
    STEPS = [s for s in STEPS if s.__name__[len("build_"):] in ONLY]  # noqa: F821
for _step in STEPS:
    _step()
print(f"v2 build done ({', '.join(s.__name__ for s in STEPS)}).")
if PROBLEMS:
    print(f"{len(PROBLEMS)} problem(s):")
    for _p in PROBLEMS:
        print("  -", _p)
