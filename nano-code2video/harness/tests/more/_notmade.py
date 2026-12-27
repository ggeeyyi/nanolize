# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""What the scene tests of a check that was not made share (notmade_scene.py, notmade_reader.py): the stand-in
scene with made-up losses (_scene.py with _notmade_plug.py), and the readers of what it left."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from _revise import tree, here, rj

BASE = dict(compose=True, closure='report', plan_review='off', pilots='off', farm_frames=None, dp=1, shot_cands=2, surface=0, motion=0)
FAIL = dict(fail=['compose_save_builders_S1', 'compose_save_integration_S1'])
root = Path(tempfile.mkdtemp(prefix='notmade-'))


def start(run, config, want, kill=None):
    """One start of the stand-in scheduler on `run`; kill: see _scene.py (KILL)."""
    env = dict(os.environ, CASE='healthy', CONFIG=json.dumps(config), PLUG=str(here / '_notmade_plug.py'), NOTMADE=json.dumps(want))
    env.pop('KILL', None)
    if kill:
        env['KILL'] = kill
    return subprocess.run([sys.executable, '-Bu', str(here / '_scene.py'), str(tree), str(run)], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, timeout=420)


def scene(name, config, want):
    run = root / name
    p = start(run, config, want)
    assert p.returncode == 0 and (run / 'stop.flag').exists() and not (run / 'failed.flag').exists(), 'the scene %s: exit %s\n%s' % (name, p.returncode, p.stdout[-5000:])
    items = {x['id']: x for x in rj(run / 'findings.json')['items']}
    asked = {}                                      # {item id: the triage seat that was asked about it}
    for f in sorted((run / 'closure').rglob('*.json')):
        st = rj(f)
        if isinstance(st, dict) and isinstance(st.get('ids'), dict) and st.get('name'):
            asked.update({fid: st['name'] for fid in st['ids'].values()})
    return run, items, asked, (run / 'sched.log').read_text()


def lacks(run):
    return (rj(run / 'film/delivery.json') or {}).get('lacks') or {}


def record(run, tag, sid='S1'):
    return rj(run / 'compose' / ('sets' if tag in ('integration', 'look', 'cams') else 'shots') / tag / (sid + '.json'))


def stands(name, config):
    """The scene with the two lost saves and `checks_record` under one more setting: the records as in A."""
    run, items, asked, log = scene(name, dict(BASE, checks_record=True, **config), FAIL)
    mine = {k: x for k, x in items.items() if x.get('kind') == 'not checked' and x['source'] == 'compose'}
    head = mine['compose:S1:not_made_composition_of_integration']
    assert sum(int(x.get('count') or 1) for x in mine.values()) == 2 and set(x['shot'] for x in mine.values()) == {'S1'}, mine
    for x in mine.values():
        assert x['state'] == 'left' and x['by'] in ('notmade', 'intake') and x['open_reason']['class'] == 'unverified' and 'history' not in x, x
        assert x['id'] not in asked, (x['id'], asked[x['id']])
    assert head['task'] == 'compose_save_integration_S1' and 'no CUDA device found' in head['why'], head
    row = lacks(run)['checks']
    assert row['what'] == '2 checks that the scene was asked to make were not made' and head['id'] in row['ids'], row
    notes = ''.join(f.read_text() for f in sorted((run / 'closure').rglob('notes.md')))
    assert 'not_made' not in notes and 'were not made' not in notes and 'compose_save_integration_S1' not in notes, notes[-2000:]
    seats = sorted(set(asked.values()))
    other = [x for x in items.values() if x.get('kind') == 'unobserved']
    return run, items, mine, seats, sum(x['id'] in asked for x in other), len(other)


def built_from(run, sid, now=None):
    """(the version of `sid` that goes on, {what its records say it was built from: the hash it was held to}), read
    from the chain that the composition check writes: every version's record names the one before it (`previous`)
    and the sha256 of that one's saved assembly (`before_sha256`). now: the version that goes on, where the caller
    has it from another reader; else the fix stage's row."""
    now = now or rj(run / 'stage/5-fix.json')['shots'][sid]['version']
    out, r = {}, record(run, 'lock_' + now, sid)
    while r and r.get('previous') and r['previous'] not in out:
        out[r['previous']] = r.get('before_sha256')
        r = record(run, r['previous'], sid)
    return now, out


def where(tag, sid):
    """The path, from the run, of the record of the composition version `tag` of `sid`."""
    return 'compose/%s/%s/%s.json' % ('sets' if tag in ('integration', 'look', 'cams') else 'shots', tag, sid)


def lost(run, tag, sid):
    """A record that the composition of `tag` of `sid` was not made, MADE UP by the test of a version that the
    scene did measure (no start of the scene makes a lost check again: notmade_scene.py, case G). Returns the item."""
    import c2vtree  # noqa: F401  (the tree's own folders on the path)
    import notmade
    return notmade.state(run, 'compose', sid, 'composition of %s' % tag, 'made up by this test: the task compose_%s_%s_1 had not ended' % (tag, sid),
                         ['the task compose_%s_%s_1 to end well' % (tag, sid)], task='compose_%s_%s_1' % (tag, sid), because='time', version=tag, owner='compose')


def first_shard(run, tag, sid):
    """The task that compose.state() names when it takes a record of this version back: the first shard of the
    version's record that returned. None where the record has none (nothing was measured)."""
    return next((r['name'] for r in (rj(run / where(tag, sid)) or {}).get('shards') or () if r.get('observed') and r.get('name')), None)


def taken_back(run, tag, sid, pin=True, lose=True, task=True):
    """The record that the composition of `tag` of `sid` was not made, taken back the way compose.state() does it:
    with the version's own record, as the pin the sha256 that this record states of the file that was measured
    (None where it states none), and as the task the first shard of that record that returned (first_shard: a
    task the stand-in run itself handed out and ended; the test seats none). lose: the loss is made up here first
    (lost()); False: the record that stands is the scene's own or was made up before. pin, task: another value
    to pass instead (task=None: a caller that names no task)."""
    import c2vtree  # noqa: F401
    import notmade
    rel = where(tag, sid)
    if lose:
        lost(run, tag, sid)
    return notmade.made(run, 'compose', sid, 'composition of %s' % tag, tag, [rel], pin=rj(run / rel).get('sha256') if pin is True else pin,
                        task=first_shard(run, tag, sid) if task is True else task), rel


def rule_words(c):
    """The rule's own name in a take-back's closing that names a task: `rule_words` where this module wrote it, and
    the field of the ledger's intake where its cure() did (`rule_words`, or `rule` in an intake of before the rename)."""
    return c['rule_words'] if 'rule_words' in c else c.get('rule')


def behind(run, c):
    """What stands behind a take-back's closing, read from the run's own files and from nothing the test wrote: the
    record that the closing names as its evidence lists EVERY shard of the measurement, each returned and each with
    the sha256 of its report; the task named after "rule:" is ONE OF THEM; every shard is a program's task of the
    run (tasks/<name>.json, kind "cmd") that ended well with the question it was handed (q/done/<name>.json); and
    the report of each lies in its folder with that sha256. Returns the names of the shards, in the record's order."""
    import hashlib
    rec = rj(run / c['evidence'][0])
    shards = rec['shards']
    assert shards and all(r.get('observed') is True and r.get('sha256') and r.get('name') for r in shards), shards
    names = [r['name'] for r in shards]
    assert str(c['by']).startswith('rule:') and c['by'][len('rule:'):] in names, 'the task the closing names is not a shard of the record it names: %r, %r' % (c['by'], names)
    for r in shards:
        t, d = rj(run / 'tasks' / (r['name'] + '.json')), rj(run / 'q/done' / (r['name'] + '.json'))
        assert t['name'] == r['name'] and t['kind'] == 'cmd' and d['rc'] == 0 and not d.get('lost') and d['question'] == t['question'], (t, d)
        report = run / 's' / r['name'] / 'work/out/check/compose.json'
        assert hashlib.sha256(report.read_bytes()).hexdigest() == r['sha256'], (r, str(report))
    return names


def by_hand(run, names):
    """AN OPERATOR'S HAND, which no program of the tree has for a task of a stage that has not ended: the journal,
    the end record and the folder of each task are moved aside (what redo.py does to the tasks of a stage it makes
    again), so that the next start of the run hands the task out anew. Returns the folder they were moved to."""
    aside = run / 'by-hand'
    for n in names:
        for rel in ('tasks/%s.json' % n, 'q/done/%s.json' % n, 's/%s' % n):
            assert (run / rel).exists(), rel
            (aside / rel).parent.mkdir(parents=True, exist_ok=True)
            (run / rel).rename(aside / rel)
        for sub in ('todo', 'run'):
            for q in sorted((run / 'q' / sub).glob('[gc]_%s.json*' % n)):
                (aside / 'q' / sub).mkdir(parents=True, exist_ok=True)
                q.rename(aside / 'q' / sub / q.name)
    return aside


def hand_road(name, config):
    """The one road on which a record that a check was not made is taken back, played with two real starts of the
    stand-in scheduler on one run:
      1  the first start loses the two saves of S1 (rc 1), writes the record that the comparison of the integration
         was not made, and is killed inside stage 2, before that stage's record;
      2  an operator's hand moves the two failed tasks aside (by_hand: NOT a program of the tree);
      3  the second start, in which nothing fails, makes stage 2 again, hands the two saves out anew, measures the
         integration of S1, and compose.state() itself takes the record back (the test calls nothing of notmade).
    Returns (run, the item as the first start left it, the item at the end, the calls of notmade.made() in the
    second start as the plug's watch wrote them)."""
    run = root / name
    on = dict(BASE, checks_record=True, **config)
    p = start(run, on, FAIL, kill='before_2-build')
    assert p.returncode != 0 and not (run / 'stop.flag').exists() and not (run / 'stage/2-build.json').exists(), (p.returncode, p.stdout[-3000:])
    fid = 'compose:S1:not_made_composition_of_integration'
    first = next(x for x in rj(run / 'findings.json')['items'] if x['id'] == fid)
    assert first['state'] == 'left' and first['kind'] == 'not checked' and first['version'] == 'integration', first
    assert all(rj(run / 'q/done' / (t + '.json'))['rc'] == 1 for t in FAIL['fail']), first
    by_hand(run, FAIL['fail'])
    p = start(run, on, dict(watch=True))
    assert p.returncode == 0 and (run / 'stop.flag').exists() and not (run / 'failed.flag').exists(), 'the second start of %s: exit %s\n%s' % (name, p.returncode, p.stdout[-6000:])
    after = next(x for x in rj(run / 'findings.json')['items'] if x['id'] == fid)
    return run, first, after, rj(run / 'made_calls.json') or []
