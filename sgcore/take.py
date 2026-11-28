"""(2.31) Your take: a melody, chords or a bassline you played on the computer keys or a MIDI keyboard, and the song
written around it.

A take is a few bars of notes, [[beat, length, midi, velocity]] per part ('lead', 'chords', 'bass'), recorded to the
metronome - or played freely in seconds, when the tempo is worked out here (estimate_tempo). From it:

- analyze()    - the tempo, the number of bars, the key (Krumhansl-Schmuckler on how long each pitch class sounds) and the
                 chords: read from a chords or bass take, or chosen to fit a melody (harmonize).
- harmonize()  - chords for a melody, one per chord slot: every scale-degree triad is scored on how well it holds the
                 melody's notes (the ones on strong beats count most, a 7th counts a little), then the genre's own
                 progressions are tried first - one is used if it fits nearly as well as the best free choice, so the
                 harmony still sounds like the genre. Otherwise the best path through the slots is taken, with the
                 genre's chord moves preferred.
- compose() uses the result: the song is in your key at your tempo, your melody is the hook (the drops / choruses),
  the verses sing a lower version of it on their own chords (hook-first writing) and the breakdown plays it at half
  speed; a chords or bass take is kept note for note, looped through the song, and sets the whole song's progression.
"""
import math

NAMES = ['C', 'C#', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'Ab', 'A', 'Bb', 'B']
# Krumhansl-Kessler key profiles
MAJ = [6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88]
MIN = [6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17]
ROLES = ('lead', 'chords', 'bass')


def _clean(notes):
    out = []
    for n in notes or []:
        try:
            b, d, m, v = float(n[0]), float(n[1]), int(n[2]), float(n[3]) if len(n) > 3 else 0.8
        except (TypeError, ValueError, IndexError):
            continue
        if b >= 0 and 0 < d < 64 and 0 <= m <= 127:
            out.append([b, max(0.05, d), m, max(0.05, min(1.0, v if v <= 1 else v / 127.0))])
    return sorted(out)


def estimate_tempo(times, lo=70, hi=180):
    """Beats per minute of freely played notes (their start times in seconds), or None when there are too few.
    Each candidate tempo is scored on how close the notes fall to its beat grid (8th notes count, a little less),
    with a gentle preference for 90-130."""
    ts = sorted(float(t) for t in times)
    if len(ts) < 4 or ts[-1] - ts[0] < 1.5:
        return None
    t0 = ts[0]
    best = None
    bpm = lo
    while bpm <= hi:
        p = 60.0 / bpm
        s = 0.0
        for t in ts:
            ph = (t - t0) / p
            s += math.cos(2 * math.pi * ph) + 0.5 * math.cos(4 * math.pi * ph)
        s /= len(ts)
        s -= 0.12 * abs(math.log2(bpm / 110.0))          # 90-130 are likeliest when the grid fits equally well
        if best is None or s > best[0] + 1e-9:
            best = (s, bpm)
        bpm += 0.5
    return round(best[1])


def from_seconds(notes, bpm=None):
    """[[sec, sec_len, midi, vel]] played freely -> ([[beat, len, midi, vel]], bpm). The first note is beat 0."""
    notes = _clean(notes)
    if not notes:
        return [], bpm or 120
    bpm = bpm or estimate_tempo([n[0] for n in notes]) or 120
    t0 = notes[0][0]
    k = bpm / 60.0
    return [[(b - t0) * k, d * k, m, v] for b, d, m, v in notes], bpm


def quantize(notes, grid=0.25, strength=1.0):
    """Pull every start toward the nearest grid line (0.25 = 16th notes, 1/3 = 8th-note triplets); strength 0..1."""
    out = []
    s = max(0.0, min(1.0, float(strength)))
    for b, d, m, v in _clean(notes):
        q = round(b / grid) * grid
        e = round((b + d) / grid) * grid
        b2 = b + s * (q - b)
        d2 = max(grid, (e - q)) if s >= 0.999 else max(0.05, d + s * ((e - q) - d))
        out.append([round(b2, 4), round(d2, 4), m, v])
    return out


def bars_of(take, beats_per_bar=4):
    """Whole bars the take spans (its own 'bars' if given, else rounded up to 1, 2, 4 or a multiple of 4)."""
    if take.get('bars'):
        return max(1, int(take['bars']))
    end = max((n[0] + n[1] for r in ROLES for n in _clean(take.get(r))), default=0.0)
    b = max(1, math.ceil(end / beats_per_bar - 0.02))
    for x in (1, 2, 4):
        if b <= x:
            return x
    return int(math.ceil(b / 4.0) * 4)


def pc_weights(notes, bass_weight=1.0):
    w = [0.0] * 12
    for b, d, m, v in _clean(notes):
        acc = 1.5 if abs(b % 4) < 0.05 else (1.2 if abs(b - round(b)) < 0.05 else 1.0)
        w[m % 12] += min(d, 4.0) * acc * (0.5 + v) * bass_weight
    return w


def key_candidates(take):
    """[(correlation, root, scale)] best first, from every note of the take; the bass counts double."""
    w = [0.0] * 12
    for r in ROLES:
        for i, x in enumerate(pc_weights(take.get(r), 2.0 if r == 'bass' else 1.0)):
            w[i] += x
    if sum(w) <= 0:
        return [(0.0, 0, 'major')]

    def corr(a, b):
        ma, mb = sum(a) / 12, sum(b) / 12
        num = sum((x - ma) * (y - mb) for x, y in zip(a, b))
        den = math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b)) or 1.0
        return num / den
    scores = []
    for r in range(12):
        rot = w[r:] + w[:r]
        scores.append((corr(rot, MAJ), r, 'major'))
        scores.append((corr(rot, MIN), r, 'minor'))
    return sorted(scores, reverse=True)


def detect_key(take):
    """(root pitch class, 'major' | 'minor', confidence 0..1) from every note of the take; the bass counts double."""
    w = [0.0] * 12
    for r in ROLES:
        for i, x in enumerate(pc_weights(take.get(r), 2.0 if r == 'bass' else 1.0)):
            w[i] += x
    if sum(w) <= 0:
        return 0, 'major', 0.0

    def corr(a, b):
        ma, mb = sum(a) / 12, sum(b) / 12
        num = sum((x - ma) * (y - mb) for x, y in zip(a, b))
        den = math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b)) or 1.0
        return num / den
    scores = []
    for r in range(12):
        rot = w[r:] + w[:r]
        scores.append((corr(rot, MAJ), r, 'major'))
        scores.append((corr(rot, MIN), r, 'minor'))
    scores.sort(reverse=True)
    conf = max(0.0, min(1.0, (scores[0][0] - scores[1][0]) * 4 + scores[0][0] * 0.5))
    return scores[0][1], scores[0][2], round(conf, 2)


def _slots(notes, n, slot_beats):
    """Per chord slot: (strong-beat weights, other weights) by pitch class; notes that cross a slot line count in both."""
    S = [[0.0] * 12 for _ in range(n)]
    W = [[0.0] * 12 for _ in range(n)]
    L = n * slot_beats
    for b, d, m, v in _clean(notes):
        b = b % L
        e = b + d
        i = int(b // slot_beats)
        while i < n and i * slot_beats < e:
            a = max(b, i * slot_beats)
            z = min(e, (i + 1) * slot_beats)
            dur = max(0.0, z - a)
            strong = abs(a % 1) < 0.05 and (abs(a % 2) < 0.05 or dur >= 1.0)
            onset = a == b
            (S if strong and onset else W)[i][m % 12] += dur * (0.5 + v) * (1.6 if abs((a - i * slot_beats)) < 0.05 else 1.0)
            if not onset:                                        # a held note sounding over the next chord: a light vote
                W[i][m % 12] += 0.3 * dur
            i += 1
    return S, W


def triad(key, d):
    return [key.deg(d + i, 4) % 12 for i in (0, 2, 4)]


def chord_fit(key, d, strong, weak):
    """How well the triad on degree d holds these notes: chord tones on strong beats score, non-chord tones on strong
    beats cost; on weak beats only chord tones count (passing notes are free); a 7th is half a chord tone."""
    t = triad(key, d)
    sev = key.deg(d + 6, 4) % 12
    s = 0.0
    for pc in range(12):
        if strong[pc]:
            s += strong[pc] * (1.0 if pc in t else (0.35 if pc == sev else -0.8))
        if weak[pc]:
            s += weak[pc] * (0.35 if pc in t else (0.1 if pc == sev else -0.05))
    return s


def _tile(p, n):
    if not p:
        return None
    if len(p) == n:
        return list(p)
    if n % len(p) == 0:
        return list(p) * (n // len(p))
    if len(p) % n == 0 and n >= 2:
        return list(p[:n])
    return None


def harmonize(melody, key, n, slot_beats, pool=()):
    """Chords (scale degrees, one per slot) for a melody. -> (prog, how: 'genre' | 'fitted', fit 0..1)."""
    S, W = _slots(melody, n, slot_beats)
    degs = [d for d in range(7) if key.chord_ok(d)] or [0, 3, 4]
    fit = [{d: chord_fit(key, d, S[i], W[i]) for d in degs} for i in range(n)]
    total = sum(sum(S[i]) + 0.35 * sum(W[i]) for i in range(n)) or 1.0
    pool = [list(p) for p in (pool or []) if p and all(key.chord_ok(d) for d in p)]
    moves = {}
    for p in pool:
        for a, b in zip(p, p[1:] + p[:1]):
            moves[(a, b)] = moves.get((a, b), 0) + 1

    def move_bonus(a, b):
        if a == b:
            return -0.15 * total / n
        return (0.18 if moves.get((a, b)) else 0.0) * total / n

    free0 = max(degs, key=lambda d: fit[0][d])
    # free choice: the best path through the slots (Viterbi), the genre's chord moves preferred, home chord first
    V = [{d: fit[0][d] + (0.15 * total / n if d == 0 else 0.0) for d in degs}]
    back = []
    for i in range(1, n):
        row, bk = {}, {}
        for d in degs:
            prev = max(degs, key=lambda q: V[-1][q] + move_bonus(q, d))
            row[d] = V[-1][prev] + move_bonus(prev, d) + fit[i][d]
            bk[d] = prev
        V.append(row)
        back.append(bk)
    end = max(degs, key=lambda d: V[-1][d] + (0.3 * move_bonus(d, free0) if n > 1 else 0))
    free = [end]
    for bk in reversed(back):
        free.append(bk[free[-1]])
    free.reverse()
    free_fit = sum(fit[i][d] for i, d in enumerate(free)) + (0.15 * total / n if free[0] == 0 else 0.0)
    # the genre's own progressions, if one holds the melody nearly as well
    best = None
    for p in pool:
        t = _tile(p, n)
        if t:
            f = sum(fit[i][d] for i, d in enumerate(t)) + (0.15 * total / n if t[0] == 0 else 0.0)
            if best is None or f > best[0]:
                best = (f, t)
    if best and best[0] >= free_fit - 0.04 * abs(free_fit) - 0.02 * total:
        prog, how = best[1], 'genre'
    else:
        prog, how = free, 'fitted'
    raw = sum(fit[i][d] for i, d in enumerate(prog))          # how well the chords hold the notes (no preferences)
    return prog, how, round(max(0.0, min(1.0, raw / total)), 3)


def read_chords(notes, key, n, slot_beats, bass=False):
    """The progression a chords take (or a bassline: its lowest note on each slot) plays, as scale degrees."""
    degs = [d for d in range(7) if key.chord_ok(d)] or [0, 3, 4]
    out = []
    ns = _clean(notes)
    L = n * slot_beats
    for i in range(n):
        a, b = i * slot_beats, (i + 1) * slot_beats
        mine = [x for x in ns if a - 0.05 <= x[0] % L < b - 0.05]
        if not mine:
            out.append(out[-1] if out else 0)
            continue
        if bass:
            first = min(mine, key=lambda x: (x[0] % L, x[2]))
            low = min(mine, key=lambda x: x[2])
            roots = {first[2] % 12: 1.0}
            roots[low[2] % 12] = roots.get(low[2] % 12, 0) + 0.6
            out.append(max(degs, key=lambda d: (roots.get(key.deg(d, 4) % 12, 0), d == 0)))
        else:
            w = [0.0] * 12
            lowest = min(x[2] for x in mine)
            for x in mine:
                w[x[2] % 12] += min(x[1], slot_beats) + (0.8 if x[2] == lowest else 0)
            out.append(max(degs, key=lambda d: (sum(w[pc] for pc in triad(key, d)) + 0.5 * w[key.deg(d, 4) % 12], d == 0)))
    return out


def _prog_sense(prog, scale):
    """How much a progression sounds like one: it has the home chord, starts on it (or on vi / the relative), and
    its chord moves are common ones (GENERIC_PROGS of that scale). 0..1."""
    from .compose import GENERIC_PROGS
    bank = GENERIC_PROGS.get(scale) or GENERIC_PROGS['major']
    moves = {(a, b) for p in bank for a, b in zip(p, p[1:] + p[:1])}
    pairs = list(zip(prog, prog[1:] + prog[:1])) if len(prog) > 1 else []
    common = sum(1 for x in pairs if x in moves) / len(pairs) if pairs else 0.5
    return 0.35 * (0 in prog) + 0.25 * (prog[0] == 0) + 0.4 * common


def analyze(take, chord_bars=1, pool=(), key=None):
    """Everything compose() needs from a take: {bars, root, scale, key_name, confidence, prog, how, fit, roles}.
    `key` (a theory.Key) overrides the detected key. `pool` is a list of the genre's progressions, or a function
    scale -> that list. Close key candidates (C major / A minor, C / F ...) are told apart by which one gives the
    take a progression that makes sense."""
    from .theory import Key
    if key is None:
        cands = key_candidates(take)
        top = [c for c in cands[:4] if c[0] >= cands[0][0] - 0.12] or cands[:1]
        best = None
        for c, r, sc in top:
            a = analyze(take, chord_bars, pool, Key(r, sc))
            score = c + 3.0 * a['fit'] + 0.3 * _prog_sense(a['prog'], sc)
            if best is None or score > best[0]:
                best = (score, a)
        a = best[1]
        if a['scale'] == 'minor':                              # the raised 7th played more than the flat one: harmonic minor
            w = [0.0] * 12
            for r_ in ROLES:
                for i, x in enumerate(pc_weights(take.get(r_))):
                    w[i] += x
            if w[(a['root'] + 11) % 12] > max(0.5, 1.2 * w[(a['root'] + 10) % 12]):
                h = analyze(take, chord_bars, pool, Key(a['root'], 'harmonic_minor'))
                if h['fit'] > a['fit'] + 0.02:                 # ... and its chords hold the notes better
                    a = h
        gap = cands[0][0] - (cands[1][0] if len(cands) > 1 else 0)
        a['confidence'] = round(max(0.0, min(1.0, gap * 4 + cands[0][0] * 0.5)), 2)
        return a
    conf = 1.0
    if callable(pool):
        pool = pool(key.scale_name) or []
    bars = bars_of(take)
    cb = max(1, int(chord_bars))
    while cb > 1 and bars % cb:
        cb //= 2
    n = max(1, bars // cb)
    sb = 4 * cb
    roles = [r for r in ROLES if _clean(take.get(r))]
    if 'chords' in roles:
        prog, how, fit = read_chords(take['chords'], key, n, sb), 'your chords', 1.0
    elif 'bass' in roles and 'lead' not in roles:
        prog, how, fit = read_chords(take['bass'], key, n, sb, bass=True), 'your bassline', 1.0
    elif 'lead' in roles:
        prog, how, fit = harmonize(take['lead'], key, n, sb, pool)
        if 'bass' in roles:                                     # a bassline under the melody: its roots set the chords
            prog = read_chords(take['bass'], key, n, sb, bass=True)
            S, W = _slots(take['lead'], n, sb)
            tot = sum(sum(S[i]) + 0.35 * sum(W[i]) for i in range(n)) or 1.0
            fit = round(max(0.0, min(1.0, sum(chord_fit(key, d, S[i], W[i]) for i, d in enumerate(prog)) / tot)), 3)
            how = 'from your bassline, under your melody'
    else:
        prog, how, fit = [0], 'none', 0.0
    return dict(bars=bars, chord_bars=cb, root=key.root, scale=key.scale_name, key_name=key.name(), confidence=conf,
                prog=prog, roman=key.roman(prog), how=how, fit=fit, roles=roles)


def half_speed(melody, bars, prog, cb, key):
    """The melody's first half at half speed, re-fitted to these chords (the breakdown's version of the hook)."""
    L = bars * 4
    out = []
    for b, d, m, v in _clean(melody):
        if b >= L / 2:
            break
        t = b * 2
        chord = prog[(int(t // 4) // cb) % len(prog)]
        ct = triad(key, chord)
        strong = abs(t % 2) < 0.05
        if strong and m % 12 not in ct:
            m = min((m + k for k in range(-4, 5) if (m + k) % 12 in ct), key=lambda x: (abs(x - m), x))
        out.append((t, min(d * 2, 8.0), m, v * 0.85))
    return out
