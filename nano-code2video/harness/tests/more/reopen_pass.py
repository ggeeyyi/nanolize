# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""A pass over the whole set that WINS its vote, and then a reopen round (lanework/reopen.py), with the dependency
record where the tree has it (common/deps.py of another package; config `deps`).

When a pass wins, the scheduler copies the winner's module into the set and writes the note set/LAYERS.md: its own
words and the winner's notes (sched.layer_vote). There it tells the record from what it put the note together
(deps.assembled: ONE call where the file is written; with the key off, and in a tree without the module, nothing is
called). Without that call the set holds a file nobody is known to have made: the record can only assume that every
task of the stage that ended before it may be behind it, the film MAY then be made of their work (use `film?`), and
a round asks again authors whose work goes on in no film (candidates that were not elected).

Whole scenes with stand-in sessions (_scene.py, _reopen_scene.py), side by side.
  plain     no pass wins (the seats of the two votes are split): who a round asks, as the reference
  passwins  the surface pass wins (REOPEN_CASE passwins): its module and the note lie in the set. The record says
            from what the note was made (the winner's module and its notes, with the bytes of the note as it lies
            in the set), and the set holds no file nobody is known to have made. The round asks exactly the authors
            of the plain scene and the author of the pass, whose work now goes on through the set (use `film`);
            nobody is asked of whose work the film only MAY be made; every candidate that was not elected stays not
            asked, each held against the files (_reopen.who_goes_on); the round is kept, the gate before the farm
            passes and names nobody the round did not ask, and the round asked nobody the gate does not name
  passboth  the surface pass and the motion pass win (passwins motionwins): the note is written in two steps and
            the record's line for it is the one of the last step (both winners, the bytes of the whole note); the
            round asks the authors of the plain scene and the authors of the two passes
  off       the surface pass wins in a run without config `deps`: the note is written, no record is
In a tree without the module only passwins and passboth, without the key: the note is written, the scene ends with
the round kept, and nothing of a record is written."""
import json

from _revise import tree, root, rj
from _reopen import scenes, ended, st, going, journal, who_goes_on, last_line

import c2vtree  # noqa: E402,F401
import reopen   # noqa: E402

real = (tree / 'common' / 'deps.py').exists()
base = root('reopen_pass')
ONE = dict(reopen_rounds=1)
ON = dict(ONE, deps=True) if real else ONE
JOBS = dict(passwins=dict(config=ON, case='passwins'), passboth=dict(config=ON, case='passwins motionwins'))
if real:
    JOBS.update(plain=dict(config=ON), off=dict(config=ONE, case='passwins'))
WON = dict(plain={}, passwins=dict(surface='sf1'), passboth=dict(surface='sf1', motion='mo1'), off=dict(surface='sf1'))
NOTES = dict(surface='SURFNOTES.md', motion='MOTIONNOTES.md')
got = scenes({n: (base / n, kw) for n, kw in JOBS.items()}, width=4)
for n in JOBS:
    ended(base / n, *got[n])
print('%d scenes ended' % len(JOBS), flush=True)


def passes(n):
    """What the votes of the passes left in the set of scene n: ({kind: the pass that won}, every pass that did not),
    held against the files of the set."""
    run = base / n
    layers = st(run, '4-shots')['layers']
    won = {kind: r['winner'] for kind, r in sorted(layers.items()) if r.get('winner')}
    print('%s: the passes: %s' % (n, json.dumps({kind: dict(winner=r.get('winner'), dropped=r.get('dropped'), votes=r.get('votes')) for kind, r in sorted(layers.items())})), flush=True)
    assert sorted(layers) == ['motion', 'surface'] and all(r['candidates'] for r in layers.values()), (n, 'this scene has no pass of one of the two kinds: it does not test that', layers)
    assert won == WON[n], (n, 'the votes of the passes did not end as the scene asks', layers)
    note = run / 'set' / 'LAYERS.md'
    assert note.is_file() == bool(won), (n, won)
    for kind, tag in won.items():
        out = run / 's' / tag / 'work' / 'out'
        assert (run / 'set' / (kind + '.py')).read_bytes() == (out / (kind + '.py')).read_bytes(), (n, 'the module of the pass that won is not in the set', kind, tag)
        assert 'session %s)' % tag in note.read_text() and (out / NOTES[kind]).read_text().strip() in note.read_text(), (n, kind, tag, note.read_text())
    return won, sorted('task:' + t for r in layers.values() for t in r['candidates'] if t != r.get('winner'))


def kept(n):
    """The last round of scene n, which was kept, and the versions that go on."""
    run = base / n
    tr = st(run, '5-reopen')['trials'][-1]
    print('%s: the scene\'s last line: %s' % (n, json.dumps(last_line(run))), flush=True)
    assert tr['kept'] is True, (n, tr.get('why'))
    return tr, going(run)


if not real:
    for n in JOBS:
        won, _ = passes(n)
        kept(n)
        assert not (base / n / 'deps').exists(), (n, 'a tree without the module wrote a record')
    print('this tree has no common/deps.py: the pass wins, the note is written, the round is kept, no record is written; what the record says was not run')
    print('reopen_pass ok')
    raise SystemExit(0)
import deps  # noqa: E402
PASSES = reopen.passes(deps)

# with the key off: the note as before, and nothing of a record
won, _ = passes('off')
kept('off')
assert not (base / 'off' / deps.LOG).exists(), 'a run without config deps wrote the record'
print('off: the surface pass won in a run without config deps: the note is in the set, the round is kept, there is no %s' % deps.LOG, flush=True)

who = {}
for n in ('plain', 'passwins', 'passboth'):
    run = base / n
    won, lost = passes(n)
    tr, went = kept(n)
    t = journal(run)
    # (1) the record: from what the note was made, and no file of the set that nobody is known to have made
    g = deps.graph(run)
    folder, line = g.current('set') or {}, g.current('file:set/LAYERS.md')
    dark = [x.split(' <- ')[0] for x in folder.get('dark') or []]
    print('%s: files of the set nobody is known to have made: %s | the record\'s line for the note: %s' % (n, dark, json.dumps(line, default=str)[:900]), flush=True)
    assert folder and 'LAYERS.md' not in dark, (n, 'the set holds a note nobody is known to have made', dark)
    if won:
        assert line and line['is'] == deps.sha(run / 'set' / 'LAYERS.md'), (n, 'the record\'s line for the note is not the one of the bytes that lie in the set', line)
        frm = {e['id']: e for e in line['from']}
        assert sorted(frm) == sorted('task:' + tag for tag in won.values()), (n, 'the note is not said to be made from the work of the passes that won, and of nothing else', sorted(frm))
        for kind, tag in won.items():
            e = frm['task:' + tag]
            assert e.get('basis') == 'record' and {'out/%s.py' % kind, 'out/' + NOTES[kind]} <= set(e.get('parts') or []), (n, 'not the module and the notes of the pass', e)
        assert (folder.get('made') or {}).get('LAYERS.md', ['file:set/LAYERS.md']) == ['file:set/LAYERS.md'], (n, folder.get('made'))
    else:
        assert line is None, (n, 'no pass won, and the record has a line for a note', line)
    # (2) the round: nobody is asked of whose work the film only MAY be made; no candidate that was not elected is asked
    others, aside, use, d = tr.get('others') or {}, tr.get('shown_only') or [], tr['use'], tr['deps']
    maybe = sorted(rid for rid, u in use.items() if u == 'film?')
    elect = st(run, '4-shots')['shots']
    lost += ['task:' + c['name'] for sid in sorted(went) for c in elect[sid]['candidates'] if c['name'] != elect[sid]['winner']]
    asks = sorted(x for x in t if x.startswith('reask'))
    print('%s: asked beside the authors of the shots: %s' % (n, json.dumps({rid: [a['kind'], a['use'], a.get('answer')] for rid, a in sorted(others.items())})), flush=True)
    print('%s: the round\'s `use`: %s | not asked, their result does not go on: %s | not elected: %s | sessions that asked again: %s'
          % (n, json.dumps(use, sort_keys=True), aside, sorted(lost), asks), flush=True)
    assert tr['reading'] == 'record', (n, tr['reading'])
    assert not maybe, (n, 'an author is asked because the film MAY be made of its work: the record cannot tell from what a file was made', maybe)
    assert lost and set(lost) & set(aside), (n, 'this scene has no candidate that was not elected, or the record names none of them: the scene does not test that')
    assert not [x for x in lost if x in others or x in d['stated'] or 'reask1_' + x[5:] in t or (run / 'reopen' / 'asked' / ('reask1_%s.json' % x[5:])).exists()], \
        (n, 'a candidate that was not elected was asked', sorted(lost), asks)
    assert not set(aside) & (set(others) | {'task:' + v for v in went.values()}) and not [x for x in asks if 'task:' + x.split('_', 1)[1] in aside], (n, aside, asks)
    assert asks == sorted(a['task'] for a in list(tr['asked'].values()) + list(others.values())), (n, 'a session asked again that the round\'s record does not name', asks)
    # ... and that is no loosened check: each author not asked is held against the record's path and against the files
    assert who_goes_on(run, deps, say=True) == len(aside)
    # (3) the author of a pass that won: its work goes on through the set; it is asked as the author of other work than a shot's
    #     module, says "nothing depends", and is kept on that statement
    for kind, tag in won.items():
        o = others.get('task:' + tag)
        assert o and o['use'] == 'film' and o['kind'] != 'module' and o['answer'] == 'nothing depends' and 'task:' + tag in d['stated'], (n, kind, tag, o, sorted(d['stated']))
        assert not callable(getattr(deps, 'ways', None)) or [w for w in o['ways'] if w['kind'] == 'set'], (n, 'the record does not say that the set took the work of the pass', o)
    # (4) the gate before the farm: it passes; it names nobody the round has no answer from, and the round asked nobody it does not name
    rec = rj(run / 'reopen' / 'gate.json')
    print('%s: the gate: %s | to_ask: %s | what the record cannot tell: %s' % (n, rec['verdict'], json.dumps(rec['to_ask']), json.dumps(rec.get('assumed'))), flush=True)
    assert rec['checked'] is True and rec['ok'] is True and rec['verdict'] in PASSES and rec['findings'] == [] and rec['left'] == [] and rec['failing'] == [], (n, rec)
    assert (rec['verdict'] == 'holds?') == bool((rec.get('assumed') or {}).get('n')), (n, rec['verdict'], rec.get('assumed'))
    assert rec['to_ask']['no_answer'] == [] and rec['to_ask']['asked_more'] == [], (n, 'the round and the record do not name the same authors', rec['to_ask'])
    assert not [x for x in rec['to_ask']['names'] if x in aside or x in lost] and set(rec['to_ask']['not_going_on']) <= set(aside), (n, rec['to_ask'], aside)
    who[n] = (set(others) | {'task:' + v for v in went.values()}, set(aside))

# a pass that wins adds its author to those a round asks, and nobody else
for n in ('passwins', 'passboth'):
    more = {'task:' + tag for tag in WON[n].values()}
    print('%s: asked beyond the plain scene: %s | no longer asked: %s | set aside beyond the plain scene: %s'
          % (n, sorted(who[n][0] - who['plain'][0]), sorted(who['plain'][0] - who[n][0]), sorted(who[n][1] - who['plain'][1])), flush=True)
    assert who[n][0] == who['plain'][0] | more, (n, 'a pass that won changes who is asked by more than its own author', sorted(who[n][0] ^ (who['plain'][0] | more)))
    assert not more & who['plain'][0], (n, 'the author of a pass that did not win was asked in the plain scene', sorted(more & who['plain'][0]))
print('plain: no pass wins, no note; passwins, passboth: the record says from what the note in the set was made (the last step: the bytes that lie there), the set holds '
      'no file nobody is known to have made; the round asks the authors of the plain scene and the author of each pass that won, nobody whose work the film only MAY '
      'be made of, no candidate that was not elected; the gate passes and the round and the record name the same authors', flush=True)
print('reopen_pass ok')
