"""Stereo pose: FourEyes raw or quad (NDI) -> MediaPipe on TL and BL -> body distance -> OSC to TD.

Both detections come from the same quad frame, which is the point of doing this outside TD:
TL and BL are captured simultaneously, so the vertical offset between the same joint in the
two views is pure parallax, giving distance.

    v2\\.venv\\Scripts\\python v2\\scripts\\services\\pose_stereo.py            # live, OSC to TD :9010
    ... --show                       # debug window: both views, skeletons, distances
    ... --model heavy                # slower, steadier landmarks
    ... --files "data/quad/*.jpg"    # run on saved quad frames instead of NDI
    ... --skel-host 192.168.1.20 --skel-port 9999    # skeletons to another computer (port 0 = off)
    ... --save data/quad --save-every 30   # save some quad frames for later tests

OSC out (all floats, one value each, so a TD OSC In CHOP gets plain channels):
    /af/n            people with a trusted distance (0-2)
    /af/near         distance of the nearest person (m)
    /af/z0, /af/z1   distance of person slot 0 / 1 (m)
                     (distances HOLD their last value when a body is lost; they start at 2 m)
    /af/seen0, seen1 1 while that person has a trusted distance, else 0
    /af/x0, /af/x1   torso centre in TL, 0..1 (left -> right as the camera sees it)
    /af/err          mean epipolar error of the torso (px): low = the two views agree
    /af/fps          frames processed per second
    /bodies          (to --bodies-port) 161 floats for TD's stick figures: live 0, ghost 0, live 1,
                     ghost 1, each 13 x [x, y, visibility] + how sure (0 = not there); then a counter,
                     plus 0.5 when the body to follow is the second (kept until that body is gone).
                     The ghost is where that body may be --horizon seconds from now (sl2/predict.py)
    /af/j0, /af/j1   33 x [x, y, z_m, vis] for each person (an OSC In DAT is better for these)

Skeletons also go to --skel-host:--skel-port (default 127.0.0.1:9999, the Regressor's port) as
/pose/1, /pose/2 and /pose/raw/1, /pose/raw/2. See sl2/skeleton.py for the layout. They need only
the TL view, so they keep coming when the distance cannot be measured.

OSC in, on --ctrl-port: /horizon <seconds>.

Only one copy runs per OSC port. TD's tracker component starts this with --parent-pid, so it quits with TD.
"""
import argparse
import glob
import os
import socket
import sys
import threading
import time

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
V2 = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(V2, "scripts"))
from sl2 import predict, rig, skeleton, stereo_pose as sp  # noqa: E402

import mediapipe as mp  # noqa: E402
from mediapipe.tasks.python import BaseOptions, vision  # noqa: E402
from pythonosc.dispatcher import Dispatcher  # noqa: E402
from pythonosc.osc_server import BlockingOSCUDPServer  # noqa: E402
from pythonosc.udp_client import SimpleUDPClient  # noqa: E402

TILE = rig.TILE
OFFS = rig.offsets(TILE)
PAIR = ("TL", "BL")
OFF = np.subtract(OFFS[PAIR[1]], OFFS[PAIR[0]])     # BL relative to TL, px*m


# ---------------------------------------------------------------- sources

class NDISource:
    """The quad from TD, or straight from the Pi: FOUREYES (raw), rectified here, or FOUREYES (quad).

    Straight from the Pi is for running without TD. Next to TD it means a second full-size stream,
    which is too much for Wi-Fi.
    """
    TD, RAW, QUAD = "(STILL_LIFE QUAD)", "FOUREYES (RAW)", "FOUREYES (QUAD)"
    STALLED = 3          # reads of 1 s without a frame before looking again (the camera may have switched)

    def __init__(self, source="auto", wait=10):
        import NDIlib as ndi
        self.ndi = ndi
        self.names = {"td": (self.TD,), "pi": (self.RAW, self.QUAD)}.get(source, (self.TD, self.RAW, self.QUAD))
        if not ndi.initialize():
            raise RuntimeError("NDI init failed")
        self.recv, self.raw, self.maps, self.missed = None, False, None, 0
        self.find = ndi.find_create_v2()        # kept, so it knows about sources that come and go
        if not self.connect(wait):
            if source == "td":
                raise RuntimeError("no picture from TD: build 'foureyes' again, and check /project1/foureyes/to_tracker")
            raise RuntimeError("no NDI source FOUREYES (raw) or (quad). Set the camera's touchscreen to TD STREAM, "
                               "or: python v2/scripts/sl2/foureyes.py role stream")

    def connect(self, wait=1):
        ndi, t0 = self.ndi, time.time()
        while time.time() - t0 < wait:
            ndi.find_wait_for_sources(self.find, 1000)
            found = {s.ndi_name.upper(): s for s in ndi.find_get_current_sources(self.find)}
            for name in self.names:
                src = next((s for n, s in found.items() if n.endswith(name)), None)
                if src is None:
                    continue
                if self.recv is not None:
                    ndi.recv_destroy(self.recv)
                rc = ndi.RecvCreateV3()
                rc.color_format = ndi.RECV_COLOR_FORMAT_BGRX_BGRA
                self.recv = ndi.recv_create_v3(rc)
                ndi.recv_connect(self.recv, src)
                self.raw, self.missed = name == self.RAW, 0
                print("NDI:", src.ndi_name, flush=True)
                return True
        return False

    def read(self):
        """Newest frame as a rectified quad, or None."""
        frame = self._newest()
        if frame is None:
            self.missed += 1
            if self.missed >= self.STALLED:
                self.connect()
            return None
        self.missed = 0
        if not self.raw:
            return frame
        size = frame.shape[1::-1]
        if self.maps is None or self.maps[0] != size:
            self.maps = (size, cv2.convertMaps(*rig.quad_map(size), cv2.CV_16SC2))
        return cv2.remap(frame, *self.maps[1], cv2.INTER_LINEAR)

    def _newest(self):
        """Drains anything queued so we never fall behind."""
        ndi, frame = self.ndi, None
        timeout = 1000
        while True:
            t, v, _, _ = ndi.recv_capture_v2(self.recv, timeout)
            if t != ndi.FRAME_TYPE_VIDEO:
                break
            frame = np.ascontiguousarray(v.data[:, :, :3])
            ndi.recv_free_video_v2(self.recv, v)
            timeout = 0
        return frame


class FileSource:
    def __init__(self, pattern):
        self.files = sorted(glob.glob(pattern))
        if not self.files:
            raise RuntimeError(f"no files match {pattern}")
        self.i = 0

    def read(self):
        f = cv2.imread(self.files[self.i % len(self.files)])
        self.i += 1
        time.sleep(1 / 15)
        return f


# ---------------------------------------------------------------- pose

def landmarker(model, n_people):
    path = os.path.join(V2, "models", f"pose_landmarker_{model}.task")
    opts = vision.PoseLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=path),
        running_mode=vision.RunningMode.VIDEO,
        num_poses=n_people,
        min_pose_detection_confidence=0.5,
        min_tracking_confidence=0.5)
    return vision.PoseLandmarker.create_from_options(opts)


def detect(lmk, bgr, ts_ms):
    img = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
    res = lmk.detect_for_video(img, ts_ms)
    return [np.array([[p.x, p.y, p.z, p.visibility if p.visibility is not None else 1.0] for p in person])
            for person in res.pose_landmarks]


def tiles(quad):
    h, w = quad.shape[0] // 2, quad.shape[1] // 2
    return {"TL": quad[:h, :w], "TR": quad[:h, w:], "BL": quad[h:, :w], "BR": quad[h:, w:]}


# ---------------------------------------------------------------- debug view

BONES = [(11, 12), (11, 23), (12, 24), (23, 24), (11, 13), (13, 15), (12, 14), (14, 16),
         (23, 25), (25, 27), (24, 26), (26, 28), (0, 11), (0, 12)]
COLS = [(0, 220, 255), (255, 120, 0)]


def draw(img, lm, col):
    h, w = img.shape[:2]
    pts = [(int(x * w), int(y * h)) for x, y in lm[:, :2]]
    for a, b in BONES:
        cv2.line(img, pts[a], pts[b], col, 1, cv2.LINE_AA)
    for j in sp.TORSO:
        cv2.circle(img, pts[j], 3, col, -1, cv2.LINE_AA)


# ---------------------------------------------------------------- process housekeeping

def only_copy(port):
    """Hold a local TCP port for as long as we run, so a second copy for the same OSC port refuses to start."""
    s = socket.socket()
    try:
        s.bind(("127.0.0.1", 30000 + port % 30000))
    except OSError:
        sys.exit(f"another pose_stereo.py is already sending to port {port}; close it first")
    return s


def exit_with(pid):
    """End this process when process `pid` (TouchDesigner) ends. Windows only."""
    import ctypes
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.OpenProcess.restype = ctypes.c_void_p
    k.WaitForSingleObject.argtypes = (ctypes.c_void_p, ctypes.c_uint32)
    h = k.OpenProcess(0x00100000, False, pid)          # SYNCHRONIZE
    if not h:
        sys.exit(f"parent process {pid} is not running")

    def wait():
        k.WaitForSingleObject(h, 0xFFFFFFFF)
        os._exit(0)
    threading.Thread(target=wait, daemon=True).start()


# ---------------------------------------------------------------- stick figures for TD

class Bodies:
    """Live bodies and their predicted ghosts, as the one fixed-length /bodies message."""
    HOLD = 0.3          # s a figure stays after its last detection, so one missed frame does not blink

    def __init__(self, people, horizon, host, port, ctrl_port):
        self.predictor = predict.Predictor(people, horizon)
        self.want = horizon
        self.osc = SimpleUDPClient(host, port)
        self.figs = [None] * people        # (time, 80 floats)
        self.count = 0
        self.main = 0                      # the body to follow: stays the same until it is gone
        if ctrl_port:
            d = Dispatcher()
            d.map("/horizon", self._horizon)
            threading.Thread(target=BlockingOSCUDPServer(("127.0.0.1", ctrl_port), d).serve_forever, daemon=True).start()

    def _horizon(self, _addr, *v):
        if v and np.isfinite(v[0]):
            self.want = float(v[0])        # applied by the main loop, between frames

    def see(self, k, landmarks, now):
        ghost, conf = self.predictor.update(k, now, landmarks)
        lm = landmarks[list(predict.JOINTS)]
        self.figs[k] = (now, [*lm[:, [0, 1, 3]].ravel(), 1.0,
                              # joints hidden now are hidden in the ghost too: their positions are made up
                              *np.column_stack([ghost, lm[:, 3]]).ravel(), max(conf, 0.01)])

    def send(self, now):
        self.predictor.set_horizon(self.want)
        self.count = (self.count + 1) % 1000
        out, here = [], []
        for k in range(2):
            f = self.figs[k] if k < len(self.figs) else None
            here.append(bool(f and now - f[0] < self.HOLD))
            out += f[1] if here[k] else [0.0] * 80
        if not here[self.main] and here[1 - self.main]:
            self.main = 1 - self.main
        self.osc.send_message("/bodies", [float(v) for v in out + [self.count + 0.5 * self.main]])

    def status(self):
        p = self.predictor
        s = [f"{100 * p.skill(k):+.0f}%" for k in range(len(p.tracks)) if p.skill(k) is not None]
        return f"ghost +{p.horizon:.1f}s  memory {p.seconds():.0f}s" + (f"  vs standing still {' '.join(s)}" if s else "")


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=9010)
    ap.add_argument("--model", default="full", choices=["lite", "full", "heavy"])
    ap.add_argument("--people", type=int, default=2)
    ap.add_argument("--skel-host", default="127.0.0.1")
    ap.add_argument("--skel-port", type=int, default=9999, help="0 = do not send skeletons")
    ap.add_argument("--bodies-port", type=int, default=9012, help="stick figures for TD")
    ap.add_argument("--ctrl-port", type=int, default=9013, help="listens here for /horizon; 0 = off")
    ap.add_argument("--horizon", type=float, default=5.0, help="seconds the ghost looks ahead")
    ap.add_argument("--parent-pid", type=int, default=0, help="quit when this process does")
    ap.add_argument("--show", action="store_true")
    ap.add_argument("--source", default="auto", choices=["auto", "td", "pi"],
                    help="td = the picture TD passes on, pi = straight from the camera, auto = td if it is there")
    ap.add_argument("--files")
    ap.add_argument("--save")
    ap.add_argument("--save-every", type=int, default=30)
    a = ap.parse_args()

    lock = only_copy(a.port)  # noqa: F841  (held until exit)
    if a.parent_pid:
        exit_with(a.parent_pid)
    src = FileSource(a.files) if a.files else NDISource(a.source)
    lmk = {c: landmarker(a.model, a.people) for c in PAIR}     # one per view: VIDEO mode tracks over time
    osc = SimpleUDPClient(a.host, a.port)
    skel = SimpleUDPClient(a.skel_host, a.skel_port) if a.skel_port else None
    slots = sp.Slots(a.people)
    bodies = Bodies(a.people, a.horizon, a.host, a.bodies_port, a.ctrl_port)
    if a.save:
        os.makedirs(a.save, exist_ok=True)
    print(f"pair {PAIR}, offset {OFF.round(2)} px*m, model {a.model}, OSC -> {a.host}:{a.port}, "
          f"skeletons -> {f'{a.skel_host}:{a.skel_port}' if skel else 'off'}")

    t0 = time.time()
    zs, xs = [2.0] * a.people, [0.5] * a.people      # held when a body is lost
    near, n_frames, n_win, fps, t_fps, last_print = 2.0, 0, 0, 0.0, time.time(), 0.0
    while True:
        quad = src.read()
        if quad is None:
            continue
        now = time.time()
        ts = int((now - t0) * 1000)
        tl = tiles(quad)
        people = {c: detect(lmk[c], tl[c], ts) for c in PAIR}
        if a.save and n_frames % a.save_every == 0:
            cv2.imwrite(os.path.join(a.save, f"quad_{int(now * 1000)}.jpg"), quad)

        # person slots follow the bodies in TL, so /pose/1 and z0 are always the same dancer
        slot_of = slots.assign([tuple(A[list(sp.TORSO), :2].mean(0)) for A in people[PAIR[0]]], now)
        if skel:
            for A, k in zip(people[PAIR[0]], slot_of):
                if k is not None:
                    for addr, vals in skeleton.messages(k, A):
                        skel.send_message(addr, vals)

        for A, k in zip(people[PAIR[0]], slot_of):
            if k is not None:
                bodies.see(k, A, now)
        bodies.send(now)

        found, ids = [], []   # (centre_x, centre_y, z, err, landmarks_with_z, BL landmarks), slot
        for ia, ib in sp.match(people[PAIR[0]], people[PAIR[1]], OFF, TILE):
            A, B = people[PAIR[0]][ia], people[PAIR[1]][ib]
            w, err = sp.joint_depths(A, B, OFF, TILE)
            z = sp.body_depth(w, err, np.minimum(A[:, 3], B[:, 3]))
            if z is None:
                continue
            zj = np.where((w > 1 / sp.Z_RANGE[1]) & (w < 1 / sp.Z_RANGE[0]), 1 / np.maximum(w, 1e-6), 0)
            j = np.column_stack([A[:, :2], zj, np.minimum(A[:, 3], B[:, 3])])
            c = A[list(sp.TORSO), :2].mean(0)
            found.append((c[0], c[1], z, float(err[list(sp.TORSO)].mean()), j, B))
            ids.append(slot_of[ia])

        seen_now = [0.0] * a.people
        for f, k in zip(found, ids):
            if k is None:
                continue
            zs[k], xs[k], seen_now[k] = f[2], f[0], 1.0
            osc.send_message(f"/af/j{k}", [float(v) for v in f[4].ravel()])
        if found:
            near = min(f[2] for f in found)
        n_frames += 1
        n_win += 1
        if now - t_fps >= 1:
            fps, n_win, t_fps = n_win / (now - t_fps), 0, now
        osc.send_message("/af/n", float(len(found)))
        osc.send_message("/af/near", float(near))
        osc.send_message("/af/err", float(np.mean([f[3] for f in found])) if found else 0.0)
        osc.send_message("/af/fps", float(fps))
        for k in range(a.people):
            osc.send_message(f"/af/z{k}", float(zs[k]))
            osc.send_message(f"/af/x{k}", float(xs[k]))
            osc.send_message(f"/af/seen{k}", seen_now[k])

        if now - last_print > 1:
            last_print = now
            seen = {c: len(people[c]) for c in PAIR}
            print(f"{fps:4.1f} fps  detected {seen}  matched {len(found)}  "
                  + "  ".join(f"z{k}={zs[k]:.2f}m{'' if seen_now[k] else ' (held)'}" for k in range(a.people))
                  + (f"  err={np.mean([f[3] for f in found]):.1f}px" if found else "")
                  + "  " + bodies.status(), flush=True)

        if a.show:
            views = [cv2.resize(tl[c], TILE, interpolation=cv2.INTER_AREA) for c in PAIR]
            for f, k in zip(found, ids):
                col = COLS[(k or 0) % 2]
                draw(views[0], f[4], col)
                draw(views[1], f[5], col)
                x, y = int(f[0] * views[0].shape[1]), int(f[1] * views[0].shape[0])
                cv2.putText(views[0], f"{f[2]:.2f} m", (x - 30, max(20, y - 40)), 0, 0.7, col, 2, cv2.LINE_AA)
            cv2.imshow("pose_stereo  (top: TL, bottom: BL)  q = quit", np.vstack(views))
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break


if __name__ == "__main__":
    main()
