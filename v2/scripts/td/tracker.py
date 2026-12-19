"""Buttons of /project1/tracker (called from its generated Parameter Execute DAT)."""
import os
import sys

# build.py also adds this path, but only for the session it runs in; a reopened .toe needs it here.
_scripts = os.path.abspath(os.path.join(project.folder, "..", "scripts"))  # noqa: F821
if _scripts not in sys.path:
    sys.path.insert(0, _scripts)

from sl2 import launcher  # noqa: E402


def options(comp):
    p = comp.par
    args = ["--source", "td", "--model", p.Model.eval(), "--skel-host", p.Skelhost.eval() or "127.0.0.1",
            "--skel-port", int(p.Skelport.eval()) if p.Skeleton.eval() else 0]
    return args + (["--show"] if p.Show.eval() else [])


def on_pulse(par):
    if par.name == "Start":
        print("tracker:", launcher.start(options(par.owner)))
    elif par.name == "Stop":
        launcher.stop()
        print("tracker: stopped")


def status(_tick=0):
    return launcher.status()
