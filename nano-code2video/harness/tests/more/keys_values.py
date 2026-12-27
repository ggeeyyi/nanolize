# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""A key that is a switch or one of a few words takes the values its row in docs/CONFIG.md gives it and no other
(drivers/proofrun.py validate(), takes()). Seven keys: proof_picture, proof_place, proof_geometry, proof_lens,
proof_evidence, proof_truth, master_frames. And deps, at a scene's start alone (row 9).

What a key takes is written in this file from the document's row, not from the program (DECLARED below). A value is
held by its type as well: 1 is not true, "false" is not false.

1. The document: each key has its row in docs/CONFIG.md, with the default this file holds it to, and the row names
   every other value this file lets through.
2. A declared value is taken: validate() says nothing, and the proof's list (plan()) is what the value always made
   of it (a switch that is on is in the list, one that is off or absent is not; the two words of proof_truth and the
   word of proof_picture are in it as they are written).
3. A wrong word, one row a key and more: refused by validate() with one sentence that names the key, every value
   it takes and what it got. Among them the words that switched a key ON before ("off", "false", "no") and the
   words that left proof_picture silently as it was ("Exposed", "expose", true).
4. JSON null is read as the key absent: validate() returns nothing and prints nothing, and the list is the list
   of a config without the key.
5. Every key absent: validate() returns nothing, prints nothing and asks for no file, for no config, an empty one
   and one that holds only the older keys of the proof; the four older keys are refused in the words they always had.
6. The scheduler: a scene by itself with a wrong word does not start (it waits with the sentence, no stage has a
   record), one row a key; a scene that is started AGAIN after its config got a wrong word does not go on.
7. A proof made by hand (drivers/proofrun.py RUN) reads the run's config as it is now: a wrong word of one of the
   proof's six keys is said and no report folder is made; null lets it through.
8. Where master_frames acts: the two calls of filmwork/masterframes.py stand in sched.py alone, behind the line
   that calls validate(); no other program of the tree imports that module (a film's scenes are scenes of sched.py;
   a variant makes its own film and never asks the key). This row reads the programs' text to hold that wire.
9. deps, at a scene's start alone: its row gives it true and false. validate() takes both, null and the key absent
   without a word and refuses every other value with the sentence, among them the texts that switched the record
   ON ("off", "false", "no", "0"); a scene by itself with such a word does not start and has no record folder.
   The film's own stages and the other drivers do not ask the key (its row says so): nothing of them is held here."""
import contextlib
import io
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402,F401  (the modules in the group folders of the install are found from here on)
import proofrun  # noqa: E402

# key: (the default of its row, every value its row gives it, where a switch that is on stands in the proof's list)
DECLARED = dict(
    proof_picture=('', ['', 'exposed'], 'picture_by'),
    proof_place=(False, [True, False], 'place'),
    proof_geometry=(False, [True, False], 'geometry'),
    proof_lens=(False, [True, False], 'lens_rays'),
    proof_evidence=(False, [True, False], 'evidence'),
    proof_truth=('', ['', 'report', 'judge'], 'truth'),
    master_frames=(False, [True, False], None),              # not a key of the proof: nothing of it is in the proof's list
)
WRONG = dict(
    proof_picture=['Exposed', 'expose', 'exposed ', True, False, 1, 0, ['exposed'], dict(by='exposed')],
    proof_place=['off', 'false', 'no', 'true', 'on', 1, 0, '', [True]],
    proof_geometry=['off', 'false', 'no', 'true', 1, 0, ''],
    proof_lens=['off', 'false', 'no', 'true', 1, 0, ''],
    proof_evidence=['off', 'false', 'no', 'true', 'on', 1, 0, ''],
    proof_truth=['Judge', 'jugde', 'off', 'false', 'no', True, False, 1, ['judge']],
    master_frames=['off', 'false', 'no', 'true', 1, 0, '', [0]],
)
assert sorted(DECLARED) == sorted(WRONG) and len(DECLARED) == 7


def sentence(key, got):
    takes = [json.dumps(v) for v in DECLARED[key][1]]
    return 'config: "%s" is %s or %s; got %r' % (key, ', '.join(takes[:-1]), takes[-1], got)


def quiet(fn, *a):
    """What a call returns and what it prints."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        r = fn(*a)
    return r, out.getvalue() + err.getvalue()


def refused(cfg):
    try:
        r, said = quiet(proofrun.validate, cfg)
    except ValueError as e:
        return str(e)
    raise AssertionError('validate() took %r (returned %r, printed %r)' % (cfg, r, said))


# ---------------------------------------------------------------- 1. the document
rows = {}
for line in (tree / 'docs' / 'CONFIG.md').read_text().splitlines():
    m = re.match(r'\| `(\w+)` \| `([^`]*)` \| (.*)$', line)
    if m and m.group(1) in DECLARED:
        assert m.group(1) not in rows, ('two rows of one key in docs/CONFIG.md', m.group(1))
        rows[m.group(1)] = (m.group(2), m.group(3))
assert sorted(rows) == sorted(DECLARED), ('a key of this test has no row in docs/CONFIG.md', sorted(set(DECLARED) - set(rows)))
for key, (default, values, _where) in DECLARED.items():
    cell, meaning = rows[key]
    assert cell == (repr(default) if isinstance(default, str) else str(default)), ('the default of the row is not the one this test holds the key to', key, cell)
    for v in values:
        if v != default and isinstance(v, str):
            assert '`"%s"`' % v in meaning, ('the row does not name a value this test lets through', key, v)
print('1. docs/CONFIG.md has a row for each of the %d keys, with the default and the words this test holds them to' % len(DECLARED))

# ---------------------------------------------------------------- 2. a declared value is taken, and acts as it did
tmp = Path(tempfile.mkdtemp(prefix='keys_values-'))
run = tmp / 'run'
(run / 'hand').mkdir(parents=True)
(run / 'hand' / 'contracts.json').write_text(json.dumps(dict(fps=24, shots=[dict(id='S1', frames=24)])))
plain, plain_mounts = proofrun.plan(run, {})
assert not [k for k in ('picture_by', 'place', 'geometry', 'lens_rays', 'evidence', 'truth') if k in plain], sorted(plain)
taken = 0
for key, (default, values, where) in DECLARED.items():
    for v in values:
        assert quiet(proofrun.validate, {key: v}) == (None, ''), (key, v)
        spec, mounts = proofrun.plan(run, {key: v})
        if where is None or v == default:                    # off, or not a key of the proof: the list of a config without the key
            assert spec == plain and mounts == plain_mounts, (key, v, sorted(set(spec) ^ set(plain)))
        else:
            want = v if key == 'proof_picture' else dict(mode=v, dir=None) if key == 'proof_truth' else True
            assert spec[where] == want and {k: x for k, x in spec.items() if k != where} == plain, (key, v, spec.get(where))
        taken += 1
assert quiet(proofrun.validate, dict(proof=True, proof_picture='exposed', proof_place=True, proof_geometry=True, proof_lens=True, proof_evidence=True,
                                     proof_truth='judge', master_frames=True)) == (None, '')
print('2. %d declared values are taken without a word, and the proof\'s list holds each as it always did' % taken)

# ---------------------------------------------------------------- 3. a wrong word is refused, with one sentence
count = 0
for key, bad in WRONG.items():
    for v in bad:
        said = refused({key: v})
        assert said == sentence(key, v) and '\n' not in said, (key, v, said)
        assert said == refused(dict({k: d[1][0] for k, d in DECLARED.items()}, **{key: v})), ('the same word beside the six other keys set as declared', key, v)
        count += 1
print('3. %d wrong words of the %d keys are refused, each with its sentence; for one: %s' % (count, len(WRONG), sentence('proof_place', 'off')))

# ---------------------------------------------------------------- 4. JSON null is read as the key absent
for key in DECLARED:
    assert quiet(proofrun.validate, {key: None}) == (None, ''), key
    assert proofrun.plan(run, {key: None}) == (plain, plain_mounts), key
everything_null = {key: None for key in DECLARED}
assert quiet(proofrun.validate, everything_null) == (None, '') and proofrun.plan(run, everything_null) == (plain, plain_mounts)
print('4. null: validate() says nothing and the list is the list of a config without the key, for each key and for all at once')

# ---------------------------------------------------------------- 5. every key absent: as it was
OLDER = dict(proof=True, data=True, proof_at=['farm', 'data'], proof_wait_min=2.5, proof_summary='three',
             proof_resolve=dict(at_lines=540, step_px=1.5, **{'from': 'a model of viewing'}))


def touched(*a, **k):
    raise AssertionError('validate() asked for a file: %r' % (a[:1],))


for cfg in (None, {}, dict(res=[256, 144], frames=9), OLDER):
    with patch('builtins.open', touched), patch.object(os, 'stat', touched), patch.object(os, 'lstat', touched), \
            patch.object(os, 'listdir', touched), patch.object(os, 'scandir', touched), patch.object(os, 'mkdir', touched):
        got = quiet(proofrun.validate, cfg)
    assert got == (None, ''), (cfg, got)
for cfg, said in ((dict(proof_at=['film']), 'proof_at must be a list of data, lock, farm'),
                  (dict(proof_wait_min=-1), 'proof_wait_min must be minutes between 0 and 600'),
                  (dict(proof_summary='four'), 'proof_summary must be two or three'),
                  (dict(proof_resolve=[1]), 'proof_resolve must be {"at_lines": n, "step_px": x, "travel_px": x, "rms_px": x, "from": "..."} with positive numbers')):
    assert refused(cfg) == said, (cfg, refused(cfg))
print('5. every key absent: validate() returns nothing, prints nothing and asks for no file; the four older keys are refused in their own words')

# ---------------------------------------------------------------- 6. the scheduler: a scene by itself, a scene started again
SCENE = str(tree / 'tests' / 'more' / '_scene.py')


def scene(name, config=None, kill=None, resume=False):
    """One start of the stand-in scene's scheduler: (its exit code, what it printed, the run)."""
    r = tmp / name
    env = dict(os.environ, CASE='healthy')
    for k in ('KILL', 'PLUG', 'CONFIG'):
        env.pop(k, None)
    if config is not None:
        env['CONFIG'] = json.dumps(config)
    if kill:
        env['KILL'] = kill
    p = subprocess.run([sys.executable, '-Bu', SCENE, str(tree), str(r)] + (['--resume'] if resume else []), env=env, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True, timeout=900)
    return p.returncode, p.stdout, r


def made(r):
    """What a scene has made: the records of its stages and the tasks it handed out."""
    return sorted(p.name for p in (r / 'stage').glob('*.json')), sorted(p.name for p in (r / 'tasks').glob('*')) if (r / 'tasks').is_dir() else []


for key, bad in WRONG.items():
    rc, out, r = scene('alone_' + key, {key: bad[0]})
    want = 'invalid config: ' + sentence(key, bad[0])
    assert rc not in (0, -signal.SIGKILL) and want in out and 'RESULT ' in out, ('a scene with a wrong word started', key, bad[0], rc, out[-1500:])
    assert made(r) == ([], []) and not (r / 'farm' / 'plan.json').exists(), ('a stage or a task before the config was refused', key, made(r))
    mark = json.loads((r / 'blocked.json').read_text()) if (r / 'blocked.json').exists() else {}
    assert want in str(mark.get('reason')), ('the scene does not wait with the sentence', key, mark)
print('6a. a scene by itself: a wrong word of each of the %d keys stops it at its start with the sentence; no stage, no task' % len(WRONG))

rc, out, r = scene('again', dict(master_frames=False), kill='before_1-lead')
assert rc == -signal.SIGKILL and 'KILL before 1-lead.json' in out, ('the scene was not killed before its first stage\'s record', rc, out[-1500:])
before = made(r)
assert before[1], 'the scene was killed before it handed out a task: nothing to start again'
cfg = json.loads((r / 'config.json').read_text())
(r / 'config.json').write_text(json.dumps(dict(cfg, master_frames='off')))
rc, out, r = scene('again', resume=True)
want = 'invalid config: ' + sentence('master_frames', 'off')
assert rc not in (0, -signal.SIGKILL) and want in out, ('a scene started again with a wrong word went on', rc, out[-1500:])
assert made(r) == before, ('the scene that was refused at its second start made something', before, made(r))
print('6b. a scene started again after its config got "master_frames": "off": refused at the start, nothing more is made (%d tasks before and after)' % len(before[1]))

# ---------------------------------------------------------------- 7. a proof made by hand
hand = tmp / 'hand_run'
(hand / 'hand').mkdir(parents=True)
(hand / 'hand' / 'contracts.json').write_text(json.dumps(dict(fps=24, shots=[])))
BY_HAND = [sys.executable, '-B', str(tree / 'drivers' / 'proofrun.py'), str(hand), '--no-box', '--no-program', '--no-picture', '--no-telemetry']
for key, v in (('proof_picture', 'Exposed'), ('proof_place', 'no'), ('proof_geometry', 1), ('proof_lens', 'false'), ('proof_evidence', 'off'), ('proof_truth', 'jugde')):
    (hand / 'config.json').write_text(json.dumps({key: v}))
    p = subprocess.run(BY_HAND, capture_output=True, text=True, timeout=300)
    assert p.returncode == 2 and p.stdout.strip() == sentence(key, v) and not (hand / 'proof').exists(), (key, v, p.returncode, (p.stdout + p.stderr)[-800:])
(hand / 'config.json').write_text(json.dumps(dict(proof_picture=None, proof_evidence=None)))
p = subprocess.run(BY_HAND, capture_output=True, text=True, timeout=300)
assert 'config: ' not in p.stdout + p.stderr and (hand / 'proof').is_dir(), ('null did not let a proof by hand through', p.returncode, (p.stdout + p.stderr)[-800:])
print('7. a proof made by hand: a wrong word of each of the proof\'s six keys in the run\'s config is said and no report folder is made; null lets it through')

# ---------------------------------------------------------------- 8. where master_frames acts
programs = [p for p in tree.rglob('*.py') if p.relative_to(tree).parts[0] not in ('tests', 'docs', 'examples', 'trials') and '.git' not in p.parts]
importers = sorted(str(p.relative_to(tree)) for p in programs if re.search(r'^\s*(import|from)\s+masterframes\b', p.read_text(errors='replace'), re.M))
assert importers == ['sched.py'], ('another program than the scene\'s scheduler imports filmwork/masterframes.py: its start must hold the key too', importers)
lines = (tree / 'sched.py').read_text().splitlines()
calls = [i for i, ln in enumerate(lines) if re.search(r'\bmasterframes\.\w+', ln) and not ln.lstrip().startswith(('#', 'import '))]
checks = [i for i, ln in enumerate(lines) if ln.strip().startswith('proofrun.validate(CFG)')]
first_stage = next(i for i, ln in enumerate(lines) if re.match(r"\s+stage\('", ln))
assert len(checks) == 1 and len(calls) == 2 and checks[0] < first_stage < calls[0] < calls[1], (checks, first_stage, calls)
assert all(lines[i].strip().startswith('aside(masterframes.') for i in calls), [lines[i].strip()[:60] for i in calls]
for name in ('drivers/variant.py', 'drivers/film.py'):
    assert 'master_frames' not in (tree / name).read_text() and 'masterframes' not in (tree / name).read_text(), name
print('8. master_frames is asked at two lines of sched.py alone, both behind the line that calls validate() and behind the first stage; '
      'a film and a variant never ask it')

# ---------------------------------------------------------------- 9. deps, at a scene's start alone
DEPS_WRONG = ['off', 'false', 'no', '0', 'true', 'on', 'yes', 1, 0, '', [0], dict(a=0)]
row = [m.group(1) for m in (re.match(r'\| `deps` \| `[^`]*` \| (.*)$', ln) for ln in (tree / 'docs' / 'CONFIG.md').read_text().splitlines()) if m]
assert len(row) == 1 and '`true`' in row[0] and '`false`' in row[0] and "scene's start" in row[0], \
    ('the row of deps does not name its two values and where another one is refused', row)
for v in (True, False, None):
    assert quiet(proofrun.validate, dict(deps=v)) == (None, ''), v
    assert proofrun.plan(run, dict(deps=v)) == (plain, plain_mounts), v            # no key of the proof: nothing of it is in the proof's list
for v in DEPS_WRONG:
    said = refused(dict(deps=v))
    assert said == 'config: "deps" is true or false; got %r' % (v,) and '\n' not in said, (v, said)
    assert said == refused(dict({k: d[1][0] for k, d in DECLARED.items()}, deps=v)), ('the same word beside the seven keys set as declared', v)
rc, out, r = scene('alone_deps', dict(deps='off'))
want = 'invalid config: config: "deps" is true or false; got \'off\''
assert rc not in (0, -signal.SIGKILL) and want in out and 'RESULT ' in out, ('a scene with "deps": "off" started', rc, out[-1500:])
assert made(r) == ([], []) and not (r / 'deps').exists(), ('a stage, a task or the record\'s folder before the config was refused', made(r))
mark = json.loads((r / 'blocked.json').read_text()) if (r / 'blocked.json').exists() else {}
assert want in str(mark.get('reason')), ('the scene does not wait with the sentence', mark)
print('9. deps: true, false, null and absent are taken without a word; %d other values are refused with the sentence; a scene by itself with '
      '"deps": "off" stops at its start: no stage, no task, no record folder' % len(DEPS_WRONG))
print('keys_values ok')
