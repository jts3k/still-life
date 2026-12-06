# still, life: learning system prototype handoff

**For:** Claude Code, working with Jesse Stiles (media designer)
**Written:** 2026-12-06
**Deadline:** rough demos ready for a residency with slowdanger (Anna Thompson and Taylor Knight) at the **Barnard Movement Lab, NYC, in about two weeks**. Earlier planning notes give conflicting dates (Dec 15–19 vs Dec 17–21), and the space is booked only through Dec 20. **Confirm the dates with Jesse.**

---

## 1. Project context

*still, life* (2026–2028) is a hybrid performance installation and sculptural exhibition by slowdanger, with Jesse as media designer. The body is staged as a shifting sculptural instrument, entangled with discarded industrial materials, and the work references Escher's *Still Life with Mirror* (1934). Its themes include paradox, recursive perception, decay and labor, power as never neutral, and cycles of activation and residue. It has to work both as a **durational gallery installation** and as a **stage performance**. The touring model brings in local collaborators at each stop. The work builds on Jesse's **Regressor**, a Max for Live ML regression device that maps performer pose to sound.

Jesse's background: deep Max/MSP, RNBO, TouchDesigner and physical computing; ML tools (Regressor, FluCoMa); a former Music Supervisor for the Merce Cunningham Dance Company. He's highly technical, so skip the basics.

## 2. The core design problem

Anna and Taylor **haven't fixed the inputs and outputs**, and they may change during the process. So the system has to be a **data architecture with swappable edges**, not a fixed mapping. The likely final inputs are contact mics on materials, geophones, and body tracking. The likely final outputs are sound, projection and lighting. The collaborators lean toward small, cheap, modular hardware (Raspberry Pi class), but **hardware is deliberately deferred**: solve it as a data problem first, and keep the core portable.

Two ideas Jesse wants to explore:
- **Prediction:** the media shouldn't only *follow* what happens live. It should also *anticipate*, and sometimes lead.
- **A shared latent space:** different input types map into one common representation, so any input can drive any output.

## 3. Residency demo scope (what to build now)

**Inputs:** audio (mic), body tracking (camera), speech via STT.
**Outputs:** a **wireframe body** moving in 3D space, **audio**, **text**.

**Platform conventions (from Jesse):**
- Prototype in **TouchDesigner**, using Python libraries as needed.
- **All Python lives in `scripts/`** as real `.py` files. Nothing is authored inside TD DATs. Any DAT that holds code must load it from an external file (Text DAT `file` parameter with sync to file turned on; extensions and callbacks point at synced DATs).
- **git** for version control.

## 4. Architecture

### 4.1 Three layers (design principle)

```
 INPUT ADAPTERS            SHARED LAYER / CORE                 OUTPUT ADAPTERS
 audio  ─┐                                                    ┌─▶ wireframe body (live / predicted / generated)
 pose   ─┼─▶ features ─▶ normalize ─▶ shared vector z (fixed D) ─▶ ESN core ─┼─▶ audio params
 speech ─┘                                (latent)        (memory, prediction) └─▶ text (reservoir speaking)
```

- **Fix the dimension in the middle and let the edges vary.** Each input adapter turns its source into a normalized, fixed-rate feature stream. The core only ever sees the shared vector `z`. Each output adapter is a small mapping from core state or `z` to its targets, trained by example in Regressor style. That way swapping a sensor or a synth means retraining one adapter, not the system.
- **Silence and stillness map to zero.** Each feature should sit at 0 when its source is inactive. (A lesson from the reservoir-speaking prototype, §8: a constant offset in the input permanently corrupts the reservoir's behavior.)

### 4.2 Process layout (recommended)

TouchDesigner is the **I/O and rendering hub**. The heavy ML runs in **separate Python processes**, and everything talks over **OSC/UDP on localhost**. Reasons:
- TD 2025 builds ship Python 3.11, and adding packages into TD's own Python causes conflicts (TD's tools rely on its bundled NumPy and OpenCV). External processes keep torch, faster-whisper and so on out of TD. Derivative's TDPyEnvManager is an option if something truly must run inside TD.
- The core stays **portable** (a later move to a Pi, or Max/RNBO receiving the same OSC) and **testable** with pytest. The other half of Claude Code's work is in TD, which it can't operate directly.
- A blocking model call can't drop TD frames.

| Process | Responsibility | Notes |
|---|---|---|
| **TouchDesigner** (`td/still_life.toe`) | Camera → MediaPipe pose; render the wireframe bodies; display text; audio output (or forward to Max); control panel; record video for review | Use the torinmb **MediaPipe TouchDesigner plugin** (GPU, Mac and PC). Its 2-person pose mode is described as jittery and not true multi-pose tracking, which matters with **two dancers** (see open questions). |
| `scripts/services/audio_service.py` | Mic → features at the control rate → OSC | `sounddevice` + numpy. Alternative: compute features in TD, but a Python service keeps it portable and consistent. |
| `scripts/services/stt_service.py` | Mic → streaming transcription → OSC text plus a sentence embedding | `faster-whisper` (CUDA) on Windows/NVIDIA. On Apple Silicon, consider `mlx-whisper` or `whisper.cpp`. Embedding: a small sentence-transformer (e.g. all-MiniLM-L6-v2) reduced to a few dimensions. |
| `scripts/services/core_service.py` | Normalizer, shared latent, ESN core, prediction readouts, output adapters, recorder, trainer | numpy + scikit-learn; torch only if needed. Fixed 60 Hz clock, sample-and-hold of the latest inputs. |
| `scripts/tools/` | Offline training, replaying recordings, simulators | Lets everything run with **no camera or mic**, which is essential for development and tests. |

### 4.3 Data contract (OSC)

Define it in `config/streams.yaml` and enforce it in `scripts/shared/schema.py`. Every stream **describes itself** (name, dims, rate, range, labels) and announces that on startup and every few seconds at `/sl/meta/<stream>`, so adapters can be hot-swapped and discovered.

```
/sl/in/audio/feat     f[k]   level, brightness (centroid), onset (flux), + ~8 mel bands, 0..1
/sl/in/pose/raw       f[99]  33 MediaPipe landmarks × xyz, hip-centered, scale-normalized
/sl/in/pose/feat      f[k]   quantity of motion, velocity, extension/contraction, height, jerk …
/sl/in/speech/text    s      transcribed phrase (partial + final flag)
/sl/in/speech/embed   f[d]   reduced sentence embedding; /sl/in/speech/rate f
/sl/core/z            f[D]   shared vector (D ≈ 16 to start)
/sl/core/state        f[n]   PCA-reduced reservoir state (for visualization)
/sl/out/pose/live     f[99]  smoothed live pose (pass-through for rendering)
/sl/out/pose/pred     f[99]  predicted pose at horizon h
/sl/out/pose/gen      f[99]  generated / cross-modal pose
/sl/out/audio/params  f[m]   synth parameters
/sl/out/text          s      generated characters/words
/sl/ctrl/*                   horizon, blend, rho, leak, temp, record start/stop, train, preset
```
Ports go in `config/ports.yaml` (e.g. TD listens on 9000, core on 9001). Use a 60 Hz control rate to start.

## 5. The core: ideas to implement

### 5.1 Echo state network (reservoir computing)
A fixed random recurrent network with feedback. Only linear readouts are trained, using ridge regression, which takes seconds. It accepts inputs of any size through random input weights, has fading memory, and is cheap enough for a Pi.
`x ← (1−leak)·x + leak·tanh(rho·W·x + Win·z + b)`; `y = Wout·[x; z; 1]`.
Feedback (spectral radius) below 1 means echoes fade. Near 1, memory gets long. Above 1, it sustains itself. **Feedback and leak can be changed live** and act as compositional controls. Jesse thinks of it as an FDN reverb with saturation, at control rate.

### 5.2 Prediction (the media leads as well as follows)
Implement these in rough priority order:
1. **Predictive readout.** Train `Wout` to output `z(t+h)`, or the pose at `t+h`, with h roughly 0.25–2 s and a live slider. **Demo: a "ghost" wireframe body that moves ahead of the dancer.** Its mispredictions are expressive material in themselves.
2. **Free-run (closed loop).** Feed predictions back in as the next input, so the ghost keeps dancing after the dancer stops.
3. **Driven ↔ autonomous blend.** A control `α` that mixes external input with fed-back prediction. "Who leads" becomes something you compose, which ties to the project's themes of power and framing.
4. Later: a slow second reservoir for minute-scale structure (useful in gallery mode); readouts that predict what's about to happen.

### 5.3 Shared latent space (staged)
- **Stage A, no training data needed:** hand-designed descriptors per modality (energy, density, smoothness, periodicity, novelty; something close to Laban effort qualities, which is a vocabulary dancers know), plus running normalization, concatenated or randomly projected to D dimensions.
- **Stage B, at the residency, from paired recordings:** **CCA** (canonical correlation analysis) between synchronized audio features and pose features. It's linear and trains instantly, and it gives a shared space where both modalities land, which enables **body → sound and sound → body**. Also **pose PCA**: 8–12 principal components of the dancers' pose space, so that any predicted or generated pose is decoded through the PCA and always looks like a plausible body.
- **Stage C, after the residency:** a learned cross-modal latent (contrastive or multimodal autoencoder), plus speech in the same space.

### 5.4 Legibility
Complex feedback can hide the interactivity. Build in ways to make it visible:
- An optional direct one-to-one channel.
- Low feedback first, raised gradually, so the audience learns the grammar.
- Moments of stillness that reveal the echo.
- A **PCA trajectory of the reservoir state** drawn as a persistent trace (a "residue" drawing).
- The ghost body itself, which is a very legible picture of prediction.

## 6. Proposed residency demos, in priority order

1. **D0, foundation:** all three inputs streaming and normalized, with live meters. A **synchronized session recorder** (all streams, timestamps, take metadata to `data/sessions/…`) and **one-click training** from a recorded take. Without this, nothing else can be trained on Anna's and Taylor's movement.
2. **D1, ghost body (prediction):** live wireframe body plus predicted ghost, with horizon, blend and free-run controls.
3. **D2, cross-modal:** sound → body (the materials "dance" a wireframe) and body → sound, through Stage A descriptors first, then CCA once paired takes exist.
4. **D3, speaking reservoir v2:** port the reservoir-speaking prototype (§8) to Python in the core service, driven by `z` instead of only by audio. **STT words are added to its corpus live**, so what the performers say becomes its vocabulary.
5. **Stretch:** the residue trajectory drawing; a slow layer; output audio sent to transducers on materials, closing the loop through the room, in the spirit of Tudor's *Rainforest*.

Each demo should be a **scene/preset** in TD that can be switched from one control panel, and should run from a recorded take as well as live, so it can be shown when the camera or mic is unavailable.

## 7. Suggested repo layout

```
still-life-system/
  README.md
  HANDOFF.md                    # this file
  .gitignore                    # data/, models/*.npz (optional), .venv/, TD Backup/, incremental *.N.toe saves
  config/
    streams.yaml  ports.yaml  presets/
  td/
    still_life.toe              # keep it thin: mostly I/O, render, and DATs synced to files
    toxes/                      # externalized COMPs (.tox), MediaPipe plugin (or documented download)
  scripts/
    td/                         # code that runs INSIDE TD: extensions, callbacks, startup (sys.path),
      build_network.py          #   optional script that builds the TD network reproducibly
    services/                   # audio_service.py, stt_service.py, core_service.py
    shared/                     # schema.py, osc.py, features.py, esn.py, latent.py, recorder.py, normalize.py
    tools/                      # replay.py, simulate.py, train.py, inspect_session.py
  tests/                        # pytest for shared/ and services (no TD needed)
  data/sessions/                # gitignored recordings
  models/                       # trained readouts and PCA/CCA (small .npz files are fine to commit)
  prototypes/reservoir-speaking/  # the earlier browser prototype and its handoff
  requirements.txt (or pyproject.toml), with separate extras for services vs. TD-side
```

**TD conventions:**
- On startup, add `project.folder + '/scripts'` to `sys.path`, from a startup Execute DAT that is itself synced to `scripts/td/startup.py`.
- Code that runs inside TD should import only what TD ships (numpy is available).
- `.toe` files are binary: commit them, but avoid parallel edits, and push logic into scripts and `.tox` files.
- A `build_network.py` that creates operators through TD's Python API makes the network reproducible and reviewable in git. It's worth considering, given that Claude Code can't click around in TD. TouchDesigner MCP servers exist (e.g. "tdmcp") that could let Claude Code drive TD directly. They're unvetted, so evaluate one only if Jesse wants to.

## 8. Prior work: reservoir-speaking prototype (include it in the repo)

A single-file browser prototype (`reservoir-speaking.html`, Dec 2026) with its own `HANDOFF.md`, delivered as `reservoir-speaking-handoff.zip`. An ESN trained as a character-level language model on a source text (default: the still, life project description). Mic features (level, brightness, onsets) disturb it during generation. Findings that carry over to the core:
- Train with **no external input**. External input then pushes the reservoir off the paths it learned, which is the expressive effect.
- **Strong steady input locks it into one repeated letter** ("eeee"). Usable audio gain was about 0.1–0.4. Noise scaled by level, plus a sampling-temperature rise, kept the disturbed output varied.
- Readout features `[x; one-hot input; 1]`, ridge λ ≈ 1e-4·T. N = 400 trains in under 2 s in the browser.
- Changing feedback and leak after training gives usable "modes": responsive, echoing, and dreaming (feedback > 1 → looping babble).
- Voice ideas for later: **espeak-ng or formant synthesis, not humanlike neural TTS**; a variant trained on phonemes instead of letters; RAVE trained on recorded speech for speech-like texture.

## 9. Open questions to ask Jesse first

1. **The residency machine:** OS and GPU. Jesse has a Windows desktop with an RTX 5090 ("Kraken") and a Mac Studio at home. Which one travels, or is it a laptop? This decides the STT backend and whether CUDA is available.
2. **Camera and two bodies:** webcam vs. depth camera (ZED/Orbbec). How to track **two dancers** reliably: two cameras, the MediaPipe Python pose landmarker with `num_poses=2` in a separate process, or a depth camera.
3. **Audio output:** TD audio CHOPs, or forward `/sl/out/audio/params` to Max/RNBO (Jesse's home turf; an RNBO VST3 inside TD's VST host is another route to check).
4. **Audio hardware:** will contact mics or geophones and an interface be available at the residency, or a laptop mic only? (On Windows, ASIO may not let TD and a Python service share a device.)
5. **TD build and license** (2025 official assumed).
6. **The final residency dates.**

## 10. Working agreements

- Keep the core runnable and testable **without TouchDesigner** (simulators and replays).
- Commit small and often, with clear messages. Never commit recordings or large models.
- Prefer simple, legible models that can be retrained in seconds at the residency (ESN, ridge, PCA, CCA) over anything that needs hours of training. Deep models can wait until after the residency.
- Favor robustness over features. On the day, the demos must start reliably, recover from a lost camera or mic, and switch scenes from one panel.
