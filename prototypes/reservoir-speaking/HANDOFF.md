# Reservoir Speaking: handoff

A browser prototype for **still, life**, a 2026–2028 performance installation by the dance duo slowdanger (Anna and Taylor), with Jesse Stiles as media designer. It demonstrates one idea from early system design: an **echo state network (ESN) that speaks**. A reservoir is trained as a character-level language model on a source text. While it generates text, audio from a microphone (contact mics and geophones in the real piece) disturbs the reservoir. The speech breaks down into chant-like strings of vowels and then re-forms as the echo fades.

Treat this as a sketch to iterate on. It is not production code.

## Files

| File | Role |
|---|---|
| `reservoir-speaking.html` | **Source of truth.** One self-contained page: HTML, CSS, JS and the ESN core inline. No build step. |
| `dev/esn_core.js` | The same ESN core as in the page (lines ~151–225), exported for Node tests. It is a copy, so keep both in sync, or have the page load the core from a single shared file. |
| `dev/test.js`, `dev/test3.js`, `dev/test4.js` | Node sampling tests used for tuning: baseline output, audio-disturbance gains, and feedback/leak changed after training. Run with `node dev/test.js [N] [ridge]`. |
| `dev/smoke.py` | Playwright smoke test (headless Chromium with a fake mic device): loads the page, trains, turns on the mic, drags the pad, takes screenshots, checks for errors and horizontal overflow. |

## Running it

- **Laptop:** open `reservoir-speaking.html` directly in Chrome. Live mic worked on `file://` in headless Chromium with a fake mic device. It hasn't been checked in a real browser yet.
- **Phone:** phone browsers only allow the mic over https. Serve the page with any static host (GitHub Pages, or `npx serve` plus a tunnel).
- **Claude artifact version** (https://claude.ai/artifact/3s1wsTu7pubbWCKJCHq6G5, private): the viewer's sandbox blocks the microphone. The page detects that it's inside a frame and shows a note. There, you disturb the reservoir by loading an audio file or using the gesture pad.

## How it works (as built)

### Reservoir: `buildESN(text, N, seed)`
- Vocabulary: the unique characters of the cleaned text. Cleaning collapses whitespace, straightens curly quotes and dashes, and lowercases by default. That gave V = 34 for the default text.
- Recurrent weights `W`: sparse, with K = 10 incoming connections per neuron and Gaussian weights. They are normalized to spectral radius ≈ 1 by power iteration (80 iterations, then the norm averaged over 20 more, because the matrix is non-normal and a complex dominant eigenvalue pair makes the estimate oscillate). The **live** feedback `rho` multiplies `W` at runtime, so changing it doesn't require retraining.
- `Win` (V×N): random ±(0.3–1.0). `Wa` (3×N): Gaussian weights for the audio features. Bias: Gaussian with σ = 0.2.

### Update: `stepESN(m, c, a, p)`
```
pre_i = rho·Σ W_ij x_j + inScale·Win[c,i] + b_i
        + audioGain·(Wa·a)_i + noise·U(−1,1)
x_i  ← (1−leak)·x_i + leak·tanh(pre_i)
```

### Training: `trainESN` (ridge regression readout, in the browser)
- Teacher forcing on the text, **with no audio input**. The reservoir never sees sound during training, so any sound pushes it off the paths it learned. That's the core mechanism.
- Short texts are repeated until they reach at least 4,000 characters. Training is capped at `maxT` = 12,000 steps (8,000 for N = 600). Washout is 60 steps.
- Readout features: φ = [x (N), one-hot of the current character (V), 1]. Including the one-hot input gives the readout direct bigram capacity, which noticeably improves output.
- Accumulates the matrices AᵀA and AᵀY sparsely, using the fact that the one-hot part is mostly zeros. λ = 1e-4 · T. Solves with Cholesky, F = N + V + 1.
- Runs in chunks of 300 steps with `setTimeout` yields so the progress bar can update. It takes about 1.6–1.8 s for N = 400 on a laptop. It still runs on the main thread.

### Generation: `genChar()`, called from the `frame()` rAF loop
- `readoutESN` → `sampleESN` (softmax(y/τ)) → feed the sampled character back in → `stepESN` with the audio features.
- τ = `temp + chaos·level`
- `audioGain = dist·0.4`, `noise = dist·0.8·level`
- Characters per second: `rate · ((1−gate) + gate·min(1, 2.5·level))`. Gate = 0 means it always speaks. Gate = 1 means it speaks only while it hears sound.
- The reservoir steps **once per character**, not per audio frame. Audio features are smoothed with envelopes (attack 0.5, release 0.07 per frame), so each character step sees a summary of the recent sound.
- Each character gets a "heat" from level × disturbance, in four buckets that become CSS classes `h1c`–`h3c` (red tint; red bold uppercase at the top).

### Audio features: `analyse()`
- AnalyserNode with fftSize 2048 and no smoothing.
- **Level:** RMS → dB + trim, mapped from −60…−6 dB to 0…1.
- **Brightness:** spectral centroid / 6 kHz.
- **Onsets:** positive spectral flux / total magnitude.
- Brightness and onsets are gated by level, so silence gives zeros.
- The gesture pad sets its own values (level from drag speed, brightness from height, onsets from speed), merged with `max()`.

### UI and state
- Sliders are defined in the `SL` array. Presets are in `PRESETS` (stage, echo, dream).
- localStorage (wrapped in try/catch) uses the keys `rs_settings`, `rs_trim` and `rs_corpus`.
- The neuron grid is drawn on a canvas. Colors come from a hidden probe element, because canvas can't parse CSS `light-dark()`. Reading the variable directly drew everything grey.
- Design: steel-grey background, near-black text, one signal red for disturbance (`--sig`); Archivo + IBM Plex Mono from Google Fonts. Dark mode uses `light-dark()` plus overrides on `[data-theme]`.

## Tuning findings (don't relearn these)

1. **Strong steady input locks the reservoir into one repeated letter** ("eeeeee…"). An audio gain of 2–5 with constant features killed the output completely.
2. **Silence must inject exactly zero.** An early version centered the features (v − 0.25), which left a constant offset during silence and ruined the text permanently. Features are now non-negative and gated by level.
3. **The usable range is audioGain ≈ 0.1–0.4.** In that range, sound turns the text into vowel-heavy chant ("EEIEEI IREEE"), and it rebuilds into fragments ("…mile miror (1934), the work…") as the sound decays. Adding uniform noise scaled by level, plus the temperature rise, keeps the disturbed state from collapsing into a single vowel loop.
4. **Changing settings after training also gives usable variations.** Feedback 0.85 drifts but stays readable. 1.1 gives looser recombination. 1.3 gives looping vowel babble ("dreaming"). Leak 0.3 turns the output into fragments made-up from bits of words. Leak 0.9 stays readable but drifts.
5. The default text, the project description, is only 901 characters. Longer texts (5–50 pages) should produce a richer, stranger vocabulary. That hasn't been tested yet.

## Known rough edges

- Untested on real phones, iOS Safari, or with real contact mics. `getUserMedia` requests `echoCancellation`, `noiseSuppression` and `autoGainControl` all set to false, which matters for contact mics.
- Training blocks the main thread in chunks. Moving it to a Web Worker (from a blob: URL) would keep the page smooth on phones.
- The spectral radius estimate is approximate.
- The training note reports the source length, not the length after repetition or the cap.
- An audio file you load plays through the speakers. That's fine for demos, but a monitor on/off toggle would help.
- Trained models aren't saved. Every load retrains with a new random seed (`Date.now()`), so results differ from load to load.

## Next steps (from the design conversation, roughly in priority order)

1. **Voice.** The goal is speech that sounds alien and sculptural, not human. Send the output to **espeak-ng** (for example a WASM build) instead of neural TTS. Browser `speechSynthesis` works as a stopgap. A stronger version trains on **phonemes** instead of letters (convert the source with an espeak-ng phonemizer and send phonemes straight to the synthesizer), producing pronounceable non-English.
2. **Save and load models** as JSON (weights, readout, vocabulary, seed) for repeatable behavior in performance.
3. **The wider system architecture this fits into:** input adapters fold any source (contact mics, geophones, body tracking) into a fixed-size, normalized shared vector at one control rate. The reservoir is the core, and output adapters (this text generator, synth parameters, video, DMX) read from it. Possible steps: a body-tracking input via MediaPipe, more audio features or channels, and **OSC output** to Max/RNBO/TouchDesigner (a browser needs a WebSocket→OSC bridge). Each stream should describe itself: name, dimensions, rate and range.
4. **Who leads.** Add modes beyond "performer acts, media follows": closed-loop autonomous generation, a readout trained to predict the input ahead of time, a slow second reservoir that sets larger structure, and a blend control between driven and autonomous.
5. **Legibility.** A PCA trajectory of the reservoir state drawn as a persistent trace (a "residue" drawing), or a "teach the grammar" mode that starts with low feedback and gradually raises it.
6. **Eventually port to small hardware** (Raspberry Pi class). The core is cheap: one inference step at N = 400 takes under 0.1 ms in Node.

## Conventions for continuing

- Keep the page a single self-contained file. Then it can be republished as a Claude artifact, which blocks network requests other than a few CDNs and Google Fonts, and blocks the mic.
- Re-run `dev/smoke.py` after UI changes, and the `dev/test*.js` scripts after changes to the ESN core.
