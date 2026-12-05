"""(2.33) Flat Beat / Wobble Beat and part cloning.
   python -m tests.flatbeat"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sgcore.compose import Options, compose  # noqa: E402
from sgcore.flatbeat import filter_move, flatbass, wobble_phase, wobble_spec  # noqa: E402


def test_flat_beat():
    from sgcore.flatbeat import _RECORD
    riffs = set()
    for sd in (1, 2, 3, 4, 5, 6):
        s = compose(Options(style='flat_beat', seed=sd))
        tr = {t['name']: t for t in s['st']['tracks']}
        assert tr['bass']['inst'] == 'flatbass' and not any(n.startswith('tom') for n in tr)
        assert not any(b in _RECORD for b in s['st']['bass'] + s['st']['riff_alt'])   # never the record's own line
        riffs.add(tuple(s['st']['bass']))
        root = s['key'].root
        bass = [e for e in s['events'] if e.track == 'bass']
        assert bass and all(isinstance(e.mod, str) and e.mod.startswith('cyc:') for e in bass)   # rhythm read as the LFO
        assert {(e.midi - root) % 12 for e in bass} <= {0, 1, 2, 3, 7, 10, 11}
        hook = {(e.midi - root) % 12 for e in s['events'] if e.track.startswith('lead')}
        assert hook and hook <= {0, 3, 5, 7, 10} and hook != {9, 6, 3}   # its own minor-pentatonic hook
    assert len(riffs) >= 4                                               # every song writes its own line
    print('ok  flat beat-style: an original line and hook per song, the rhythm read as the LFO')


def test_wobble_beat():
    s = compose(Options(style='wobble_beat', seed=3))
    bass = [e for e in s['events'] if e.track == 'bass']
    assert bass and all(e.mod is not None for e in bass)              # it wobbles the whole way through
    for sec in s['sections']:
        ev = [e for e in bass if sec['bar'] * 4 <= e.beat < (sec['bar'] + sec['bars']) * 4
              and int(e.beat // 4 - sec['bar']) % 4 != 3]                # (not the phrase-end fill bars)
        first = {str(e.mod).split(':')[1].split(',')[0] if isinstance(e.mod, str) else e.mod for e in ev}
        assert len(first) <= 2, (sec['name'], first)                    # steady: one rate per 8 bars
    rates, beat = wobble_spec('lfo:1:0.5')
    ph = wobble_phase(rates, 0.5, 44100, beat)
    assert abs(ph[0] - 0.5) < 1e-6                                     # on the song's beat grid, not the note's start
    assert wobble_spec('pt:3') == (None, None) and wobble_spec(2) == ([2.0], None)
    for k in ('wah', 'up', 'down', 'slow', 'rapid', 'rhythm', 'aggr', 'close', 'snap'):
        y = flatbass(45, 0.5, dict(spb=0.46, vel=1.0), None, f'fm:{k}:0')
        assert np.isfinite(y).all() and 0.2 < np.abs(y).max() < 1.5, k
        assert filter_move(k, np.linspace(0, 0.5, 50), 0.5, 0.46).max() <= 1.0001
    print('ok  wobble beat: steady per section, on the beat grid')


def test_clone():
    ex = [dict(inst='acid', follows='bass', octave=0, db=0, clone=True)]
    for style, sd in (('house', 2), ('trance', 4), ('flat_beat', 3)):
        s = compose(Options(style=style, seed=sd, extra_parts=ex))
        src = {(round(e.beat, 3), e.midi, str(e.mod)) for e in s['events'] if e.track == 'bass'}
        cl = {(round(e.beat, 3), e.midi, str(e.mod)) for e in s['events'] if e.track == 'extra1'}
        assert src and src == cl, (style, len(src), len(cl))            # every note, slide and wobble
    b0 = [e for e in s['events'] if e.track == 'bass'][5]
    ed = {'del': [['bass', b0.beat, b0.midi]], 'add': [['bass', 400.0, 1.0, 40, 0.9], ['extra1', 401.0, 1.0, 52, 0.9]]}
    s2 = compose(Options(style='flat_beat', seed=3, extra_parts=ex, note_edits=ed))
    cl2 = {(round(e.beat, 3), e.midi) for e in s2['events'] if e.track == 'extra1'}
    assert (round(b0.beat, 3), b0.midi) not in cl2 and (400.0, 40) in cl2 and (401.0, 52) in cl2   # follows your edits
    s3 = compose(Options(style='flat_beat', seed=3, extra_parts=[dict(inst='flatbass', follows='bass', octave=12, clone=True)]))
    assert any(t.get('extra') for t in s3['st']['tracks'])            # same synth an octave up is kept
    print('ok  clone a part: same notes on another synth, follows your edits')


def test_heldmid():
    """(2.34) the bright held-note mid-bass: a dominant sine sub under a bright mid, every kind of wobble code read."""
    from scipy.signal import welch
    from sgcore.deepwob import heldmid
    p = dict(spb=60 / 140)
    for mod in (None, 2, 0.25, 'lfo:1,0.5,0.25:2', 'cyc:0.5,0.5,1', 'cyc:0.25,0.25', 'fm:wah:0'):
        y = heldmid(33, 1.8, p, 31, mod)
        assert np.isfinite(y).all() and 0.2 < np.abs(y).max() < 1.5, mod
    y = heldmid(33, 4 * 60 / 140, p, None, 2)[0]
    f, P = welch(y, 44100, nperseg=8192)
    tot = P[(f > 20) & (f < 11000)].sum()
    assert P[(f > 20) & (f < 90)].sum() / tot > 0.6                    # the sub carries the weight
    assert P[(f > 1000) & (f < 4000)].sum() / tot > 0.005               # ... under a bright mid
    s = compose(Options(style='wobble_beat', seed=7, instruments={'bass': 'heldmid'}))
    assert {t['name']: t['inst'] for t in s['st']['tracks']}['bass'] == 'heldmid'
    print('ok  held-note mid-bass: sub-led, bright, reads every wobble code')


def main():
    test_flat_beat()
    test_heldmid()
    test_wobble_beat()
    test_clone()
    print('all good')


if __name__ == '__main__':
    main()
