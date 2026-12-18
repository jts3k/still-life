# still, life v2

v1 (the repo root: `scripts/`, `td/`) is kept as research. v2 is built one step at a time, and
each step is a component you can poke at in TD before the next is added. v1 modules stay
importable (`from shared import esn`) when we want to borrow one.

```
v2/
  scripts/sl2/     plain Python (no TD needed): device clients, models
  scripts/td/      TD-side code; build.py builds the network
  td/              still_life_v2.toe (save it here)
```

**Build:** save an empty TD project as `v2/td/still_life_v2.toe`, open the Textport, and run
`exec(open(project.folder + '/../scripts/td/build.py').read())`. Re-run it after any change.
It rebuilds the step components and keeps your custom-parameter values.

## Steps

### 1. FourEyes input (`/project1/foureyes`)

FourEyes (Pi 5 quad camera, `192.168.8.166`, UI at http://192.168.8.166:8000) sends NDI over
the GL.iNet Ethernet link. **Its NDI senders stay off between sessions until you switch them on.** The build
switches `main` and `depth` on, or you can run `python v2/scripts/sl2/foureyes.py ndi depth on`.

| Output | What it is |
|---|---|
| `main` | the camera's active mode (Live Depth, Pixel Shuffle, ...), rotated upright |
| `depth` | grey depth, white = near. Near/Far mapping set on FourEyes (`foureyes.py set far 4`) |
| `near` | white where depth > *Nearslice*: a crude body mask from depth alone |

Knobs: *Rotate* (the camera is mounted sideways), *Nearslice*, *Softness*.
Things to notice: frame rate (about 8–10 fps, because the Pi throttles when hot), how
blobby the depth is, the 0.25 m minimum range, and how much the near slice already
separates a body from the room.

Terminal control: `python v2/scripts/sl2/foureyes.py state | mode live | ndi quad on | set far 6`.

**Quad** (`quad` output): the four rectified views as 576×324 tiles, TL TR / BL BR. This is now
the main input. **Set the camera's touchscreen switch to TD STREAM** (or run
`python v2/scripts/sl2/foureyes.py role stream`): the Pi then skips effects and depth and sends only
`quad`, at about 28 fps. In CAMERA it manages about 10 fps, and the build turns `quad` on if it is off.

### 2. Refocus (`/project1/refocus`)

Synthetic-aperture refocus in TD, the same idea as FourEyes's "Refocus Ghost". The Pi has
already put all four views on one plane, so focusing at Z metres is just shifting camera *j* by
`offset_j / Z` and averaging. The offsets come from the calibration (`v2/config/foureyes_calib.json`,
a copy from FourEyes-repo) and `python v2/scripts/sl2/rig.py` prints them. TR is about 28 px·m and BL
about 24 px·m at tile size.

| Node | What to look at |
|---|---|
| `crop_XX` | each raw view: spot the parallax between them |
| `shift_XX` | each view moved so the focus plane lines up with TL |
| `mean4` | the average: sharp at Focus, ghosted elsewhere |
| `ghost_out` | crossfade TL → mean (*Ghost*), then *Rotate* |

Ghost size for something at distance Z ≈ `28 px × |1/Z − 1/Focus|`: a dancer at 2 m against a wall
at 6 m ≈ 9 px. It is strongest up close, and the rig's real aperture is small (10 cm). Going beyond
the real optics ("parallax > 1" on FourEyes) needs a per-pixel depth map.

### 3. Autofocus from the body (`/project1/autofocus`)

Pose runs outside TD, in `scripts/services/pose_stereo.py`. It takes one quad frame, runs MediaPipe
on TL and BL, and measures how far each torso joint moved between the two views: `Z = 24.3 / dy`.
TL and BL must come from the *same* frame, or movement would look like depth. That is why this is
one process and not two copies of the TD plugin.

```
v2\.venv\Scripts\python v2\scripts\services\pose_stereo.py --show
```

(or press *Start* on `/project1/tracker`, step 4). Then turn on **Auto** on `/project1/refocus`.

| Knob / channel | What it does |
|---|---|
| *Target* | nearest person, person 0 or person 1 |
| *Smooth* | seconds of lag. Low = twitchy, high = focus arrives late |
| *Offset* | focus behind (+) or in front of (-) the body: the dancer ghosts, the room sharpens |
| `af/seen0-1` | 1 while that body is tracked. Distances hold their last value when it is lost |
| `af/err` | px of disagreement between the views; low is good |

Limits: head and torso must be visible in both views, so stand about 1.5 m or more away. Precision
falls with distance: at 3 m, dy is about 8 px, so 1 px of error is roughly 0.4 m.

Setup (Python 3.11, because Windows Firewall already allows it and blocks NDI discovery for 3.12):
`py -3.11 -m venv v2/.venv`, then `pip install -r v2/requirements.txt` in it. Models go in `v2/models/`, from
`https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_full/float16/latest/pose_landmarker_full.task`
(and `heavy`).

### 4. Tracker (`/project1/tracker`)

Starts `pose_stereo.py` from TD, in `v2/.venv`, because TD's own Python has no MediaPipe. It quits when
TD does. Changes to the settings apply when you press *Start / restart*.

| Knob | What it does |
|---|---|
| *Start / restart*, *Stop* | run the tracker. *Status* shows its newest line; the full log is `v2/logs/pose_stereo.log` |
| *Show camera window* | both views with the skeletons drawn on |
| *Model* | Full is faster, Heavy is steadier |
| *Send skeletons*, *host*, *port* | where the skeletons go. 127.0.0.1:9999 is the Regressor's default; set the host for Live on another computer |

Skeleton messages, always 99 floats, grouped by axis (33 x, 33 y, 33 z), matching the poses stored in the Regressor:

| Address | Contents |
|---|---|
| `/pose/1`, `/pose/2` | centred on the hips: body shape, wherever the dancer stands |
| `/pose/raw/1`, `/pose/raw/2` | uncentred: x, y are 0..1 across the TL view, so position counts too |

Type the address into the Regressor. Person 1 here is `z0` / *Person 0* in autofocus. z is
MediaPipe's estimate, not metres. While a body is not seen nothing is sent, so the Regressor holds.
