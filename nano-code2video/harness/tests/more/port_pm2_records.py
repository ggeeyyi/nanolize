# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""A run judged by one model says so in every record that holds its votes, and in its last lines.

The modes `codex` and `claude` of a run (its stamp, RUN/stamp.json): each record below carries `judged_by`, which
names the one model, the effort its review seats were started with and where that came from, the panels the run
has, and the limit in words: equal seats and thresholds are not an equal jury, with the measured numbers, and no
count of the run is agreement between models (common/onemodel.py, docs/ONEMODEL.md).

1. `judged_by` itself: its keys; the effort is what lib.review_effort says, the one function the review seats are
   started by (codex: `review_effort` of the config, else high from "models: codex"; claude: `review_effort`, else no
   effort and "cli default"); the model (Codex: the model line of the settings the run's review homes are made of);
   the note.
2. The records: a stage record (lib.stage), the pilots' record, the ledger with the stamp of the run, the summary
   the ledger keeps when the scene ends, RUN/revise.json, the delivery record and the last line of the run.
3. report.py, a process that starts no session and reads no site file: it repeats the `judged_by` the run's records
   hold, in report.json and before its numbers. With no record yet it says "not recorded" and decides nothing.
4. The note that points an author to a kit whose text speaks of both model families says what that means here, and
   names the one model.
5. A control twin of a judge seat that was not asked (no prepared home was left for it, or its session could not be
   made) is never silent in such a run: RUN/controls_dropped.json names the seat, and the stage record of that
   stage, the delivery record, report.json and the last lines say `controls_dropped` {n, why}. Where the tree's
   lib._control reports it itself, the twin is dropped through lib._control; else the test reports it as that
   function is to, and says so.

Each mode is a process of its own. No session, no Blender.   python3 port_pm2_records.py TREE"""
import json
import os
import inspect
import subprocess
import sys
import time
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'core'))
import _port_pm2 as P  # noqa: E402

if len(sys.argv) < 3:
    got = P.each(__file__, Path(sys.argv[1]).resolve(), P.MODES[1:])
    assert got['codex']['effort'] == [['high', 'models: codex'], ['xhigh', 'review_effort']], got['codex']['effort']
    assert got['claude']['effort'] == [[None, 'cli default'], ['xhigh', 'review_effort']], got['claude']['effort']
    assert got['codex']['records'] == got['claude']['records'] and len(got['codex']['records']) >= 8, got
    assert got['codex']['twins'] == got['claude']['twins'], got
    print('port_pm2_records ok: %d records and 3 printed lines of a run judged by one model say which model, at which effort and with '
          'which limit, in the modes codex and claude; a control twin that was not asked is in 4 records and 2 printed lines (%s); '
          'the seat seam was %s; %s'
          % (len(got['codex']['records']), got['codex']['twins'], 'a stand-in of this test' if got['codex']['stood'] else "the tree's own", P.bound_all(got)))
    sys.exit(0)

MODE = sys.argv[2]
from fixture import *  # noqa: E402,F401,F403
import closure  # noqa: E402
import deliver  # noqa: E402
import kits  # noqa: E402
import onemodel  # noqa: E402
import pilots  # noqa: E402
import revise  # noqa: E402

CFG = dict(res=[256, 144], frames=9, fable=True, view_s=1)
write(run / 'config.json', CFG)
lib.C.CFG = None
BOUND = P.bound(tree, root, run, MODE)                # (one tool: config and stamp of a run pool/mkrun.py makes on a site of that tool, P.site_fixture; both: no stamp)
KEPT = (run / 'config.json').read_bytes()             # the config this run has now: CFG as the command left it (beside CFG whatever the tree's mkrun.py writes for such a run)
HELD = json.loads(KEPT)
assert all(HELD[k] == v for k, v in CFG.items())
out = dict(stood=P.seam(lib), records=[])
s = module()                                          # the scheduler of this run: it owns the run, as lib.stage asks
NAME = dict(codex='Codex', claude='Claude')[MODE]

# ---------------------------------------------------------------- 1. judged_by
by = P.marked(onemodel.mark()['judged_by'], MODE)
want = ('high', 'models: codex') if MODE == 'codex' else (None, 'cli default')
assert (by['effort'], by['effort_from']) == want == tuple(lib.review_effort(None, run)), (by['effort'], by['effort_from'])
assert by['model'] == getattr(lib.SITE, MODE + '_model'), by['model']
write(run / 'config.json', dict(HELD, review_effort='xhigh'))
lib.C.CFG = None
named = onemodel.mark()['judged_by']
assert (named['effort'], named['effort_from']) == ('xhigh', 'review_effort') == tuple(lib.review_effort(None, run))
out['effort'] = [list(want), [named['effort'], named['effort_from']]]
(run / 'config.json').write_bytes(KEPT)
lib.C.CFG = None
# the model of a Codex run is the one its review homes are made with; the effort written there is not read: the
# seats are started by lib.review_effort, and the record says what that says
(run / 'homes' / '.seed').mkdir(parents=True)
(run / 'homes' / '.seed' / 'med.toml').write_text('model = "made-up-model"\nmodel_reasoning_effort = "medium"\n')
by = P.marked(onemodel.mark()['judged_by'], MODE)
assert by['model'] == ('made-up-model' if MODE == 'codex' else lib.SITE.claude_model) and (by['effort'], by['effort_from']) == want, by
one_panel = P.marked(onemodel.mark(dict(CFG, fable=False))['judged_by'], MODE, 1)
assert 'one panel judged' in one_panel['note'] and 'could not be reached' in one_panel['note']
assert onemodel.tool('codex') == onemodel.tool('claude') == dict(tool=MODE) and onemodel.tool('strip') == {} and onemodel.tool(None) == {}
# a config whose key `models` is there and names no mode (`"models": null`; written by hand, {} and {"mode": null}) says who judged
# as the config without the key does: the mode of a run is its stamp, and nothing of this part reads `models` of a config
for base in (CFG, dict(CFG, fable=False)):
    for value in (None, {}, dict(mode=None)):
        cfg = dict(base, models=value)
        assert onemodel.mark(cfg) == onemodel.mark(base) and onemodel.line(cfg) == onemodel.line(base) and onemodel.panels(cfg) == onemodel.panels(base), (
            'a config with `models`: %r does not say who judged as the config without the key does' % (value,))
        assert onemodel.one_panel(cfg, MODE) == onemodel.one_panel(base, MODE) and onemodel.one_panel(cfg, MODE, film=True) == onemodel.one_panel(base, MODE, film=True)
write(run / 'config.json', dict(HELD, models=None))        # (the config the run has, and the key)
lib.C.CFG = None
assert onemodel.mode() == MODE and onemodel.mark() == dict(judged_by=by) and onemodel.line() == onemodel.line(CFG), 'with `"models": null` in its config.json the run does not say who judged as before'
(run / 'config.json').write_bytes(KEPT)
lib.C.CFG = None
print('1. judged_by: %s, model %s, effort %s from %s; a config that names no mode with its key `models` says the same' % (by['tool'], by['model'], by['effort'], by['effort_from']), flush=True)


def holds(name, rec):
    assert rec.get('judged_by') == by, '%s does not say who judged, or says it otherwise: %s' % (name, rec.get('judged_by'))
    out['records'].append(name)


# ---------------------------------------------------------------- 2. the records
lib.stage('port_pm2_votes', lambda: dict(votes=dict(a=2, b=1)))
holds('a stage record', lib.read_json(run / 'stage' / 'port_pm2_votes.json'))
pilots.save(run, pilots.load(run))
holds('pilots.json', lib.read_json(run / 'pilots.json'))
closure.add(run, 'qc', 'S1', 'flicker_40', 'the lamp flickers', frames=[40, 52], version='S1a')
ledger = lib.read_json(run / 'findings.json')
holds('the ledger', ledger)
assert (ledger['backend'], ledger['models']) == ('slurm', MODE), 'the ledger does not carry the stamp of the run'
holds('the summary the ledger keeps', closure._close(run, CFG, lambda it: 'the scene ended'))
holds('the summary in the ledger', lib.read_json(run / 'findings.json')['scene'])
stub = types.SimpleNamespace(ns=dict(FARM=str(run / 'farm'), write_json=lib.write_json), cfg=CFG, run=run, log=lambda *a: (_ for _ in ()).throw(AssertionError(a)),
                             record=lambda: {'from': 'the delivered run', 'shots': {}})
revise.Revise.write_record(stub, dict(revise=dict(S1=dict(state='kept'))))
holds('revise.json', lib.read_json(run / 'revise.json'))
where, last = run / 'film', []
deliver.lack('missing', 'a subtitle', where=where)
for _ in range(2):                                    # twice: the second call finds the record as it is
    del last[:]
    assert deliver.last(0, lambda *a: last.append(' '.join(map(str, a))), where=where, what='film') == 0
    rec = deliver.read(where)
    assert (rec['backend'], rec['models']) == ('slurm', MODE) and 'a subtitle' in last[-1], (rec, last)
    told = [x for x in last if x.startswith('JUDGED BY ONE MODEL')]
    assert len(told) == 1 and told[0] == onemodel.line(CFG, run), last
holds('film/delivery.json', rec)
line = told[0]
effort = 'high, from models: codex' if MODE == 'codex' else 'cli default'
assert line.startswith('JUDGED BY ONE MODEL: %s (model %s; review effort %s) sat on every seat. The seat names "codex" and "claude" are two panels of it, '
                       'six like seats split by name; no count of this run is agreement between models. Equal seats and thresholds are not an equal jury.'
                       % (NAME, by['model'], effort)), line
assert onemodel.controls() == onemodel.controls(run) == {} and onemodel.controls_line(run) == '' and not any('CONTROLS' in x for x in last), last
assert '23.6 %' in line and '2.6 %' in line and line.count('25 %') == line.count('not a controlled comparison') == (MODE == 'codex'), line
print('2. the records: %s' % ', '.join(out['records']), flush=True)

# ---------------------------------------------------------------- 3. report.py reads the run, and no site file
env = dict(os.environ, C2V_SITE=str(root / 'no' / 'site.json'))
p = subprocess.run([sys.executable, str(tree / 'report.py'), str(run)], capture_output=True, text=True, timeout=120, env=env, cwd=str(root))
assert p.returncode == 0 and 'c2v site settings' not in p.stderr, 'report.py asked for a site file, or failed:\n%s\n%s' % (p.stdout[-800:], p.stderr[-1500:])
holds('report.json', json.loads((run / 'report.json').read_text()))
assert p.stdout.split('\n').count(line) == 1, 'report.py does not say once who judged:\n' + p.stdout[:1500]
assert 'controls_dropped' not in json.loads((run / 'report.json').read_text()) and 'CONTROLS' not in p.stdout
# a run that was only made (its stamp, nothing recorded yet): the reader decides nothing, and says so
bare = root / 'bare'
(bare / 'q' / 'done').mkdir(parents=True)
(bare / 'config.json').write_text(json.dumps(dict(CFG, review_effort='low')))
BOUND += P.bound(tree, root, bare, MODE)
p = subprocess.run([sys.executable, str(tree / 'report.py'), str(bare)], capture_output=True, text=True, timeout=120, env=env, cwd=str(root))
assert p.returncode == 0 and 'c2v site settings' not in p.stderr, p.stderr[-1500:]
unknown = json.loads((bare / 'report.json').read_text())['judged_by']
assert (unknown['mode'], unknown['effort'], unknown['effort_from'], unknown['model']) == (MODE, None, 'not recorded', None), unknown
assert 'review effort not recorded' in p.stdout and 'model not recorded' in p.stdout, p.stdout[:800]
out['records'].append('report.json of a run with no record yet')
print('3. report.py: without a site file it repeats what the run recorded; "not recorded" where nothing is', flush=True)

# ---------------------------------------------------------------- 4. the note that points to a kit
hand = dict(shots=[dict(id='S1', targets=[dict(part='BB_hand', risk='hand')])])
note = kits.note('SHOT.md', tree / 'kit', hand, dict(SID='S1'), {})
add = ('\nIn this run one model sits on every judge seat. Where `~/kit/closeup/README.md` says "by judges of both model families", '
       'read "by two panels of judges of one model, %s": the same seats and the same list of facts.\n' % NAME)
assert note.count(add) == 1 and 'say so in your report.\n' + add in note and '`~/kit/closeup/README.md`' in note.replace(add, ''), note
assert 'by judges of both model families' in ' '.join((tree / 'kit' / 'closeup' / 'README.md').read_text().split()), 'the kit says it otherwise now: the note must follow'
write(run / 'config.json', dict(HELD, fable=False))
lib.C.CFG = None
assert 'read "by one panel of judges of one model, %s"' % NAME in kits.note('SHOT.md', tree / 'kit', hand, dict(SID='S1'), {})
assert kits.one_model(tree / 'kit', dict(name='animatic', readme='README.md')) == '' or 'both model families' in (tree / 'kit/animatic/README.md').read_text()
out['note'] = note.replace(add, '')
print('4. kits.note: one sentence after the paragraph of the kit', flush=True)

# ---------------------------------------------------------------- 5. a control twin that was not asked
(run / 'config.json').write_bytes(KEPT)
lib.C.CFG = None
WHY = 'no prepared home was left for it'
own = 'onemodel.dropped' in inspect.getsource(lib._control)       # the tree's own lib._control reports a twin it does not ask
pair = [(str(root / 'a.png'), 'a.png'), (str(root / 'b.png'), 'b.png')]


def drop(name):
    if not own:
        return onemodel.dropped(name, WHY)
    from unittest.mock import patch
    with patch.object(lib, 'homes_left', lambda pool: 0), patch.object(lib.ask, 'is_control', lambda n, share: (True, 0)), \
            patch.object(lib, '_ask', lambda *a, **kw: (_ for _ in ()).throw(AssertionError('a twin was asked with no home left'))):
        lib._control(name, 'which?', pair, 'pair_schema.json', 6, 'codex')


def twins():
    for name in ('pj_S1_front_0', 'pj_S1_front_0', 'mj_S1_strip_1'):     # (a seat asked again is one twin)
        drop(name)
    return dict(votes=dict(a=2, b=1))


t0 = time.time()
lib.stage('port_pm2_twins', twins)
rows = lib.read_json(run / 'controls_dropped.json')
assert sorted(rows) == ['mj_S1_strip_1', 'pj_S1_front_0'] and all(sorted(r) == ['at', 'why'] and r['at'] >= t0 for r in rows.values()), rows
why = '; '.join(sorted({r['why'] for r in rows.values()}))
assert own or why == WHY
want = dict(controls_dropped=dict(n=2, why=why))
rec = lib.read_json(run / 'stage' / 'port_pm2_twins.json')
assert rec['controls_dropped'] == want['controls_dropped'] and rec['judged_by'] == by, rec
lib.stage('port_pm2_later', lambda: dict(votes=dict(a=1, b=2)))       # a stage in which every twin was asked says nothing of the earlier ones
assert 'controls_dropped' not in lib.read_json(run / 'stage' / 'port_pm2_later.json')
assert onemodel.controls() == onemodel.controls(run) == want and onemodel.controls(since=time.time() + 1) == {}
# the cut of a film and the owner stage ask on a line before their receipt, with the NAME of their stage (drivers/film.py: 3-cut,
# checks/owner_stage.py: 4-owner): the twins counted are those since THAT stage began (RUN/stage/.NAME.start, where lib.stage wrote the
# time), not those of the whole run
ats = sorted(r['at'] for r in rows.values())
for name in ('3-cut', '4-owner'):
    start = run / 'stage' / ('.%s.start' % name)
    lib.write_json(start, ats[-1] + .001)             # the stage began after both twins were dropped: none is its own
    got = onemodel.stage(dict(votes=1), name=name)
    assert got == dict(judged_by=by), 'the stage %s counts control twins that were dropped before it began: %s' % (name, got)
    lib.write_json(start, ats[0] - .001)              # it began before them: both are counted
    assert onemodel.stage(dict(votes=1), name=name) == dict(judged_by=by, **want)
    if ats[0] < ats[-1]:                              # it began between the two: one
        lib.write_json(start, ats[-1])
        assert onemodel.stage(dict(votes=1), name=name)['controls_dropped']['n'] == 1
    assert onemodel.stage(dict(votes=1, receipt='x'), name=name) == {}      # (a record that has its receipt is closed)
    start.unlink()
del last[:]
assert deliver.last(0, lambda *a: last.append(' '.join(map(str, a))), where=where, what='film') == 0
assert deliver.read(where)['controls_dropped'] == want['controls_dropped'], deliver.read(where)
said = [x for x in last if x.startswith('CONTROLS NOT ASKED: 2 control twin(s) of judge seats were not asked in this run (%s).' % why)]
assert len(said) == 1 and 'A twin decides nothing' in said[0] and 'controls_dropped.json' in said[0], last
p = subprocess.run([sys.executable, str(tree / 'report.py'), str(run)], capture_output=True, text=True, timeout=120, env=env, cwd=str(root))
assert p.returncode == 0 and 'c2v site settings' not in p.stderr, p.stderr[-1500:]
assert json.loads((run / 'report.json').read_text())['controls_dropped'] == want['controls_dropped']
assert p.stdout.split('\n').count(said[0]) == 1 and p.stdout.split('\n').count(line) == 1, p.stdout[:1500]
out['twins'] = "through the tree's own lib._control" if own else 'reported by this test as lib._control is to: the tree\'s own does not yet'
print('5. a control twin that was not asked: 2 seats in RUN/controls_dropped.json, in the stage record, the delivery record, report.json and '
      'the last lines (%s); a stage asked by its name (3-cut, 4-owner) counts the twins since it began' % out['twins'], flush=True)
line, out['bound'] = P.bound_said(MODE, BOUND)      # how the runs bound by hand in this mode came by config and stamp, said in a line
print(line, flush=True)
print('OUT ' + json.dumps(out, sort_keys=True))
