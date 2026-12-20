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
3. The first time on a computer it downloads what it needs by itself (about 75 MB). The line at the bottom shows how far it is.
   It starts speaking early on, and starts listening at **ready**. After that it works offline.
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
- **Mac: a library could not be loaded:** delete the `runtime` folder and open it again on that Mac. Don't copy `runtime` between computers.

## How it is built

| File | |
|---|---|
| `still-voice.js` | the main script, in `node.script`: what to say and when, OSC |
| `still-voice-ear.js` | passes audio from Max to Node at 16 kHz |
| `still-voice-mouth.js` | writes the mouth track into the `buffer~` that `gen~` reads. No files in between |
| `lib/reservoir.js` | the reservoir: `learn`, `recall`, `mutate` |
| `lib/speech.js` | speech to text |
| `lib/mouth.js` | the voice, part 1: text to phonemes to a track of mouth positions |
| `lib/formant.genexpr` | the voice, part 2: the synth, compiled into the patch's `gen~` |
| `lib/setup.js`, `lib/downloads.json` | the first download, with pinned versions and checksums |
| `lib/params.json` | every control: range, default, hint |
| `tools/build.py` | writes the two patches and the zip. Edit this, not the patches. Run `python tools/build.py` |
| `test/` | `reservoir.test.js` (no models needed), `pipeline.test.js <file.wav>` (whole chain, without Max), `formant.test.js [folder]` (renders the voice, checks it can be understood) |

In the patch, boxes are grouped in titled sections and cables run straight down. Sections talk to each other with `send` and
`receive`; the names are listed in `tools/build.py`.

The tests run with the Node that ships with Max, in `resources/packages/Node for Max/source/bin`.

Third-party parts: [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) 1.13.8 (Apache 2.0, includes espeak-ng, GPL 3),
[espeak-ng for JavaScript](https://www.npmjs.com/package/espeak-ng) 1.0.2 (GPL 3),
listening model by [Kroko / Banafo](https://huggingface.co/Banafo/Kroko-ASR) (see its license before commercial use).
