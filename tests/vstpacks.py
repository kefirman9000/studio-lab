"""Offline tests for the VST pack downloader and the genre rigs (no internet, no plugins needed).
   python -m tests.vstpacks"""
import io
import json
import os
import shutil
import sys
import tarfile
import tempfile
import zipfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sgcore import vstpacks, vstrigs, vsthost
from sgcore.compose import Options, compose
from sgcore.styles import STYLES


def rel(tag, names, pre=False):
    return dict(tag_name=tag, prerelease=pre, draft=False,
                assets=[dict(name=n, browser_download_url='https://github.com/x/y/releases/download/' + tag + '/' + n, size=1) for n in names])


def test_pick_asset():
    surge = vstpacks.BY_ID['surge']
    rels = [rel('Nightly', ['surge-xt-win64-NIGHTLY-pluginsonly.zip'], pre=True),
            rel('1.3.4', ['surge-xt-win64-1.3.4-setup.exe', 'surge-xt-win64-1.3.4-pluginsonly.zip', 'surge-xt-macOS-1.3.4.dmg',
                          'surge-xt-linux-x86_64-1.3.4.tar.gz', 'surge-xt-linux-1.3.4-x86_64.deb', 'surge-xt-win64-1.3.4-setup.exe.sha256'])]
    assert vstpacks.pick_asset(surge, rels, 'windows')['name'] == 'surge-xt-win64-1.3.4-pluginsonly.zip'   # stable beats nightly
    assert vstpacks.pick_asset(surge, rels, 'mac')['name'].endswith('.dmg')
    assert vstpacks.pick_asset(surge, rels, 'linux')['name'].endswith('.tar.gz')
    dg = [dict(tag_name='v1', prerelease=False, draft=False, assets=[
        dict(name='jc303-win64-plugins.zip', browser_download_url='https://github.com/a', size=1, digest='sha256:' + 'ab' * 32),
        dict(name='jc303-win64-plugins.zip.sha256', browser_download_url='https://github.com/b', size=1)])]
    pa = vstpacks.pick_asset(vstpacks.BY_ID['jc303'], dg, 'windows')
    assert pa['sha256'] == 'ab' * 32 and pa['sha256_url'] == 'https://github.com/b'
    only_exe = [rel('1.3.4', ['surge-xt-win64-1.3.4-setup.exe'])]
    assert vstpacks.pick_asset(surge, only_exe, 'windows') is None              # installers are never picked
    jc = [rel('v0.12.3', ['jc303-win64-plugins.zip', 'jc303-macos-universal-plugins.zip', 'jc303-linux64-plugins.zip'])]
    for osn, want in (('windows', 'win64'), ('mac', 'macos'), ('linux', 'linux64')):
        assert want in vstpacks.pick_asset(vstpacks.BY_ID['jc303'], jc, osn)['name']
    assert 'dpf' not in vstpacks.BY_ID                                          # retired after an antivirus alert
    nightly_only = [rel('Nightly', ['dexed-1.0.1-win.zip'], pre=True)]
    assert vstpacks.pick_asset(vstpacks.BY_ID['dexed'], nightly_only, 'windows')          # falls back to pre-release
    assert vstpacks.pick_asset(vstpacks.BY_ID['jc303'], [rel('v1', ['source.tar.gz'])], 'windows') is None
    print('ok  asset picking')


def test_safe_unpack(tmp):
    z = os.path.join(tmp, 'a.zip')
    with zipfile.ZipFile(z, 'w') as f:
        f.writestr('JC303/JC303.vst3/Contents/x86_64-win/JC303.vst3', b'MZ')
        f.writestr('JC303/readme.txt', b'hi')
        f.writestr('../evil.txt', b'no')
        f.writestr('/abs.txt', b'no')
    out = os.path.join(tmp, 'zx')
    vstpacks.unpack(z, out)
    assert not os.path.exists(os.path.join(tmp, 'evil.txt')) and not os.path.exists('/abs.txt')
    b = vstpacks.find_bundles(out)
    assert len(b) == 1 and b[0].endswith('JC303/JC303.vst3'), b                      # nested inner .vst3 not double-counted
    t = os.path.join(tmp, 'a.tar.gz')
    with tarfile.open(t, 'w:gz') as f:
        for name, data in (('pk/Surge XT.vst3/Contents/x', b'1'), ('pk/Surge XT Effects.vst3/Contents/x', b'1')):
            ti = tarfile.TarInfo(name)
            ti.size = len(data)
            f.addfile(ti, io.BytesIO(data))
        ti = tarfile.TarInfo('pk/link')
        ti.type, ti.linkname = tarfile.SYMTYPE, '/etc/passwd'
        f.addfile(ti)
    out = os.path.join(tmp, 'tx')
    vstpacks.unpack(t, out)
    assert not os.path.lexists(os.path.join(out, 'pk', 'link'))
    picked = [x for x in vstpacks.find_bundles(out) if vstpacks.wanted(vstpacks.BY_ID['surge'], x)]
    assert [os.path.basename(x) for x in picked] == ['Surge XT.vst3'], picked
    # .deb = ar archive with data.tar.gz
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode='w:gz') as f:
        ti = tarfile.TarInfo('./usr/lib/vst3/Dexed.vst3/Contents/x')
        ti.size = 1
        f.addfile(ti, io.BytesIO(b'1'))
    payload = data.getvalue()
    deb = os.path.join(tmp, 'd.deb')
    with open(deb, 'wb') as f:
        f.write(b'!<arch>\n')
        for nm, blob in (('debian-binary', b'2.0\n'), ('data.tar.gz', payload)):
            f.write(f'{nm + "/":<16}{0:<12}{0:<6}{0:<6}{100644:<8}{len(blob):<10}`\n'.encode())
            f.write(blob + (b'\n' if len(blob) % 2 else b''))
    out = os.path.join(tmp, 'dx')
    vstpacks.unpack(deb, out)
    assert [os.path.basename(x) for x in vstpacks.find_bundles(out)] == ['Dexed.vst3']
    # only the pack's own plugins are written to disk - other plugins in the same download never touch the disk
    z2 = os.path.join(tmp, 'bundle.zip')
    with zipfile.ZipFile(z2, 'w') as f:
        f.writestr('Pk/JC303.vst3/Contents/x86_64-win/JC303.vst3', b'MZ' + bytes(20000))
        f.writestr('Pk/SoulForce.vst3/Contents/x86_64-win/SoulForce.vst3', b'MZ' + bytes(20000))
        f.writestr('Pk/readme.txt', b'x')
    out = os.path.join(tmp, 'kx')
    vstpacks.unpack(z2, out, keep=vstpacks.keeper(vstpacks.BY_ID['jc303']))
    written = [os.path.relpath(os.path.join(r, n), out) for r, d, fs in os.walk(out) for n in fs]
    assert written == [os.path.join('Pk', 'JC303.vst3', 'Contents', 'x86_64-win', 'JC303.vst3')], written
    assert vstpacks.complete(os.path.join(out, 'Pk', 'JC303.vst3'))
    os.makedirs(os.path.join(tmp, 'Hollow.vst3', 'Contents', 'x86_64-win'))
    assert not vstpacks.complete(os.path.join(tmp, 'Hollow.vst3'))             # binary removed by antivirus
    print('ok  safe unpacking (zip / tar / deb, traversal + symlinks blocked)')


def test_install_flow(tmp):
    """Full install with the network replaced by a local file."""
    src = os.path.join(tmp, 'jc303-win64-plugins.zip')
    with zipfile.ZipFile(src, 'w') as f:
        f.writestr('jc303/JC303.vst3', b'MZ' + bytes(20000))
        f.writestr('jc303/JC303.clap', b'x')
    plug = os.path.join(tmp, 'plugins')
    old = (vstpacks.PLUGIN_DIR, vstpacks.RECORD, vstpacks.resolve, vstpacks.download)
    try:
        vstpacks.PLUGIN_DIR, vstpacks.RECORD = plug, os.path.join(plug, '.packs.json')
        good = vstpacks.sha256_of(src)
        vstpacks.download = lambda url, dst, progress=None, expected=0: shutil.copy(src, dst)
        vstpacks.resolve = lambda pid, osname=None: dict(url='https://github.com/x', name='jc303-win64-plugins.zip', size=1, version='v9',
                                                         sha256='0' * 64)
        try:
            vstpacks.install('jc303', log=lambda *a: None)
            raise AssertionError('a file with the wrong checksum was installed')
        except RuntimeError as e:
            assert 'checksum' in str(e)
        assert not os.path.exists(os.path.join(plug, 'JC303.vst3'))
        vstpacks.resolve = lambda pid, osname=None: dict(url='https://github.com/x', name='jc303-win64-plugins.zip', size=1, version='v9',
                                                         sha256=good)
        r = vstpacks.install('jc303', log=lambda *a: None)
        assert not os.path.exists(os.path.join(plug, 'JC303.clap'))
        assert r['ok'] and os.path.isfile(os.path.join(plug, 'JC303.vst3')), r
        assert json.load(open(vstpacks.RECORD))['jc303']['version'] == 'v9'
        vstpacks.remove('jc303')
        assert not os.path.exists(os.path.join(plug, 'JC303.vst3'))
    finally:
        vstpacks.PLUGIN_DIR, vstpacks.RECORD, vstpacks.resolve, vstpacks.download = old
    assert not vstpacks._host_ok('http://github.com/a') and not vstpacks._host_ok('https://evil.example/a.zip')
    print('ok  install / record / remove')


def test_rigs(tmp):
    for pid, p in vstrigs.PATCHES.items():
        assert p['player'] in vstrigs.PLAYERS, pid
        assert set(p.get('required', [])) <= {k.split('|')[0] for k in p['params']}, pid
    for inst, cands in vstrigs.ROLE_PATCHES.items():
        assert all(c in vstrigs.PATCHES for c in cands), inst
    fake = lambda names: [dict(name=n, path=os.path.join(tmp, n + '.vst3'), format='vst3') for n in names]
    every = fake(['Surge XT', 'Surge XT Effects', 'TAL-NoiseMaker', 'Dexed', 'JC303', 'Nekobi', 'Kars'])
    pick = lambda inst, style: vstrigs.choose(inst, style, STYLES[style]['category'], every, [])
    assert pick('acid', 'acid_house')[1] == 'jc303.acid'
    assert pick('sawbass', 'synthwave')[1] == 'tal.saw_bass'                    # 80s styles -> TAL
    assert pick('supersaw', 'trance')[1] == 'surge.supersaw'                    # trance -> Surge
    assert pick('epiano', 'city_pop')[1] == 'dexed.epiano'                      # FM keys work in Classic styles
    assert pick('piano', 'jazz') is None and pick('strings', 'orchestral') is None
    only_303 = fake(['Nekobi'])
    assert vstrigs.choose('sawbass', 'synthwave', 'Electronic', only_303, []) is None   # no 303 bass in synthwave
    assert vstrigs.choose('sawbass', 'techno', 'Electronic', only_303, [])[1] == 'nekobi.bass'
    mine = [dict(id='u1', name='Serum supersaw', path=os.path.join(tmp, 'Serum.vst3'), ok=True),
            dict(id='u2', name='Vital lead', path=os.path.join(tmp, 'Vital.vst3'), ok=True),
            dict(id='a1', name='Surge XT · Supersaw', path='x', ok=True, auto=True)]
    assert vstrigs.choose('supersaw', 'trance', 'Electronic', every, mine)[1] == 'u1'   # your named sound beats the rig
    assert vstrigs.choose('leadsaw', 'synthwave', 'Electronic', every, mine)[1] == 'u2'
    assert vstrigs.choose('sawbass', 'synthwave', 'Electronic', every, mine)[1] == 'tal.saw_bass'
    assert vstrigs.choose('epiano', 'lofi', 'Electronic', every, [dict(id='x', name='Keyscape Rhodes', path='k', ok=True)])[1] == 'x'
    bbc = [dict(id='bbc1', name='BBC strings legato', path=os.path.join(tmp, 'BBC_Symphony_Orchestra__64_Bit_.vst3'), ok=True)]
    assert vstrigs.choose('strings', 'orchestral', 'Orchestral', every, bbc)[1] == 'bbc1'
    assert vstrigs.choose('horn', 'orchestral', 'Orchestral', every, bbc) is None
    old_broken = vsthost.broken
    vsthost.broken = lambda: {os.path.join(tmp, 'JC303.vst3'): 'Unable to scan plugin'}
    assert pick('acid', 'acid_house')[1] == 'nekobi.acid'                       # a plugin that won't load is skipped
    vsthost.broken = old_broken
    assert vstrigs.recipe_for('tal.saw_bass', -0.12)['params']['Filter Cutoff'] < vstrigs.PATCHES['tal.saw_bass']['params']['Filter Cutoff']
    # end to end through compose (plugin files are fakes: nothing is rendered here)
    old = (vsthost.SOUNDS, vsthost.available, vstrigs.plugins_on_disk)
    try:
        vsthost.SOUNDS = os.path.join(tmp, 'sounds')
        vsthost.available = lambda: True
        vstrigs.plugins_on_disk = lambda refresh=False: every
        song = compose(Options(style='acid_house', seed=3, vst_rig=True, variety=0))
        bass = next(t for t in song['st']['tracks'] if t['layer'] == 'bass')
        assert bass['inst'] == 'vst:auto_jc303_acid' and bass['fallback'] == 'acid', bass
        song = compose(Options(style='acid_house', seed=3, vst_rig=True, variety=0, instruments={'bass': 'reese'}))
        assert next(t for t in song['st']['tracks'] if t['layer'] == 'bass')['inst'] == 'reese'   # your pick wins
        plain = compose(Options(style='acid_house', seed=3, variety=0))
        assert not any(t['inst'].startswith('vst:') for t in plain['st']['tracks'])
        for s in STYLES:                                                      # every style composes with the rig on
            compose(Options(style=s, seed=5, vst_rig=True))
    finally:
        vsthost.SOUNDS, vsthost.available, vstrigs.plugins_on_disk = old
    print('ok  genre rigs')


def test_safety(tmp):
    from sgcore import safety
    assert safety.verdict({'malicious': 0, 'suspicious': 0, 'undetected': 68, 'harmless': 0})['clean']
    assert not safety.verdict({'malicious': 1, 'suspicious': 0, 'undetected': 67})['clean']      # one engine is enough to refuse
    assert not safety.verdict({'malicious': 0, 'suspicious': 1, 'undetected': 67})['clean']
    assert not safety.verdict({})['clean']                                                       # no result is not "clean"
    if not sys.platform.startswith('win'):
        assert safety.defender_scan(tmp)['ran'] is False
    src = os.path.join(tmp, 'six-sines-1.2.0-windows-x64.zip')
    with zipfile.ZipFile(src, 'w') as f:
        f.writestr('Six Sines.vst3/Contents/x86_64-win/Six Sines.vst3', b'MZ' + bytes(20000))
    plug = os.path.join(tmp, 'plugins_s')
    calls = []
    def fake_vt(method, url, key, data=None, headers=None, timeout=60):
        calls.append(url)
        stats = {'malicious': flagged[0], 'suspicious': 0, 'undetected': 70 - flagged[0]}
        res = {'E1': {'engine_name': 'SomeAV', 'category': 'malicious'}} if flagged[0] else {}
        return 200, {'data': {'attributes': {'last_analysis_stats': stats, 'last_analysis_results': res}}}
    vstpacks.BY_ID.update({p_['id']: p_ for p_ in vstpacks._UNUSED_PACKS})   # a test pack with a known bundle name
    old = (vstpacks.PLUGIN_DIR, vstpacks.RECORD, vstpacks.resolve, vstpacks.download, safety._vt)
    try:
        vstpacks.PLUGIN_DIR, vstpacks.RECORD = plug, os.path.join(plug, '.packs.json')
        vstpacks.resolve = lambda pid, osname=None: dict(url='https://github.com/x', name=os.path.basename(src), size=1,
                                                         version='v1.2.0', sha256=vstpacks.sha256_of(src))
        vstpacks.download = lambda url, dst, progress=None, expected=0: shutil.copy(src, dst)
        safety._vt = fake_vt
        flagged = [2]
        try:
            vstpacks.install('sixsines', log=lambda *a: None, vt_key='k' * 64)
            raise AssertionError('installed although VirusTotal engines flagged it')
        except RuntimeError as e:
            assert '2 of 70' in str(e) and 'SomeAV' in str(e)
        assert not os.path.exists(os.path.join(plug, 'Six Sines.vst3'))
        try:
            vstpacks.install('sixsines', log=lambda *a: None, vt_key=None, require_vt=True)
            raise AssertionError('installed without the VirusTotal result that was required')
        except RuntimeError as e:
            assert 'VirusTotal' in str(e)
        flagged = [0]
        r = vstpacks.install('sixsines', log=lambda *a: None, vt_key='k' * 64)
        assert r['ok'] and os.path.isdir(os.path.join(plug, 'Six Sines.vst3'))
        chk = json.load(open(vstpacks.RECORD))['sixsines']['checks']
        assert 'matches' in chk['checksum'] and '0/70' in chk['virustotal'], chk
    finally:
        vstpacks.PLUGIN_DIR, vstpacks.RECORD, vstpacks.resolve, vstpacks.download, safety._vt = old
    rels = [rel('v1.0.3', ['ob-xf-Windows-v1.0.3.exe', 'ob-xf-Windows-arm64-v1.0.3.zip', 'ob-xf-Windows-v1.0.3.zip',
                           'ob-xf-macOS-v1.0.3.dmg', 'ob-xf-Linux-v1.0.3.zip', 'ob-xf-assets.zip'])]
    assert vstpacks.pick_asset(vstpacks.BY_ID['obxf'], rels, 'windows')['name'] == 'ob-xf-Windows-v1.0.3.zip'   # no installer, no ARM
    assert vstpacks.pick_asset(vstpacks.BY_ID['obxf'], [rel('v1', ['ob-xf-Windows-v1.exe'])], 'windows') is None
    aw = [rel('DAWPlugin', ['AirwindowsConsolidated-x-Windows-arm64ec.zip', 'AirwindowsConsolidated-x-Windows-Setup.exe',
                            'AirwindowsConsolidated-x-Windows-x64.zip'])]
    assert vstpacks.pick_asset(vstpacks.BY_ID['airwindows'], aw, 'windows')['name'].endswith('Windows-x64.zip')   # never ARM
    v = safety.defender_verdict(-2147467259, 'CmdTool: Failed with hr = 0x80004005. Check MpCmdRun.log for more information')
    assert v['ran'] is False and v['clean'] is None                     # a scan that couldn't run is not a threat
    assert safety.defender_verdict(2, 'found 1 threats')['clean'] is False and safety.defender_verdict(0, '')['clean'] is True
    nightly = [rel('Nightly', ['ob-xf-Windows-2026-11-17-e03452f.zip'])] + rels
    assert vstpacks.pick_asset(vstpacks.BY_ID['obxf'], nightly, 'windows')['version'] == 'v1.0.3'   # numbered release, not the nightly
    assert vstpacks.pick_asset(vstpacks.BY_ID['obxf'], rels, 'linux')['name'] == 'ob-xf-Linux-v1.0.3.zip'
    assert 'obxf' in [p_['id'] for p_ in vstpacks.PACKS]
    for gone in ('sixsines', 'monique', 'odin2'):
        assert gone not in [p_['id'] for p_ in vstpacks.PACKS]
    print('ok  safety: checksum, Defender (a failed scan is not a threat), VirusTotal 0-detection rule, packs')


def test_chords_poly():
    """A synth left in mono / legato with glide (many presets, some plugins' first program) turned a chord into
    one late, sliding note. Parts with chords switch the plugin to polyphonic, no glide."""
    from sgcore import vst_worker as w

    class P:
        def __init__(self, name, raw=0.5, vals=None):
            self.name, self.raw_value, self.valid_values = name, raw, vals

    class Plug:
        def __init__(self):
            self.parameters = {'voices': P('Voices', 0.0, ['1', '2', '4', '6']), 'portamento_mode': P('Portamento Mode', 0, ['Off', 'Auto', 'On']),
                               'portamento_amount': P('Portamento Amount', 0.6), 'a_play_mode': P('A Play Mode', 0, ['Poly', 'Mono', 'Mono (ST)']),
                               'osc_1_unison_voices': P('A Osc 1 Unison Voices', 0.4), 'filter_cutoff': P('Filter Cutoff', 0.3)}
            self.voices, self.portamento_mode, self.a_play_mode = '1', 'Auto', 'Mono'
    pl = Plug()
    assert w.has_chords([(0.0, 1.0, 62, 90), (0.0, 1.0, 66, 90), (0.0, 1.0, 69, 90)])
    assert not w.has_chords([(0.0, 0.5, 62, 90), (0.5, 0.5, 66, 90), (1.0, 0.4, 69, 90)])
    w.make_poly(pl)
    assert pl.voices == '6' and pl.portamento_mode == 'Off' and pl.a_play_mode == 'Poly'
    assert pl.parameters['portamento_amount'].raw_value == 0.0
    assert pl.parameters['osc_1_unison_voices'].raw_value == 0.4 and pl.parameters['filter_cutoff'].raw_value == 0.3
    print('ok  chords through a plugin play as chords (poly, no glide)')


def test_import(tmp):
    """(2.32) drop in your own plugin: a bundle folder, a zip, a single .vst3 file; VST2 refused; remove."""
    plug = os.path.join(tmp, 'plug_imp')
    old = (vstpacks.PLUGIN_DIR, vstpacks.RECORD, vstpacks.IMPORT_DIR)
    try:
        vstpacks.PLUGIN_DIR, vstpacks.RECORD, vstpacks.IMPORT_DIR = plug, os.path.join(plug, '.packs.json'), os.path.join(tmp, 'imp')
        b = os.path.join(tmp, 'src', 'AGML4.vst3', 'Contents', 'x86_64-win')
        os.makedirs(b)
        open(os.path.join(b, 'AGML4.vst3'), 'wb').write(b'MZ' + bytes(20000))
        r = vstpacks.import_plugin(os.path.join(tmp, 'src', 'AGML4.vst3'), log=lambda *a: None)
        assert r['added'] == ['AGML4'] and os.path.isdir(os.path.join(plug, 'AGML4.vst3')), r
        z = os.path.join(tmp, 'ABPL.zip')
        with zipfile.ZipFile(z, 'w') as f:
            f.writestr('ABP Lite II/ABP Lite II.vst3', b'MZ' + bytes(20000))
            f.writestr('ABP Lite II/readme.txt', b'hi')
        assert vstpacks.import_plugin(z, log=lambda *a: None)['added'] == ['ABP Lite II']
        assert not os.path.exists(os.path.join(plug, 'readme.txt'))
        dll = os.path.join(tmp, 'Old.dll')
        open(dll, 'wb').write(b'MZ' + bytes(20000))
        try:
            vstpacks.import_plugin(dll, log=lambda *a: None)
            raise AssertionError('a VST2 dll was accepted')
        except RuntimeError as e:
            assert 'VST2' in str(e)
        empty = os.path.join(tmp, 'empty.vst3')
        os.makedirs(empty)
        try:
            vstpacks.import_plugin(empty, log=lambda *a: None)
            raise AssertionError('an empty bundle was accepted')
        except RuntimeError as e:
            assert 'incomplete' in str(e)
        dst = vstpacks.staged_path('abc123def', 'Kars.vst3/Contents/x/Kars.so')     # a dropped folder, file by file
        os.makedirs(os.path.dirname(dst))
        open(dst, 'wb').write(bytes(20000))
        assert vstpacks.import_batch('abc123def', log=lambda *a: None)['added'] == ['Kars']
        assert not os.path.exists(vstpacks.import_staging('abc123def'))
        for bad in ('../x', 'a/../../x', ''):
            try:
                vstpacks.staged_path('abc123def', bad)
                raise AssertionError('escaped the upload folder: ' + bad)
            except ValueError:
                pass
        vstpacks.remove_plugin(os.path.join(plug, 'AGML4.vst3'))
        assert not os.path.exists(os.path.join(plug, 'AGML4.vst3')) and 'user:AGML4' not in vstpacks._record()
        try:
            vstpacks.remove_plugin(os.path.join(tmp, 'src', 'AGML4.vst3'))
            raise AssertionError('removed a plugin outside the plugins folder')
        except RuntimeError:
            pass
    finally:
        vstpacks.PLUGIN_DIR, vstpacks.RECORD, vstpacks.IMPORT_DIR = old
    print('ok  import / remove your own plugins')


def test_guitars(tmp):
    """(2.32) Ample guitars / basses: the right parts, never distorted ones; named sounds; notes folded into range."""
    fake = lambda names: [dict(name=n, path=os.path.join(tmp, n + '.vst3'), format='vst3') for n in names]
    ample = fake(['AGML4', 'ABPL4'])
    ch = lambda inst, style, dist=False, plugs=ample, mine=(): vstrigs.choose(inst, style, STYLES[style]['category'], plugs, list(mine),
                                                                           dist=dist)
    assert ch('acguitar', 'bossa_nova')[1] == 'ample_ac.guitar'
    assert ch('ebass', 'funk')[1] == 'ample_bass.bass'
    assert ch('ebass', 'metal') is None and ch('ebass', 'rock')[1] == 'ample_bass.bass'   # metal keeps its gritty bass
    assert vstrigs.choose('acguitar', 'samba', 'Classic', ample, [], layer='bass') is None    # the 7-string's bass line stays
    allsyn = fake(['TAL-NoiseMaker', 'Surge XT', 'JC303'])
    assert vstrigs.choose('brass', 'electro_swing', 'Electronic', allsyn, []) is None       # real horns, not a synth stab
    assert vstrigs.choose('strings', 'uk_drill', 'Electronic', allsyn, []) is None          # orchestral drill strings
    assert vstrigs.choose('sawbass', 'psytrance', 'Electronic', allsyn, [])[1] != 'jc303.bass'
    assert ch('upright', 'jazz') is None and ch('slapbass', 'smooth_funk') is None
    assert ch('guitar', 'pop') is None                                          # only an electric Ample plays electric parts
    el = fake(['Ample Guitar T'])
    assert ch('cleanguitar', 'neo_soul', plugs=el)[1] == 'ample_el.guitar'
    assert ch('guitar', 'rock', plugs=el) is None and ch('guitar', 'blues', dist=True, plugs=el) is None
    mine = [dict(id='m1', name='Shreddage acoustic guitar', path='p', ok=True), dict(id='m2', name='MODO electric bass', path='p', ok=True),
            dict(id='m3', name='Serum sub bass', path='p', ok=True)]
    assert ch('acguitar', 'folk', mine=mine)[1] == 'm1' and ch('cleanguitar', 'rnb', mine=mine) is None
    assert ch('ebass', 'disco', mine=mine)[1] == 'm2'
    assert vsthost.fold_notes([(0, 1, 30, 90), (0, 1, 95, 90), (0, 1, 50, 90)], 40, 84) == [(0, 1, 42, 90), (0, 1, 83, 90), (0, 1, 50, 90)]
    assert vsthost.known_range(dict(path='/p/Ample Bass P Lite II.vst3')) == (28, 65)
    assert vsthost.known_range(dict(path='/p/Surge XT.vst3')) is None
    old = vsthost.find_plugins
    try:
        vsthost.find_plugins = lambda max_age=20: fake(['Vital', 'AGML4'])
        s_ = vstpacks.status()
        k = {x['id']: x['installed'] for x in s_['known']}
        assert k['vital'] and k['ample_ac'] and not k['ample_bass'], k
    finally:
        vsthost.find_plugins = old
    print('ok  guitars and basses')


def test_links():
    """(2.32.1) direct download links: GitHub file for this OS, maker's fixed links, pages for account-only plugins."""
    old = vstpacks._get_json
    try:
        vstpacks._LINKS.clear()
        vstpacks._get_json = lambda url, timeout=20: [rel('v0.12.3', ['jc303-win64-plugins.zip', 'jc303-macos-universal-plugins.zip'])]
        l = vstpacks.download_link('jc303', 'windows')
        assert l['kind'] == 'file' and l['url'].endswith('/jc303-win64-plugins.zip') and l['page'], l
        def boom(url, timeout=20):
            raise OSError('offline')
        vstpacks._LINKS.clear()
        vstpacks._get_json = boom
        assert vstpacks.download_link('jc303', 'windows')['url'] == 'https://github.com/midilab/jc303/releases/latest'
        assert vstpacks.download_link('tal', 'mac')['kind'] == 'file'
        assert 'amplesound.net' in vstpacks.download_link('ample_bass', 'windows')['url']
        links = vstpacks.all_links('windows')
        assert {x['id'] for x in links} >= {'surge', 'tal', 'vital', 'ample_ac', 'ample_bass'}
        assert all(x['url'].startswith('https://') for x in links), [x for x in links if not x['url'].startswith('https://')]
    finally:
        vstpacks._get_json = old
        vstpacks._LINKS.clear()
    print('ok  download links')


def main():
    test_chords_poly()
    test_links()
    tmp = tempfile.mkdtemp()
    try:
        test_pick_asset()
        test_safe_unpack(tmp)
        test_install_flow(tmp)
        test_rigs(tmp)
        test_import(tmp)
        test_guitars(tmp)
        test_safety(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print('all good')


if __name__ == '__main__':
    main()
