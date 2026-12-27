# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""`late_fix` beside the sound that is made after the picture (`sound` "follow") is refused at the scheduler's start
(late.validate, late.FOLLOW).

With `sound` "follow" the sound of a scene is made from inputs that are frozen once, when the farm opens: each
shot's version with its events and its stills. A late round of kind (b) (config `late_fix`) can keep ANOTHER
version of a shot after the farm, and nothing makes the sound again: the film would show one version of the shot
and sound as the other. Until something makes that sound again, the two keys are not taken together
(docs/CONFIG.md, `late_fix`: "Not in a run with `sound` "follow" either: the scheduler's start refuses the two
together"): the start refuses the pair with one sentence that names both keys and the reason, and nothing is made.

  by value    late.validate() with the pair, with `late_rounds` set, at 0 and absent: ValueError, the sentence is
              late.FOLLOW. Accepted: `late_fix` alone and beside `sound` "ambience"; `sound` "follow" alone, beside
              `late_rounds` without `late_fix` (a round of kind (a) renders frames of the SAME version again) and
              beside `late_fix` false or absent; no key at all. With the closing standard on as well the start is
              refused too (by one of the two sentences).
  pair        a whole start with both keys and `late_rounds`: refused; no round, no farm, no film, no input of
              the sound
  pair_bare   the same with `late_rounds` absent: the pair is refused whether or not a round could be made

Not run here: a whole scene with `late_rounds` and `sound` "follow" without `late_fix` (by value above; the late
round's scenes are late_fix_scene.py's and the sound's are sound_stage.py's, each with its own stand-ins).

    python late_sound_pair.py TREE        exit 0 = pass
"""
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
here = Path(__file__).resolve().parent
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402,F401
import late  # noqa: E402

# ---------------------------------------------------------------- by value: what the start's check takes and refuses
START = 'late_fix cannot be on in a run with sound "follow"'
for more in (dict(late_rounds=1), dict(late_rounds=2, late_min=40), dict(late_rounds=0), {}):
    try:
        late.validate(dict(more, late_fix=True, sound='follow'))
    except ValueError as e:
        said = str(e)
    else:
        raise AssertionError(('accepted late_fix beside sound "follow"', more))
    assert said == late.FOLLOW and said.startswith(START + ': '), said
    assert 'late_fix' in said and 'sound "follow"' in said and 'version' in said and 'again' in said, ('both keys and the reason, in one sentence', said)
assert len('invalid config: ' + late.FOLLOW) <= 300, 'the sentence fits the 300 letters a scene\'s last lines keep of a reason'
for fine in (dict(late_fix=True), dict(late_fix=True, sound='ambience'), dict(sound='follow'), dict(late_fix=False, sound='follow'), dict(late_fix=None, sound='follow'),
             dict(sound='ambience'), {}):
    for more in (dict(late_rounds=1), dict(late_rounds=0), {}):
        assert late.validate(dict(more, **fine)) is None, ('each key alone, late_fix false or absent beside the late sound, late_fix beside the first sound: accepted', fine, more)
for mode in ('report', 'act'):
    try:
        late.validate(dict(late_rounds=1, late_fix=True, sound='follow', closure_standard=mode))
    except ValueError as e:
        assert str(e) in (late.PAIR % (mode,), late.FOLLOW), ('one of the two sentences', str(e))
    else:
        raise AssertionError(('accepted late_fix beside sound "follow" and the closing standard', mode))
print('by value: late_fix beside sound "follow" is refused with or without late_rounds; the sentence names both keys and the reason (%d letters); each key alone, '
      'late_rounds beside sound "follow" without late_fix, late_fix false or absent, and late_fix beside sound "ambience" are accepted' % len(late.FOLLOW))

# ---------------------------------------------------------------- whole starts
root = Path(tempfile.mkdtemp(prefix='late_sound_pair-'))
CONFIG = dict(qc_act='act', qc_wait_min=2, qc_again_min=1, late_rounds=1, late_gpu_h=1, late_min=10, late_wait_min=1)
if c2vtree.has('take.py', tree):
    CONFIG['take_from'] = 12


def scene(tag, config):
    r = root / tag
    env = dict(os.environ, CASE='healthy', PLUG=str(here / '_late_plug.py'), CONFIG=json.dumps(config))
    for k in ('KILL', 'QCACT_LATE', 'QCACT_HELD', 'SIZE', 'LATE_PLAY', 'LATE_KILL', 'LATE_SPAN', 'LATE_FIX', 'LATE_WRITE', 'LATE_STEP', 'LATE_SEAT', 'LATE_STEP6', 'LATE_TWIN', 'LATE_TWO', 'LATE_LONG',
              'LATE_BARE', 'LATE_BACK'):
        env.pop(k, None)
    p = subprocess.run([sys.executable, '-Bu', str(here / '_scene.py'), str(tree), str(r)], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=800)
    return r, p.returncode, p.stdout


PLAYS = dict(
    pair=dict(CONFIG, late_fix=True, sound='follow', farm_frames=None),
    pair_bare={k: v for k, v in dict(CONFIG, late_fix=True, sound='follow', farm_frames=None).items() if k == 'late_fix' or not k.startswith('late_')})
with ThreadPoolExecutor(2) as pool:
    RES = dict(zip(PLAYS, pool.map(lambda kv: scene(kv[0], kv[1]), PLAYS.items())))
for tag in PLAYS:
    r, rc, out = RES[tag]
    assert rc != 0 and START in out, (tag, 'the start refuses the two keys together, by name', rc, out[-1500:])
    assert 'version' in out.split(START, 1)[1][:260], (tag, 'the reason is in the sentence', out[-1500:])
    assert not (r / 'late').exists() and not (r / 'stage' / '6-farm.json').exists() and not (r / 'stage' / '7-film.json').exists() and not (r / 'soundlane').exists(), \
        (tag, 'nothing is made: no round, no farm, no film, no input of the sound')
    made = sorted(p.name for p in (r / 'stage').glob('*.json'))
    print('%s: the scheduler\'s start refused late_fix beside sound "follow" (rc %d); no round, no farm, no film, no input of the sound; in the run: stage records %s, '
          '%d task(s), %d frame(s); the whole sentence in its lines: %s' % (tag, rc, made, len(list((r / 'tasks').glob('*.json'))), len(list((r / 'farm').glob('out/*.png'))),
                                                                           late.FOLLOW in out))
assert 'late_rounds' not in PLAYS['pair_bare'] and PLAYS['pair_bare']['late_fix'] is True and PLAYS['pair_bare']['sound'] == 'follow', PLAYS['pair_bare']
print('PASS')
