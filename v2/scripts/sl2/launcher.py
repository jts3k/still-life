"""Start and stop pose_stereo.py in v2's own Python environment (stdlib only; used from TD).

TD's Python has no MediaPipe, so the tracker runs as a separate process from v2/.venv. It is told
TD's process id and quits when TD does. Output goes to v2/logs/pose_stereo.log.

The process handle lives in this module, which stays loaded when the TD network is rebuilt.
"""
import os
import subprocess

V2 = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PYTHON = os.path.join(V2, ".venv", "Scripts", "python.exe")
SCRIPT = os.path.join(V2, "scripts", "services", "pose_stereo.py")
LOG = os.path.join(V2, "logs", "pose_stereo.log")

_proc = None
_stopped = True          # True when we stopped it on purpose (or never started it)


def running():
    return _proc is not None and _proc.poll() is None


def start(args=()):
    """Start the tracker, replacing one we started earlier. Returns a status line."""
    global _proc, _stopped
    if not os.path.isfile(PYTHON):
        return f"no Python environment at {PYTHON} (see v2/README.md)"
    stop()
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    env = {k: v for k, v in os.environ.items() if k.upper() not in ("PYTHONHOME", "PYTHONPATH")}
    cmd = [PYTHON, "-u", SCRIPT, "--parent-pid", str(os.getpid())] + [str(a) for a in args]
    with open(LOG, "w", encoding="utf-8") as log:
        _proc = subprocess.Popen(cmd, cwd=os.path.dirname(V2), env=env, stdin=subprocess.DEVNULL, stdout=log,
                                 stderr=subprocess.STDOUT, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    _stopped = False
    return "starting..."


def stop():
    global _proc, _stopped
    if running():
        _proc.terminate()
        try:
            _proc.wait(3)
        except subprocess.TimeoutExpired:
            _proc.kill()
    _proc, _stopped = None, True


def last_line():
    """Newest status line from the log, skipping MediaPipe's own chatter."""
    try:
        with open(LOG, "rb") as f:
            f.seek(0, os.SEEK_END)
            f.seek(max(0, f.tell() - 4000))
            lines = f.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return ""
    noise = ("WARNING:", "INFO:", "W0000", "I0000", "E0000")
    return next((x.strip() for x in reversed(lines) if x.strip() and not x.startswith(noise)), "")


def status():
    if running():
        return "running: " + (last_line() or "starting...")
    if _stopped:
        return "stopped"
    return f"exited: {last_line()}"
