# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The words a task is handed are the words of the tree this branch was cut from (v0.1.0), byte for byte: with no
key at all, and with the keys that tree has switched on. A key a branch adds is off in all of it.

Three stand-in scenes are made by this tree's scheduler, each in one process on a CPU, to their films:
  plain   no key and no plug: the stand-in scene as _scene.py makes it
  shots   several shots led by data, with the proof and with the ledger acting (_pin_plug.py)
  take    one long take led by data with the keys of the packages joined (the config of all_joined.py, _all_plug.py)
Of each, the whole text of every task as it was handed out is read (RUN/s/<task>/PROMPT.md: the prompt of a
session, the question of a judge, the order of a command), with the paths of the run and of the tree taken out,
and held against tests/data/pin_texts.json.gz, which holds what v0.1.0 handed out. Two makes of one scene by that
tree hand out the same texts, so nothing is left out of the comparison.

It fails on a text that differs (with the first line that does), on a task that the base handed out and this tree
does not, and on a task more. Words that a branch puts behind a new key leave it green while the key is off. A
branch that means to change the words of the base says so and makes the record again:
    PIN_TEXTS_MAKE=tests/data/pin_texts.json.gz python tests/more/pin_texts.py TREE     (in the sandbox of tests/ck.sh)
which makes every scene twice and refuses to write when the two makes differ."""
import gzip
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
here = tree / 'tests' / 'more'
sys.path.insert(0, str(here))
import _joined  # noqa: E402  (the config of the joined scene)

GOLD = tree / 'tests' / 'data' / 'pin_texts.json.gz'
SCENES = dict(plain=(None, None),
              shots=(dict(fable=True, checks_for='all', election_short=False, plan_review='off', data=True, proof=True, closure='act'), '_pin_plug.py'),
              take=(_joined.config(), '_all_plug.py'))
tmp = Path(tempfile.mkdtemp(prefix='pin_texts-'))


def start(run, cfg, plug, resume=False):
    env = dict(os.environ, CASE='healthy')
    for k in ('KILL', 'CONFIG', 'PLUG', 'SIZE', 'PLAY', 'DATA_CASE', 'SOUND_PLUG', 'PILOT_FAKE_SOUND', 'QCACT_LATE', 'QCACT_HELD', 'PROOF_DATA', 'PROOF_FIELD'):
        env.pop(k, None)
    if plug:
        env['PLUG'] = str(here / plug)
    if cfg is not None and not resume:
        env['CONFIG'] = json.dumps(cfg)
    p = subprocess.run([sys.executable, '-Bu', str(here / '_scene.py'), str(tree), str(run)] + (['--resume'] if resume else []), env=env,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=600)
    return p.returncode, p.stdout


def make(job):
    """One scene from nothing to its end (let go at the go-ahead before its farm where it asks for one). Returns
    (name, {task: its text})."""
    name, k = job
    cfg, plug = SCENES[name]
    run = tmp / ('%s%d' % (name, k)) / 'run'
    run.parent.mkdir()
    rc, said = start(run, cfg, plug)
    blocked = run / 'blocked.json'
    if rc == 2 and blocked.exists() and json.loads(blocked.read_text()).get('kind') == 'FarmHold':
        p = subprocess.run([sys.executable, '-B', str(tree / 'gate.py'), str(run), '--resume'], capture_output=True, text=True, timeout=300)
        assert p.returncode == 0, p.stdout[-800:] + p.stderr[-800:]
        rc, said = start(run, cfg, plug, resume=True)
    assert rc == 0, 'the scene %s did not reach its end:\n%s' % (name, said[-1500:])
    out = {}
    for p in sorted((run / 'tasks').glob('*.json')):
        f = run / 's' / p.stem / 'PROMPT.md'
        if f.exists():
            out[p.stem] = f.read_text().replace(str(run), 'RUN').replace(str(tree), 'TREE')
    return name, out


def differ(want, got):
    """In words: where what was handed out now is not what the base handed out."""
    bad = []
    for k in sorted(set(want) | set(got)):
        if k not in got:
            bad.append('%s: the base handed it out and this tree does not' % k)
        elif k not in want:
            bad.append('%s: this tree hands it out and the base did not' % k)
        elif want[k] != got[k]:
            a, b = want[k].splitlines(), got[k].splitlines()
            i = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
            bad.append('%s: line %d differs\n    base: %s\n    now:  %s' % (k, i + 1, (a[i] if i < len(a) else '(the text ends)')[:200],
                                                                              (b[i] if i < len(b) else '(the text ends)')[:200]))
    return bad


sha = lambda s: hashlib.sha256(s.encode()).hexdigest()[:20]
target = os.environ.get('PIN_TEXTS_MAKE')
with ThreadPoolExecutor(6) as pool:
    made = list(pool.map(make, [(name, k) for name in SCENES for k in ((1, 2) if target else (1,))]))
if target:
    texts, scenes = {}, {}
    for name in SCENES:
        a, b = [t for n, t in made if n == name]
        assert not differ(a, b), 'two makes of %s by one tree differ: %s' % (name, differ(a, b)[:5])
        texts.update({sha(t): t for t in a.values()})
        scenes[name] = dict(config=SCENES[name][0], plug=SCENES[name][1], tasks={k: sha(t) for k, t in a.items()})
    assert len(texts) == len({t for t in texts.values()})
    raw = json.dumps(dict(version=1, scenes=scenes, texts=texts), sort_keys=True, ensure_ascii=False).encode()
    Path(target).write_bytes(gzip.compress(raw, mtime=0))
    print('wrote', target, {n: len(s['tasks']) for n, s in scenes.items()}, len(texts), 'texts,', len(raw), 'bytes,', Path(target).stat().st_size, 'packed')
    raise SystemExit(0)

gold = json.loads(gzip.decompress(GOLD.read_bytes()))
assert gold['version'] == 1 and set(gold['scenes']) == set(SCENES)
bad, fix = [], {}
for name, got in made:
    rec = gold['scenes'][name]
    assert rec['config'] == SCENES[name][0] and rec['plug'] == SCENES[name][1], 'the record of %s was made with another config' % name
    want = {k: gold['texts'][d] for k, d in rec['tasks'].items()}
    assert len(want) >= 100, 'the record of %s is too small' % name
    bad += ['%s / %s' % (name, x) for x in differ(want, got)]
    fix[name] = [t for k, t in want.items() if re.fullmatch(r'S\d+fix', k)]        # the fix sessions
# the record itself holds what it is there for: the words of a key that is on, and none of them where no key is
assert fix['plain'] and all('DATA FIXED:' not in t for t in fix['plain']), 'the plain scene has no fix session, or one with the words of the data'
assert fix['shots'] and all('DATA FIXED:' in t for t in fix['shots']) and fix['take'] and all('DATA FIXED:' in t for t in fix['take'])
assert not bad, '%d texts are not the base\'s:\n%s' % (len(bad), '\n'.join(bad[:12]))
print('PASS')
