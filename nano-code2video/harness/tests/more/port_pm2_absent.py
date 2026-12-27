# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""A run of both models is not touched by the marking of one-model runs: nothing is added to any record, row,
line or sentence, and the programs that read a run need no site file.

Four cases, each a process of its own:

none          a run with no RUN/stamp.json: every key absent, and what an explicit `backend`: "slurm" with
              `models`: "both" gives too (siteconf.stamp is {} for it and mkrun.py writes no file).
local         a run with the stamp {"backend": "local", "models": "both"}: both models on another backend. The
              ledger and the delivery record take the two fields of the stamp, and nothing else is added anywhere.
              The two local runs of this case (the run the fixture binds, and the run of the close look whose
              ledger is read) have the config and the stamp of a run the tree's own pool/mkrun.py makes on a
              made-up site with the backend `local` (_port_pm2.local_fixture: the command's own files, taken
              into the bound folder before anything is asked; the run of the look is a local run from its
              making, not stamped after the look). No `backend` is written into a config by this test. Where
              the tree's mkrun.py writes no stamp (without that line of another part no command makes a local
              run), the stamp is laid by the test, and the case's line says so.
nosite        the first case in a process that has no site file in reach and never imports lib: the pilots' record,
              the ledger and report.py work, as they do on the reference, and add nothing.
nosite-codex  the same process on a run whose stamp says `codex`: the mode is read from the run, not from a site.
              The records are marked, and report.py says who judged.

In the first two cases, for every record this part touches: onemodel.mode() is None; mark(), tool(), line(),
profiles.one_panel() give the empty thing; the record has none of the fields `tool`, `judged_by`, `one_model`,
`panels`, and where the reference's shape is short it is written out here (the keys of a stage record, of a row of
judges, of a vote, of the ledger, of revise.json); the delivery record is byte for byte what it was before the last
line was made; every sentence is the reference's, word for word. And a config whose key `models` is there and names
no mode (`"models": null`; written by hand, {} and {"mode": null}) gets what the config without the key gets:
nothing of this part reads `models` of a config, the mode of a run is its stamp. With `"models": null` in the run's
own config.json the questions of the run and report.py (its lines and report.json) are byte for byte the same.

No session, no Blender.   python3 port_pm2_absent.py TREE"""
import json
import os
import subprocess
import sys
import tempfile
import types
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'core'))
import _port_pm2 as P  # noqa: E402

CASES = ('none', 'local', 'nosite', 'nosite-codex')
if len(sys.argv) < 3:
    got = P.each(__file__, Path(sys.argv[1]).resolve(), CASES)
    assert got['none']['checked'] == got['local']['checked'] and got['none']['texts'] == got['local']['texts'], (got['none'], got['local'])
    assert got['local']['runs'] == 2 and 'local' not in got['none'], got
    print('port_pm2_absent ok: %d records and %d sentences of a run of both models are the reference\'s, with no stamp and with the stamp '
          'local + both; closure, pilots and report.py work with no site file in reach and read the mode from the run; the seat seam was %s; '
          'of the %d local runs of the case local %s; %s'
          % (len(got['none']['checked']), len(got['none']['texts']), 'a stand-in of this test' if got['none']['stood'] else "the tree's own",
             got['local']['runs'], got['local']['local'], P.bound_all(got, ('nosite-codex',))))
    sys.exit(0)

CASE = sys.argv[2]
ABOUT = ('Each element below was looked at on its own, cut out at the size the audience sees it, against a list of facts '
         'for its kind, by judges of both model families. This is a report: it took part in no vote.')
RULE = 'the judges of every family rejected the element: the review of the fix session lists it'

# ================================================================ no site file in reach, lib never imported
if CASE.startswith('nosite'):
    tree = Path(sys.argv[1]).resolve()
    tmp = Path(tempfile.mkdtemp(prefix='port_pm2_absent-'))
    os.environ['C2V_SITE'] = str(tmp / 'no' / 'site.json')
    os.chdir(str(tmp))
    sys.path.insert(0, str(tree))
    import c2vtree  # noqa: E402,F401
    import closure  # noqa: E402
    import onemodel  # noqa: E402
    import pilots  # noqa: E402
    ONE = 'codex' if CASE == 'nosite-codex' else None
    run = tmp / 'run'
    (run / 'q' / 'done').mkdir(parents=True)
    cfg = dict(res=[256, 144], frames=9, fable=True, review_effort='low')
    (run / 'config.json').write_text(json.dumps(cfg))
    BOUND = P.bound(tree, tmp, run, ONE or 'both')    # (codex: config and stamp of a run pool/mkrun.py makes, in a process of its own, on a made-up site of slurm
    cfg = json.loads((run / 'config.json').read_text())   # and that tool; THIS process has no site file in reach, before and after)
    assert onemodel.mode(run) == ONE and onemodel.mode() is None, 'a process that works on no run has no mode'
    # the pilots' record and the rule of the close look
    ids = [i['id'] for i in pilots.cards()['other']['items']]
    bad = dict(accept='fail', reason='the thumb is fused', checks=[dict(id=i, verdict='fail' if i == ids[1] else 'pass', note='the thumb') for i in ids])
    e = dict(k='t0', kind='other', named='hand', what='the hands of the potter', source='tag', frame=24,
             judges=[dict(name='c_%s%d' % (f, j), family=f) for f in ('codex', 'claude') for j in range(3)])
    rec = onemodel.looks(dict(t0=pilots.outcome(e, {j['name']: bad for j in e['judges']}, ['codex', 'claude'], None)), run)['t0']
    assert rec['level'] == 'address'
    d = pilots.load(run)
    d['close']['S1'] = dict(t0=rec)
    pilots.save(run, d)
    saved = json.loads((run / 'pilots.json').read_text())
    text = pilots.fix_items(run, 'S1')
    closure.add(run, 'close', 'S1', 't0', 'the hands: the thumb', level='address', version='S1a')
    closure.rules(run, 'S1', 'pre')
    it = closure.items(run, 'S1')[0]
    ledger = json.loads((run / 'findings.json').read_text())
    summary, rep = closure.summary(run, cfg), closure._report(run)
    p = subprocess.run([sys.executable, str(tree / 'report.py'), str(run)], capture_output=True, text=True, timeout=120, cwd=str(tmp))
    assert p.returncode == 0 and 'c2v site settings' not in p.stderr + p.stdout, 'report.py asked for a site file, or failed:\n%s\n%s' % (p.stdout[-800:], p.stderr[-1500:])
    report = json.loads((run / 'report.json').read_text())
    assert 'lib' not in sys.modules, 'the site file was read for a question about a finished run'
    if ONE:
        by = saved['judged_by']
        assert sorted(by) == P.FIELDS and (by['mode'], by['effort'], by['effort_from']) == ('codex', None, 'not recorded'), by
        assert ledger['judged_by'] == by == report['judged_by'] and (ledger['backend'], ledger['models']) == ('slurm', 'codex')
        assert rec['one_model'] == 'codex' and rec['panels'] == 2 and rec['votes']['claude']['tool'] == 'codex' and P.head_one('codex') in text and 'family' not in text, text
        assert it['why'] == 'the Codex judges of both panels rejected the element: the review of the fix session lists it', it['why']
        assert sum(x.startswith('JUDGED BY ONE MODEL: Codex (model not recorded; review effort not recorded)') for x in p.stdout.split('\n')) == 1, p.stdout[:800]
    else:
        for name, x in (('the close look', rec), ('pilots.json', saved), ('the ledger', ledger), ('the summary', summary), ('the report of the ledger', rep), ('report.json', report)):
            assert not P.found(x), '%s: %s' % (name, P.found(x))
        assert sorted(ledger) == ['items', 'version'] and sorted(rep) == ['ended', 'left', 'spent', 'tally'], (sorted(ledger), sorted(rep))
        assert ABOUT in text.split('\n') and P.HEAD in text.split('\n') and it['why'] == RULE, (text, it['why'])
        assert 'JUDGED BY' not in p.stdout and 'one model' not in p.stdout and not any('one model' in x for x in closure.report_lines(rep))
    print('%s: the pilots\' record, the ledger and report.py with no site file in reach%s' % (CASE, ': marked from the stamp of the run' if ONE else ': nothing added'), flush=True)
    line, bound = P.bound_said(CASE, BOUND, ONE)
    print(line, flush=True)
    print('OUT ' + json.dumps(dict(case=CASE, bound=bound)))
    sys.exit(0)

# ================================================================ a run of both models, in a scheduler's process
from fixture import *  # noqa: E402,F401,F403
sys.path.insert(0, str(tree / 'kit' / 'animatic'))
import closure  # noqa: E402
import deliver  # noqa: E402
import kits  # noqa: E402
import onemodel  # noqa: E402
import pilots  # noqa: E402
import profiles  # noqa: E402
import revise  # noqa: E402
import versions  # noqa: E402

STAMP = dict(backend='local', models='both') if CASE == 'local' else {}
CFG = dict(res=[256, 144], frames=9, fable=True, view_s=1)
write(run / 'config.json', CFG)
HOW = []                                              # how each local run of this case came by its config and its stamp (P.local_fixture)
if STAMP:                                             # the local run: its config, its stamp (and the facts of its machine, where the tree gives them) are
    HOW.append(P.local_fixture(tree, root, run))      # those of a run the tree's own pool/mkrun.py makes on a local site with this config
else:
    P.stamp(run, 'both')
lib.C.CFG = None
KEPT = (run / 'config.json').read_bytes()             # the config this run has: CFG as this test wrote it, or CFG as the command left it
assert (run / 'stamp.json').exists() == bool(STAMP) and all(json.loads(KEPT)[k] == v for k, v in CFG.items())
out = dict(stood=P.seam(lib), checked=[], texts=[])
s = module()


def clean(name, rec, keys=None):
    assert not P.found(rec), '%s has a field of a one-model run: %s' % (name, P.found(rec))
    assert keys is None or sorted(rec) == sorted(keys), '%s: its keys are %s' % (name, sorted(rec))
    out['checked'].append(name)


def same(name, text, want):
    assert text == want, '%s is not the sentence of the reference:\n%r\n%r' % (name, text, want)
    out['texts'].append(name)


# ---------------------------------------------------------------- the empty things
assert onemodel.mode() is None and onemodel.mode(run) is None and onemodel.mark() == {} and onemodel.mark(CFG, run) == {}
assert onemodel.tool('codex') == onemodel.tool('claude') == onemodel.tool('codex', run) == {} and onemodel.line() == onemodel.line(CFG, run) == ''
assert onemodel.recorded(run) is None and onemodel.stamp(run) == STAMP == onemodel.stamp()
for old, new in onemodel.WORDS:
    assert onemodel.words(old) is old and onemodel.words('x %s y' % old, run) == 'x %s y' % old and onemodel.say(old, 'codex') == new.format(one='Codex')
row, rows, recs, held = dict(model='codex'), [dict(model='claude'), dict(family='codex')], dict(t0=dict(votes=dict(codex=dict(fail=1)))), ['a', 'the judges of every family']
assert onemodel.tools(row) is row and row == dict(model='codex') and onemodel.tools(rows, 'family', run) is rows and rows == [dict(model='claude'), dict(family='codex')]
assert onemodel.looks(recs) is recs and onemodel.looks(recs, run) == dict(t0=dict(votes=dict(codex=dict(fail=1))))
onemodel.reword(held, 1), onemodel.reword(held, 1, run)
assert held == ['a', 'the judges of every family']
# a control twin that is not asked: nothing is written down in a run of both models (such a run says what it said)
onemodel.dropped('pj_S1_front_0', 'no prepared home was left for it')
onemodel.dropped('pj_S1_front_0', 'no prepared home was left for it', run)
assert not (run / 'controls_dropped.json').exists() and onemodel.controls() == onemodel.controls(run) == onemodel.controls(since=0) == {} and onemodel.controls_line(run) == ''
# the stamp of a run is looked at once in a process and kept by siteconf.made, the one keeper: after the first look no
# call of this module asks the file system for stamp.json again, whatever is asked and under whichever name of the folder
assert not hasattr(onemodel, '_made'), 'onemodel keeps an answer of its own beside siteconf.made'
P.counting()
assert onemodel.siteconf.made(run, fresh=True) == STAMP and (P.looks() in P.READ if STAMP else P.looks() == P.NO_FILE), 'the counter does not see the listed look'
for _ in range(3):
    assert onemodel.mode(run) is None and onemodel.stamp(str(run)) == STAMP and onemodel.mark(CFG, run) == {} and onemodel.tool('codex', run) == {}
    assert onemodel.stamp(str(run) + '/') == STAMP and onemodel.stamp(str(run) + '/.') == STAMP and onemodel.stamp() == STAMP and onemodel.mode() is None
    assert onemodel.words('the judges of every family', run) == 'the judges of every family' and onemodel.controls(run) == {}
assert P.looks(low=True) == [], 'the stamp of the run was asked of the file system again'
assert profiles.MODELS == [None], 'no maker of a run said a mode in this process'
for cfg in (dict(fable=False), dict(fable=False, no_codex=True), dict(models='both', fable=False), {}):
    assert profiles.one_panel(cfg, 'sched.py') == [] and profiles.preflight(dict(cfg), 'sched.py', 'base') is None, cfg
assert profiles.one_panel(dict(fable=False, scene_cfg=dict(fable=False)), 'film.py') == []
ref = dict(profile='film', accept_off=['qc_act', 'timeline'], off=dict(qc_act='qc is disabled', timeline='no check of named moments'))
assert profiles.lines(ref) == ['Profile film. Checks off: qc_act, timeline', '  qc_act: qc is disabled', '  timeline: no check of named moments']
rev = dict(adopt=str(root), real_check='notes', closure='act', revise_close='gate')
same('the veto line of a run with `no_codex`', profiles.scene_off(dict(rev, no_codex=True))['revise_close'], 'the veto needs two judge families')
same('the veto line of a run with `fable`: false', profiles.scene_off(dict(rev, fable=False))['revise_close'], 'the veto needs two judge families')

# ---------------------------------------------------------------- a stage record
lib.stage('port_pm2_votes', lambda: dict(votes=dict(a=2, b=1)))
clean('a stage record', lib.read_json(run / 'stage' / 'port_pm2_votes.json'), ['votes', '_start', '_end'])

# ---------------------------------------------------------------- a close look, its record, its text, the ledger
F, PASS = P.F, P.P
r, seen, text, d, state, lock_out = P.look(lib, root, 'reject', dict(codex0=F, codex1=F, codex2=PASS, claude0=F, claude1=F, claude2=F), {},
                                           'both', made=(lambda x: HOW.append(P.local_fixture(tree, root, x))) if STAMP else None)
if STAMP:                                             # the run of the look was a local run from its making (config and stamp as the command leaves them, before
    assert onemodel.siteconf.made(r) == STAMP         # the look): nothing is laid into it afterwards, and the keeper has its stamp
rec = d['close']['S1']['t0']
clean('the close look', rec, ['kind', 'named', 'what', 'says', 'source', 'share', 'frame', 'box', 'picture', 'error', 'status', 'votes', 'items', 'level', 'findings'])
assert rec['level'] == 'address' and sorted(rec['votes']['codex']) == ['answered', 'asked', 'fail', 'majority_fail', 'reasons'], rec['votes']
rows = [j for e in state['elements'] for j in e['judges']]
assert len(rows) == 6 and all(sorted(j) == ['family', 'name'] for j in rows), rows
clean('the state of the look', state)
fresh = pilots.load(root / 'fresh')
clean('pilots.json', d, set(fresh) | {'tally', 'close_election'})
pick = lambda t, start: next((x for x in t.split('\n') if x.startswith(start)), None)
same('the sentence over the close look', pick(text, 'Each element'), ABOUT)
same('the head of what a fix must address', pick(text, 'To address'), P.HEAD)
_, _, text2, _, _, _ = P.look(lib, root, 'advise', dict(codex0=PASS, codex1=PASS, codex2=PASS, claude0=F, claude1=F, claude2=PASS), {}, 'both')
same('the head of the remarks', pick(text2, 'Remarks for'), P.REMARK)
lib.C.RUN, lib.C.S, lib.C.Q, lib.C.CFG = r, r / 's', r / 'q', None
closure.follow(r, 'S1', 'reject_S1')
closure.rules(r, 'S1', 'pre')
it = closure.items(r, 'S1')[0]
same('the rule before the fix', it['why'], RULE)
ledger = json.loads((r / 'findings.json').read_text())
clean('the ledger', ledger, ['items', 'version'] + sorted(STAMP))
assert {k: ledger[k] for k in STAMP} == STAMP
ccfg = dict(lib.read_json(r / 'config.json'), closure='act')
clean('the summary of the ledger', closure.summary(r, ccfg))
rep = closure._report(r)
clean('the ledger in the report', rep, ['ended', 'left', 'spent', 'tally'])
assert not any('one model' in x or 'panel' in x for x in closure.report_lines(rep))
hook = closure.Closure(dict(CFG=ccfg, RUN=r, log=P.quiet))
again = hook.round_text('S1', dict(dir=str(lock_out), version='S1fix', fixed=True), 2)
same('the text of one more round', pick(again, 'This version'),
     'This version was looked at again after its fix. What is listed under "To address in this fix" is still rejected by the judges of every family. '
     'Work on that and on nothing else, and keep everything else in the shot as it is.')
same('what is left after the last round', closure.settle(r, 'close:S1:t0', 'left', 'closure', 'the judges of every family still reject it in the delivered version S1fix; x')['why'],
     'the judges of every family still reject it in the delivered version S1fix; x')
ended = closure._close(r, ccfg, lambda x: 'the scene ended')
clean('the summary the ledger keeps', ended, ['bounds', 'left', 'mode', 'spent', 'tally'])
clean('the ledger of a scene that ended', json.loads((r / 'findings.json').read_text()), ['closed', 'items', 'scene', 'version'] + sorted(STAMP))

# ---------------------------------------------------------------- revise.json, the delivery record, the last line
P.bind(lib, run)
stub = types.SimpleNamespace(ns=dict(FARM=str(run / 'farm'), write_json=lib.write_json), cfg=CFG, run=run, log=lambda *a: (_ for _ in ()).throw(AssertionError(a)),
                             record=lambda: {'from': 'the delivered run', 'shots': {}})
revise.Revise.write_record(stub, dict(revise=dict(S1=dict(state='kept'))))
clean('revise.json', lib.read_json(run / 'revise.json'), ['at', 'revised', 'shots', 'source', 'stage'])
where, last = run / 'film', []
deliver.lack('missing', 'a subtitle', where=where)
before = (where / 'delivery.json').read_bytes()
assert deliver.last(0, lambda *a: last.append(' '.join(map(str, a))), where=where, what='film') == 0
after = (where / 'delivery.json').read_bytes()
if STAMP:                                             # (`at` is the time the record was written: it moves with every write)
    timeless = lambda raw: {k: v for k, v in json.loads(raw).items() if k != 'at'}
    assert timeless(after) == dict(timeless(before), **STAMP), 'the delivery record of a stamped run of both models takes the stamp and nothing else'
else:
    assert after == before, 'the delivery record changed when the last line was made'
clean('film/delivery.json', json.loads(after))
assert len(last) == 1 and last[0].startswith('THIS FILM LACKS 1 THING IT WAS ASKED TO CARRY: (1) '), last
out['texts'].append('the last line of the run')

# ---------------------------------------------------------------- a pooled contest, a silent family
heard = []
s.log = lambda *a: heard.append(' '.join(str(x) for x in a))
views = [k for k, _ in s.VIEWS][:3]
a, b = dict(name='S1a', check=dict(rules_failed=[])), dict(name='S1b', check=dict(rules_failed=[]))
seats = lambda tag, keys: [('%s_%s_%d' % (tag, k, j), 'which?', [], 'pair_schema.json', m, j % 2 == 1, k)
                           for k in keys for j, m in enumerate(['codex', 'codex', 'claude'])]
pj, mj = seats('pj', views), seats('mj', ['strip'])
SIDE = {False: 'R', True: 'L'}
full = lambda x: dict(better_frame=SIDE[x[5]], more_things=SIDE[x[5]], finer_detail=SIDE[x[5]], better=SIDE[x[5]], reason='the seats have dust')
win, rec, _ = s.elect([a, b], [(0, 1, pj, mj)], {x[0]: None if x[4] == 'claude' else full(x) for x in pj + mj})
clean('the record of an election', rec)
assert all(sorted(x) == ['a', 'answer', 'b', 'flip', 'judge', 'kind', 'model', 'view'] for x in rec['items']) and len(rec['items']) == 12, rec['items'][:1]
assert rec['silent'] == dict(seats=4, of=12, families=['claude'], views=[]), rec['silent']
s.tell_silent('the election of shot S1', rec)
same('the line about a silent family', heard[-1],
     'the election of shot S1 : 4 of 12 seats gave no answer when asked twice, and the count is without them; NOT OBSERVED: no answer of claude')

# ---------------------------------------------------------------- the versions vote
asked = []
ns = dict(jprompt=lambda name, **kw: 'which version is the better one?', CFG=dict(judge_min=6, fable=True))
pa, pb = root / 'a.png', root / 'b.png'
pa.write_bytes(b'a')
pb.write_bytes(b'b')
hj = []
with patch.object(lib, '_ask', lambda name, prompt, pictures, schema, minutes, model, **kw: asked.append(model)), patch.object(lib, '_same', lambda *a, **kw: False):
    v = versions.ask(ns, 'P', dict(strip=None, title='the door', target={}, shot='S1', frame=3), dict(a=dict(usable=True, boxes=[1]), b=dict(usable=True, boxes=[1])),
                     {('P', 'a'): [pa], ('P', 'b'): [pb]}, hj)
clean('the versions vote', v)
assert asked == [x[4] for x in hj] == ['codex', 'codex', 'claude', 'claude', 'codex', 'claude'] and all(sorted(x) == ['flip', 'judge', 'model'] for x in v['pairs'][0]['items'] + v['controls'])
same('a versions pair without a family', onemodel.words('a pair had no family with answers in both orders'), 'a pair had no family with answers in both orders')
same('photo controls that no family passed', onemodel.words('no family passed the controls'), 'no family passed the controls')

# ---------------------------------------------------------------- the note that points to a kit
hand = dict(shots=[dict(id='S1', targets=[dict(part='BB_hand', risk='hand')])])
note = kits.note('SHOT.md', tree / 'kit', hand, dict(SID='S1'), {})
assert '`~/kit/closeup/README.md`' in note and 'one model' not in note and 'panel' not in note and note.endswith('say so in your report.\n'), note[-400:]
assert kits.one_model(tree / 'kit', dict(name='closeup', readme='README.md')) == ''

# ---------------------------------------------------------------- the photo controls, as their record is kept
import photofloor  # noqa: E402
fl = photofloor.Floor(root / 'pf', dict(res=[3840, 2160], judge_min=6, fable=True, photo_floor=str(root / 'none.json')))
with patch.object(lib, 'log', P.quiet):
    fl.folder.mkdir(parents=True)
    fl.start()
clean('photofloor/report.json', json.loads(fl.path.read_text()), ['checks', 'error', 'families'])
out['texts'].append('the note that points to a kit')

# ---------------------------------------------------------------- report.py, with and without a site file
for env in (dict(os.environ), dict(os.environ, C2V_SITE=str(root / 'no' / 'site.json'))):
    p = subprocess.run([sys.executable, str(tree / 'report.py'), str(run)], capture_output=True, text=True, timeout=120, env=env, cwd=str(root))
    assert p.returncode == 0 and 'c2v site settings' not in p.stderr, 'report.py failed, or asked for a site file:\n%s\n%s' % (p.stdout[-800:], p.stderr[-1500:])
    report = json.loads((run / 'report.json').read_text())
    assert not P.found(report) and 'JUDGED BY' not in p.stdout and 'one model' not in p.stdout, (P.found(report), p.stdout[:600])
    assert STAMP or ('backend' not in report and 'models' not in report)
out['checked'].append('report.json')

# ---------------------------------------------------------------- a config whose key `models` is there and names no mode
# Nothing of this part reads `models` of a config: the mode of a run is its stamp (onemodel.mode asks the keeper of the stamp, or
# the seat seam for the run the process works on). So a config with `"models": null` (the key there and nothing named: as the key
# absent, by the reader of the key, siteconf.models_mode) and, written by hand, with a value that is no mode ({} and {"mode": null}:
# no run is made with one, mkrun.py refuses it) gets from every function of onemodel that takes a config what the config without
# the key gets. With `"models": null` the functions of profiles that carry a line of this part give the same too, and so do the
# questions of the run whose own config.json holds it, and report.py on that run: its lines and report.json, byte for byte.
def tell(f):
    try:
        return f()
    except Exception as exc:                        # (a refusal is an answer here: it must be the same one)
        return '%s: %s' % (type(exc).__name__, exc)


def asked(cfg, pool=False):
    got = dict(mark=onemodel.mark(cfg), line=onemodel.line(cfg), panels=list(onemodel.panels(cfg)),
               one=[onemodel.one_panel(cfg, m) for m in onemodel.TOOLS], film=[onemodel.one_panel(cfg, m, film=True) for m in onemodel.TOOLS])
    if pool:
        got.update(panel=[tell(lambda: profiles.one_panel(dict(cfg), script)) for script in ('sched.py', profiles.FILM)],
                   off=tell(lambda: profiles.checks_off(dict(cfg), 'sched.py')), pre=tell(lambda: profiles.preflight(dict(cfg), 'sched.py', 'base')),
                   waived=tell(lambda: profiles.preflight(dict(cfg, accept_off=[]), 'sched.py', 'base')))
    return json.dumps(got, sort_keys=True, default=str)


named = 0
for base in (CFG, dict(CFG, fable=False), dict(CFG, no_codex=True)):
    for value, pool in ((None, True), ({}, False), (dict(mode=None), False)):
        assert asked(dict(base, models=value), pool) == asked(base, pool), ('a config with `models`: %r does not get what the config without the key gets:\n%s\n%s'
                                                                            % (value, asked(dict(base, models=value), pool), asked(base, pool)))
        named += 1
was = (p.stdout, (run / 'report.json').read_bytes(), onemodel.mode(), onemodel.stamp(), onemodel.mark(), onemodel.line(), onemodel.words(RULE), onemodel.tools(dict(model='codex')))
write(run / 'config.json', dict(json.loads(KEPT), models=None))      # (the config the run has, and the key: in a local run with whatever the command wrote beside CFG)
lib.C.CFG = None
p = subprocess.run([sys.executable, str(tree / 'report.py'), str(run)], capture_output=True, text=True, timeout=120, env=env, cwd=str(root))
now = (p.stdout, (run / 'report.json').read_bytes(), onemodel.mode(), onemodel.stamp(), onemodel.mark(), onemodel.line(), onemodel.words(RULE), onemodel.tools(dict(model='codex')))
assert p.returncode == 0 and now == was, 'with `"models": null` in its config.json the run of both is not what it is with the key absent: %s' % [i for i, (a, b) in enumerate(zip(was, now)) if a != b]
assert now[2] is None and now[4] == {} and now[5] == '' and now[6] == RULE and now[7] == dict(model='codex')
(run / 'config.json').write_bytes(KEPT)
lib.C.CFG = None
out['named'] = named
if STAMP:
    out['runs'], out['local'] = len(HOW), P.how_said(HOW)
print('%s: %d records and %d sentences are the reference\'s; a config that names no mode with its key `models` (null; by hand {} and {"mode": null}) gets what '
      'the config without the key gets (%d configs), and report.py on the run with `"models": null` is byte for byte the report without the key'
      % (CASE, len(out['checked']), len(out['texts']), named), flush=True)
if STAMP:
    print('%s: of its %d local runs (the run bound by the fixture, the run of the close look) %s' % (CASE, out['runs'], out['local']), flush=True)
print('OUT ' + json.dumps(out, sort_keys=True))
