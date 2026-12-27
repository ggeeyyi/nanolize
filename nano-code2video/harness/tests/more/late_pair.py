# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""`late_fix` beside the closing standard is refused at the scheduler's start (late.validate, late.PAIR).

After a late round keeps a new version of a shot (kind (b), config `late_fix`), the film is cut from that version
while the record of stage 5-fix still names the earlier one. The closing standard (config `closure_standard`
"report" or "act") reads that record: it would count closings that were asked of the earlier version for the one
the film shows. Until that record is carried on, the two keys are not taken together: the start refuses the pair
with one sentence that names both keys and the reason, and nothing is made.

  by value      late.validate() with the pair, for "report" and "act", with `late_rounds` set, at 0 and absent:
                ValueError, the sentence is late.PAIR with the standard's value. Each key alone, `late_fix` false or
                absent beside the standard, the standard "off" beside `late_fix`, and no key at all: accepted.
  pair_report   a whole start with both keys (`closure_standard` "report"): refused, no round, no farm
  pair_act      the same with "act"
  pair_bare     the same with `late_rounds` absent: the pair is refused whether or not a round could be made
  fix_alone     `late_fix` without the standard: the scene starts and comes to its film, as before

The same across starts (Late.validate, late.HELD): the run's own record is read beside the keys. A run that HOLDS a
round of kind (b) that was kept, or one that is not closed yet (a start would finish it, and it can end kept), is
not started with the closing standard on, whatever `late_fix` says now.

  by value      on made-up run folders: a kept round of kind (b), and one not closed (planned, authored, rendering,
                decided): refused for "report" and "act", with the sentence late.HELD. A round of kind (b) that was
                put back or not made, rounds of kind (a), a run without rounds: accepted. Without the closing
                standard the run's journals are not opened at all (the run handed over fails when it is touched).
  swap          a whole scene with `late_fix` whose second round, the author's, is kept; then the run's config is
                written again as an operator would, `late_fix` out and `closure_standard` "act" in, and the
                scheduler is started again: refused, and the ledger, every stage record, the rounds' journals and
                the farm's plan are byte for byte as before that start
  swap_keep     the same with `late_fix` left in: refused with the sentence of the pair (late.PAIR), the same bytes

Not run here: a whole start with `closure_standard` and `late_rounds` and without `late_fix` in a run that holds no
round (by value above; the standard alone in a whole scene is closing_scene.py's, which has no key of the late
round). NOT refused, and not played here: `late_fix` put into a run that ENDED under `closure_standard` with the
standard taken out (a late round in a scene that has ended).

    python late_pair.py TREE        exit 0 = pass
"""
import hashlib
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
START = 'late_fix cannot be on in a run with closure_standard'
for mode in ('report', 'act'):
    for more in (dict(late_rounds=1), dict(late_rounds=2, late_min=40), dict(late_rounds=0), {}):
        try:
            late.validate(dict(more, late_fix=True, closure_standard=mode))
        except ValueError as e:
            said = str(e)
        else:
            raise AssertionError(('accepted late_fix beside closure_standard', mode, more))
        assert said == late.PAIR % (mode,) and said.startswith('%s %r: ' % (START, mode)), said
        assert 'late_fix' in said and 'closure_standard' in said and 'stage 5-fix' in said and 'earlier' in said, ('both keys and the reason, in one sentence', said)
assert len('invalid config: ' + late.PAIR % ('report',)) <= 300, 'the sentence fits the 300 letters a scene\'s last lines keep of a reason'
for fine in (dict(late_fix=True), dict(late_fix=True, closure_standard='off'), dict(late_fix=False, closure_standard='report'), dict(late_fix=False, closure_standard='act'),
             dict(late_fix=None, closure_standard='act'), dict(closure_standard='report'), dict(closure_standard='act'), dict(closure_standard='off'), {}):
    for more in (dict(late_rounds=1), dict(late_rounds=0), {}):
        assert late.validate(dict(more, **fine)) is None, ('each key alone, late_fix false or absent, the standard off: accepted', fine, more)
print('by value: late_fix beside closure_standard "report" or "act" is refused with or without late_rounds; the sentence names both keys and the reason '
      '(%d letters); each key alone, late_fix false or absent beside the standard, and the standard off are accepted' % len(late.PAIR % ('report',)))

# ---------------------------------------------------------------- by value: the run's own record beside the keys
root = Path(tempfile.mkdtemp(prefix='late_pair-'))


class Opened(Exception):
    pass


class Shut:
    """A run that must not be opened: whatever is asked of it fails."""

    def __getattr__(self, k):
        raise Opened(k)

    def __truediv__(self, k):
        raise Opened(k)


def start(cfg, run):
    """What Late.validate() says of this config in this run: None, the sentence of its ValueError, or Opened."""
    try:
        return late.Late(dict(CFG=cfg, RUN=run)).validate()
    except ValueError as e:
        return str(e)
    except Opened as e:
        return e


def held(tag, *journals):
    """A made-up run folder with these journals of late rounds, in order."""
    run = root / 'byvalue' / tag
    run.mkdir(parents=True)
    for k, j in enumerate(journals, 1):
        (run / 'late' / ('r%d' % k)).mkdir(parents=True)
        (run / 'late' / ('r%d' % k) / 'round.json').write_text(json.dumps(dict(j, k=k)))
    return run


A_BACK, A_KEPT, A_OPEN = (dict(kind='a', frames=[2006], state='closed', verdict='put back'), dict(kind='a', frames=[2006], state='closed', verdict='kept'),
                          dict(kind='a', frames=[2006], state='rendering'))
B_KEPT, B_BACK, B_NONE = (dict(kind='b', shot='S2', author='S2fix3', state='closed', verdict=v) for v in ('kept', 'put back', 'not made'))
for cfg in ({}, dict(late_rounds=2), dict(late_fix=True), dict(late_rounds=2, late_fix=True), dict(closure_standard='off'), dict(late_rounds=2, late_fix=True, closure_standard='off')):
    assert start(cfg, Shut()) is None, ('without the closing standard the run\'s journals are not opened: nothing is asked of the run', cfg, start(cfg, Shut()))
assert isinstance(start(dict(closure_standard='act'), Shut()), Opened), 'with the closing standard on the run is read (the row above can fail)'
HOLDS = 'cannot be on in a run that holds late round'
kept = held('kept', A_BACK, B_KEPT)
for mode in ('report', 'act'):
    for more in ({}, dict(late_rounds=2), dict(late_rounds=2, late_fix=False), dict(late_rounds=0)):
        said = start(dict(more, closure_standard=mode), kept)
        assert said == late.HELD % (mode, 2, 'S2', 'kept') and said.startswith('closure_standard %r %s 2 of kind (b) (shot S2, kept): ' % (mode, HOLDS)), \
            ('a run that holds a kept round of kind (b) is not started with the closing standard on, whatever late_fix says now', mode, more, said)
        assert 'stage 5-fix' in said and 'earlier' in said and len('invalid config: ' + said) <= 300, ('the reason, within the 300 letters a scene\'s last lines keep', said)
    assert start(dict(late_rounds=2, late_fix=True, closure_standard=mode), kept) == late.PAIR % (mode,), 'with late_fix still on, the sentence of the pair comes first'
for state in ('planned', 'authored', 'rendering', 'decided'):
    run = held('open_' + state, A_BACK, dict(kind='b', shot='S2', author='S2fix3', state=state))
    said = start(dict(late_rounds=2, closure_standard='act'), run)
    assert said == late.HELD % ('act', 2, 'S2', 'not closed: ' + state), ('a round of kind (b) that is not closed can still end kept: refused too', state, said)
    assert len('invalid config: ' + said) <= 300, said
for tag, journals in (('back', (A_BACK, B_BACK)), ('none', (A_BACK, B_NONE)), ('back_none', (B_BACK, B_NONE))):
    for mode in ('report', 'act'):
        assert start(dict(late_rounds=2, closure_standard=mode), held('%s_%s' % (tag, mode), *journals)) is None, \
            ('a round of kind (b) that was put back or not made left the shot in the version stage 5-fix names: accepted', tag, mode)
for tag, journals in (('a_kept', (A_KEPT,)), ('a_open', (A_OPEN,)), ('a_two', (A_BACK, A_KEPT))):
    assert start(dict(late_rounds=2, closure_standard='act'), held(tag, *journals)) is None, ('rounds of kind (a) make no new version: accepted', tag)
assert start(dict(late_rounds=2, closure_standard='act'), held('no_rounds')) is None and start(dict(closure_standard='report'), root / 'byvalue' / 'no_run') is None, \
    'a run that holds no round is started with the standard as before'
assert start(dict(closure_standard='act'), held('b_then_a', B_KEPT, A_KEPT)) == late.HELD % ('act', 1, 'S2', 'kept'), 'a kept round of kind (b) is held whatever came after it'
assert start(dict(late_rounds=2, late_fix=True), kept) is None, 'without the standard the run that kept an author round is started as before'
print('by value, the run\'s own record: with closure_standard "report" or "act" a run that holds a round of kind (b) that was kept, or one not closed (planned, authored, '
      'rendering, decided), is refused whatever late_fix says (%d letters); put back, not made, kind (a) and no round are accepted; without the standard the '
      'journals are not opened' % len(late.HELD % ('report', 2, 'S2', 'kept')))

# ---------------------------------------------------------------- whole starts
LOOK = dict(film_look='none', film_look_margin_gb=0)
CONFIG = dict(qc_act='act', qc_wait_min=2, qc_again_min=1, late_rounds=1, late_gpu_h=1, late_min=10, late_wait_min=1)
if c2vtree.has('take.py', tree):
    CONFIG['take_from'] = 12


def scene(tag, config, **more):
    r = root / tag
    env = dict(os.environ, CASE='healthy', PLUG=str(here / '_late_plug.py'), CONFIG=json.dumps(config))
    for k in ('KILL', 'QCACT_LATE', 'QCACT_HELD', 'SIZE', 'LATE_PLAY', 'LATE_KILL', 'LATE_SPAN', 'LATE_FIX', 'LATE_WRITE', 'LATE_STEP', 'LATE_SEAT', 'LATE_STEP6', 'LATE_TWIN', 'LATE_TWO', 'LATE_LONG',
              'LATE_BARE', 'LATE_BACK'):
        env.pop(k, None)
    env.update(more)
    p = subprocess.run([sys.executable, '-Bu', str(here / '_scene.py'), str(tree), str(r)], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=800)
    return r, p.returncode, p.stdout


FIX = dict({k: v for k, v in CONFIG.items() if k == 'take_from'}, look_pass=False, qc_act='act', qc_wait_min=2, qc_again_min=1, late_rounds=2, late_fix=True, late_gpu_h=1,
           late_min=90, late_wait_min=1)      # the config of late_fix_scene.py's scene `fixed`


def record(r):
    """What a refused start must leave as it is, by the bytes: the ledger, every stage record, the rounds' journals, the farm's plan."""
    files = [r / 'findings.json', r / 'farm' / 'plan.json'] + sorted((r / 'stage').glob('*.json')) + sorted((r / 'late').glob('r*/round.json'))
    return {str(p.relative_to(r)): hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None for p in files}


def swap(tag, change):
    """A scene with late_fix whose second round, the author's, is kept (the play of late_fix_scene's `fixed`); the run's config written again as
    `change` makes it; the scheduler started again. (the run, both exit codes, both outputs, the record before and after the second start, the delivery's bytes)"""
    r, rc1, out1 = scene(tag, dict(FIX, **LOOK), LATE_PLAY='same', LATE_FIX='cured')
    if rc1 != 0:
        return r, (rc1, None), (out1, ''), None, None, None
    before, film = record(r), (r / 'film' / 'delivery.json').read_bytes() if (r / 'film' / 'delivery.json').is_file() else None
    cfg = json.loads((r / 'config.json').read_text())
    (r / 'config.json').write_text(json.dumps(change(dict(cfg))))
    _, rc2, out2 = scene(tag, {}, LATE_PLAY='same', LATE_FIX='cured')
    return r, (rc1, rc2), (out1, out2), before, record(r), film == ((r / 'film' / 'delivery.json').read_bytes() if (r / 'film' / 'delivery.json').is_file() else None)


def out_in(cfg):
    cfg.pop('late_fix')
    return dict(cfg, closure_standard='act')


PLAYS = dict(
    pair_report=(dict(CONFIG, late_fix=True, closure_standard='report', **LOOK), dict(LATE_PLAY='cured')),
    pair_act=(dict(CONFIG, late_fix=True, closure_standard='act', **LOOK), dict(LATE_PLAY='cured')),
    pair_bare=({k: v for k, v in dict(CONFIG, late_fix=True, closure_standard='report', **LOOK).items() if k == 'late_fix' or not k.startswith('late_')}, {}),
    fix_alone=(dict(CONFIG, late_fix=True, **LOOK), dict(LATE_PLAY='cured')))
with ThreadPoolExecutor(6) as pool:
    SWAP = dict(swap=pool.submit(swap, 'swap', out_in), swap_keep=pool.submit(swap, 'swap_keep', lambda cfg: dict(cfg, closure_standard='act')))
    RES = dict(zip(PLAYS, pool.map(lambda kv: scene(kv[0], kv[1][0], **kv[1][1]), PLAYS.items())))
    SWAP = {tag: f.result() for tag, f in SWAP.items()}

for tag, mode in (('pair_report', 'report'), ('pair_act', 'act'), ('pair_bare', 'report')):
    r, rc, out = RES[tag]
    assert rc != 0 and START in out, (tag, 'the start refuses the two keys together, by name', rc, out[-1500:])
    assert mode in out.split(START, 1)[1][:12] and 'stage 5-fix' in out.split(START, 1)[1][:260], (tag, 'the standard\'s value and the reason are in the sentence', out[-1500:])
    assert not (r / 'late').exists() and not (r / 'stage' / '6-farm.json').exists() and not (r / 'stage' / '7-film.json').exists(), (tag, 'nothing is made: no round, no farm, no film')
    made = sorted(p.name for p in (r / 'stage').glob('*.json'))
    print('%s: the scheduler\'s start refused late_fix beside closure_standard "%s" (rc %d); no round, no farm, no film; in the run: stage records %s, %d task(s), %d frame(s); '
          'the whole sentence in its lines: %s' % (tag, mode, rc, made, len(list((r / 'tasks').glob('*.json'))), len(list((r / 'farm').glob('out/*.png'))), late.PAIR % (mode,) in out))
assert 'late_rounds' not in PLAYS['pair_bare'][0] and PLAYS['pair_bare'][0]['late_fix'] is True, PLAYS['pair_bare'][0]

r, rc, out = RES['fix_alone']
assert rc == 0 and (r / 'stage' / '7-film.json').exists() and START not in out, ('late_fix without the standard starts and comes to its film, as before', rc, out[-1500:])
cfg = json.loads((r / 'config.json').read_text())
assert cfg.get('late_fix') is True and cfg.get('closure_standard', 'off') == 'off', {k: cfg.get(k) for k in ('late_fix', 'closure_standard')}
print('fix_alone: late_fix without closure_standard: the scene started and came to its film (rc 0)')

# ---------------------------------------------------------------- the same across starts: a run that kept an author round, its config written again
for tag, want in (('swap', late.HELD % ('act', 2, 'S2', 'kept')), ('swap_keep', late.PAIR % ('act',))):
    r, (rc1, rc2), (out1, out2), before, after, film = SWAP[tag]
    assert rc1 == 0 and (r / 'stage' / '7-film.json').exists(), (tag, 'the first start comes to its film', rc1, out1[-3000:])
    rounds = [json.loads(p.read_text()) for p in sorted((r / 'late').glob('r*/round.json'))]
    assert [(j.get('kind'), j.get('state'), j.get('verdict')) for j in rounds] == [('a', 'closed', 'put back'), ('b', 'closed', 'kept')] and rounds[1].get('shot') == 'S2', \
        (tag, 'the first start kept a round of kind (b) for S2', [(j.get('kind'), j.get('state'), j.get('verdict'), j.get('shot')) for j in rounds])
    cfg = json.loads((r / 'config.json').read_text())
    assert cfg.get('closure_standard') == 'act' and cfg.get('late_rounds') == 2 and cfg.get('late_fix') == (True if tag == 'swap_keep' else None), \
        (tag, 'the config the second start read', {k: cfg.get(k) for k in ('late_fix', 'late_rounds', 'closure_standard')})
    assert rc2 not in (0, None) and want in out2, (tag, 'the second start is refused with the sentence', rc2, want, out2[-3000:])
    assert before == after and all(before.values()) and 'findings.json' in before and 'stage/7-film.json' in before and 'late/r2/round.json' in before, \
        (tag, 'the ledger, every stage record, the rounds\' journals and the farm\'s plan are byte for byte as before the refused start',
         sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k)), sorted(k for k, v in before.items() if not v))
    print('%s: a scene with late_fix kept round 2 (kind (b), shot S2); the config written again (late_fix %s, closure_standard "act"); the next start is refused (rc %d): %s; '
          '%d files (the ledger, %d stage records, %d journals, the farm\'s plan) byte for byte as before it; the delivery record the same bytes: %s'
          % (tag, 'left in' if tag == 'swap_keep' else 'taken out', rc2, want[:70] + '...', len(before), len([k for k in before if k.startswith('stage/')]),
             len([k for k in before if k.startswith('late/')]), film))
print('PASS')
