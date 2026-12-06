"""(2.35) Synth Designer: your own synths, built from a patch (a small JSON file of settings) and rendered by the same
engine as every built-in sound, so what you hear in the designer is exactly what plays in the song.

A patch is two oscillators (unison, detune, pulse width), a sub and noise, a filter with its own envelope and key
tracking, an amp envelope, a beat-synced LFO (to cutoff, pitch and level - or following the song's own wobble), a
rhythmic chop, distortion, a presence lift, a low cut for the upper layer, stereo width and glide.

Saved patches live in <app>/synth_patches/*.json and are registered as instruments named 'patch_<name>', so every
part of the app (sound menus, rendering, render workers) treats them like built-in sounds. A patch file is also what
you send to share a sound - every setting is readable."""
import json
import os
import re

import numpy as np
from scipy import signal

from . import updater, va
from .dsp import SR, mtof

ROOT = os.path.join(updater.ROOT, 'synth_patches')
PREFIX = 'patch_'
ROLES = ('bass', 'lead', 'pad', 'chords', 'arp', 'pluck')
RATES = ('song', '4', '2', '1', '1/2', '1/3', '1/4', '1/6', '1/8', '1/16', '1/32')
WAVES = ('saw', 'square', 'pulse', 'triangle', 'sine')

# --------------------------------------------------------------------------------------------- the patch format
# (id, label, group, kind, a, b, default, unit) - kind: 'num' (a..b), 'log' (a..b, log scale), 'int', 'choice' (a =
# options), 'bool'. The designer page draws its controls from this table, so a new setting needs no UI code.
SCHEMA = [
    ('a_wave', 'Wave', 'Oscillator A', 'choice', WAVES, None, 'saw', ''),
    ('a_oct', 'Octave', 'Oscillator A', 'int', -2, 2, 0, 'oct'),
    ('a_semi', 'Semitones', 'Oscillator A', 'int', -12, 12, 0, 'st'),
    ('a_fine', 'Fine', 'Oscillator A', 'num', -50, 50, 0, 'cents'),
    ('a_voices', 'Unison voices', 'Oscillator A', 'int', 1, 7, 3, ''),
    ('a_detune', 'Unison detune', 'Oscillator A', 'num', 0, 60, 14, 'cents'),
    ('a_pw', 'Pulse width', 'Oscillator A', 'num', 0.05, 0.95, 0.5, ''),
    ('a_level', 'Level', 'Oscillator A', 'num', 0, 1, 0.8, ''),
    ('b_wave', 'Wave', 'Oscillator B', 'choice', WAVES, None, 'square', ''),
    ('b_oct', 'Octave', 'Oscillator B', 'int', -2, 2, 1, 'oct'),
    ('b_semi', 'Semitones', 'Oscillator B', 'int', -12, 12, 0, 'st'),
    ('b_fine', 'Fine', 'Oscillator B', 'num', -50, 50, 7, 'cents'),
    ('b_voices', 'Unison voices', 'Oscillator B', 'int', 1, 7, 1, ''),
    ('b_detune', 'Unison detune', 'Oscillator B', 'num', 0, 60, 10, 'cents'),
    ('b_pw', 'Pulse width', 'Oscillator B', 'num', 0.05, 0.95, 0.5, ''),
    ('b_level', 'Level', 'Oscillator B', 'num', 0, 1, 0.0, ''),
    ('sub_level', 'Sub level', 'Sub & noise', 'num', 0, 1, 0.0, ''),
    ('sub_oct', 'Sub octave', 'Sub & noise', 'int', -2, 0, -1, 'oct'),
    ('sub_wave', 'Sub wave', 'Sub & noise', 'choice', ('sine', 'triangle'), None, 'sine', ''),
    ('noise_level', 'Noise', 'Sub & noise', 'num', 0, 1, 0.0, ''),
    ('glide', 'Glide time', 'Pitch', 'num', 0, 0.5, 0.0, 's'),
    ('pitch_env', 'Pitch drop', 'Pitch', 'num', -24, 24, 0, 'st'),
    ('pitch_env_time', 'Pitch drop time', 'Pitch', 'num', 0.005, 0.5, 0.05, 's'),
    ('f_type', 'Filter', 'Filter', 'choice', ('lp24', 'lp12', 'hp12', 'bp12', 'off'), None, 'lp24', ''),
    ('f_cut', 'Cutoff', 'Filter', 'log', 30, 18000, 1800, 'Hz'),
    ('f_res', 'Resonance', 'Filter', 'num', 0, 1, 0.2, ''),
    ('f_key', 'Key tracking', 'Filter', 'num', 0, 1, 0.5, ''),
    ('f_drive', 'Filter drive', 'Filter', 'num', 1, 4, 1.3, ''),
    ('f_env', 'Envelope amount', 'Filter', 'num', -4, 6, 1.5, 'oct'),
    ('fe_a', 'Attack', 'Filter envelope', 'num', 0, 2, 0.002, 's'),
    ('fe_d', 'Decay', 'Filter envelope', 'num', 0.005, 3, 0.25, 's'),
    ('fe_s', 'Sustain', 'Filter envelope', 'num', 0, 1, 0.2, ''),
    ('fe_r', 'Release', 'Filter envelope', 'num', 0.005, 3, 0.15, 's'),
    ('ae_a', 'Attack', 'Amp envelope', 'num', 0, 2, 0.003, 's'),
    ('ae_d', 'Decay', 'Amp envelope', 'num', 0.005, 3, 0.2, 's'),
    ('ae_s', 'Sustain', 'Amp envelope', 'num', 0, 1, 0.85, ''),
    ('ae_r', 'Release', 'Amp envelope', 'num', 0.005, 4, 0.08, 's'),
    ('lfo_wave', 'Shape', 'LFO', 'choice', ('sine', 'triangle', 'saw_down', 'saw_up', 'square', 'random'), None, 'sine', ''),
    ('lfo_rate', 'Rate (beats per cycle)', 'LFO', 'choice', RATES, None, '1/2', ''),
    ('lfo_cut', 'To cutoff', 'LFO', 'num', 0, 6, 0.0, 'oct'),
    ('lfo_pitch', 'To pitch', 'LFO', 'num', 0, 12, 0.0, 'st'),
    ('lfo_amp', 'To level', 'LFO', 'num', 0, 1, 0.0, ''),
    ('lfo_fade', 'Fade in', 'LFO', 'num', 0, 2, 0.0, 's'),
    ('chop', 'Chop', 'Chop', 'choice', ('off', '1/8', '1/16', '1/32'), None, 'off', ''),
    ('chop_depth', 'Chop depth', 'Chop', 'num', 0, 1, 0.85, ''),
    ('dist_type', 'Type', 'Drive & tone', 'choice', ('tanh', 'hard', 'fold'), None, 'tanh', ''),
    ('dist', 'Distortion', 'Drive & tone', 'num', 0, 1, 0.0, ''),
    ('presence', 'Presence (1-4 kHz)', 'Drive & tone', 'num', 0, 3, 0.0, ''),
    ('low_cut', 'Low cut (upper layer)', 'Drive & tone', 'log', 20, 400, 20, 'Hz'),
    ('width', 'Stereo width', 'Drive & tone', 'num', 0, 1, 0.5, ''),
    ('level', 'Output level', 'Drive & tone', 'num', 0, 1.5, 0.8, ''),
]
FIELDS = {s[0]: s for s in SCHEMA}
DEFAULTS = {s[0]: s[6] for s in SCHEMA}


def clean(patch):
    """A complete, valid patch: unknown keys dropped, missing ones filled with defaults, values clamped to range."""
    src = patch.get('params', patch) if isinstance(patch, dict) else {}
    out = {}
    for k, (_, _, _, kind, a, b, d, _) in FIELDS.items():
        v = src.get(k, d)
        try:
            if kind == 'choice':
                v = str(v) if str(v) in a else d
            elif kind == 'bool':
                v = bool(v)
            elif kind == 'int':
                v = int(min(max(int(round(float(v))), a), b))
            else:
                v = float(min(max(float(v), a), b))
        except (TypeError, ValueError):
            v = d
        out[k] = v
    return out


# --------------------------------------------------------------------------------------------- starting points
def _p(**kw):
    return dict(DEFAULTS, **kw)


# name: (part, category, settings). 'New synth' is the blank one: a single saw through an open filter.
LIBRARY = {
    'New synth': ('bass', 'Start fresh', _p(a_voices=1, b_level=0.0, f_cut=6000, f_res=0.1, f_env=0.0, f_key=0.0, ae_s=1.0,
                                             fe_s=1.0, width=0.0, level=0.8)),
    'Init': ('bass', 'Start fresh', _p()),
    # ---- bass
    'Held mid-bass': ('bass', 'Bass', _p(a_voices=4, a_detune=14, b_wave='saw', b_oct=1, b_level=0.35, sub_level=0.9,
                                         glide=0.06, f_cut=2800, f_res=0.25, f_key=0.3, f_env=0.4, fe_d=0.08, fe_s=0.8,
                                         ae_s=1.0, dist=0.5, presence=1.1, low_cut=95, width=0.6, lfo_rate='song', lfo_cut=0.5)),
    'Reese': ('bass', 'Bass', _p(a_voices=2, a_detune=22, b_wave='saw', b_oct=0, b_fine=-11, b_voices=2, b_detune=18,
                                 b_level=0.8, sub_level=0.7, f_cut=900, f_res=0.15, f_env=0.0, ae_s=1.0, dist=0.35,
                                 lfo_rate='4', lfo_cut=0.8, low_cut=80, width=0.7)),
    'Neuro reese': ('bass', 'Bass', _p(a_voices=3, a_detune=30, b_wave='pulse', b_pw=0.3, b_oct=0, b_fine=-9, b_voices=2,
                                       b_detune=25, b_level=0.7, sub_level=0.8, f_cut=1500, f_res=0.35, f_env=0.0, ae_s=1.0,
                                       dist=0.75, dist_type='fold', presence=1.4, lfo_rate='2', lfo_cut=1.5, low_cut=110,
                                       width=0.8, level=0.7)),
    'Acid line': ('bass', 'Bass', _p(a_voices=1, f_cut=320, f_res=0.8, f_env=3.5, fe_d=0.18, fe_s=0.0, ae_s=0.9,
                                     glide=0.05, dist=0.3, width=0.0, b_level=0.0)),
    'Square acid': ('bass', 'Bass', _p(a_wave='square', a_voices=1, b_level=0.0, f_cut=260, f_res=0.75, f_env=3.8,
                                       fe_d=0.14, fe_s=0.0, ae_s=0.85, glide=0.07, dist=0.45, dist_type='hard', width=0.0)),
    'Deep sub': ('bass', 'Bass', _p(a_level=0.0, b_level=0.0, sub_level=1.0, sub_oct=0, f_type='off', ae_s=1.0, ae_r=0.12,
                                    width=0.0, glide=0.04)),
    'Sub only': ('bass', 'Bass', _p(a_level=0.0, sub_level=1.0, sub_oct=0, f_type='off', ae_s=1.0, width=0.0)),
    '808 boom': ('bass', 'Bass', _p(a_level=0.0, b_level=0.0, sub_level=1.0, sub_oct=0, f_type='off', pitch_env=12,
                                    pitch_env_time=0.03, ae_d=1.4, ae_s=0.0, ae_r=0.3, dist=0.35, glide=0.08, width=0.0)),
    'Pluck bass': ('bass', 'Bass', _p(a_voices=1, b_wave='square', b_oct=0, b_level=0.4, sub_level=0.5, f_cut=220,
                                      f_res=0.3, f_env=4.0, fe_d=0.12, fe_s=0.0, ae_d=0.3, ae_s=0.0, ae_r=0.06, width=0.0)),
    'Funk bass': ('bass', 'Bass', _p(a_wave='pulse', a_pw=0.35, a_voices=1, b_level=0.0, sub_level=0.4, f_cut=380,
                                     f_res=0.45, f_env=3.0, fe_d=0.09, fe_s=0.15, ae_d=0.4, ae_s=0.6, ae_r=0.05, width=0.0)),
    'Synthwave bass': ('bass', 'Bass', _p(a_voices=2, a_detune=8, b_wave='square', b_oct=-1, b_level=0.4, f_cut=500,
                                          f_res=0.25, f_env=2.4, fe_d=0.2, fe_s=0.2, ae_s=0.8, width=0.3)),
    'Rubber bass': ('bass', 'Bass', _p(a_wave='triangle', a_voices=1, b_wave='sine', b_oct=-1, b_level=0.7, f_cut=700,
                                       f_res=0.2, f_env=1.5, fe_d=0.25, fe_s=0.3, pitch_env=-5, pitch_env_time=0.04,
                                       ae_s=0.9, glide=0.05, width=0.0)),
    # ---- wobble & growl (editable takes on the app's built-in wobble families)
    'Classic wobble': ('bass', 'Wobble & growl', _p(a_voices=2, a_detune=10, b_wave='square', b_oct=0, b_level=0.6,
                                                    sub_level=0.8, f_cut=180, f_res=0.45, f_env=0.0, ae_s=1.0,
                                                    lfo_rate='song', lfo_cut=4.2, dist=0.45, low_cut=90, width=0.3)),
    'Slow wobble': ('bass', 'Wobble & growl', _p(a_voices=3, a_detune=12, b_wave='saw', b_oct=-1, b_level=0.5,
                                                 sub_level=0.9, f_cut=150, f_res=0.5, f_env=0.0, ae_s=1.0, lfo_rate='1',
                                                 lfo_cut=4.5, dist=0.4, low_cut=85, width=0.3)),
    'Fast wub': ('bass', 'Wobble & growl', _p(a_voices=2, a_detune=12, b_wave='square', b_level=0.6, sub_level=0.8,
                                              f_cut=200, f_res=0.5, f_env=0.0, ae_s=1.0, lfo_rate='1/4', lfo_cut=4.0,
                                              dist=0.55, low_cut=90, width=0.3)),
    'Talking wobble': ('bass', 'Wobble & growl', _p(a_voices=3, a_detune=16, b_wave='pulse', b_pw=0.25, b_level=0.6,
                                                    sub_level=0.8, f_type='bp12', f_cut=700, f_res=0.7, f_env=0.0,
                                                    f_key=0.0, ae_s=1.0, lfo_rate='song', lfo_cut=2.0, lfo_wave='triangle',
                                                    dist=0.6, presence=1.0, low_cut=110, width=0.4, level=0.7)),
    'Growl': ('bass', 'Wobble & growl', _p(a_voices=3, a_detune=20, b_wave='square', b_fine=-14, b_level=0.7,
                                           sub_level=0.8, f_cut=600, f_res=0.6, f_env=0.0, ae_s=1.0, lfo_rate='1/6',
                                           lfo_cut=2.5, lfo_pitch=0.3, dist=0.8, dist_type='fold', presence=1.3,
                                           low_cut=110, width=0.5)),
    'Tear': ('bass', 'Wobble & growl', _p(a_voices=5, a_detune=35, b_wave='saw', b_oct=1, b_voices=3, b_detune=30,
                                          b_level=0.6, sub_level=0.7, f_cut=3000, f_res=0.3, f_env=0.0, ae_s=1.0,
                                          lfo_rate='1/8', lfo_cut=1.8, dist=0.9, dist_type='hard', presence=1.8,
                                          low_cut=140, width=0.8, level=0.65)),
    'Chopped mid-bass': ('bass', 'Wobble & growl', _p(a_voices=4, a_detune=16, b_wave='saw', b_oct=1, b_level=0.4,
                                                      sub_level=0.9, f_cut=2600, f_res=0.25, f_env=0.4, ae_s=1.0,
                                                      chop='1/16', chop_depth=0.9, dist=0.55, presence=1.2, low_cut=95,
                                                      width=0.6)),
    'Laser wobble': ('bass', 'Wobble & growl', _p(a_voices=2, a_detune=10, b_wave='square', b_level=0.5, sub_level=0.8,
                                                  f_cut=900, f_res=0.7, f_env=0.0, ae_s=1.0, lfo_rate='1/2',
                                                  lfo_wave='saw_down', lfo_cut=3.0, lfo_pitch=2.0, dist=0.5, low_cut=100,
                                                  width=0.4)),
    # ---- leads
    'Supersaw lead': ('lead', 'Lead', _p(a_voices=7, a_detune=24, b_wave='saw', b_oct=1, b_voices=5, b_detune=18,
                                         b_level=0.35, f_cut=6000, f_res=0.1, f_env=0.6, ae_a=0.005, ae_s=0.9,
                                         ae_r=0.25, width=1.0, level=1.1)),
    'Square lead': ('lead', 'Lead', _p(a_wave='square', a_voices=1, b_wave='square', b_fine=12, b_level=0.6, f_cut=3200,
                                       f_res=0.15, f_env=0.8, fe_d=0.3, ae_s=0.85, ae_r=0.12, glide=0.04, width=0.4,
                                       level=0.65)),
    'Sync-ish lead': ('lead', 'Lead', _p(a_voices=2, a_detune=8, b_wave='saw', b_oct=1, b_semi=7, b_level=0.5,
                                         f_cut=1800, f_res=0.4, f_env=2.5, fe_d=0.25, fe_s=0.4, dist=0.4, presence=0.8,
                                         ae_s=0.9, width=0.5, level=0.6)),
    'Soft sine lead': ('lead', 'Lead', _p(a_wave='sine', a_voices=1, b_wave='triangle', b_oct=1, b_level=0.25,
                                          f_type='off', ae_a=0.02, ae_s=0.9, ae_r=0.3, lfo_rate='1/4', lfo_pitch=0.15,
                                          lfo_fade=0.4, glide=0.05, width=0.3, level=0.7)),
    'Chip lead': ('lead', 'Lead', _p(a_wave='pulse', a_pw=0.25, a_voices=1, b_level=0.0, f_type='off', ae_a=0.0,
                                     ae_d=0.15, ae_s=0.7, ae_r=0.04, lfo_rate='1/8', lfo_pitch=0.4, lfo_fade=0.2,
                                     width=0.0, level=0.9)),
    'Screamer': ('lead', 'Lead', _p(a_voices=5, a_detune=20, b_wave='square', b_oct=1, b_level=0.5, f_cut=2400,
                                    f_res=0.55, f_env=1.5, fe_d=0.4, dist=0.85, dist_type='hard', presence=1.5,
                                    ae_s=0.95, width=0.7, level=0.5)),
    'Whistle': ('lead', 'Lead', _p(a_wave='sine', a_voices=1, b_level=0.0, noise_level=0.06, f_type='bp12', f_cut=270,
                                   f_res=0.3, f_key=1.0, f_env=0.0, ae_a=0.04, ae_s=0.9, ae_r=0.2, lfo_rate='1/6',
                                   lfo_pitch=0.2, lfo_fade=0.5, width=0.2, level=1.2)),
    # ---- pads
    'Warm pad': ('pad', 'Pad', _p(a_voices=5, a_detune=18, b_wave='triangle', b_oct=1, b_level=0.4, f_cut=1400, f_res=0.1,
                                  f_env=0.8, fe_a=0.8, fe_d=1.5, fe_s=0.5, ae_a=0.6, ae_d=1.0, ae_s=0.85, ae_r=1.2,
                                  lfo_rate='4', lfo_cut=0.4, width=1.0, level=0.6)),
    'Glass pad': ('pad', 'Pad', _p(a_wave='triangle', a_voices=3, a_detune=10, b_wave='sine', b_oct=2, b_level=0.35,
                                   f_cut=5000, f_res=0.2, f_env=0.0, ae_a=0.4, ae_d=1.0, ae_s=0.8, ae_r=1.5, lfo_rate='2',
                                   lfo_amp=0.15, width=1.0, level=0.6)),
    'Dark pad': ('pad', 'Pad', _p(a_voices=6, a_detune=22, b_wave='saw', b_oct=-1, b_voices=3, b_detune=15, b_level=0.5,
                                  f_cut=500, f_res=0.25, f_env=0.6, fe_a=1.5, fe_d=2.0, fe_s=0.4, ae_a=1.0, ae_s=0.9,
                                  ae_r=2.0, lfo_rate='4', lfo_cut=0.6, width=1.0, level=0.6)),
    'Strings pad': ('pad', 'Pad', _p(a_voices=7, a_detune=16, b_wave='saw', b_oct=1, b_voices=5, b_detune=14,
                                     b_level=0.3, f_cut=2600, f_res=0.05, f_key=0.6, f_env=0.4, fe_a=0.5, fe_d=1.0,
                                     ae_a=0.35, ae_s=0.9, ae_r=0.8, lfo_rate='1/4', lfo_pitch=0.08, lfo_fade=0.6,
                                     low_cut=150, width=1.0, level=0.55)),
    'Breathing pad': ('pad', 'Pad', _p(a_voices=4, a_detune=14, b_wave='square', b_oct=1, b_level=0.3, noise_level=0.08,
                                       f_cut=900, f_res=0.3, f_env=0.0, ae_a=0.8, ae_s=0.9, ae_r=1.5, lfo_rate='2',
                                       lfo_cut=1.4, width=1.0, level=0.6)),
    # ---- plucks & keys
    'Pluck': ('pluck', 'Pluck & keys', _p(a_voices=2, a_detune=8, b_wave='triangle', b_oct=1, b_level=0.4, f_cut=500,
                                          f_res=0.3, f_env=4.5, fe_d=0.16, fe_s=0.0, ae_d=0.35, ae_s=0.0, ae_r=0.2,
                                          width=0.7)),
    'Bell pluck': ('pluck', 'Pluck & keys', _p(a_wave='sine', a_voices=1, b_wave='sine', b_oct=2, b_semi=7, b_level=0.5,
                                               f_type='off', ae_d=0.9, ae_s=0.0, ae_r=0.6, width=0.6, level=0.7)),
    'House stab': ('chords', 'Pluck & keys', _p(a_voices=5, a_detune=18, b_wave='square', b_oct=1, b_level=0.4,
                                                f_cut=900, f_res=0.35, f_env=3.0, fe_d=0.15, fe_s=0.1, ae_d=0.3,
                                                ae_s=0.2, ae_r=0.1, width=0.9)),
    'Electric piano': ('chords', 'Pluck & keys', _p(a_wave='sine', a_voices=1, b_wave='triangle', b_oct=1, b_level=0.4,
                                                    f_cut=2500, f_res=0.0, f_env=1.0, fe_d=0.4, fe_s=0.2, ae_d=1.6,
                                                    ae_s=0.25, ae_r=0.4, lfo_rate='1/4', lfo_amp=0.12, width=0.8,
                                                    level=0.75)),
    'Organ': ('chords', 'Pluck & keys', _p(a_wave='sine', a_voices=1, b_wave='sine', b_oct=1, b_level=0.6,
                                           sub_level=0.3, sub_wave='sine', f_type='off', ae_a=0.005, ae_s=1.0, ae_r=0.05,
                                           lfo_rate='1/6', lfo_amp=0.1, width=0.6, level=0.6)),
    'Marimba-ish': ('pluck', 'Pluck & keys', _p(a_wave='sine', a_voices=1, b_wave='triangle', b_oct=2, b_level=0.25,
                                                f_type='off', pitch_env=2, pitch_env_time=0.01, ae_d=0.4, ae_s=0.0,
                                                ae_r=0.2, width=0.4, level=0.8)),
    # ---- arps & sequences
    'Trance arp': ('arp', 'Arp', _p(a_voices=3, a_detune=12, b_wave='saw', b_oct=1, b_level=0.3, f_cut=1200, f_res=0.4,
                                    f_env=2.5, fe_d=0.12, fe_s=0.1, ae_d=0.2, ae_s=0.1, ae_r=0.1, width=0.8, level=1.0)),
    'Gated saw': ('arp', 'Arp', _p(a_voices=5, a_detune=20, f_cut=3000, f_res=0.1, f_env=0.0, ae_s=1.0, chop='1/16',
                                   chop_depth=1.0, width=1.0, level=1.0)),
    'Bleep': ('arp', 'Arp', _p(a_wave='square', a_voices=1, b_level=0.0, f_cut=1800, f_res=0.5, f_env=1.5, fe_d=0.05,
                               fe_s=0.0, ae_d=0.12, ae_s=0.0, ae_r=0.05, width=0.0, level=0.9)),
    # ---- effects
    'Riser': ('lead', 'FX', _p(a_voices=7, a_detune=30, noise_level=0.4, f_cut=300, f_res=0.4, f_env=5.0, fe_a=2.0,
                               fe_s=1.0, ae_a=1.5, ae_s=1.0, ae_r=0.5, pitch_env=-12, pitch_env_time=0.5, width=1.0,
                               level=0.9)),
    'Laser zap': ('lead', 'FX', _p(a_wave='square', a_voices=1, b_level=0.0, pitch_env=24, pitch_env_time=0.06,
                                   f_cut=4000, f_res=0.5, ae_d=0.25, ae_s=0.0, ae_r=0.05, width=0.0, level=0.6)),
    'Noise sweep': ('pad', 'FX', _p(a_level=0.0, b_level=0.0, noise_level=1.0, f_type='bp12', f_cut=400, f_res=0.6,
                                    f_key=0.0, f_env=4.5, fe_a=1.2, fe_d=1.0, fe_s=0.0, ae_a=0.6, ae_s=0.8, ae_r=0.8,
                                    width=1.0, level=0.6)),
}
TEMPLATES = {k: (v[0], v[2]) for k, v in LIBRARY.items()}
CATEGORY = {k: v[1] for k, v in LIBRARY.items()}
CATEGORIES = ('Start fresh', 'Bass', 'Wobble & growl', 'Lead', 'Pad', 'Pluck & keys', 'Arp', 'FX')


# --------------------------------------------------------------------------------------------- the engine
def _filter(x, kind, cut, res, block=64):
    """12 dB/oct state-variable low-pass / high-pass / band-pass with a moving cutoff (block-wise, state carried)."""
    n = x.shape[-1]
    cut = np.broadcast_to(np.asarray(cut, float), (n,))
    q = 0.5 + 9.0 * float(res) ** 1.5
    out = np.empty_like(x)
    zi = np.zeros((x.shape[0], 2))
    for s in range(0, n, block):
        e = min(n, s + block)
        w0 = 2 * np.pi * float(np.clip(cut[s], 20.0, SR * 0.45)) / SR
        al, cw = np.sin(w0) / (2 * q), np.cos(w0)
        if kind == 'hp12':
            b = np.array([(1 + cw) / 2, -(1 + cw), (1 + cw) / 2])
        elif kind == 'bp12':
            b = np.array([al * q, 0.0, -al * q])
        else:
            b = np.array([(1 - cw) / 2, 1 - cw, (1 - cw) / 2])
        a = np.array([1 + al, -2 * cw, 1 - al])
        for c in range(x.shape[0]):
            out[c, s:e], zi[c] = signal.lfilter(b / a[0], a / a[0], x[c, s:e], zi=zi[c])
    return out


def _wave(kind, fr, n, ph0, pw):
    if kind == 'saw':
        return va.saw(fr, n, ph0)
    if kind in ('square', 'pulse'):
        return va.pulse(fr, n, ph0, 0.5 if kind == 'square' else pw)
    ph = (ph0 + np.concatenate([[0.0], np.cumsum(fr[:-1] / SR)])) % 1.0
    if kind == 'triangle':
        return 1 - 4 * np.abs(ph - 0.5)
    return np.sin(2 * np.pi * ph)


def _lfo_value(shape, ph, seed):
    if shape == 'triangle':
        return 1 - np.abs(2 * ph - 1)
    if shape == 'saw_down':
        return 1 - ph
    if shape == 'saw_up':
        return ph
    if shape == 'square':
        return 0.5 + 0.5 * np.tanh(14 * np.sin(2 * np.pi * ph))
    if shape == 'random':                                  # sample & hold, a new level every cycle
        cyc = np.floor(np.cumsum(np.diff(ph, prepend=ph[0]) < -0.5)).astype(int)
        vals = np.random.default_rng(seed).random(int(cyc.max()) + 1)
        v = vals[cyc]
        k = max(1, int(0.003 * SR))
        return np.convolve(v, np.ones(k) / k, mode='same')
    return 0.5 - 0.5 * np.cos(2 * np.pi * ph)


def _beats(rate):
    a, _, b = rate.partition('/')
    return float(a) / float(b) if b else float(a)


def _lfo_phase(P, mod, n, spb, p):
    """LFO phase 0..1: a fixed rate in beats per cycle, or 'song' - the wobble the genre writes for each note."""
    if P['lfo_rate'] != 'song':
        return (np.arange(n) / SR / (_beats(P['lfo_rate']) * spb)) % 1.0
    from .deepwob import _heldmid_phase
    ph, _ = _heldmid_phase(mod, n, spb, dict(p, spb=spb))
    return ph


def render(patch, m, dur, p=None, glide=None, mod=None):
    """One note of a patch: (2, n) float, n = note length + release."""
    P = clean(patch)
    p = p or {}
    spb = float(p.get('spb', 0.5))
    dur = max(float(dur), 0.02)
    amp = va.adsr(int(dur * SR), P['ae_a'], P['ae_d'], P['ae_s'], P['ae_r'])
    n = len(amp)
    t = np.arange(n) / SR
    seed = int(m) * 31 + 7
    rng = np.random.default_rng(seed)
    base = float(mtof(m))
    # pitch: glide from the previous note, a pitch drop at the note-on, the LFO
    semis = np.zeros(n)
    if glide is not None and P['glide'] > 0:
        semis += (float(glide) - float(m)) * np.exp(-t / max(P['glide'] / 3.0, 1e-3))
    if P['pitch_env']:
        semis += P['pitch_env'] * np.exp(-t / P['pitch_env_time'])
    ph = _lfo_phase(P, mod, n, spb, p)
    lfo = _lfo_value(P['lfo_wave'], ph, seed)
    if P['lfo_fade'] > 0:
        lfo = lfo * np.clip(t / P['lfo_fade'], 0, 1)
    if P['lfo_pitch']:
        semis += P['lfo_pitch'] * (2 * lfo - 1)
    fr = base * 2 ** (semis / 12)
    # oscillators: unison voices spread across the detune and alternated left / right
    x = np.zeros((2, n))
    for o in ('a', 'b'):
        lvl = P[o + '_level']
        if lvl <= 0:
            continue
        v = P[o + '_voices']
        f0 = fr * 2 ** (P[o + '_oct'] + (P[o + '_semi'] + P[o + '_fine'] / 100) / 12)
        offs = [0.0] if v == 1 else list(np.linspace(-1, 1, v) * P[o + '_detune'])
        for i, c in enumerate(offs):
            w = _wave(P[o + '_wave'], f0 * 2 ** (c / 1200), n, rng.random() if v > 1 else 0.0, P[o + '_pw'])
            if v == 1:
                x += w * lvl
            else:
                x[i % 2] += w * lvl * 2 / v
    if P['noise_level'] > 0:
        x += rng.standard_normal((2, n)) * 0.35 * P['noise_level']
    # filter: cutoff from the knob, key tracking, its envelope and the LFO
    fenv = va.adsr(int(dur * SR), P['fe_a'], P['fe_d'], P['fe_s'], P['fe_r'])[:n]
    fenv = np.pad(fenv, (0, n - len(fenv)))
    cut = (P['f_cut'] * (base / 261.63) ** P['f_key'] * 2 ** (P['f_env'] * fenv + P['lfo_cut'] * (lfo - 1)))
    cut = np.clip(cut, 25.0, SR * 0.45)
    if P['f_type'] == 'lp24':
        x = va.vcf(x, cut, res=P['f_res'], drive=P['f_drive'])
    elif P['f_type'] != 'off':
        x = _filter(np.tanh(x * P['f_drive']) / np.tanh(P['f_drive']), P['f_type'], cut, P['f_res'])
    if P['dist'] > 0:
        from .va_bass import dist
        x = dist(x, 1.0 + 7.0 * P['dist'], P['dist_type'])
    if P['presence'] > 0:
        x = x + P['presence'] * signal.sosfilt(signal.butter(2, [1000, 4200], 'band', fs=SR, output='sos'), x, axis=-1)
    if P['low_cut'] > 25:
        x = signal.sosfilt(signal.butter(2, P['low_cut'], 'high', fs=SR, output='sos'), x, axis=-1)
    if P['chop'] != 'off':
        g = 0.5 + 0.5 * np.tanh(14 * np.sin(2 * np.pi * t / (_beats(P['chop']) * spb)))
        x = x * (1 - P['chop_depth'] * (1 - g))
    # the sub: unfiltered, under everything, gliding with the note
    if P['sub_level'] > 0:
        sf = fr * 2 ** P['sub_oct']
        s = _wave(P['sub_wave'], sf, n, 0.0, 0.5)
        k = int(0.004 * SR)
        s[:k] *= np.linspace(0, 1, k)
        x = x + np.vstack([s, s]) * P['sub_level']
    if P['lfo_amp']:
        x = x * (1 - P['lfo_amp'] * lfo)
    mid, side = (x[0] + x[1]) / 2, (x[0] - x[1]) / 2 * P['width']
    y = np.vstack([mid + side, mid - side]) * amp * P['level'] * 0.35
    return np.nan_to_num(y)


# --------------------------------------------------------------------------------------------- saved patches
def _safe(name):
    return re.sub(r'[^A-Za-z0-9 _-]', '', str(name)).strip()[:40]


def slug(name):
    return re.sub(r'[^a-z0-9]+', '_', _safe(name).lower()).strip('_') or 'patch'


def inst_id(name):
    return PREFIX + slug(name)


def listing():
    """[{name, role, id, params}] of saved patches, by name."""
    out = []
    if os.path.isdir(ROOT):
        for f in sorted(os.listdir(ROOT), key=str.lower):
            if f.endswith('.json'):
                try:
                    with open(os.path.join(ROOT, f), encoding='utf-8') as fh:
                        d = json.load(fh)
                except (OSError, ValueError):
                    continue
                name = _safe(d.get('name') or f[:-5]) or f[:-5]
                role = d.get('role') if d.get('role') in ROLES else 'bass'
                out.append(dict(name=name, role=role, id=inst_id(name), params=clean(d)))
    return out


def get(name_or_id):
    for d in listing():
        if name_or_id in (d['name'], d['id']):
            return d
    return None


def to_file(name, role, params):
    """The JSON that is saved and shared: name, part, format version and every setting."""
    return dict(format='studio-lab-synth-patch', version=1, name=_safe(name), role=role if role in ROLES else 'bass',
                params=clean(params))


def save(name, role, params):
    name = _safe(name)
    if not name:
        raise ValueError('give the patch a name')
    os.makedirs(ROOT, exist_ok=True)
    for d in listing():                                   # a renamed-case twin is the same patch
        if d['id'] == inst_id(name) and d['name'] != name:
            delete(d['name'])
    with open(os.path.join(ROOT, slug(name) + '.json'), 'w', encoding='utf-8') as f:
        json.dump(to_file(name, role, params), f, indent=2)
    register()
    return inst_id(name)


def delete(name):
    f = os.path.join(ROOT, slug(name) + '.json')
    if os.path.isfile(f):
        os.remove(f)
    register()


def import_text(text, name=None):
    """A shared patch file (or a bare settings dict) -> saved; returns its instrument id."""
    d = json.loads(text)
    if not isinstance(d, dict):
        raise ValueError('not a synth patch')
    return save(name or d.get('name') or 'Imported patch', d.get('role', 'bass'), d.get('params', d))


def _make(d):
    params = dict(d['params'])                           # read once when registered (saving re-registers)

    def fn(m, dur, p, glide=None, mod=None):
        return render(params, m, dur, p, glide, mod)
    fn.__name__ = d['id']
    return fn


def fallback(inst):
    """A patch that was deleted (or a song from another computer): play the default patch, never fail the render."""
    return lambda m, dur, p, glide=None, mod=None: render(DEFAULTS, m, dur, p, glide, mod)


def register():
    """Put every saved patch in the instrument tables (sound menus, renderer), and take deleted ones out."""
    from . import instruments as I
    have = {d['id']: d for d in listing()}
    for k in [k for k in I.INSTRUMENTS if k.startswith(PREFIX) and k not in have]:
        I.INSTRUMENTS.pop(k, None)
        I.INSTRUMENT_INFO.pop(k, None)
    for k, d in have.items():
        I.INSTRUMENTS[k] = _make(d)
        I.INSTRUMENT_INFO[k] = 'My synth: ' + d['name']
    return have


# --------------------------------------------------------------------------------------------- the designer's preview
PHRASES = {
    'note': [(0, 45, 4, None, 2)],
    'key': [(0, 45, 1.5, None, 1)],                     # the designer's keyboard: one note, any pitch (root)
    'bass': [(0, 33, 3, None, 1), (3, 33, 1, 33, 0.5), (4, 31, 2, 33, 1), (6, 36, 1.5, 31, 0.5), (7.5, 45, 0.5, 36, 0.25),
             (8, 33, 4, 45, 1), (12, 33, 2, 33, 0.25), (14, 40, 2, 33, 0.125)],
    'lead': [(0, 69, 1, None, 1), (1, 72, 0.5, 69, 1), (1.5, 74, 1.5, 72, 1), (3, 76, 1, 74, 1), (4, 74, 0.5, 76, 1),
             (4.5, 72, 0.5, 74, 1), (5, 69, 3, 72, 1)],
    'chords': [(0, 57, 4, None, 2), (0, 60, 4, None, 2), (0, 64, 4, None, 2), (4, 53, 4, None, 2), (4, 57, 4, None, 2),
               (4, 60, 4, None, 2)],
}


def preview(params, what='bass', bpm=140.0, root=0):
    """A short phrase (or one note) at the song's tempo, so the LFO, chop and glide are heard as they will be."""
    spb = 60.0 / float(bpm or 140.0)
    notes = PHRASES.get(what, PHRASES['bass'])
    end = max(b + d for b, _, d, _, _ in notes) * spb
    n = int((end + 1.5) * SR)
    out = np.zeros((2, n))
    for beat, m, d, g, mod in notes:
        y = render(params, m + root, d * spb, dict(spb=spb), None if g is None else g + root, mod)
        s = int(beat * spb * SR)
        e = min(n, s + y.shape[1])
        out[:, s:e] += y[:, :e - s]
    peak = float(np.max(np.abs(out))) or 1.0
    return out / max(peak, 1.0) * 0.95
