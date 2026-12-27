# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The one-tool mode on a JOINED tree (it needs checks/intake.py, a program of another part: this part alone has none): the reason
`intake` gives for a judge of a close look whom the vote did not follow speaks of model families ("the vote of
the close look raises an element when a majority of one family rejects it, ..."), and a run of one tool must not
say that sentence: it has two panels of one model.

Each mode (both, codex, claude) in a process of its own:
  the look      one shot, one element, six stand-in judges of whom ONE rejects (pilots.close_look by fakes, the
                helper and the case `fine` of port_pm2_rules.py): level none. The run: both = a folder this test
                binds, no stamp; one tool = that folder with config and stamp of a run pool/mkrun.py makes on a
                made-up site of that tool (_port_pm2.bound), `intake` and `closure` in the config it is given.
  intake        intake.Intake(ns)._looks, the door the scheduler calls after an election and after a fix, with
                the scheduler's names handed over BY THIS TEST (RUN, CFG, log, NOW, C), as the loop's own
                tests/more/intake_unit.py does: ONE item, left, signed `intake`, class bounds.
  both          `why` and `open_reason.detail` hold the phrase as intake's program has it, the ledger carries
                nothing of onemodel, report.py prints the sentence as it is; with a file that is no stamp in the
                run the report prints it in the words of onemodel.UNSAID and that line matches FAMILY no more.
  codex/claude  `why` and `open_reason.detail` name the one model and its panel ("a majority of one panel of
                Codex judges rejects it") and match FAMILY no more; the ledger's top says who judged; report.py
                prints that sentence; no printed line and nothing in report.json says "one family".
The parent holds that the sentence of the three runs differs in that phrase alone.

Lines FACT are printed before anything is held, so a tree without the cure still says what its run wrote (and
fails): `item` and `report` are digests of what a run of both wrote and printed, the same with and without the
cure.

What this does not show: the scheduler calling the door in a run; the other reasons intake gives (none speaks of
families: port_pm2_report.py reads every literal of the programs); the item's own text ("N of M judges of codex
rejected it: ..."), which names a panel by its seat name and holds what the judges wrote, and is not reworded.
No session, no Blender.   python3 port_pm2_intake.py TREE"""
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'core'))
import _port_pm2 as P  # noqa: E402

# the pattern of the scan of port_pm2_report.py, letter for letter
FAMILY = re.compile(r'famil|both models|cross-model|two models|between models|either model|each model|other model|all models|every model|'
                    r'both tools|two tools|either tool|codex and claude|claude and codex', re.I)
OLD = 'a majority of one family rejects it'           # the phrase of intake's sentence, as onemodel.WORDS must hold it
ONE = 'a majority of one panel of %s judges rejects it'
UNKNOWN = 'a majority of one seat group rejects it (mode not known)'

if len(sys.argv) < 3:
    tree = Path(sys.argv[1]).resolve()
    got = P.each(__file__, tree, P.MODES)
    both = got['both']['why']
    assert both.count(OLD) == 1, both
    for m in ('codex', 'claude'):
        new = ONE % P.NAMES[m]
        assert got[m]['why'].count(new) == 1 and got[m]['why'].replace(new, OLD) == both, \
            'the reason of the run of %s differs from the reason of a run of both in more than the phrase:\n  %s\n  %s' % (m, got[m]['why'], both)
    assert all(got[m]['printed'] >= 1 for m in P.MODES), got
    print('port_pm2_intake ok: the reason intake gives for a judge of a close look whom the vote did not follow (one item, left, class bounds, signed '
          'intake; its `why` and its `open_reason.detail`) says "%s" in a run of both, where the ledger carries nothing of onemodel and the report prints '
          'it as it is (%d line(s)); with a file that is no stamp the report prints "%s"; in a run of codex and of claude it says "%s" / "%s", matches '
          'the pattern of the scan no more, and the report prints it (%d, %d line(s)) and says "one family" nowhere; the three reasons differ in that '
          'phrase alone. The door was called by this test with the scheduler\'s names handed over. %s'
          % (OLD, got['both']['printed'], UNKNOWN, ONE % 'Codex', ONE % 'Claude', got['codex']['printed'], got['claude']['printed'], P.bound_all(got)), flush=True)
    sys.exit(0)

MODE = sys.argv[2]
from fixture import *  # noqa: E402,F401,F403
sys.path.insert(0, str(tree / 'kit' / 'animatic'))
import closure  # noqa: E402
import intake  # noqa: E402
import onemodel  # noqa: E402
import pilots  # noqa: E402
import siteconf  # noqa: E402

one = MODE if MODE != 'both' else None
out, BOUND = dict(mode=MODE), []
digest = lambda x: hashlib.sha256(json.dumps(x, sort_keys=True).replace(str(root.resolve()), 'ROOT').replace(str(root), 'ROOT').encode()).hexdigest()[:16]  # noqa: E731


def fact(name, value):
    print('FACT %s: %s' % (name, json.dumps(value, sort_keys=True, default=str)), flush=True)


# ---------------------------------------------------------------- the look: six seats, one rejects, nobody is followed
r, seen, text, d, state, lock_out = P.look(lib, root, 'fine', dict(codex0=P.P, codex1=P.P, codex2=('fail', ['grip']), claude0=P.P, claude1=P.P, claude2=P.P),
                                           dict(intake=True, closure='act'), MODE, made=lambda x: BOUND.extend(P.bound(tree, root, x, MODE)))
cfg = json.loads((r / 'config.json').read_text())
tag = state['tag']
look = pilots.load(r)['looks'][tag]
rows = list(intake.dissent_rows(look, tag))
heard = []
ns = dict(RUN=r, CFG=cfg, log=lambda *a: heard.append(' '.join(str(x) for x in a)), NOW=dict(stage='4-shots'), C=lib.C)
made = intake.Intake(ns)._looks('S1', tag, {}, None)
items = [x for x in closure.items(r) if x.get('by') == intake.BY]
it = items[0] if items else {}
why, reason = it.get('why') or '', it.get('open_reason') or {}
fact('config', {k: cfg.get(k) for k in ('intake', 'closure', 'models', 'no_codex', 'fable')})
fact('look', dict(level=d['close']['S1']['t0']['level'], seats=sorted(seen), tag=tag, dissent_rows=len(rows)))
fact('why', why)
fact('detail', reason.get('detail'))
fact('the table has the phrase', OLD in [old for old, _ in onemodel.WORDS])
if not one:
    fact('item', digest({k: it.get(k) for k in ('id', 'text', 'state', 'by', 'why', 'open_reason', 'kind', 'question', 'version')}))

env = dict(os.environ, C2V_SITE=str(root / 'no' / 'site.json'))


def report():
    """report.py on the run as it is now: (its printed lines, report.json)."""
    p = subprocess.run([sys.executable, str(tree / 'report.py'), str(r)], capture_output=True, text=True, timeout=120, env=env, cwd=str(root))
    assert p.returncode == 0 and 'Traceback' not in p.stderr, 'report.py ended with %s:\n%s\n%s' % (p.returncode, p.stdout[-800:], p.stderr[-1500:])
    return p.stdout.split('\n'), json.loads((r / 'report.json').read_text())


lines, rep = report()
flat = json.dumps(rep, sort_keys=True)
fact('printed lines that hold the reason', [x[:300] for x in lines if OLD in x or 'a majority of one panel' in x])
if not one:
    fact('report', digest(lines))

# ---------------------------------------------------------------- held
assert cfg.get('intake') is True and cfg.get('closure') == 'act', 'the run does not hold the two keys it was given: %s' % cfg
assert d['close']['S1']['t0']['level'] == 'none' and len(seen) == 6 and len(rows) == 1, (d['close']['S1']['t0'], seen, rows)
assert made == 1 and len(items) == 1, 'intake did not make ONE item for the judge the vote did not follow: %s, %s' % (made, heard)
assert (it['state'], it['by'], reason.get('class')) == ('left', 'intake', 'bounds') and reason.get('detail') == why and reason.get('margin'), it
if one:
    NEW = ONE % P.NAMES[one]
    assert NEW == onemodel.say(OLD, one), 'onemodel.WORDS does not put %r in the place of %r' % (NEW, OLD)
    assert why.count(NEW) == 1 and OLD not in why and not FAMILY.search(why), \
        'in a run of %s the reason intake gives for an outvoted judge speaks of model families: %r' % (one, why)
    P.marked(closure.load(r)['judged_by'], one)
    held = [x for x in lines if NEW in x]
    assert held and not any(FAMILY.search(x) for x in held), 'report.py does not print the reason of the one-model run as the ledger has it: %s' % lines
    assert not any('one family' in x for x in lines) and 'one family' not in flat and NEW in flat, [x for x in lines if 'one family' in x]
else:
    assert OLD in [old for old, _ in onemodel.WORDS], 'onemodel.WORDS has not the phrase %r of intake\'s sentence' % OLD
    assert why.count(OLD) == 1 and 'panel' not in why and FAMILY.search(why), why
    assert not P.found(closure.load(r)) and 'judged_by' not in rep, (P.found(closure.load(r)), sorted(rep))
    held = [x for x in lines if OLD in x]
    assert held and OLD in flat, 'report.py does not print the reason of a run of both as the ledger has it: %s' % lines
    assert not (r / siteconf.MADE).exists()
    (r / siteconf.MADE).write_bytes(b'{')              # a file that is no stamp: the report cannot know the mode of the run
    lines2, _ = report()
    said = [x for x in lines2 if UNKNOWN in x]
    assert len(said) == len(held) and not any(OLD in x for x in lines2) and not any(FAMILY.search(x) for x in said), \
        'a report that does not know the mode printed the reason otherwise than in the words of onemodel.UNSAID: %s' % [x for x in lines2 if 'majority' in x]
    assert onemodel.unsaid(OLD) == UNKNOWN
    (r / siteconf.MADE).unlink()
    assert report() == (lines, rep), 'the report is not what it was once the file is gone'
out.update(why=why, printed=len(held))
print('%s: the reason says %r; %d printed line(s) of the report hold it' % (MODE, (NEW if one else OLD), len(held)), flush=True)
line, out['bound'] = P.bound_said(MODE, BOUND)
print(line, flush=True)
print('OUT ' + json.dumps(out, sort_keys=True))
