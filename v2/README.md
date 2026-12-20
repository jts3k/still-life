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

FourEyes (Pi 5 quad camera, UI at http://192.168.8.166:8000) sends NDI over the GL.iNet Ethernet link.
Without the router, use the laptop's Mobile hotspot: `HOSTS` in `foureyes.py` lists the addresses tried. **Its NDI senders stay off between sessions until you switch them on.** The build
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

**Quad** (`quad` output): the four rectified views, TL TR / BL BR, 1152×648 each. This is the main input.
**Set the camera's touchscreen switch to TD STREAM** (or run `python v2/scripts/sl2/foureyes.py role stream`).
The Pi then skips effects and depth and sends its sensor picture untouched as `FOUREYES (raw)`, and the
straightening and colour matching happen here on the GPU:

| Node | What to look at |
|---|---|
| `ndi_raw` | the mosaic as it arrives: bent lenses, views in the order BL TL / TR BR |
| `rectify` | lens distortion out, all four on one plane, sorted TL TR / BL BR |
| `colour_gains` | 4 pixels: what brings each camera's colour to TL's. Drifts over a few seconds |
| `colour_match` | `rectify` with those applied |
| `pick_views` | ours from raw, or the Pi's own quad |
| `to_tracker` | passes the quad (576×324 per view) to the tracker inside this computer, so the Pi sends only one stream. One is about 125 Mbps; two are too much for Wi-Fi, and the picture blinks to black |

| Knob | What it does |
|---|---|
| *Four views from* | *Whichever is sending* follows the touchscreen switch by itself |
| *Match the cameras' colours* | turn it off if one view looks too bright. It compares the middle of each view, which goes wrong when something is closer than about a metre |

In CAMERA the Pi keeps its effects and sends its own 576×324 quad at about 10 fps (if its quad sender is on).
`foureyes.py quad half` makes TD STREAM send the small Pi-made quad too; `quad raw` goes back.
Measured with a receiver connected: `raw` 28 fps at 71 °C; the Pi doing the same size itself (`quad full`) 16 fps at 84 °C.
The calibration in `v2/config/` must match the one on the Pi: re-copy it after recalibrating, then build `foureyes` and `refocus` again.

### 2. Refocus (`/project1/refocus`)

Synthetic-aperture refocus in TD, the same idea as FourEyes's "Refocus Ghost". The Pi has
already put all four views on one plane, so focusing at Z metres is just shifting camera *j* by
`offset_j / Z` and averaging. The offsets come from the calibration (`v2/config/foureyes_calib.json`,
a copy from FourEyes-repo) and `python v2/scripts/sl2/rig.py` prints them. TR is about 28 px·m and BL
about 24 px·m at 576×324, twice that at 1152×648.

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

Pose runs outside TD, in `scripts/services/pose_stereo.py`. It takes one quad frame (from
TD's `to_tracker`, or straight from the Pi when TD is not running), runs MediaPipe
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

### 5. Depth and mask (`/project1/depth`)

Distance per pixel, computed on this machine's GPU from the same quad frame as the picture. The Pi's own `depth`
stream is slower (about 10 fps) and is a separate stream, so it can trail a moving body. The shaders are in
`scripts/td/glsl/`.

| Node | What to look at |
|---|---|
| `prep` | local detail only, so the cameras' different exposures don't matter |
| `match` | tries *Steps* distances per pixel and keeps the one where the views agree. Raw and speckled |
| `fill1`-`fill3` | doubtful pixels borrow from trusted neighbours of similar colour |
| `smooth` | calms flicker; big confident jumps pass straight through |

| Output | What it is |
|---|---|
| `depth` | metres (looks white, because values go above 1) |
| `view` | the same for looking at, white = near |
| `conf` | how much to trust each pixel |
| `mask` | white inside the slice of distance you chose |
| `cut` | TL with everything outside the slice removed |

All are seen from TL and follow refocus's *Rotate*, so they line up with `ghost_out`.

| Knob | What it does |
|---|---|
| *Near*, *Far*, *Softness* | the slice, in metres |
| *Follow*, *Thickness* | centre the slice on the tracked body instead (needs the tracker, step 4) |
| *Trust* | leave out pixels less certain than this. 0 = keep everything |
| *Smoothing* | seconds. High = calm, but trails behind movement |
| *Right cameras' vote* | TR and BR help with upright edges (limbs), but are exposed about 18 ms after TL and BL. Lower it if fast movement smears |
| *Closest*, *Steps* | search range and fineness. Fewer steps = less GPU |

Limits: blank walls and darkness give nothing to match on (check `conf`). Heads against a blank wall get a
halo. The floor near the dancer is at the dancer's distance, so it is in the mask too. One pixel of error
is about 0.15 m at 2 m and 0.4 m at 3 m.

### 6. Bodies (`/project1/bodies`)

Stick figures over the picture: white = where the body is now, red = where it may be in *Predict ahead* seconds.
Project `BODIES_OUT`. Add this step without touching the rest of the network:

```
exec(open(project.folder + '/../scripts/td/build.py').read(), {**globals(), 'ONLY': ['bodies']})
```

Then press *Start / restart* on `/project1/tracker`, which does the tracking and the predicting.

| Knob | What it does |
|---|---|
| *Draw over* | the picture underneath. Found by itself if a TOP is called `REFOCUS_OUT` |
| *Predict ahead (s)* | how far ahead the ghost looks, 0 to 30. Works live |
| *Fade unsure ghosts* | 1 = a ghost with nothing similar to go on is nearly invisible. 0 = always solid |
| *Output size x background* | draw lines finer than the picture |

`overlay_out` is the figures alone, see-through, for your own compositing.

How the ghost is made (`scripts/sl2/predict.py`): it remembers every pose since the tracker started, finds the
moment whose last second looked most like the last second now, and shows what came next from where the body
stands now. So it needs to watch for a while first (until then it lets the current motion coast to a stop), it is
good at phrases that come back, and it guesses at anything new. The tracker's *Status* line shows
`vs standing still`: +100% = always right, 0% = no better than assuming the body stays put. The memory is lost when
the tracker stops.

### 7. Material (`/project1/material` + `/project1/StreamDiffusionTD`)

The predicted body made of whatever you type: `ethernet cables`, `cracked ice`, `red roses`. Uses Dotsimulate's
StreamDiffusionTD (0.3.1, already installed on this machine) with its sd-turbo 512x512 TensorRT engine. Needs step 6.

```
exec(open(project.folder + '/../scripts/td/build.py').read(), {**globals(), 'ONLY': ['material']})
```

Press *Start stream* (about a minute to load), run the tracker, and project `MATERIAL_OUT`. The build loads
StreamDiffusionTD into the project if it is not there, and never replaces it afterwards. On a machine without it,
drop the .tox into /project1 by hand, name it `StreamDiffusionTD` and build again.

| Node | What to look at |
|---|---|
| `guide_out` | the body as a solid shape with coloured strands: what StreamDiffusion is given |
| `generated` | what it made of it |
| `place` | cut off its black background and put where the body was when the picture was asked for |

| Knob | What it does |
|---|---|
| *Made of* | the material. Works live. Do not write "person" or "body": the shape already says that, and the words turn it into anatomy |
| *Text before / after* | wrapped around it: "a dense tangle of ... , macro photo, black background" |
| *How much to change* | low = the guide shows through, high = more like the text, less like the body. 0.5-0.7 is good |
| *Strands*, *Colour* | what the generator gets to work with. Lower *Colour* for pale or single-coloured things |
| *Which body* | predicted, or the live one |
| *Stray from the body* | how far loose ends may stick out |
| *Framing* | *Whole picture*: StreamDiffusion gets the full frame (896x512), so the body keeps its place and size by itself. *Close up*: only a square around the body (512x512), sharper and faster, then scaled back into place. Stop and start the stream after changing it |
| *Picture delay* | seconds between asking for a picture and getting it (about 0.2). It hardly matters for whole picture; if it is off, close up puts it in the wrong place at the wrong size |
| *Stick figures opacity* | 0 hides the lines |

One body at a time. *Person* on Auto stays with one body until it is gone, then takes the other.

## Voice (separate from TD)

[voice/](voice/README.md): a Max patch and Max for Live device with a synthetic voice that talks by itself,
out of a reservoir that learns from the speech it hears. Windows and Mac. It uses OSC ports 9020 (in) and 9021 (out).
