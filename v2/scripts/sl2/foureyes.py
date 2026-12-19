"""Tiny client for the FourEyes camera's HTTP API (stdlib only: runs inside TD or from a terminal).

FourEyes serves its touchscreen UI and a JSON API on port 8000. Anything you can tap on the
touchscreen you can do from here. Its NDI senders remember being off across reboots, so
call ensure_streams() before expecting NDI.

From a terminal (repo root):
    python v2/scripts/sl2/foureyes.py state
    python v2/scripts/sl2/foureyes.py ndi depth on
    python v2/scripts/sl2/foureyes.py mode live
    python v2/scripts/sl2/foureyes.py role stream      # or camera
    python v2/scripts/sl2/foureyes.py quad raw         # stream role: untouched 1152x648 views, rectified on this computer
    python v2/scripts/sl2/foureyes.py quad half        # stream role: 576x324 views, rectified by the Pi
    python v2/scripts/sl2/foureyes.py param live view depth

The camera is looked for at each address in HOSTS. To force one, set the environment variable FOUREYES_HOST.

In TD:
    from sl2 import foureyes as fe
    fe.ensure_streams(); fe.set_mode('live')
"""
import json
import os
import socket
import sys
import urllib.parse
import urllib.request

HOSTS = ("192.168.8.166",     # on the GL.iNet router
         "192.168.137.65",    # on this laptop's Mobile hotspot
         "foureyes.local")    # anywhere mDNS resolves
PORT = 8000
TIMEOUT = 1.5            # seconds; keep short because TD blocks while waiting
STREAMS = ("main", "depth", "quad")


_found = None


def find_host():
    """The first address that answers; remembered until it stops answering."""
    global _found
    forced = os.environ.get("FOUREYES_HOST")
    if forced:
        return forced
    for h in ([_found] if _found else []) + [h for h in HOSTS if h != _found]:
        try:
            socket.create_connection((h, PORT), timeout=0.5).close()
            _found = h
            return h
        except OSError:
            pass
    _found = None
    raise ConnectionError(f"FourEyes does not answer at {', '.join(HOSTS)}. If it has a new address, "
                          "add it to HOSTS in v2/scripts/sl2/foureyes.py")


def _url(path, host=None, **query):
    q = ("?" + urllib.parse.urlencode(query)) if query else ""
    return f"http://{host or find_host()}:{PORT}{path}{q}"


def _get(path, host=None):
    with urllib.request.urlopen(_url(path, host), timeout=TIMEOUT) as r:
        return json.loads(r.read())


def _post(path, host=None, **query):
    req = urllib.request.Request(_url(path, host, **query), data=b"", method="POST")
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return json.loads(r.read())


def state(host=None):
    """Full state: mode, settings (incl. which NDI senders are on), stats (fps, proc_ms), battery."""
    return _get("/api/state", host)


def summary(host=None):
    s = state(host)
    st, b = s["stats"], s.get("battery") or {}
    on = sorted(s["ndi"])          # what is actually being sent
    return (f"role={s['settings'].get('role', 'camera')}  mode={s['mode']}  fps={st['fps']}  depth_ms={st['depth_ms']}  "
            f"ndi_on={on or 'none'}  battery={b.get('percent')}%")


def set_ndi(stream, on=True, host=None):
    return _post("/api/setting", host, key=f"ndi.{stream}", value="true" if on else "false")


def ensure_streams(streams=("main", "depth"), host=None):
    """Turn on the given NDI senders if they are off. Returns the list it switched on."""
    st = state(host)
    if st["settings"].get("role") == "stream":
        return []          # TD STREAM role: the camera sends raw (or quad) by itself
    cur = st["settings"]["ndi"]
    turned = [s for s in streams if not cur.get(s)]
    for s in turned:
        set_ndi(s, True, host)
    return turned


def set_role(role, host=None):
    """camera (effects + stills) or stream (the four views only, fastest). Same as the touchscreen switch."""
    return set_setting("role", role, host)


def set_quad_size(size, host=None):
    """What the stream role sends. The camera role is not affected.

    raw:  FOUREYES (raw), the untouched mosaic, 1152x648 per view. TD and the tracker rectify it. 28 fps.
    half: FOUREYES (quad), 576x324 per view, rectified by the Pi. 28 fps.
    full: FOUREYES (quad), 1152x648 per view, rectified by the Pi. Too much for it: 16 fps and overheating.
    """
    if size not in ("raw", "half", "full"):
        raise ValueError("quad size is raw, half or full")
    if "quad_size" not in state(host)["settings"]:
        raise RuntimeError("this FourEyes does not know quad_size yet: deploy the newer FourEyes-repo to it")
    return set_setting("quad_size", size, host)


def set_mode(mode_id, host=None):
    """live, shuffle, rgbsplit, ghost, wiggle, echo, smear, bands, portrait."""
    return _post("/api/mode", host, id=mode_id)


def set_param(mode_id, param, value, host=None):
    """Set a parameter on a mode (FourEyes applies it to the active mode, so switch first)."""
    set_mode(mode_id, host)
    return _post("/api/param", host, id=param, value=value)


def set_setting(key, value, host=None):
    """Global settings: near, far (depth mapping, metres), fps, depth_fps, num_disp, balance."""
    return _post("/api/setting", host, key=key, value=value)


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] == "state":
        print(summary())
    elif a[0] == "ndi" and len(a) == 3:
        print(set_ndi(a[1], a[2] in ("on", "true", "1")))
    elif a[0] == "role" and len(a) == 2:
        print(set_role(a[1]))
    elif a[0] == "quad" and len(a) == 2:
        print(set_quad_size(a[1]))
    elif a[0] == "mode" and len(a) == 2:
        print(set_mode(a[1]))
    elif a[0] == "param" and len(a) == 4:
        print(set_param(a[1], a[2], a[3]))
    elif a[0] == "set" and len(a) == 3:
        print(set_setting(a[1], a[2]))
    else:
        print(__doc__)
