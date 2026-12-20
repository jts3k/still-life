# still, voice

A voice that talks to itself. It retells what it remembers, while a small neural reservoir mutates the words.
It also listens, and learns from what it hears, so people's words become its vocabulary. It does not answer: it talks
at the pace of the **Speed** dial, and at 0 it is silent. Everything runs on your computer, with no account or cloud service.

## Set up

You need Max 9, or Ableton Live 12 Suite (or Live with Max for Live). Windows, or a Mac with macOS 14 or later
(Intel Macs: macOS 15).

1. Unzip the `StillVoice` folder somewhere permanent. Keep its files together.
2. Open it:
   - **Live:** drag `StillVoice.amxd` onto an **audio track**. Pick your mic as the track's input and set Monitor to **In**.
   - **Max:** open `StillVoice.maxpat` and turn audio on. It listens to input 1.
3. The first time, it downloads what it needs by itself (about 75 MB, into the folder's `runtime`). The line at the bottom
   shows how far it is. You can type to it after a few seconds; it starts listening at **ready**. From then on it works
   offline (see [Offline](#offline)).
4. Its memory starts empty, so it is silent. Talk to it, type in the box and press Enter, or load a text with **Source text…**. What it hears turns up in what it says.

Through speakers it also hears, and learns from, itself. If you don't want that, use headphones or keep the mic away
from the speakers. The voice replaces the track's sound, so you don't hear the mic itself.

## Controls

| Memory | What it does |
|---|---|
| **Mutate** | How far it strays from what it remembers. 0 = repeats phrases word for word. 1 = only the length of the phrase is kept |
| **Temp** | Randomness of letters. Low = words it knows, high = babble |
| **Disturb** | How much the sound in the room shakes the reservoir. Loud moments break the words down more |
| **Chaos** | How much loudness adds to Temp |
| **Feedback** | Below 1, echoes of earlier words fade. Above 1 the reservoir feeds itself |
| **Leak** | Low = slow and stuck, high = quick and nervous |
| **Learn** | How strongly each phrase is learned, from now on, and how often it comes back. 0 = it learns nothing from people |
| **Forget** | How much older memory fades with each new phrase |

| Voice | What it does |
|---|---|
| **Speed** | How fast it talks, also mid-word. 0 = no speech and no text; it waits where it is. Very low = words stretched over seconds |
| **Pitch**, **Melody** | Base pitch; depth of the spoken melody. Melody 0 = monotone, below 0 = upside down |
| **Formant** | Size of the head. Low = giant, high = insect |
| **Breath** | From voice to whisper |
| **Tension** | Vocal cords, from soft and dull to pressed and buzzing |
| **Ring** | How long the mouth resonates. High = the formants whistle |
| **Glide** | How lazily the mouth moves. High = words melt into each other |
| **Volume** | Loudness |

| Switch or button | What it does |
|---|---|
| **Listen** | Transcribes the input and learns from it |
| **Hear self** | Keeps listening while it speaks. Off = it only listens while it is silent, for example at Speed 0 |
| **Speak** | Off = silent, but the text carries on |
| **Freeze** | Holds the current sound. On a vowel it becomes a drone to play with the dials |
| **Relearn** | Rebuilds its memory at the current Feedback and Leak. Until then, moving those two bends the speech |
| **Forget all** | Empties the memory: the text file and everything heard. It falls silent after the current phrase |
| **Source text…** | Start from a .txt file, up to 12,000 characters. This replaces everything it knows. `source.txt` is an example |

The voice dials act at once. The memory dials count from the next phrase on.

Too much nonsense? Lower **Mutate** or **Temp**, and press **Relearn** after moving Feedback or Leak.

What it hears is kept in memory only. It is never written to disk, and closing the device forgets it.

Good first moves: start at Mutate 0 and turn it up slowly. Say one odd phrase three times and wait for it to come back.
Freeze on a vowel, turn Ring up, then sweep Formant.
In Live, Mutate and the other dials can be automated and MIDI-mapped.

## How it works

Three parts, all on your computer: ears that transcribe, a memory that mutates words, and a voice that is synthesized live.

### Listening: sherpa-onnx with a streaming Zipformer

- The input (in Live, left and right mixed) is filtered below 6.5 kHz, resampled to 16 kHz and passed to Node in 40 ms
  chunks (`still-voice-ear.js`).
- [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) runs a streaming speech recognizer on the CPU: a Zipformer transducer,
  the English model by [Kroko / Banafo](https://huggingface.co/Banafo/Kroko-ASR) (68 MB), with greedy search. It transcribes
  while you speak, so words show up in **Heard** about 0.3 s behind the voice.
- A phrase ends after about 0.9 s without a new word, or after 10 s. Only whole phrases are learned.
- It also measures level, brightness and onsets every 40 ms. The last 3 seconds of these drive **Disturb** and **Chaos**.
- English only. Before learning, text is lowercased and reduced to letters, spaces and `' . , ? ! -`, so numbers are dropped.

### Memory: an echo state network that reads letters

- The reservoir is 800 neurons with 10 random connections each. It reads text one letter at a time, and a trained readout
  predicts the next letter. Only the readout learns. It is updated with each new phrase, in about 0.1–0.2 s (ridge regression).
- To speak, it picks a phrase it remembers: a sentence from the text file or a phrase it heard, at most 16 words. **Learn**
  makes heard phrases more likely to come back, **Forget** makes older ones fade.
- Then it retells the phrase letter by letter. In each word it may slip (**Mutate**, raised by **Disturb** × loudness).
  From there it finishes the word from its own predictions (**Temp**, plus **Chaos** × loudness) and may wander on into
  the next words. **Feedback** and **Leak** change how long the reservoir's echoes last.
- Limits: the text file counts up to 12,000 characters (about 2,000 words). Of heard phrases, the latest 150 are kept for
  retelling and **Relearn**; older ones leave a fading trace until Relearn. In practice **Forget** is the tighter limit: at
  0.05 a phrase has half its weight after about 14 newer ones. This also fades the text file. At 0 nothing fades.
- It starts empty and stays silent until it knows something. **Forget all** empties it again.

### Voice: phonemes, a mouth track, and a formant synth in gen~

No recorded voice and no neural network: the voice is built from a model of the throat and mouth. That makes it sound
robotic, but every part of it can be played while it speaks.

1. **Phonemes.** [espeak-ng](https://github.com/espeak-ng/espeak-ng), compiled to WebAssembly and run in Node, turns the
   text into phonemes (US English, IPA). It also pronounces invented words, which the reservoir makes plenty of.
2. **Mouth track** (`lib/mouth.js`). Each phoneme becomes a target for the mouth, from published measurements of
   adult male voices (Peterson & Barney 1952, Klatt 1980): three formant frequencies, voicing, breath, nasality, and hiss with its
   own pitch and width. Stressed vowels are longer and higher; stops are a closure, a burst and a puff of air. Statements fall at the end,
   questions rise. The targets are smoothed into 10 channels, one frame per millisecond, and written straight into a `buffer~`
   (`still-voice-mouth.js`).
3. **Synth** (`lib/formant.genexpr`, in `gen~`), after Klatt's formant synthesizer:
   - a glottal pulse with a softened spectrum (**Pitch**, **Melody**, **Tension**), with slight random wobble;
   - breath noise that follows the opening of the vocal cords (**Breath**);
   - a nasal pole and zero, which cancel until the nose opens;
   - five resonators in a row for the mouth, the first three from the track (**Formant** scales them all, **Ring** narrows them);
   - one more resonator for s, sh, f and the bursts of t, k and p.

   It reads the track at the rate set by **Speed**, so speed changes mid-word. **Glide** slows the mouth down, **Freeze** stops it.

How clear it is: in `test/formant.test.js` the built-in recognizer catches about 60% of the words in ten test sentences.

## Offline

After the first download, nothing goes online. Listening, learning and speaking all run on your computer. OSC only uses
this computer's local address. This was checked by running everything with network access blocked.

- The first download needs the internet, once per copy of the folder. It goes into `runtime` inside the folder: moving the
  folder keeps it; a new unzipped copy downloads again.
- For a computer that is never online: on Windows, copy the whole folder, `runtime` included, from a Windows computer
  where it has run. On a Mac, do the first download on that Mac (see [If something is wrong](#if-something-is-wrong)).
- Max itself may look for updates. That is not needed for this device.

## OSC (optional)

It listens on port **9020**, on this computer only, and sends to **127.0.0.1:9021**. To change these, edit the two
`oscin` / `oscout` messages in the patch. Only one copy at a time can use port 9020.

| Send to it | |
|---|---|
| `/voice/text "…"` | treat this text as if it had been heard (learn it) |
| `/voice/say "…"` | speak this text unchanged, after the current phrase |
| `/voice/mutate 0.5` | any control: `mutate temp disturb chaos feedback leak learn forget listen hearself speak freeze volume speed pitch melody formant breath tension ring glide` |
| `/voice/disturb 0.8 0.5 0.2` | level, brightness and onsets, 0–1: lets a sensor shake the reservoir. One value sets the dial instead |
| `/voice/relearn`, `/voice/reset` | the buttons |
| `/stt/<label>/partial`, `/stt/<label>/final` | text from win_stt2osc, used instead of the built-in listening (turn **Listen** off) |

It sends `/voice/heard "…" final`, `/voice/said "…"`, `/voice/speaking 0/1` and `/voice/status "…"`.

## If something is wrong

- **It says nothing:** its memory may be empty, or **Speed**, **Speak** or **Volume** may be down.
- **It does not hear you:** check the level meter. In Live, Monitor must be **In**. Also check **Listen** is on.
- **"OSC port 9020 is already in use":** another copy is open. Everything except OSC input still works.
- **The download fails:** it tries again every 30 seconds. Finished parts are kept.
- **It is slow to react to a dial:** the memory dials count from the next phrase, and long phrases at low Speed take a while.
- **Mac: a library could not be loaded:** delete the `runtime` folder and open it again on that Mac. Don't copy `runtime` between computers.

## How it is built

| File | |
|---|---|
| `still-voice.js` | the main script, in `node.script`: what to say and when, OSC |
| `still-voice-ear.js` | passes audio from Max to Node at 16 kHz |
| `still-voice-mouth.js` | writes the mouth track into the `buffer~` that `gen~` reads. No files in between |
| `lib/reservoir.js` | the reservoir: `learn`, `recall`, `mutate` |
| `lib/speech.js` | speech to text, and the sound measurements for Disturb |
| `lib/mouth.js` | the voice, part 1: text to phonemes to a track of mouth positions |
| `lib/formant.genexpr` | the voice, part 2: the synth, compiled into the patch's `gen~` |
| `lib/setup.js`, `lib/downloads.json` | the first download, with pinned versions and checksums |
| `lib/params.json` | every control: range, default, hint |
| `tools/build.py` | writes the two patches and the zip. Edit this, not the patches. Run `python tools/build.py` |
| `test/` | `reservoir.test.js` (no models needed), `pipeline.test.js <file.wav>` (whole chain, without Max), `formant.test.js [folder]` (renders the voice, checks it can be understood) |

In the patch, boxes are grouped in titled sections and cables run straight down. Sections talk to each other with `send` and
`receive`; the names are listed in `tools/build.py`.

The tests run with the Node that ships with Max, in `resources/packages/Node for Max/source/bin`.

Third-party parts, all downloaded on first use: [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) 1.13.8 (Apache 2.0),
[espeak-ng for JavaScript](https://www.npmjs.com/package/espeak-ng) 1.0.2 (GPL 3),
listening model by [Kroko / Banafo](https://huggingface.co/Banafo/Kroko-ASR) (see its license before commercial use).
