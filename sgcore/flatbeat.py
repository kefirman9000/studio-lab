"""(2.33) Filter-snap bass for the 'Flat Beat' family: one mono analog bass that IS the song.

Measured from Mr. Oizo's "Flat Beat" (1999), averaged over 70 bars:
  - the bass crawls chromatically - A, A#, B, C (30 / 22 / 17 / 12 % of the time) - one semitone at a time, sliding;
  - its "wobble" is a filter that SNAPS open on each note and closes over about a beat: the brightness sits at
    ~300 Hz, jumps to ~1450 Hz on the bar's first note and to ~900 Hz on the smaller one half a bar later, then falls
    back - a "WOW ... wow" per bar, retriggered by the notes (not a free-running LFO);
  - the bass carries the low end itself (no separate clean sub, unlike a dubstep wub) and almost nothing lives above
    it: the record's top octaves sit 15-19 dB under the sub.
An MS-20-style voice: a saw and a square an octave apart, a screaming resonant low-pass, driven, with portamento
between notes. `mod` adds a tempo-synced LFO on the song's beat grid on top of the snap (see wobble_spec), or
'cyc:0.5,1.5,1.5' - LFO cycles of their own lengths over a held note (Flat Beat: the riff's note rhythm IS the LFO).
p: snap (0-1: the per-note filter snap; 0 = none), lfo (wobble depth), shape ('sine' | 'saw'), lo (closed cutoff, Hz), hi (snap peak, Hz), hold (beats open), fdec (close time, beats), res (0-1), drive, sub,
glide (s).
"""
import numpy as np

from . import va
from .dsp import SR, mtof, soft
from .va_bass import sync_hz


def wobble_spec(mod):
    """(2.33) The wobble for a note: (rates, beat) - rates in beats per LFO cycle, one per beat of the note (the last one
    carries on: a fill like 1,1,0.5,0.25 speeds up), and the note's position in the bar so the LFO runs on the song's
    beat grid (each cycle starts exactly on a beat). mod: a number, or 'lfo:1,1,0.5:2.5'. (None, None): no wobble."""
    if isinstance(mod, (int, float)) and mod:
        return [float(mod)], None
    if isinstance(mod, str) and mod.startswith(('lfo:', 'seq:')):
        try:
            parts = mod[4:].split(':')
            r = [float(x) for x in parts[0].split(',') if x and float(x) > 0]
            return (r or None), (float(parts[1]) if len(parts) > 1 and parts[1] else None)
        except ValueError:
            return None, None
    return None, None


def cycle_phase(cycles, spb, n):
    """(2.33) LFO phase for a held note whose LFO cycles have their own lengths (in beats): 'cyc:0.5,1.5,1.5' = a half-
    beat cycle, then two of a beat and a half - the rhythm of the notes in the sequenced bassline, read as the LFO."""
    t = np.arange(n) / SR / spb                          # time in beats
    edges = np.concatenate([[0.0], np.cumsum(cycles)])
    k = np.minimum(np.searchsorted(edges, t, side='right') - 1, len(cycles) - 1)
    ph = (t - edges[k]) / np.maximum(np.asarray(cycles)[k], 1e-3)
    return np.clip(ph, 0.0, 1.0)


def wobble_phase(rates, spb, n, beat=None):
    """LFO phase (0..1) on the beat grid: starts where the bar is at this note's beat; the speed can change on each
    beat (a fill) and the phase runs on smoothly through the change (no jump in the filter, no click)."""
    t = np.arange(n) / SR
    b0 = float(beat or 0.0)
    if len(rates) == 1:
        return ((b0 + t / spb) / rates[0]) % 1.0
    k = np.minimum(np.floor(b0 + t / spb) - np.floor(b0), len(rates) - 1).astype(int)
    hz = np.array([sync_hz(r, spb) for r in rates])[k]
    return ((b0 / rates[0]) % 1.0 + np.cumsum(hz) / SR) % 1.0


MOVES = ('wah', 'up', 'down', 'slow', 'rapid', 'rhythm', 'aggr', 'close', 'snap')


def filter_move(kind, t, dur, spb, beat=None):
    """(2.33) A note's filter movement (0 = dark, 1 = wide open) - the Flat Beat line's articulation, bar by bar:
    up      dark -> bright across the note            down    bright -> dark
    slow    a long growl that slowly opens            rapid   fast wobble (16ths) over a half-open filter
    rhythm  an 8th-note wobble on the beat grid        aggr    tears open fast and stays open, a little wobble on top
    close   a short blip that shuts abruptly          snap    opens on the note, holds about a beat, closes
    wah     ONE LFO cycle per note (dark -> open -> dark): the notes' rhythm IS the wobble rate - how the Flat Beat
            line is sequenced (repeated 8ths = an 8th-note wobble, then 16ths = it speeds up, a held note = one slow wah)"""
    d = max(dur, 0.05)
    x = np.clip(t / d, 0.0, 1.0)
    if kind == 'wah':
        return 0.08 + 0.92 * (0.5 - 0.5 * np.cos(2 * np.pi * np.minimum(x * 1.06, 1.0)))
    if kind == 'up':
        return x ** 0.7
    if kind == 'down':
        return (1.0 - x) ** 1.3
    if kind == 'slow':
        return 0.85 * x ** 1.8
    if kind in ('rapid', 'rhythm'):
        rate = 0.25 if kind == 'rapid' else 0.5          # beats per cycle
        ph = ((float(beat or 0.0) + t / spb) / rate) % 1.0
        base = 0.3 if kind == 'rapid' else 0.15
        return base + (0.95 - base) * (0.5 - 0.5 * np.cos(2 * np.pi * ph))
    if kind == 'aggr':
        rise = np.clip(t / (0.15 * spb), 0, 1) ** 0.5
        ph = ((float(beat or 0.0) + t / spb) / 0.5) % 1.0
        return rise * (0.88 + 0.12 * np.sin(2 * np.pi * ph))
    if kind == 'close':
        return 0.9 * np.exp(-t / (0.08 * spb))
    hold = 0.8 * spb                                     # snap
    return np.where(t < hold, 1.0, np.exp(-(t - hold) / (0.28 * spb)))


def flatbass(m, dur, p, glide=None, mod=None):
    f = float(mtof(m))
    spb = float(p.get('spb', 0.465))
    gate = int(max(dur, 0.05) * SR)
    env = va.adsr(gate, 0.003, float(p.get('decay', 0.12)), float(p.get('sustain', 0.92)), 0.06)
    n = len(env)
    t = np.arange(n) / SR
    if glide is not None:                                # portamento from the note before (the chromatic slides)
        fg = float(mtof(glide))
        fr = f + (fg - f) * np.exp(-t / float(p.get('glide', 0.05)))
    else:
        fr = np.full(n, f)
    vel = float(p.get('vel', 1.0))
    sq = va.pulse(fr * 2, n, 0.31, 0.5 + 0.08 * np.sin(2 * np.pi * 0.4 * t))   # the MS-20's second osc, an octave up
    sw = float(p.get('saw', 0.75))                       # saw + square, the square an octave up, a little detuned
    x = sw * va.saw(fr, n, 0.17) + 0.45 * sq + 0.2 * va.saw(fr * 1.004, n, 0.6)
    lo = float(p.get('lo', 260)) * (f / 55.0) ** 0.35   # a little key tracking: higher notes stay as bright
    hi = float(p.get('hi', 3500)) * (0.55 + 0.45 * vel)  # a softer note snaps less far open (the bar's 2nd "wow")
    # measured: the filter HOLDS near the top for about a beat (1486 -> 1126 Hz over three 16ths), then closes within
    # ~half a beat - a held "WOOOW" rather than a quick blip; the softer 2nd note holds about half as long
    hold = float(p.get('hold', 0.8)) * spb * (0.5 + 0.5 * (vel - 0.6) / 0.4)
    fdec = max(0.03, float(p.get('fdec', 0.28)) * spb)
    sag = 1.0 - 0.12 * np.minimum(t / max(hold, 1e-3), 1.0)            # a slight sag while it holds
    snap = np.where(t < hold, sag, 0.88 * np.exp(-(t - hold) / fdec)) * np.minimum(t / 0.004, 1.0)
    shape = snap
    snap = snap * float(p.get('snap', 1.0))              # 0: no per-note snap - the LFO alone moves the filter
    shape = snap
    if isinstance(mod, str) and mod.startswith('cyc:'):  # (2.33) a held note, its LFO cycles timed by the riff's notes
        try:
            cyc = [max(0.05, float(x)) for x in mod[4:].split(',') if x]
        except ValueError:
            cyc = []
        if cyc:
            ph = cycle_phase(cyc, spb, n)
            shape = float(p.get('lfo', 1.0)) * (0.06 + 0.94 * (0.5 - 0.5 * np.cos(2 * np.pi * ph)))
    if isinstance(mod, str) and mod.startswith('fm:'):  # (2.33) this note's own filter movement (Flat Beat's line)
        parts = mod.split(':')
        try:
            fb = float(parts[2]) if len(parts) > 2 and parts[2] else None
        except ValueError:
            fb = None
        shape = filter_move(parts[1], t, max(dur, 0.05), spb, fb)
    rates, beat = wobble_spec(mod)
    if rates:                                            # wobble: a tempo-synced LFO on the cutoff, on the beat grid
        ph = wobble_phase(rates, spb, n, beat)
        if p.get('shape') == 'saw':                      # opens at the start of each cycle, closes slowly: "WAAow"
            w = (1.0 - ph) ** 1.6                         # (the measured Flat Beat movement)
            w = np.convolve(w, np.ones(64) / 64, mode='same')   # no click where it snaps back open
        else:                                            # smooth up-and-down "wow"
            w = 0.5 - 0.5 * np.cos(2 * np.pi * ph)
        shape = np.maximum(snap, float(p.get('lfo', 0.85)) * w)
    cut = lo * (max(hi, lo * 1.1) / lo) ** shape
    y = va.vcf(x * 0.55, cut, res=float(p.get('res', 0.78)), drive=float(p.get('drive', 1.8)), tone=False)
    y = soft(y * 1.6, 1.4) * 0.62                         # the gritty, overdriven MS-20 output
    sub = float(p.get('sub', 0.25))
    if sub:                                               # a touch of pure fundamental under the grit
        y = y + sub * np.sin(2 * np.pi * np.cumsum(fr) / SR)
    return (y * env).astype(np.float32)


NEW_233 = (
    ('flatbass', flatbass, 'Filter-snap MS-20 bass (Flat Beat): opens on each note, slides chromatically', 38),
)


def register():
    from .instruments import GM_PROGRAM, INSTRUMENT_INFO, INSTRUMENTS, ROLE_CHOICES
    for name, fn, info, gm in NEW_233:
        INSTRUMENTS[name] = fn
        INSTRUMENT_INFO[name] = info
        GM_PROGRAM[name] = gm
        if name not in ROLE_CHOICES.setdefault('bass', []):
            ROLE_CHOICES['bass'].append(name)


# ----------------------------------------------------------------------------- (2.33) original riffs and hooks
# The genre keeps the technique of the 1999 record - one held bass note per pitch whose LFO cycles follow the riff's
# rhythm, a neighbour note sliding back to the root, a tension bar every 4th bar whose wobble changes speed - but every
# song writes its OWN line and hook: the record's bar ('R.R.....R---..d-') and its 8ths-into-16ths bar are never used.
ROOT_CELLS = ['R...R...R---..X-', 'R.R.R...R-----X-', 'R---..R...R-..X-', 'R.....R.R---X---', 'R-R-....R.R...X-',
              'R...R.R...R-..X.', 'R---R---R.R.X---', 'R.R...R...R---X-', 'R-..R-..R-..R.X-', 'R.....R.....X---',
              'R--.R--.R-..X---', 'R...R.R.R.R...X-']
NEIGHBOURS = ['d', 'd', 'u', 'D', 'U', 'F']           # semitone below / above, whole tone below / above, the 5th
TENSION_BARS = ['Y---Y---Y.Y.YYYY', 'Y.Y.Y.Y.Y.Y.YYYY', 'Y--Y--Y--Y--YYYY', 'Y-------Y.Y.Y.Y.', 'YYYYYYYYY.Y.Y---',
                'Y.Y.Y.Y.YYYY----', 'Y---Y--Y--Y-YYYY', 'Y-Y-Y-Y-YYYYYYYY']
TENSION_NOTES = ['U', 'U', 'T', 'F', 'O', 'u', 'D']
_RECORD = {'R.R.....R---..d-', 'R.R.....R---..d.', 'U.U.U.U.UUUUUUU.'}


def gen_riff(rnd):
    """A 4-bar Flat Beat-style line (bars 1-3 on the root with a neighbour sliding back, bar 4 the tension bar) and its
    'variation' version (the low 5th or the octave dropped into a gap)."""
    cell = rnd.choice(ROOT_CELLS)
    nb = rnd.choice(NEIGHBOURS)
    b1 = cell.replace('X', nb)
    b3 = b1[:-1] + '.' if b1.endswith('-') else b1   # the 3rd bar's neighbour is clipped, leading into the tension bar
    if rnd.random() < 0.3:                              # sometimes the 4th bar stays home with another neighbour
        b4 = cell.replace('X', rnd.choice([n for n in NEIGHBOURS if n != nb]))
    else:
        b4 = rnd.choice(TENSION_BARS).replace('Y', rnd.choice(TENSION_NOTES))
    bars = [b1, b1, b3, b4]
    assert not any(b in _RECORD for b in bars)
    alt = []
    for b in bars:
        gaps = [i for i in (4, 5, 6, 12) if b[i] == '.']
        alt.append(b if not gaps or b == b4 else b[:gaps[0]] + rnd.choice('FO') + b[gaps[0] + 1:])
    return bars, alt


HOOK_TONES = [0, 3, 5, 7, 10, 12, 15]                  # minor pentatonic (never the record's 6th / b5 / minor 3rd figure)


def gen_hook(rnd):
    """A sparse 2-bar vocal-chop hook: 3 tones of the minor pentatonic, 3-5 short notes a bar."""
    tones = sorted(rnd.sample(HOOK_TONES[1:], 2) + [rnd.choice([7, 12])])
    out = []
    for _ in range(2):
        k = rnd.randint(3, 5)
        steps = sorted(rnd.sample(range(0, 16, 2), k - 1) + [rnd.choice([3, 7, 11, 13, 15])])
        bar = []
        for i, st in enumerate(steps):
            nxt = steps[i + 1] if i + 1 < len(steps) else 16
            bar.append((st, max(1, min(3, nxt - st)), rnd.choice(tones if i else tones[-1:] + tones)))
        out.append(bar)
    return out
