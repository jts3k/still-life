"""Control panel: custom parameters on /project1/sl/panel -> /sl/ctrl/* on the core.

Called from the generated Parameter Execute DAT shim (panel_exec). Parameter names map to control
names by lowercasing (Horizon -> /sl/ctrl/horizon). Pulses map via PULSES.
"""
FLOATS = ("Horizon", "Alpha", "Rho", "Leak", "Inputgain", "Noise", "Gengain", "Gensmooth", "Xmodal")
PULSES = {
    "Recordstart": lambda p: ("record/start", [str(p.Take.eval() or "take")]),
    "Recordstop": lambda p: ("record/stop", []),
    "Train": lambda p: ("train", [str(p.Trainon.eval() or "last")]),
    "Reset": lambda p: ("reset", []),
    "Resync": None,     # re-send every float, e.g. after the core restarts
    "Reloadmatrix": None,
}


def _send(name, args):
    op("oscout").sendOSC("/sl/ctrl/" + name, args)  # noqa: F821


def send_all(panel):
    for n in FLOATS:
        _send(n.lower(), [float(getattr(panel.par, n).eval())])


def on_value_change(par, prev):
    panel = par.owner
    if par.name in FLOATS:
        _send(par.name.lower(), [float(par.eval())])
    elif par.name == "Source":
        src = par.eval()
        if src == "replay":
            src = "replay:" + (panel.par.Replaytake.eval() or "last")
        _send("source", [src])
    elif par.name == "Matrix":
        name = par.eval() or "default"
        op("matrix_py").module.load(name)  # noqa: F821
        _send("matrix", [name])
    elif par.name == "Preset":
        if par.eval():
            _send("preset", [par.eval()])


def on_pulse(par):
    panel = par.owner
    if par.name == "Resync":
        send_all(panel)
        _send("matrix", [panel.par.Matrix.eval() or "default"])
        return
    if par.name == "Reloadmatrix":
        op("matrix_py").module.load(panel.par.Matrix.eval() or "default")  # noqa: F821
        return
    f = PULSES.get(par.name)
    if f:
        name, args = f(panel.par)
        _send(name, args)
