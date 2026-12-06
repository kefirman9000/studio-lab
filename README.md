<p align="center">
  <img src="docs/screenshot-1.png" alt="Studio Lab" width="100%">
</p>

<h1 align="center">Studio Lab</h1>

<p align="center"><i>A small creative lab for sound ideas.</i></p>

---

<p align="center">
  <img src="docs/screenshot-2.png" alt="Studio Lab - session" width="100%">
</p>

<p align="center">
  <img src="docs/screenshot-3.png" alt="Studio Lab - detail" width="420">&nbsp;&nbsp;
  <img src="docs/screenshot-4.png" alt="Studio Lab - sounds &amp; instruments" width="520">
</p>

<p align="center">
  <img src="docs/screenshot-editor.png" alt="Studio Lab - song editor" width="100%">
</p>

## Hear it

Short excerpts made by Studio Lab. Each one is rendered straight from the app, with no editing afterwards, using its
built-in sounds only (no downloaded instruments or plugins):

| Genre | Excerpt |
|---|---|
| Bhajan groove - tabla, dholak & bongos (Hindu devotional) | [▶ Eb mixolydian, 99 BPM](docs/samples/tabla_bhajan.mp3) |
| Spooky surf - monster TV theme | [▶ E minor, 147 BPM](docs/samples/monster_theme.mp3) |
| Outlaw country | [▶ Eb minor, 110 BPM](docs/samples/outlaw_country.mp3) |
| Stoner rock - raga / psych (sitar & tabla) | [▶ B phrygian dominant, 82 BPM](docs/samples/stoner_raga.mp3) |
| Anatolian psych rock (saz & fuzz) | [▶ Eb phrygian dominant, 115 BPM](docs/samples/anatolian_psych.mp3) |
| Ethio-jazz (vibes & horns) | [▶ G minor, 95 BPM](docs/samples/ethio_jazz.mp3) |
| Qawwali (harmonium & claps) | [▶ F# harmonic minor, 94 BPM](docs/samples/qawwali.mp3) |
| Flamenco rumba (guitar & palmas) | [▶ F phrygian, 109 BPM](docs/samples/flamenco_rumba.mp3) |
| Rockabilly (slap bass & twang) | [▶ B mixolydian, 160 BPM](docs/samples/rockabilly.mp3) |
| Gamelan (Javanese) | [▶ C# pelog, 79 BPM](docs/samples/gamelan.mp3) |
| Juke / ghetto house - raw | [▶ E minor, 129 BPM](docs/samples/juke_raw.mp3) |
| Garage rock (60s fuzz & organ) | [▶ E dorian, 143 BPM](docs/samples/garage_rock.mp3) |
| Deep Dubstep (soundsystem) | [▶ G minor, 140 BPM](docs/samples/deep_dubstep.mp3) |
| Liquid DnB | [▶ B minor, 176 BPM](docs/samples/liquid_dnb.mp3) |
| Future garage | [▶ B minor, 128 BPM](docs/samples/future_garage.mp3) |
| Nu-disco / disco lounge | [▶ C# minor, 120 BPM](docs/samples/nu_disco.mp3) |
| Mallet melodic house | [▶ B lydian, 123 BPM](docs/samples/mallet_house.mp3) |
| Hard trap (brass & strings) | [▶ F# minor, 153 BPM](docs/samples/hard_trap.mp3) |
| 80s sophisti-pop / jazz-funk pop | [▶ D dorian, 107 BPM](docs/samples/sophisti_pop.mp3) |
| Solo Piano Miniature | [▶ B major, 83 BPM](docs/samples/piano_miniature.mp3) |

## Getting started

### The easy way (nothing else to install)

Go to the [latest release](https://github.com/kefirman9000/studio-lab/releases/latest) and download the installer for your computer. It carries its own copy of everything Studio Lab needs (Python, the audio libraries, plugin support, MP3 export) - you don't need to install Python or anything else.

| | |
|---|---|
| **Windows** | Download `StudioLab-Setup-<version>.exe` and double-click it. If Windows shows *"Windows protected your PC"*, click **More info → Run anyway** (the installer isn't signed with a paid certificate). No admin password needed. Studio Lab appears in the Start menu (and on the desktop, if you tick the box). |
| **Mac** | There's no Mac installer any more (dropped in 2.24.2). Use the *With your own Python* steps below, then double-click `Start Studio Lab (Mac).command`. |

Updates work the same as always: click **⟳ Updates** inside the app. Your songs, presets and sounds are kept when you update or reinstall (on Windows they live in the install folder, on a Mac in *~/Library/Application Support/Studio Lab*). To remove Studio Lab, use *Add or remove programs* on Windows, or drag it to the Trash on a Mac.

### With your own Python

You need **Python 3.9 or newer** ([python.org](https://www.python.org/downloads/); on Windows tick *Add python.exe to PATH* while installing). The start files check this and tell you if your Python is missing or too old. Then download this repository (green **Code** button → **Download ZIP**) and unzip it, or clone it.

| | |
|---|---|
| **Windows** | Double-click `Start Studio Lab (Windows).bat` |
| **macOS** | Double-click `Start Studio Lab (Mac).command` (first time: right-click → Open) |
| **Linux** | `pip install -r requirements.txt && python3 studiolab.py` |

The app opens in your browser. Everything runs locally on your machine.

*Optional:* install [ffmpeg](https://ffmpeg.org/download.html) (or `pip install lameenc`) for MP3 export. Without either, songs are saved as WAV (everything else works the same). The installers include MP3 export already.

## Genres

431 genres in three tabs - Electronic, Classic and Orchestral, each sorted into sub-groups (House & Disco, Drum & Bass & Breaks, Jazz, Swing & Big Band, Solo Piano ...) - from house, techno, trance, dubstep, drum & bass, funky breaks, hard dance and hopecore to hip hop, UK road rap, R&B, rock, 90s alt rock, metal, punk, jazz, big band, smooth jazz, country, bluegrass, reggae, salsa, soca, Afrobeats, amapiano, kuduro, Shangaan electro, singeli, batida, balani show, coupe-decale, funana, mahraganat, raga and Hindu devotional music (bhajan, kirtan, aarti, sitar & tabla jugalbandi, santoor raga), Arabic maqam music with real quarter tones (takht ensemble, belly dance, Arabic pop, Sufi dhikr), and from Baroque, Classical and Romantic forms (theme & variations, sonata, minuet & trio) to solo piano miniatures, film scores and the **Cinematic Journey** orchestral generator. Each genre has its own instruments, drum patterns, grooves, song forms and mix. Many are modelled bar by bar on reference records: where the kick, sub, hats and keys come in and drop out, how long each section runs, and how the builds work (often by taking things away, not by speeding up snare rolls). **Build-ups** (ramps into choruses and drops) can be on, subtle (natural band-style fills, no EDM risers) or off, with 23 build-up styles to pick from; **Transition FX** (risers, reverse cymbals, impacts, tape stops) can be varied, fewer, drum fills only or off. **Character** gives every genre twelve high-level traits: arrangement, density, human feel, melodic behaviour, bass personality, drop style, variation, context, texture, rhythmic feel, harmony and energy curve. Change any of them (or tick 🎲 Surprise me) to get a different kind of song in the same genre, e.g. a sparse slow-build house track or a switch-up-heavy one. The full list, with what each one does, is in [docs/GENRES.md](docs/GENRES.md) (a plain one-line-per-genre list, grouped as in the app: [docs/GENRE_LIST.txt](docs/GENRE_LIST.txt)). Every genre's complete technical rules, traits included, are in [docs/GENRE_SPEC.md](docs/GENRE_SPEC.md) for review.

## Vocals

Pick **Vocals** in the Feel card for a singer on the song's melody: **"ooh"**, **"aah"** or **your own lyrics** (simple words work best - each syllable gets one note, and the words repeat), in a female, male, choir or robot voice. Genres without verses and choruses (bhajan, kirtan, raga ...) sing their lead melody. From the command line: `--vocals lyrics --voice choir --lyrics "hare krishna hare rama"`.

## Daisy Bell

Open **🩺 Report a problem** and click the little robot at the bottom for "Daisy Bell (A Bicycle Built for Two)" (1892, public domain) sung by a creepy early-computer voice over a music-box waltz - it winds down at the end like a machine losing power. From the command line: `python studiolab.py daisy` (add `--deep` for the deep voice).

## Storage

The output folder tidies itself (Library → 🧹 Storage): previews are cleared after a day, and full songs you haven't marked **⭐ Keep** are trimmed to their MIDI and settings after a week (or deleted, or kept - your choice). A trimmed song can be rebuilt note for note with **⟳ Re-render**.

## Song editor

Every result has an **✏️ Edit** button that opens the song in the editor. Click a section on the timeline to re-roll
one part, lengthen or shorten it, move it, duplicate or remove it, or mute parts in it. Below the timeline is
**every sound playing in the song**: the main parts, extra parts, layers, the sounds that take over in other sections,
and the build-up drums. Change any of them or switch it off, then preview it or render the full song. The notes stay
exactly the same.

**Open a past project:** drag any file from an earlier song onto the window, such as its MP3, WAV, MIDI or
`_settings.json`. If the song is still in your output folder, it opens in the editor straight away. If not, it is
rebuilt from its settings.

## Sounds & instruments

Everything that makes sound lives in one window: click **🎚 Sounds & instruments** (top right). It opens on an overview of what you have, with a tab for each: **🎻 Real instruments**, **🎻 Orchestra plugin**, **🎨 Synth Designer**, **🎹 VST instruments**, **🎚 Genre VSTs**, **🎛 My samples** and **🔌 Plugins & DAWs**.

**Sounds stay put.** Each new song keeps the sounds you just heard, so changing one part's sound doesn't swap the others; a new genre starts fresh but keeps the sounds you picked yourself. Prefer every song to choose all its own sounds? Set **Sounds between songs → Genre picks** at the top of Parts.

### Synth Designer

Build your own synth sounds with **🎨 Synth Designer** (top bar, or 🎚 Sounds & instruments → 🎨 Synth Designer). It opens as its own full-screen page, laid out like a soft synth: a panel for each section, each with knobs and a live picture.

**Sound browser (left):** **＋ New synth** starts fresh from a plain saw. Below it are your saved synths and 44 starting points in categories (bass, wobble & growl, lead, pad, pluck & keys, arp, FX), with search. **▶** next to any sound plays a quick sample without loading it, and clicking its name loads it to edit.

**Play it live:** the keyboard at the bottom (always in view) is a live instrument. Notes start the moment you press, last as long as you hold, play chords, and glide when you sweep the mouse across the keys. With glide turned up, a held note slides to the next one. Your computer keys play too: Z–M for one octave and Q–U for the next. Turn a knob while holding a note and you hear it change.

- **OSC A / OSC B:** two oscillators (saw, square, pulse, triangle or sine, up to 7 detuned unison voices each), with their waveforms drawn as you change them.
- **SUB · NOISE and PITCH:** a sub and noise, glide, and a pitch drop at the start of each note.
- **FILTER:** low-pass, high-pass or band-pass with key tracking and drive, with its response curve drawn live. FILTER ENV and AMP ENV draw their envelope shapes.
- **LFO:** locks to the beat (or set it to **song** to follow the wobble each genre writes) and can move the cutoff, pitch or level, with its shape drawn. **CHOP** gates the sound in rhythm.
- **DRIVE · TONE:** distortion, a presence lift, a low cut for the upper layer, stereo width and level.

**Turning knobs:** drag up or down (hold Shift for fine moves), scroll or use the arrow keys. Double-click resets a knob.

**Playing it:**
- **Presets:** ◀ ▶ in the top bar step through every sound in the browser.
- **Hearing it in context:** **▶ Play** plays a bass line, lead line, chords or one long note at any tempo, rendered by the song engine itself, and with **Play while I tweak** on, every change plays again. The scope shows the waveform of whatever is playing.
- **What you hear is what you get:** the keys use a live copy of the song engine (same oscillators, filter, envelopes and distortion), and ▶ Play and your songs use the song engine itself.

**💾 Save** adds it to every sound menu as **My synth: …**, and **✅ Use in my song** makes it the part's sound for the next song. **⬇ Export** saves a small .json file that lists every setting, to back it up or send to someone, and **⬆ Import** loads one. Saved synths are kept when you update.

### Real instruments

The **🎻 Real instruments** tab downloads free recorded instruments (all public domain / CC0, checked by checksum): an orchestra (strings, brass, woodwinds, harp, mallets), a Steinway grand and an upright, guitars, an electric and an upright bass, percussion, and six real drum kits - a studio kit, a 70s soul kit, a brushed jazz kit, a big rock kit, a modern studio kit and a dirty one - plus a collection of real snares (crisp DnB piccolo, dead 70s, huge 80s). Each genre picks the parts and the kit that suit it; anything not downloaded is played by the built-in synths.

### Drums: style, drummer, percussion and sounds - four separate choices

| Choice | What it changes |
|---|---|
| **Drum style** | What the drums play: the genre's own beat, a beat from the **beat library** (four on the floor, disco, 2-step, breakbeat, boom bap, trap, half-time, drum & bass, Jersey club, dembow, Afrobeats, rock, Motown, shuffle, train beat, bossa, swing, soft pulse, minimal), a classic break (jungle break, fast funk break, laid-back funk break ...), the genre's programmed beat without its break, or any other genre's beat. Beats that fit your tempo are listed first, then half / double time, then the rest by feel (four-on-the-floor, half-time, two-step, breakbeat, shuffle, backbeat ...). |
| **Drummer** | How it's played: fills (none / fewer / more), ghost notes (off / more) and hi-hats (sparse 8ths / busy 16ths). |
| **Percussion** | What rides on top of the kit: the genre's own, none, or a set - shakers, tambourine, disco, Latin, Afro, Caribbean, woodblocks. |
| **Drum sounds** | The kit: drum machines (808, 909, CR-78, 606, 707, DMX, LinnDrum ...), real kits, sampled-break kits, drum & bass kits, or your own samples. |
| **Drum voices** | Any single drum from somewhere else: the kick, snare, clap, hi-hats, ride, crash, rim or shaker can each come from another drum machine, a real kit or **one of your own samples** (＋ Load a sample for this drum…), while the rest of the kit stays. |

Changing the drum sounds never changes the pattern: jungle on a 909 still plays its jungle break.

## Privacy

Everything runs on your own computer. The app opens a page only your own browser can reach (127.0.0.1), protected by a secret that changes every launch. Nothing is uploaded anywhere. The only internet use is the optional update check and downloads you start yourself (instruments, sound library).

## Updating

Click **⟳ Updates** in the top-right corner. Your files, presets and settings are kept.
(If you cloned with git, `git pull` works too.)

## Genre VSTs

Studio Lab finds the plugins installed on your computer and uses them automatically. The **🎚 Genre VSTs** tab downloads free, open-source plugins - **Surge XT**, **Dexed**, **JC303** and **RipplerX** (modelled mallets, bells and harp) instruments, plus **Dragonfly Reverb** (halls, rooms, plates) and **Airwindows Consolidated** (mixing effects) - and play each genre through the plugin that defines its sound: a 303 for acid, supersaws for trance, a DX7 electric piano for city pop. Plugins you already own, like TAL-NoiseMaker, are used too; save sounds from any plugin with names like "Serum supersaw" or "BBC strings" and matching parts use them.

**Orchestra plugins** (BBC Symphony Orchestra, LABS, Kontakt ...) keep their instruments in their own browser and don't list them to other programs, so Studio Lab detects them instead: **🎚 Sounds & instruments → 🎻 Orchestra plugin → ✨ Detect my instruments** opens the plugin once; click through the instruments (and articulations) you want in its own browser, then close it. Each one is recognised and saved with the right name - e.g. "BBC violins spiccato (Violins 1 · Spiccato)", "BBC celli pizzicato (Celli · Pizzicato)" - and every part that plays strings, celli, horns or woodwinds uses the right one, in any genre. Anything the plugin doesn't name is kept for you to name, and you can still set up one section at a time by hand. Try the orchestral genres: Neoclassical, Chamber, Baroque, Fantasy RPG, Hybrid Trailer, Cinematic, Waltz, Orchestral Hip Hop, Symphonic Metal. Long notes then swell with the mod wheel (CC1), just as a player would ride it.

```
python studiolab.py vsts --for trance      # download what trance needs, show which plugin plays each part
python studiolab.py generate --style trance
python studiolab.py generate --style house --melody blues --voicing drop2 --level lead=-3
```

Each part's **Sound** menu lists your installed plugins too, so you can put any instrument on any part.

## Tips

- Press **▶ Preview** again for a new song; tick 🔒 next to the seed to keep one while you tweak.
- Click a section on a result's timeline to edit it: **▶ Hear this section** plays it with a short lead-in, **🔁 Loop it** repeats up to 8 bars of it seamlessly while you try new takes or sounds.
- On a result, 🔒 keeps a part (drums, bass, chords, melody) for your next previews, ♥ teaches *Surprise me* what you like, and **A/B** compares two results.
- **✨ Start here** (top right) is the quick way in: pick a kind of music and press one button.
- Search the genre list by name, instrument or mood (try *sitar*, *surf*, *organ*), ☆ star your favourites, and find recently used genres at the top.
- On a result, **✨ More like this** makes a new song keeping what you tick (groove, chords, melody, sounds); **🔀 Something different** changes everything but the genre.
- **🎼 Learn from MIDI or audio** reads a song's MIDI file - its tempo, chord loops and drum and bass rhythms - or a recording (MP3, WAV, FLAC ...: its tempo, key, swing, drum grooves and chord loops; best on music with a steady, straight beat) - and either adds those grooves to the genre you're on (it plays them among its own from then on) or saves a new genre of your own under ★ My genres that plays only them. Forget or delete either one any time; nothing is changed until you choose.
- **🎯 Match a reference** takes audio, MIDI, MusicXML or a Studio Lab settings file - for audio it also suggests the genres it sounds closest to (tempo, key, drum feel and sound).
- **📤 Share** on a result saves a tiny settings file; a friend opens it with **Presets → Load a shared song** and gets the exact same song.
- The **Full song length** row picks a radio edit, normal, extended / club or a 16-bar loop in one click.
- Export a **DAW pack** for Ableton Live, FL Studio, Logic, Reaper and others.
- **Write a song around your playing:** open **🎹 Play**, record a melody, chords or a bassline on your computer keys or a MIDI keyboard, then press **✨ Write a song around this**. The song is in your key and tempo, with chords that fit your melody.
- For releasing music, tick **Cutdowns** (60 / 30 / 15 s edits for stock sites), **Seamless loop** (for long loop videos) or **📦 Release folder** (all of it plus a `release.json`) under *Full song exports*.
- In the **A/B** bar, press **A is better** or **B is better**: your picks are saved, and `python tools/ab_report.py` shows what the winners had in common.

```
python studiolab.py generate --style rock --reference song.mid --groove laidback --ending hit --formats wav,daw
```

## Works with

- [LMMS](https://lmms.io) (free)
- [Waveform Free](https://www.tracktion.com/products/waveform-free) (free)
- Any DAW that reads MIDI or WAV

## Command line

```
python studiolab.py generate --help
```

## Development

```
pip install -r requirements.txt
python -m tests.quick         # the quick checks that run first on every push - a few minutes
python -m tests.features      # genre features (riffs, tuned kicks, classical forms, effects) - about a minute
python -m tests.smoke         # every genre renders (python -m tests.smoke --shard 1/3 for a third of them)
python -m tests.genres        # genre authenticity checks
```

Every genre is defined in one place: its `style(...)` call in `sgcore/styles.py` (patterns, instruments, mix, and its `pools=` of alternative sounds). Composition lives in `sgcore/compose.py`, with music theory in `theory.py`, idiomatic figures (riffs, montunos, variations) in `figures.py`, build-ups and endings in `arrange.py` and previews / loops in `windows.py`; sound is in `instruments.py`, `render.py` and `dsp.py`.

## License

MIT

## Support

If you enjoy Studio Lab, you can support its development through [GitHub Sponsors](https://github.com/sponsors/kefirman9000).
