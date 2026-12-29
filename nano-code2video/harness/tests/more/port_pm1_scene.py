# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""A whole scene of the tree's own scheduler, with stand-in sessions (tests/more/_scene.py: every stage, 274 tasks
in a run of both tools), once as a run of both tools and once as a run of Codex sessions only.

The other tests of the models mode make each kind of session the way its caller makes it; here the callers
themselves run, so a line of a caller that changes what the seam hands back is seen.

1. A run of both tools (no key, no stamp). Every text a session gets (RUN/s/NAME/PROMPT.md) is, byte for byte, the
   text the tree before the modes gives it: the digest of all of them is the constant TEXTS, printed by this same
   file on that tree (upstream main ea6433f3), where the file makes the scene, prints the digests and checks nothing else. The
   texts that pass through the seam are held by name as well (SEAM: the critics, lib.reader_text; the round-2
   authors of the hero package, lib.models_note). The scene is made twice, so a text that differs from one making
   to the next would show here and not as a difference of the trees. And no record of the run has a field of a
   run of one tool: no `tool`, no `judged_by`, nor one of the other names (ONE_TOOL) in any .json of the folder.
   In the second making every call of the scene's process that names a stamp.json is written down, whoever
   makes it (the plug _port_pm1_plug.py): the whole scene, its scheduler and every stand-in session, looks at
   RUN/stamp.json once, at the start (the two calls of a look at a file that is not there), and at no other
   stamp.json; the tree before the modes makes no such call.
2. A run of Codex sessions only (the stamp is there before the scheduler starts): the scene ends, no task is a
   Claude task, and every row of a record that names an author's seat (`session` and `model`) says which tool sat
   there (`tool`): the round-2 rows of stage/4-shots.json carry `codex`, under both seat names. The rows of the
   seats that judge (the judges, the readers of the plan in plan/state.json) are counted; where the tree has
   the rules of a run of one tool (common/onemodel.py), each of them says the tool or its file says `judged_by`.
3. A run whose stamp goes while its scheduler works. The scheduler holds the stamp it started with, and where a
   session would start it asks for the stamp again: it stops and waits (exit code 2, RUN/blocked.json, one line
   in alarm.log), and nothing of the run is made after that. Once for a run of Codex sessions only, at its 25th
   session: started again without the stamp it ends with 78 and writes nothing; with the stamp back the scene
   ends with the tasks of the scene that never waited. Once for a run of the backend `local` in the mode both,
   at its first session: the whole stamp is held, not the mode alone."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402
import siteconf  # noqa: E402

TEXTS = 'b09c31393a45bdafdaa6b6fe06a0a47cb11f1f32ea5e5d85713f4dff93d10edb'      # the digest of every session's text in the scene of both tools on upstream main ea6433f3,
SEAM = 'ca0368ee06d02910d7a8ca5dba19d5dc4c7f1571156a1cf5d8c0b0d5f2bed412'       # and of those that pass through the seam
ONE_TOOL = ('tool', 'judged_by', 'one_model', 'panels', 'controls_dropped', 'one_panel')
NEW = hasattr(siteconf, 'MODES')                    # the tree before the modes: this file prints the digests and checks nothing else
more = tree / 'tests' / 'more'
tmp = tempfile.TemporaryDirectory()
root = Path(tmp.name)
SCENES = [('both', dict(fable=True), None), ('again', dict(fable=True), None)]      # (the second making has the plug that writes down the looks at a stamp.json)
if NEW:
    SCENES.append(('codex', dict(fable=True, models='codex'), dict(backend='slurm', models='codex')))
    SCENES.append(('gone', dict(fable=True, models='codex'), dict(backend='slurm', models='codex')))      # (part 3: its stamp goes while it works)
    SCENES.append(('gone_local', dict(fable=True, backend='local'), dict(backend='local', models='both')))                 # (part 3: a run of the other backend in the mode both, the same)
GONE_AT = dict(gone=25, gone_local=1)               # the session of each of these scenes before which its stamp goes
procs = {}
for tag, cfg, stamp in SCENES:
    env = {k: v for k, v in os.environ.items() if k not in ('CASE', 'KILL', 'CONFIG', 'PLUG', 'SIZE', 'PORT_PM1_STAMP')}
    env['CONFIG'] = json.dumps(cfg)
    if stamp:
        env.update(PLUG=str(more / '_port_pm1_plug.py'), PORT_PM1_STAMP=json.dumps(stamp))
    if tag == 'again':
        env.update(PLUG=str(more / '_port_pm1_plug.py'), PORT_PM1_LOOKS=str(root / 'looks.txt'))
    if tag in GONE_AT:
        env.update(PORT_PM1_GONE='%d %s' % (GONE_AT[tag], root / (tag + '.txt')))
    (root / tag).mkdir()
    procs[tag] = subprocess.Popen([sys.executable, '-Bu', str(more / '_scene.py'), str(tree), str(root / tag / 'scene')], env=env,
                                  stdout=open(root / (tag + '.out'), 'w'), stderr=subprocess.STDOUT)
sha = lambda text: hashlib.sha256(text.encode()).hexdigest()      # noqa: E731
got = {}
for tag, p in procs.items():
    rc = p.wait(timeout=800)
    run, out = root / tag / 'scene', (root / (tag + '.out')).read_text(errors='replace')
    res = [json.loads(x[len('RESULT '):]) for x in out.splitlines() if x.startswith('RESULT ')]
    if tag in GONE_AT:                              # (part 3 looks at it)
        got[tag] = dict(run=run, rc=rc, res=res, out=out)
        continue
    assert rc == 0 and res and res[-1]['rc'] == 0 and '7-film' in res[-1]['stages'], 'the scene %s did not end: rc %s\n%s' % (tag, rc, out[-3000:])
    texts = {d.name: (d / 'PROMPT.md').read_text().replace(str(run), '@RUN@').replace(str(tree), '@TREE@') for d in sorted((run / 's').iterdir()) if (d / 'PROMPT.md').is_file()}
    tasks = {f.stem: json.loads(f.read_text()) for f in sorted((run / 'tasks').glob('*.json'))}
    files = {str(f.relative_to(run)): f.read_text(errors='replace') for f in sorted(run.rglob('*.json')) if 'homes' not in f.parts and f.stat().st_size < 30_000_000}
    got[tag] = dict(run=run, texts=texts, tasks=tasks, files=files)
    kinds = {}
    for t in tasks.values():
        kinds[t.get('kind')] = kinds.get(t.get('kind'), 0) + 1
    seam = {n: sha(t) for n, t in texts.items() if n.startswith(('crit_', 'r2'))}
    got[tag].update(kinds=kinds, digest=sha(json.dumps(sorted((n, sha(t)) for n, t in texts.items()))), seam=sha(json.dumps(sorted(seam.items()))), seam_names=sorted(seam))
    print('SCENE %-5s %d tasks by tool %s; %d sessions with a text, digest %s; %d of them pass through the seam (%s), digest %s' %
          (tag, len(tasks), json.dumps(kinds, sort_keys=True), len(texts), got[tag]['digest'], len(seam), ' '.join(sorted(seam)), got[tag]['seam']))

# ---------------------------------------------------------------- 1. a run of both tools
a, b = got['both'], got['again']
moved = sorted(n for n in set(a['texts']) | set(b['texts']) if a['texts'].get(n) != b['texts'].get(n))
print('SCENE the same scene made twice: %d sessions whose text differs%s' % (len(moved), ': ' + ' '.join(moved[:12]) if moved else ''))
assert not moved and a['digest'] == b['digest'], 'the texts of a scene differ from one making to the next: no digest of them can be held'
assert any(n.startswith('crit_') for n in a['seam_names']) and any(n.startswith('r2') for n in a['seam_names']), a['seam_names']
for tag in ('both', 'again'):
    found = sorted((k, name) for name, text in got[tag]['files'].items() for k in ONE_TOOL if '"%s"' % k in text)
    assert not found, 'a run of both tools has a field of a run of one tool in its records: %s' % found[:12]
    assert not [n for n, t in got[tag]['tasks'].items() if 'dropped' in t], 'a task of a run of both tools says `dropped`'
print('SCENE both: none of %s in any of the %d .json files of the run' % (', '.join(ONE_TOOL), len(a['files'])))
looks = [x.split(' ', 1) for x in (root / 'looks.txt').read_text().splitlines()] if (root / 'looks.txt').exists() else []
print('SCENE again: calls of the whole scene that name a stamp.json: %s' % [(k, p.replace(str(b['run']), '@RUN@')) for k, p in looks])
print('PIN TEXTS %s SEAM %s' % (a['digest'], a['seam']))
if not NEW:
    assert looks == [], 'the tree before the modes looks at no stamp.json'
    print('the tree before the modes: the digests above are the reference; nothing else is checked here')
    print('PASS')
    sys.exit(0)
assert TEXTS is not None and SEAM is not None, 'the reference digests are not written into this file yet'
assert a['seam'] == SEAM, 'a text that passes through the seam (the critics, the round-2 authors) is not the text of the tree before the modes'
assert a['digest'] == TEXTS, 'a session of a run of both tools gets another text than the tree before the modes gave it'
(root / 'missing').mkdir()
gone = root / 'missing' / 'stamp.json'
assert len(looks) == len([gone.exists(), gone.is_symlink()]) and all(p == str(b['run'] / 'stamp.json') and k in ('os.stat', 'os.lstat') for k, p in looks), \
    'a whole scene of both tools looks at its own stamp.json once, at the start (two calls), and at nothing else of that name: %s' % looks

# ---------------------------------------------------------------- 2. a run of Codex sessions only
c = got['codex']
assert 'claude' not in c['kinds'] and c['kinds'].get('codex', 0) > a['kinds'].get('codex', 0), c['kinds']
assert json.loads((c['run'] / 'stamp.json').read_text()) == dict(backend='slurm', models='codex')


def rows(x):
    """Every dict inside a JSON value."""
    if isinstance(x, dict):
        yield x
        for v in x.values():
            yield from rows(v)
    elif isinstance(x, list):
        for v in x:
            yield from rows(v)


shots = json.loads(c['files']['stage/4-shots.json'])
r2 = [row for pk in shots['round2'].values() for row in pk.values()]
assert r2 and all(row.get('tool') == 'codex' and row['model'] in ('codex', 'claude') for row in r2) and {row['model'] for row in r2} == {'codex', 'claude'}, r2
r2both = [row for pk in json.loads(a['files']['stage/4-shots.json'])['round2'].values() for row in pk.values()]
assert {tuple(sorted(row)) for row in r2both} == {tuple(sorted(k for k in row if k != 'tool')) for row in r2}, 'the rows of the two runs have the same fields but `tool`'
readers = json.loads(c['files']['plan/state.json'])['readers']
assert readers and 'claude' in {row['model'] for row in readers}, readers
if c2vtree.has('onemodel.py'):                      # the readers of the plan are seats that judge: their rows are common/onemodel.py's, where the tree has it
    assert all(row.get('tool') == 'codex' for row in readers), 'the readers of the plan (plan_readers): %s' % readers
bare, others = [], {}
for name, text in c['files'].items():
    if name.startswith(('tasks/', 'q/')):           # a task says its kind, not a seat
        continue
    try:
        value = json.loads(text)
    except ValueError:
        continue
    for row in rows(value):
        if row.get('model') == 'claude' and 'tool' not in row:
            if 'session' in row:
                bare.append((name, row.get('session')))
            else:
                others[name] = others.get(name, 0) + 1
assert not bare, 'a row that names an author\'s seat "claude" in a run of Codex sessions only and does not say the tool: %s' % bare[:10]
marked = sorted(n for n in others if '"judged_by"' in c['files'][n])
for n in sorted(others):                            # which records these are, and what such a row holds: a row of a seat that writes has no place among them
    keys = sorted({' '.join(sorted(row)) for row in rows(json.loads(c['files'][n])) if row.get('model') == 'claude' and 'tool' not in row})
    print('SCENE codex: %s: %d rows that name the seat "claude" without `tool`, with the fields: %s' % (n, others[n], '; '.join(keys)))
print('SCENE codex: %d round-2 author rows, each with `tool`: codex; rows of judges that name the seat "claude" without `tool`: %d in %d files, %d of these files '
      'say `judged_by` (the record of a run of one tool is common/onemodel.py, where the tree has it)' % (len(r2), sum(others.values()), len(others), len(marked)))
if c2vtree.has('onemodel.py'):
    assert sorted(others) == marked, 'a file with a judge\'s row that names the seat "claude" says neither `tool` nor `judged_by`: %s' % sorted(set(others) - set(marked))

# ---------------------------------------------------------------- 3. a run whose stamp goes while it works
# The whole scheduler, started in the mode codex. Before its 25th session its stamp.json goes. The scheduler stops and waits by the tree's one way to do so
# (gate.py), as a run without homes does: exit code 2, RUN/blocked.json with one sentence and the way on, one line in alarm.log. Nothing of the run is started
# after it: the session that would have been made has no folder and no task, and no task is a Claude task. A scheduler that is started again without the stamp
# ends with 78 and one line and writes nothing (the config of a run of one tool names its mode); with the stamp back it goes on and the scene ends.
# The whole stamp is held, not the mode alone: the scheduler of a run of the backend local in the mode both, whose stamp goes before its first session, stops and
# waits the same way, and nothing of it is made.


def waits(tag, made):
    """The scene `tag`, started with the stamp `made`, stopped and waits: its marker, its one alarm line, nothing half-made. Returns (run, session, marker, tasks)."""
    g = got[tag]
    run, name = g['run'], (root / (tag + '.txt')).read_text()
    marker = json.loads((run / 'blocked.json').read_text()) if (run / 'blocked.json').exists() else None
    assert g['rc'] == 2 and g['res'] and g['res'][-1]['rc'] == 2 and marker, 'the scene whose stamp went did not stop and wait: rc %s\n%s' % (g['rc'], g['out'][-3000:])
    assert marker['state'] == 'WAITING' and marker['kind'] == 'StampChanged' and marker['run'] == run.name and marker['stage'] in g['res'][-1]['stages'] + [marker['stage']], marker
    said = 'stamp changed for %s: this process started the run as backend "%s", models "%s" and %s now says nothing: the file is gone; ' \
           'nothing of the run is started until the file says the same again' % (run, made['backend'], made['models'], run / 'stamp.json')
    assert marker['reason'] == said, marker['reason']
    assert marker['resume'] == ['put %s back as the run was made: %s; then python3 %s %s --resume' % (run / 'stamp.json', json.dumps(made, sort_keys=True), tree / 'gate.py', run)], marker['resume']
    text = marker['reason'] + ' ' + ' '.join(marker['resume'])
    assert not [w for w in ('homes', 'auth', 'credentials', 'CODEX_HOME', 'login', '/s/') if w in text], 'the marker names a home, a login or a session folder: %s' % text
    alarm = [x for x in (run / 'alarm.log').read_text().splitlines() if x.strip()]
    assert len(alarm) == 1 and ' %s BLOCKED %s: stamp changed for ' % (run.name, marker['stage']) in alarm[0] and '| resume: put ' in alarm[0], alarm
    tasks = {f.stem: json.loads(f.read_text()) for f in sorted((run / 'tasks').glob('*.json'))}
    assert name and not (run / 's' / name).exists() and name not in tasks and not list((run / 'q').rglob('*%s*' % name)), 'the session %s that would have been made is half-made' % name
    assert not [f for d in ('q/todo', 'q/run') for f in (run / d).iterdir()], 'something is still queued in a run that waits'
    assert not (run / 'failed.flag').exists() and not (run / 'stop.flag').exists(), 'waiting is not failing'
    print('SCENE %s: the stamp went before session %d (%s); the scheduler ended with 2 at stage %s; %d tasks were made before, none after; the marker says: %s | %s'
          % (tag, GONE_AT[tag], name, marker['stage'], len(tasks), marker['reason'].replace(str(run), '@RUN@'), marker['resume'][0].replace(str(run), '@RUN@').replace(str(tree), '@TREE@')))
    return run, name, marker, tasks


run, name, marker, tasks = waits('gone_local', dict(backend='local', models='both'))
assert tasks == {}, 'a run whose stamp went before its first session has a task: %s' % sorted(tasks)
listing = lambda: sorted((str(f.relative_to(run)), f.stat().st_size if f.is_file() else -1) for f in run.rglob('*') if 'warm' not in f.relative_to(run).parts[:1])      # noqa: E731
before = listing()
env = {k: v for k, v in os.environ.items() if k not in ('CASE', 'KILL', 'CONFIG', 'PLUG', 'SIZE', 'PORT_PM1_STAMP', 'PORT_PM1_GONE', 'PORT_PM1_LOOKS')}
env['CONFIG'] = json.dumps(dict(fable=True))
p = subprocess.run([sys.executable, '-Bu', str(more / '_scene.py'), str(tree), str(run)], env=env, capture_output=True, text=True, timeout=800)
assert p.returncode == 2 and 'scene waits, see %s' % (run / 'blocked.json') in p.stdout and listing() == before, (p.returncode, p.stdout[-800:], p.stderr[-800:])
print('SCENE gone_local: started again while it waits: the reference\'s line and 2, nothing written (what a local run does after that belongs to the part of that backend)')

run, name, marker, tasks = waits('gone', dict(backend='slurm', models='codex'))
assert tasks and not [n for n, t in tasks.items() if t.get('kind') == 'claude'], 'a Claude task in a run that was started in the mode codex'
listing = lambda: sorted((str(f.relative_to(run)), f.stat().st_size if f.is_file() else -1) for f in run.rglob('*') if 'warm' not in f.relative_to(run).parts[:1])      # noqa: E731


def again(*more_args, stamp=False):
    """The scheduler of the scene `gone`, started again as a node starts it (a new process)."""
    if stamp:
        os.rename(run / 'stamp.away', run / 'stamp.json')
    env = {k: v for k, v in os.environ.items() if k not in ('CASE', 'KILL', 'CONFIG', 'PLUG', 'SIZE', 'PORT_PM1_STAMP', 'PORT_PM1_GONE', 'PORT_PM1_LOOKS')}
    env['CONFIG'] = json.dumps(dict(fable=True, models='codex'))
    p = subprocess.run([sys.executable, '-Bu', str(more / '_scene.py'), str(tree), str(run)] + list(more_args), env=env, capture_output=True, text=True, timeout=800)
    return p, [json.loads(x[len('RESULT '):]) for x in p.stdout.splitlines() if x.startswith('RESULT ')]


before = listing()
p, res = again()                                    # without --resume: the reference's own line, nothing else
assert p.returncode == 2 and 'scene waits, see %s' % (run / 'blocked.json') in p.stdout and listing() == before, (p.returncode, p.stdout[-800:], p.stderr[-800:])
p, res = again('--resume')                          # released, and the stamp is still away: the start refuses
line = 'stamp mismatch for %s: its config says `models`: "codex" and it has no stamp.json (the stamp is gone, or the run was made as slurm, both); ' \
       'a run starts only with the stamp it was made with, in the mode its config names' % run
assert p.returncode == 78 and res and res[-1]['rc'] == 78 and line in p.stderr and listing() == before, \
    'a scheduler that starts without the stamp of a run of one tool: 78, the one line, nothing written: %s\n%s\n%s' % (p.returncode, p.stderr[-1500:], sorted(set(listing()) ^ set(before))[:10])
p, res = again('--resume', stamp=True)              # the stamp is back with the same mode: the run goes on
assert p.returncode == 0 and res and res[-1]['rc'] == 0 and '7-film' in res[-1]['stages'], 'the scene did not go on with its stamp back: rc %s\n%s\n%s' % (p.returncode, p.stdout[-2500:], p.stderr[-1500:])
tasks2 = {f.stem: json.loads(f.read_text()) for f in sorted((run / 'tasks').glob('*.json'))}
assert set(tasks) < set(tasks2) and name in tasks2 and not [n for n, t in tasks2.items() if t.get('kind') == 'claude'] and len(tasks2) == len(c['tasks']), \
    'the scene that waited ends with the tasks of the scene that did not: %d and %d' % (len(tasks2), len(c['tasks']))
assert not (run / 'blocked.json').exists() and json.loads((run / 'previous-block.json').read_text())['kind'] == 'StampChanged' and (run / 'waited.jsonl').read_text().count('\n') == 1
print('SCENE gone: started again without --resume: the reference\'s line and 2; with --resume and no stamp: 78 and one line, nothing written; with the stamp back: '
      'the scene ends, %d tasks, none a Claude task' % len(tasks2))
print('PASS')
