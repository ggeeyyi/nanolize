# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""What a one-model run says when it is launched, and which waivers it is asked for.

1. A one-model run whose config removes the seats of the second panel (`fable`: false) says so before it starts:
   the lines of onemodel.one_panel are printed by the launch and kept in RUN/preflight.json (key `one_panel`).
   With both panels, and in a run of both models, nothing is said and no file is kept for it.
2. A one-model run beside the older key `no_codex` is not asked to waive a check that is on. The close-look veto
   of a revision (`revise_close`: "gate") counts the two panels of the one model as it counts two families, so it
   stays on, and the launch does not list it as off; a waiver that names it is refused. A run of both models
   with `no_codex` says what the reference says: the veto needs two judge families.

pool/profiles.py asks no site: the maker of the run says the mode once, profiles.models(mode), before it calls
profiles.preflight. Where the tree's own pool/mkrun.py says it (a line of another part of this work), both
points are also shown through the tree's own pool/mkrun.py (--no-auth: no login, no session): the printed lines,
the kept file and the stamp of the run. Where it does not, this test says the mode as mkrun.py is to say it and
calls the same two functions in the same order; its last line says which of the two was shown.
3. Through the tree's own pool/mkrun.py, where it says the mode: a config whose key `models` is there and names
   nothing (`"models": null`) is launched as the config without the key: on a site of both tools a run of both
   (no stamp, nothing said, nothing kept), on a made-up site file that has one tool a run of that tool, with the
   same lines of point 1 and the same kept file.

No session, no Blender.   python3 port_pm2_launch.py TREE"""
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'core'))
from fixture import *  # noqa: E402,F401,F403
import c2vtree  # noqa: E402
import onemodel  # noqa: E402
import profiles  # noqa: E402
import siteconf  # noqa: E402

says = 'profiles.models(' in c2vtree.find('mkrun.py', tree).read_text()
gates, refusals = [], []
rev = dict(adopt=str(root), real_check='notes', closure='act', revise_close='gate')
assert profiles.MODELS == [None] and profiles.one_panel(dict(fable=False), 'sched.py') == [] and profiles.preflight(dict(fable=False), 'sched.py', 'base') is None
assert profiles.scene_off(dict(rev, no_codex=True))['revise_close'] == 'the veto needs two judge families'
BASE = profiles.checks_off(dict(rev), 'sched.py')    # what a revision of both models, with both families, is asked to waive: the veto is not among it
assert BASE and 'revise_close' not in BASE and sorted(profiles.checks_off(dict(rev, no_codex=True), 'sched.py')) == sorted(list(BASE) + ['revise_close'])

# ---------------------------------------------------------------- the two functions, the mode said as the maker of a run says it
for m in ('codex', 'claude'):
    profiles.models(m)
    one = profiles.one_panel(dict(fable=False), 'sched.py')
    assert one == onemodel.one_panel(dict(fable=False), m) and len(one) == 6 and '"%s"' % m in one[0] and 'ONE panel' in one[0], one
    assert profiles.preflight(dict(fable=False), 'sched.py', 'base') == dict(profile='base', one_panel=one)
    assert profiles.lines(dict(profile='base', one_panel=one)) == one
    assert profiles.one_panel({}, 'sched.py') == profiles.one_panel(dict(fable=True), 'sched.py') == [] and profiles.preflight({}, 'sched.py', 'base') is None
    film = profiles.one_panel(dict(fable=False, scene_cfg=dict(fable=False)), 'film.py')
    assert film[0].startswith('The run uses one model, "%s"' % m) and 'In the scenes of this film (`scene_cfg`):' in film and film[-6:] == one, film
    # beside `no_codex` the veto of a revision stays on: it is not listed as off, and no waiver is asked for it
    for cfg in (dict(rev), dict(rev, no_codex=True)):
        off = profiles.scene_off(dict(cfg))
        checks = profiles.checks_off(dict(cfg), 'sched.py')
        assert 'revise_close' not in off and checks == BASE, 'mode %s, %s: the launch lists other checks as off than a revision of both families: %s' % (m, cfg, checks)
        record = profiles.preflight(dict(cfg, accept_off=sorted(checks)), 'sched.py', 'base')
        assert record['accept_off'] == sorted(BASE) and 'one_panel' not in record, record
        try:
            profiles.preflight(dict(cfg, accept_off=sorted(checks) + ['revise_close']), 'sched.py', 'base')
        except ValueError as exc:
            assert 'revise_close' not in str(exc).split('To run with exactly these checks off')[1], str(exc)
        else:
            raise AssertionError('a waiver of the veto, which is on, was accepted')
    # without its second panel the veto cannot fire, and the reason speaks of panels
    alone = profiles.scene_off(dict(rev, fable=False))
    assert alone['revise_close'] == 'the veto needs two panels of judges', alone
    record = profiles.preflight(dict(rev, fable=False, accept_off=sorted(profiles.checks_off(dict(rev, fable=False), 'sched.py'))), 'sched.py', 'base')
    assert 'revise_close' in record['accept_off'] and record['one_panel'] == one and profiles.lines(record)[-6:] == one, record
    assert record['off']['revise_close'] == 'the veto needs two panels of judges'
for said in (None, 'both'):
    profiles.models(said)
    assert profiles.MODELS == [None] and profiles.one_panel(dict(fable=False), 'sched.py') == []
    assert profiles.scene_off(dict(rev, no_codex=True))['revise_close'] == profiles.scene_off(dict(rev, fable=False))['revise_close'] == 'the veto needs two judge families'
print('the two functions: the lines of a run without its second panel, and no waiver of the veto beside `no_codex`, in the modes codex and claude', flush=True)

# ---------------------------------------------------------------- through the tree's own pool/mkrun.py
shown = 'this tree\'s pool/mkrun.py does not say the mode to profiles (the line is another part\'s): shown with the mode said by this test, in the order mkrun.py is to say it'
if says:
    pool = root / 'pool'
    pool.mkdir()
    env = {k: v for k, v in os.environ.items() if not k.startswith('PILOT_')}
    env['PYTHONDONTWRITEBYTECODE'] = '1'

    def launch(name, cfg, ok=True, env=env):
        p = subprocess.run([sys.executable, str(c2vtree.find('mkrun.py', tree)), str(pool), name, '--no-auth', '--hi', '1', '--med', '1', '--config', json.dumps(cfg)],
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env, timeout=300)
        assert ok is None or (p.returncode == 0) == ok, '%s: rc %s\n%s' % (name, p.returncode, p.stdout[-3000:])
        return p.stdout

    plain = dict(dp=2)
    for m in ('codex', 'claude'):
        one = onemodel.one_panel(dict(fable=False), m)
        said = launch('alone_' + m, dict(plain, models=m, fable=False))
        r = pool / ('alone_' + m)
        assert all(x in said.split('\n') for x in one), 'mkrun.py did not print the lines of a run without its second panel:\n%s' % said
        assert json.loads((r / 'preflight.json').read_text())['one_panel'] == one
        assert siteconf.made(r).get('models') == m and json.loads((r / 'config.json').read_text()).get('fable') is False
        said = launch('two_' + m, dict(plain, models=m))
        r = pool / ('two_' + m)
        assert 'ONE panel' not in said and not (r / 'preflight.json').exists() and siteconf.made(r).get('models') == m, said
        # a revision with the gate beside `no_codex`: where the launch takes that config in this mode, it asks for the waivers of a
        # revision of both families and not for one of the veto, and a waiver that names the veto is refused
        gate = dict(plain, models=m, no_codex=True, adopt=str(root), real_check='notes', closure='act', revise_close='gate')
        said = launch('gate_' + m, gate, ok=None)
        if 'To run with exactly these checks off' in said:
            assert 'revise_close' not in said and 'two judge families' not in said, said
            waiver = sorted(profiles.checks_off(dict(rev), 'sched.py'))
            said = launch('gate_no_' + m, dict(gate, accept_off=waiver + ['revise_close']), ok=False)
            assert 'revise_close' in said and not (pool / ('gate_no_' + m)).exists(), said
            gates.append(m)
        else:
            refusals.append('%s: %s' % (m, said.strip().split('\n')[-1][:160]))
    said = launch('both_alone', dict(plain, fable=False))
    assert 'ONE panel' not in said and 'one model' not in said and not (pool / 'both_alone' / 'preflight.json').exists() and not (pool / 'both_alone' / siteconf.MADE).exists(), said
    # a config whose key `models` is there and names nothing (`"models": null`) is launched as the config without the key. On this site
    # (both tools): a run of both, with no stamp, nothing said and nothing kept. On a made-up site that has one tool: a run of that
    # tool, whose launch says the lines of a run without its second panel and keeps them, exactly as with the key absent. (Whether
    # config.json of such a run then names the mode is another part's line: said in the last line, not held here.)
    null = launch('both_null', dict(plain, fable=False, models=None))
    assert 'ONE panel' not in null and 'one model' not in null and not (pool / 'both_null' / 'preflight.json').exists() and not (pool / 'both_null' / siteconf.MADE).exists(), null
    assert siteconf.made(pool / 'both_null') == {} and onemodel.mode(pool / 'both_null') is None
    import _site_made  # noqa: E402
    names = []
    for m in ('codex', 'claude'):
        path, site = _site_made.write(root / ('site_' + m), siteconf.KINDS)
        path.write_text(json.dumps(dict(site, models=dict(site['models'], mode=m)), indent=1))
        there = dict(env, **{siteconf.ENV: str(path)})
        one, got = onemodel.one_panel(dict(fable=False), m), {}
        for key, cfg in (('absent', dict(plain, fable=False)), ('null', dict(plain, fable=False, models=None))):
            name = 'site_%s_%s' % (key, m)
            said = launch(name, cfg, env=there)
            r = pool / name
            assert all(x in said.split('\n') for x in one), 'mkrun.py on a site of one tool (%s), `models` %s: the lines of a run without its second panel are not printed:\n%s' % (m, key, said)
            assert json.loads((r / 'preflight.json').read_text())['one_panel'] == one and json.loads((r / siteconf.MADE).read_text())['models'] == m, (m, key)
            got[key] = (json.loads((r / 'preflight.json').read_text()), [x for x in said.replace(name, 'NAME').split('\n') if x in one or 'ONE panel' in x or 'one model' in x])
            names.append('%s %s: %s' % (m, key, json.loads((r / 'config.json').read_text()).get('models')))
        assert got['null'] == got['absent'], 'on a site of one tool (%s) a config with `"models": null` is not launched as the config without the key: %s' % (m, got)
    shown = ('through the tree\'s own pool/mkrun.py (--no-auth): the printed lines, RUN/preflight.json and the stamp of 4 one-model runs and 1 run of both; '
             'a revision with the gate beside `no_codex`: %s%s; a config with `"models": null` is launched as the config without the key: on this site a run '
             'of both (no stamp, nothing said), on a made-up site of one tool a run of that tool with the same lines and the same kept file (what config.json '
             'of those runs then says for `models`, another part\'s line: %s)'
             % ('asked for no waiver of the veto in the mode(s) %s' % ', '.join(gates) if gates else 'not launched',
                '; refused by the launch before the preflight: %s' % ' | '.join(refusals) if refusals else '', '; '.join(names)))
print('port_pm2_launch ok: a one-model run without its second panel says so at its launch (6 lines, kept as `one_panel`); beside `no_codex` it is '
      'not asked to waive the veto of a revision, which stays on; a run of both models says what the reference says. ' + shown)
