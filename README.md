# still, life: learning system

Residency prototype for *still, life* (slowdanger, media design by Jesse Stiles). Residency: Barnard Movement Lab, Dec 18–20 2026.
Inputs (body, sound, speech) → one shared vector `z` → an echo state network that follows, anticipates and sometimes leads → outputs (wireframe bodies, audio parameters, text). See [HANDOFF.md](HANDOFF.md) for the design brief.

```
 TouchDesigner ──/sl/in/pose/raw──▶                                      ┌──▶ /sl/out/pose/{live,pred,gen}
 audio_service ──/sl/in/audio/feat─▶  core_service (60 Hz)                ├──▶ /sl/out/audio/params
 stt_service ────/sl/in/speech/*───▶  pose tracking → z → ESN → readouts ├──▶ /sl/out/text  (speaking reservoir)
 TD panel ───────/sl/ctrl/*────────▶  recorder · trainer · presets        └──▶ /sl/core/{z,state,status} → TD :9000
```

Everything talks OSC on localhost (`config/ports.yaml`: core listens on 9001, TD on 9000). The contract (addresses, sizes, ranges, labels, and the slots of `z`) is [config/streams.yaml](config/streams.yaml), and every stream announces itself at `/sl/meta/<name>`.

## Quick start

```powershell
py -3.11 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m pytest                                   # 25 tests, no TD/camera/mic needed
.venv\Scripts\python scripts\tools\train.py --sim                # fallback model (models/core_sim.npz, committed)
.venv\Scripts\python scripts\tools\launch.py --source sim --no-audio   # core with a simulated dancer
```

Then TouchDesigner (first time only): save a new project as `td/still_life.toe`, open the Textport and run

```python
exec(open(project.folder + '/../scripts/td/build_network.py').read())
```

This builds `/project1/sl`: OSC in/out, wireframe bodies (white = live, red = predicted ghost, grey = generated), text and status overlays, meters (`sl_chans` CHOP) and a control panel (`sl/panel`, custom parameters). Any parameter it couldn't set is listed in the Textport. Re-run it any time; it only replaces `/project1/sl`.

**Camera:** point `sl/pose_json` (a Select DAT) at the MediaPipe plugin's pose DAT output (JSON; two people are handled). Or point `sl/pose_in0` / `pose_in1` at a landmark CHOP. See [scripts/td/pose_out.py](scripts/td/pose_out.py) for the accepted layouts.
**Live:** `launch.py --audio-device "<name>"` (list devices with `scripts\services\audio_service.py --list`), and add `--stt` for speech.

## Code conventions

- All Python is in `scripts/`. TD DATs are Text DATs synced to `scripts/td/*.py`. The only code authored in TD is three generated one-line shims.
- `scripts/shared/` is numpy-only (it also runs inside TD or on a Pi). `scripts/services/` are the processes. `scripts/tools/` holds training, simulation and launch.
- Recordings go in `data/sessions/` (gitignored). Models go in `models/`: `core.npz` is the current trained model, `core_<stamp>.npz` are history (gitignored), and `core_sim.npz` is the committed fallback.

## Residency workflow

1. **Record** (panel → Record / Train): name a take, press *Record*, dance for 2+ minutes, press *Stop + save*. Record several takes with different qualities.
2. **Train**: set *Train on* to `last`, `today`, `all` or `take1,take2`, then press *Train now*. Training takes about 5–10 s in the background and the new model hot-swaps without a jump. The status line reports how well the ghost predicts compared with simply holding the current pose. Below about 90 s of tracked movement it tells you to record more.
3. **Play**: switch presets (`config/presets/*.yaml`), or move the sliders:

| Control | What it does |
|---|---|
| Horizon | how far ahead the ghost runs (0.25–2 s) |
| Alpha | 1 = the room drives the reservoir · 0 = it runs on its own predictions (free-run) · in between = shared leadership |
| Rho (feedback) | < 1 echoes fade · ~1.05 the ghost keeps moving after the dancer stops · ~1.2 bursts, then locks |
| Leak | reservoir speed (low = slow, geological) |
| Gen gain / smoothing | the generated (sound → body) figure |
| Source | live · simulator · replay a recorded take (demo with no camera or mic) |

**Control matrix** (`sl/matrix` table, `sl/matrix_help` explains every row and column): rows are sources (raw mic/body/speech features, reservoir signals `res1-4`, `energy_pred`, `surprise` = ghost-vs-dancer distance, `const` for baselines), columns are destinations (8 synth params, 3 speaking-reservoir disturbances, 4 visual opacities). `out = clip(Σ gain × source, 0, 1)`. Edits save to `config/matrix/<name>.tsv` and apply live; the panel's *Matrix* field switches files (`default`, `legible`, or make your own). Raw-input rows are the legible one-to-one routes; reservoir rows go through the ESN.

Speaking reservoir (`/sl/ctrl/text/...`): `rate temp dist chaos gate rho leak on`, `text/preset stage|echo|dream`. Final STT phrases are added to its corpus (`data/corpus_live.txt`) and it retrains in the background, so what the dancers say becomes its vocabulary.

## What's built (Dec 6) and what's next

- **D0** ✅ inputs normalized to a 60 Hz contract · synchronized recorder · one-click multi-take training · simulator + replay sources · meters
- **D1** ✅ ghost (residual horizon readouts; it beats "hold" from about 60 s of training data) · free-run · driven/autonomous blend
- **D2** ✅ Stage A: the generated body moves through the dancers' own pose PCA space, driven by the reservoir. Stage B: training on takes with sound fits CCA (audio ↔ body), giving learned sound → body (`Xmodal` blends it in) and body → sound (`/sl/out/audio/pred`, "what the movement sounds like", for Max/TD to map onto synths).
- **D3** ✅ speaking reservoir ported, driven by `z`, learns from STT. Voice (espeak-ng) not done.
- **Not yet verified in TD:** `build_network.py` and the `scripts/td/` runtime are untested in TouchDesigner (written against the TD Python API). First thing to run.
- Stretch: residue drawing from `/sl/core/state` (3-D PCA of the reservoir, already streamed) · slow layer · transducers.
