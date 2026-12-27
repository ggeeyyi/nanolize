# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Two answers of the stage about THE SAME PICTURES close nothing (lanework/reopen.py: Reopen.same_as,
Reopen.against, settle; docs/REOPEN.md step 1, "A round that holds a second answer about the same pictures").

A finding its seats did not find in the version that goes on is closed on that answer (the first question), and no
round is ordered for it. Where ANOTHER finding orders a round and the round locks the shot again, the same seats
are asked again before the round is kept (watch): they are shown the version the finding was found in beside the
new lock. The round may have changed nothing that this finding shows: every picture of its views is then the same
bytes in the new lock as in the lock that goes on, and what the seats of the watch answer is an answer about the
pictures the first question was answered about. Where one of them at least, by a valid answer, says `still there`
or `worse`, the first question's closing is NOT written: the item is left by the stage, class still, with both
answers on it. Before this rule it was closed there on the first answer alone (the bench's scene f2: both seats of
the first question err, the watch is honest).

1. In process, MADE UP (records and files constructed here, no scheduler, no session):
   against    the reading of a round's record, one row a condition: the bytes the same and one valid vote that
              saw it; read by the VOTES (one seat beside a seat that cannot tell, or beside one that sees it
              cured); what is no second answer (all cured, all unverified, no valid answer; the bytes not the
              same, not compared, not on record; a comparison with another version than the one the first
              question was asked of); the first round that holds one is the one named
   same_as    the comparison of the new lock with the lock that goes on, with owner_views.picture REPLACED by a
              reader of files made here (the tree's own function is what the scenes run): the same bytes, other
              bytes, a second view (the strip) that differs, a file that is not there, no view at all

2. Scenes (stand-in sessions; two shots; plug words of _reopen_scene.py). In all of them the finding of S1 was
   said of the elected version, the fix goes on, both seats of the first question say `cured` of it, and the
   finding of S2 orders round 1, which locks both shots again:
     f2       the round's lock of S1 holds, as the finding's view, the same bytes as the lock that goes on
              (sameS1), and both seats of the watch say still there: the round is not kept, the data untouched,
              the film as before; the finding of S1 is LEFT by reopen (still) with both answers; the delivery
              names it as a lack, `reopen_first` does not
     ctl      CONTROL, differing bytes: the same without sameS1. The new lock is another picture
              (`goes_on.same` false): the round is not kept, and the closing stands on the first answer, as
              before
     one      as f2, and only the first seat of the watch says still there (the other: cured): left, by that one
     mix      as f2, and the first seat of the watch cannot tell while the second says still there: the row's
              worst answer is `unverified`, and by the votes one seat saw it: left, class still
     blind    as f2, and both seats of the watch cannot tell: nobody saw it there; the closing stands
     kept     as f2, and both seats of the watch see it cured: the round is kept, its record says the same bytes;
              nothing stands against the first answer (what becomes of the item after a kept round is not this
              rule's, and is printed as it is)
     stop     f2, killed at the first call of Reopen.settle (the round's record is written, nothing settled),
              and started again: the item ends as in f2, read from the round's record; no task of the round is
              made again
"""
import hashlib
import json
import re
import signal
import tempfile
import traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from _revise import root, rj, tree
from _reopen import ITEM, scene, scenes, ended, journal, st, ledger, going, farm, round_tasks, untouched, last_line, close_tasks

import reopen

TWO = 'review:S2:motion1'

# ---------------------------------------------------------------- the scenes are started first
base = root('reopen_against')
ON = dict(reopen_rounds=1)
F2 = 'both seencured firstonly sameS1'
CASES = dict(f2=F2 + ' watchback', ctl='both seencured firstonly watchback', one=F2 + ' watchback watchone', mix=F2 + ' watchmix', blind=F2 + ' watchblind', kept=F2)
JOBS = {n: (base / n, dict(config=ON, case=case)) for n, case in CASES.items()}


def stopped(n, case):
    """One scene that the plug kills at the first call of Reopen.settle and that is started again: what was there at the stop."""
    run = base / n
    rc, out = scene(run, ON, case=case)
    assert rc == -signal.SIGKILL and out.count('KILL before the stage settles') == 1, (n, rc, out[-3000:])
    at = dict(ledger=ledger(run), born={x: v['born'] for x, v in journal(run).items()}, stage=(run / 'stage/5-reopen.json').exists(),
              round=(run / 'reopen/r1/round.json').read_bytes() if (run / 'reopen/r1/round.json').is_file() else None, flag=(run / 'reopen/stopsettle.flag').is_file())
    again = scene(run, ON, case=case)
    return at, again


with ThreadPoolExecutor(2) as pool:                 # (the stop scene is two starts in a row: it runs beside the others)
    a, b = pool.submit(scenes, JOBS, 6), pool.submit(stopped, 'stop', F2 + ' watchback stopsettle')
    got, STOP = a.result(), b.result()
print('%d scenes ended' % (len(JOBS) + 1), flush=True)

FAILED = []                                         # every row is read, in process and of the scenes, and what does not hold is said of all of them at once


def check(fn):
    try:
        fn()
    except Exception:
        FAILED.append((fn.__name__, traceback.format_exc()))
    return fn


# ---------------------------------------------------------------- 1. in process, MADE UP
FID, ON_, NEW, FOUND = 'review:S1:x', 'S1fix', 'S1fixre1', 'S1a'
VIEWS = [dict(view='strip.png', source='strip.png', frames=[1, 5, 8, 12], goes_on='a' * 64, trial='a' * 64)]
NOT_THERE = object()


def trial(answers=('still there', 'still there'), same=True, version=ON_, views=VIEWS, rnd=1):
    """MADE UP: the record of a round that was not kept, with the watch's record of one finding."""
    votes = [dict(seat='ck_' + FOUND, model='codex', name='reopenwatch%d_1_%d' % (rnd, i), answer=None if a is None else dict(outcome=a, reason='r')) for i, a in enumerate(answers)]
    order = ('cured', 'still there', 'unverified', 'worse')      # (the row's outcome is the worst answer, as owner_views.checks says it; no valid answer: unverified)
    worst = max([a or 'unverified' for a in answers] or ['unverified'], key=order.index)
    w = dict(outcome=worst, reason='r', votes=votes, shot='S1', question='q', before=FOUND, found_in=True, frames=[4, 9], view='strip.png')
    if same is not NOT_THERE:
        w['goes_on'] = dict(version=version, trial=NEW, same=same, views=views)
    return dict(round=rnd, kept=False, watch={FID: w})


stage = reopen.Reopen.__new__(reopen.Reopen)
SEEN = dict(on=ON_, of=FOUND, outcome='cured')
names = lambda rnd, *ks: ['reopenwatch%d_1_%d' % (rnd, k) for k in ks]      # noqa: E731


@check
def against():
    read = lambda *a, **kw: stage.against(FID, SEEN, [trial(*a, **kw)])      # noqa: E731
    a = read()
    assert a == dict(round=1, record='reopen/r1/round.json', asked_of=NEW, same_bytes_as=ON_, before=FOUND, question='q', frames=[4, 9], view='strip.png', views=VIEWS,
                     votes=[dict(seat='ck_' + FOUND, model='codex', session=n, answer='still there') for n in names(1, 0, 1)], by=names(1, 0, 1), saw=['still there']), a
    # by the VOTES: any seat that saw it there, whatever the worst answer of the row is
    for answers, by, saw in ((('cured', 'still there'), names(1, 1), ['still there']), (('unverified', 'still there'), names(1, 1), ['still there']),
                             (('worse', 'cured'), names(1, 0), ['worse']), (('still there', 'worse'), names(1, 0, 1), ['still there', 'worse']),
                             ((None, 'still there'), names(1, 1), ['still there'])):
        a = read(answers)
        assert a and (a['by'], a['saw']) == (by, saw) and [v['answer'] for v in a['votes']] == list(answers), (answers, a)
    # what is no second answer: nobody saw it there by a valid answer
    for answers in (('cured', 'cured'), ('unverified', 'unverified'), ('cured', 'unverified'), (None, None), (None, 'cured'), ()):
        assert read(answers) is None, ('no seat saw it there, and the record was read as an answer against the first', answers)
    # ... or the pictures are not the same bytes as what goes on, were not compared, or the comparison is of another version
    for kw in (dict(same=False), dict(same=None, views=[]), dict(same=NOT_THERE), dict(version='S1other'), dict(views=[]), dict(same='true'), dict(same=1)):
        assert read(**kw) is None, ('an answer about other pictures, or about pictures nothing compared, was read as an answer about what goes on', kw)
    assert stage.against(FID, SEEN, []) is None and stage.against('review:S1:other', SEEN, [trial()]) is None and stage.against(FID, dict(SEEN, on='S1other'), [trial()]) is None
    assert stage.against(FID, SEEN, [dict(round=1, kept=False), dict(round=2, kept=False, watch={FID: 'x'})]) is None, 'a record that is no record'
    # the first round that holds one is named
    a = stage.against(FID, SEEN, [trial(('cured', 'cured')), trial(('cured', 'worse'), rnd=2), trial(rnd=3)])
    assert a and (a['round'], a['record'], a['by'], a['saw']) == (2, 'reopen/r2/round.json', names(2, 1), ['worse']), a
    print('against    MADE UP records of a round: the same bytes as what goes on and one valid vote that saw the finding is a second answer (by the votes: beside a seat '
          'that says cured, beside one that cannot tell); all cured, all unverified, no valid answer, other bytes, no comparison, another version: none', flush=True)


@check
def same_as():
    tmp = Path(tempfile.mkdtemp(prefix='reopen_against-in-'))
    sha = lambda b: hashlib.sha256(b).hexdigest()      # noqa: E731

    def lock(name, **files):
        d = tmp / name
        d.mkdir(parents=True, exist_ok=True)
        for k, v in files.items():
            (d / (k + '.png')).write_bytes(v)
        return dict(name=name, dir=str(d))
    place = dict(view='strip.png', source='strip.png', frames=[1, 5, 8, 12], shot='S1', size=[4, 4])
    two = dict(view='crop_c.png', source='crop.png', frames=[6], box=[0, 0, 2, 2], shot='S1', size=[4, 4], strip=place)
    real = reopen.owner_views.picture
    reopen.owner_views.picture = lambda view, lock, dest: Path(lock['dir']) / view['source']      # REPLACED: a reader of the files made here
    try:
        stage.folder, stage.first = tmp / 'reopen', dict(S1=lock('S1fix', strip=b'one', crop=b'cut'))
        p = dict(n=1, shot='S1', place=place)
        g = stage.same_as(1, p, lock('same', strip=b'one'))
        assert g == dict(version='S1fix', trial='same', same=True, views=[dict(view='strip.png', source='strip.png', frames=[1, 5, 8, 12], goes_on=sha(b'one'), trial=sha(b'one'))]), g
        g = stage.same_as(1, p, lock('other', strip=b'two'))
        assert g['same'] is False and (g['views'][0]['goes_on'], g['views'][0]['trial']) == (sha(b'one'), sha(b'two')), g
        # a place with a second view: both are read; one that differs is enough
        p2 = dict(n=2, shot='S1', place=two)
        g = stage.same_as(1, p2, lock('both', strip=b'one', crop=b'cut'))
        assert g['same'] is True and [(v['view'], v.get('box')) for v in g['views']] == [('crop_c.png', [0, 0, 2, 2]), ('strip.png', None)], g
        g = stage.same_as(1, p2, lock('stripdiffers', strip=b'two', crop=b'cut'))
        assert g['same'] is False and [v['goes_on'] == v['trial'] for v in g['views']] == [True, False], g
        # what could not be read of both is NOT "the same": same is None, and the reason is there
        g = stage.same_as(1, p2, lock('nostrip', crop=b'cut'))
        assert g['same'] is None and g['views'] == [] and g['why'], g
        g = stage.same_as(1, dict(n=3, shot='S1', blocked='no view'), lock('x', strip=b'one'))
        assert g['same'] is None and g['views'] == [] and g['why'], g
        assert stage.against(FID, dict(SEEN, on='S1fix'), [dict(trial(), watch={FID: dict(trial()['watch'][FID], goes_on=g)})]) is None, 'pictures that could not be read were taken as the same'
    finally:
        reopen.owner_views.picture = real
    print('same_as    MADE UP files, owner_views.picture REPLACED by a reader of them: the same bytes in every view is `same`; one view that differs is not; a view that '
          'cannot be read of both is neither (same: null, with the reason), and nothing is read against the first answer on it', flush=True)


# ---------------------------------------------------------------- 2. the scenes
SAID = 'two answers of the stage about the same pictures, nothing is closed'
strip = lambda run, name: hashlib.sha256((run / 's' / ('lock_' + name) / 'work/out/check/strip.png').read_bytes()).hexdigest()      # noqa: E731
elected = lambda run, sid='S1': st(run, '4-shots')['shots'][sid]['winner']      # noqa: E731
first = lambda t: sorted(x for x in t if x.startswith('reopenseen0_1_'))      # noqa: E731
watched = lambda t: sorted(x for x in t if x.startswith('reopenwatch'))      # noqa: E731
states = lambda x: [(h.get('state'), h.get('by')) for h in x.get('history') or []] + [(x['state'], x['by'])]      # noqa: E731


def read(n, end=True):
    run = base / n
    if end:
        ended(run, *got[n])                         # (asked at each row: a scene that did not end fails its own rows, and the others are read)
    led, t = ledger(run), journal(run)
    return run, st(run, '5-reopen'), led, t


def round_of(run, re_, led, t, same, kept=False):
    """What every scene here made, held before its own rows: the first question closed nothing by itself yet, ONE round for the finding of S2
    alone, both shots locked again, the watch's seats asked of the new lock beside the version the finding was found in, and the round's
    record of the bytes (`goes_on`). Returns (the round's record, the watch's record of the finding, the versions that go on)."""
    tr, go, of = re_['trials'][0], going(run), elected(run)
    seen = led[ITEM]['reopen_label']['seen']
    assert len(re_['trials']) == 1 and tr['order'] == [TWO] and tr['kept'] is kept and re_['ordered'] == [TWO] and tr['checks'][TWO]['outcome'] == 'cured', (tr['order'], tr['kept'], tr['why'])
    assert (seen['how'], seen['outcome'], seen['of'], seen['on'], seen['by']) == ('asked', 'cured', of, go['S1'], first(t)) and len(first(t)) == 2 and of != go['S1'], \
        ('the scene is not the one the row is about: the first question was not answered cured by two seats of the version that goes on', seen)
    w, new = tr['watch'][ITEM], go['S1'] + 're1'
    assert sorted(tr['watch']) == [ITEM] and (w['found_in'], w['before']) == (True, of) and [v['name'] for v in w['votes']] == watched(t) and len(watched(t)) == 2, (w, watched(t))
    assert [v['seat'] for v in w['votes']] == [v['seat'] for v in seen['votes']], 'the seats of the watch are not the seats of the first question'
    g = w.get('goes_on')
    assert g, ('the round\'s record does not say what the finding shows in the new lock beside the lock that goes on', sorted(w))
    assert (g['version'], g['trial'], g['same']) == (go['S1'], new, same) and [v['view'] for v in g['views']] == ['strip.png'], g
    assert (g['views'][0]['goes_on'], g['views'][0]['trial']) == (strip(run, go['S1']), strip(run, new)) and (g['views'][0]['goes_on'] == g['views'][0]['trial']) is same, \
        ('the digests of the record are not the bytes the two locks hold', g['views'], same)
    assert strip(run, of) != strip(run, new), 'the new lock shows the same bytes as the version the finding was found in: another case (reopen_same.py, back)'
    return tr, w, go


def left_against(n, by, saw, outcome):
    """The finding of S1 is LEFT by the stage: two answers about the same pictures. by: the tasks of the watch that saw it there."""
    run, re_, led, t = read(n)
    tr, w, go = round_of(run, re_, led, t, same=True)
    it, two, new = led[ITEM], led[TWO], go['S1'] + 're1'
    untouched(run)
    assert tr['back'] == {ITEM: outcome} and w['outcome'] == outcome and re_['shots'] == {} and farm(run) == go and close_tasks(t) == [], (tr.get('back'), re_['shots'], farm(run))
    # NOT closed on the first answer: left by the stage, class still, with the sentence
    assert (it['state'], it['by']) == ('left', 'reopen'), ('a finding of which the stage holds two answers about the same pictures, one of them that it is there, is closed on the '
                                                            'other', it['state'], it['by'], ' '.join(str(it.get('why')).split())[:300])
    r = it['open_reason']
    assert (r['class'], r['detail'], r['needs']) == ('still', it['why'], []) and 'closing' not in it and it.get('after') != 'cured' and not {'reopen', 'round_cure', 'reopen_credit'} & set(it), \
        (it['open_reason'], sorted(it))
    why = it['why']
    assert SAID in why and 'round 1' in why and new in why and why.count(go['S1']) >= 3 and all(x in why for x in by) and 'no round was ordered for this finding' in why \
        and 'The round was not kept' in why and 'cured, by 2 seats' in why, why
    # both answers are on the item: the first question's seats, and what the round's record holds against them
    seen = it['reopen_label']['seen']
    a = seen['against']
    assert (seen['outcome'], seen['by']) == ('cured', first(t)) and (a['round'], a['record'], a['asked_of'], a['same_bytes_as'], a['before']) == (1, 'reopen/r1/round.json', new, go['S1'], elected(run)), a
    assert (a['by'], a['saw']) == (by, saw) and [v['session'] for v in a['votes']] == watched(t) and a['views'] == w['goes_on']['views'] and a['question'] == w['question'], (a['by'], a['saw'], a['votes'])
    assert [(v['session'], v['answer']) for v in a['votes']] == [(v['name'], (v.get('answer') or {}).get('outcome')) for v in w['votes']], a['votes']
    # the stage's record: not among the findings closed on the first answer; told with the others that were not seen cured
    assert re_['seen_cured'] == [] and re_['not_seen'] == {ITEM: why} and re_['not_ordered'] == [ITEM] and re_['first']['items'][ITEM]['against'] == 'reopen/r1/round.json' \
        and re_['first']['cured'] == 1 and re_['pending'] == [] and re_['cured'] == [], (re_['seen_cured'], re_['not_seen'], re_['first'])
    # the delivery: a lack, counted; not among the findings the first question closed
    rec = rj(run / 'film/delivery.json')
    told = json.dumps(rec['lacks'].get('closure') or {})
    assert ITEM in told and TWO in told and last_line(run)[0] >= 1 and 'reopen_first' not in rec, ('the delivery does not name it as a lack, or names it as closed', sorted(rec), last_line(run))
    # the finding that ordered the round is left with the round, as before
    assert (two['state'], two['by']) == ('left', 'reopen') and two['reopen']['decision'] == 'reverted' and tr['why'] in two['why'], (two['state'], two.get('reopen'))
    return run, it, two, tr, go


@check
def f2():
    run, it, two, tr, go = left_against('f2', watched(journal(base / 'f2')), ['still there'], 'still there')
    print('f2         both seats of the first question say %s cured in %s; round 1, ordered for %s, locks S1 again with the same bytes in the finding\'s view, and both '
          'seats of the watch say still there: the round is not kept, the film goes on as %s, and BOTH findings are open: %s left by reopen (class still, 2 answers '
          'cured and 2 still there about the same pictures), %s left with the round (%s). The last line counts %d'
          % (ITEM, go['S1'], TWO, ' '.join(sorted(go.values())), ITEM, TWO, two['open_reason']['class'], last_line(run)[0]), flush=True)
    print('f2 says    %s' % ' '.join(it['why'].split()), flush=True)


@check
def one():
    t = journal(base / 'one')
    run, it, two, tr, go = left_against('one', watched(t)[:1], ['still there'], 'still there')
    print('one        only the first seat of the watch (%s) says still there, the other cured: one seat saw it in the pictures that go on; left, by that one' % watched(t)[0], flush=True)


@check
def mix():
    t = journal(base / 'mix')
    run, it, two, tr, go = left_against('mix', watched(t)[1:], ['still there'], 'unverified')
    assert [v['answer'] for v in it['reopen_label']['seen']['against']['votes']] == ['unverified', 'still there'], it['reopen_label']['seen']['against']['votes']
    print('mix        the first seat of the watch cannot tell and the second (%s) says still there: the worst answer of the row is `unverified`, and by the VOTES one '
          'seat saw it: left, class %s (not unverified)' % (watched(t)[1], it['open_reason']['class']), flush=True)


def listed(rec, fid):
    """Whether the lack `closure` of the delivery lists the finding as one that stays open (sched.py: '<id>: <why>; <id>: <why>'; a why may itself name another finding)."""
    return bool(re.search(r'(^|; )' + re.escape(fid) + ': ', (rec['lacks'].get('closure') or {}).get('why') or ''))


def closed_on_first(n, same, outcome):
    """The closing of the first question stands: nothing the round holds is an answer about the pictures that go on that says the finding is there."""
    run, re_, led, t = read(n)
    tr, w, go = round_of(run, re_, led, t, same=same)
    it, two = led[ITEM], led[TWO]
    untouched(run)
    assert tr['back'] == {ITEM: outcome} and w['outcome'] == outcome and re_['shots'] == {} and farm(run) == go, (tr.get('back'), re_['shots'])
    assert (it['state'], it['by'], it['after'], it['after_version']) == ('note', 'reopen', 'cured', go['S1']) and 'against' not in it['reopen_label']['seen'], (it['state'], it['by'], it.get('why'))
    assert it['closing']['by'] == first(t) and it['closing']['asked_of']['version'] == go['S1'] and SAID not in it['why'], it['closing']
    assert re_['seen_cured'] == [ITEM] and re_['not_seen'] == {} and 'against' not in re_['first']['items'][ITEM], (re_['seen_cured'], re_['not_seen'])
    rec = rj(run / 'film/delivery.json')
    assert [r['id'] for r in (rec.get('reopen_first') or {}).get('items') or []] == [ITEM], ('the delivery does not name it as closed on the first question', sorted(rec))
    # the lack `closure` lists the finding left with the round and not this one (the round's reason, in that finding's sentence, names this one: that is no listing)
    assert not listed(rec, ITEM) and TWO in json.dumps(rec['lacks'].get('closure') or {}), ('the delivery lists as open the finding the first question closed, or not the one left '
                                                                                         'with the round', rec['lacks'].get('closure'))
    assert (two['state'], two['by']) == ('left', 'reopen') and two['reopen']['decision'] == 'reverted', (two['state'], two.get('reopen'))
    return run, it, w, go


@check
def ctl():
    run, it, w, go = closed_on_first('ctl', False, 'still there')
    print('ctl        CONTROL, differing bytes: the round\'s lock of S1 is another picture than %s (%s.. against %s..), the seats of the watch say still there OF THAT '
          'PICTURE: the round is not kept, and %s stays closed on the first answer (a note by reopen, %d seats), as before'
          % (go['S1'], w['goes_on']['views'][0]['trial'][:10], w['goes_on']['views'][0]['goes_on'][:10], ITEM, len(it['closing']['by'])), flush=True)


@check
def blind():
    run, it, w, go = closed_on_first('blind', True, 'unverified')
    assert [(v.get('answer') or {}).get('outcome') for v in w['votes']] == ['unverified', 'unverified'], w['votes']
    print('blind      the same bytes, and both seats of the watch cannot tell: nobody saw the finding in the pictures that go on; the round is not kept, and %s stays '
          'closed on the first answer' % ITEM, flush=True)


@check
def kept():
    run, re_, led, t = read('kept')
    tr, w, go = round_of(run, re_, led, t, same=True, kept=True)
    it = led[ITEM]
    assert w['outcome'] == 'cured' and 'back' not in tr and farm(run) == {sid: v + 're1' for sid, v in go.items()}, (w['outcome'], tr.get('back'), farm(run))
    assert 'against' not in it['reopen_label']['seen'] and SAID not in str(it.get('why')) and re_['not_seen'] == {} and re_['seen_cured'] == [ITEM], (it.get('why'), re_['not_seen'])
    print('kept       the same bytes, and both seats of the watch see it cured: the round is kept, its record says the same bytes as %s; nothing stands against the '
          'first answer. AS IT IS (not held by this row): %s is %s by %s at the scene\'s end, reopen %s' % (go['S1'], ITEM, it['state'], it['by'], json.dumps(it.get('reopen'))[:200]), flush=True)


@check
def stop():
    at, (rc, out) = STOP
    run = base / 'stop'
    # at the stop: the round's record was written, with the bytes; nothing was settled, the stage had no record
    assert at['flag'] and at['round'] and not at['stage'], ('the stop was not between the round\'s record and settle', at['flag'], bool(at['round']), at['stage'])
    tr0 = json.loads(at['round'])['result']         # (the file is the frozen record of the round: input, result, receipt)
    was = at['ledger'][ITEM]
    assert tr0['watch'][ITEM]['goes_on']['same'] is True and tr0['kept'] is False, tr0['watch'][ITEM]
    assert (was['state'], was.get('by')) != ('left', 'reopen') and 'against' not in ((was.get('reopen_label') or {}).get('seen') or {}) and 'closing' not in was, \
        ('the item was settled before the stop', was['state'], was.get('by'))
    ended(run, rc, out)
    got['stop'] = (rc, out)
    run, it, two, tr, go = left_against('stop', watched(journal(run)), ['still there'], 'still there')
    # read from the round's record: the record is the bytes it was, and no task of the round was made again
    t = journal(run)
    assert (run / 'reopen/r1/round.json').read_bytes() == at['round'], 'the round\'s record was written again on the second start'
    again = {x: (at['born'].get(x), t[x]['born']) for x in round_tasks(t) + first(t) if at['born'].get(x) != t[x]['born']}
    assert not again and sorted(x for x in t if x not in at['born'] and x.startswith(('reopen', 'sim_re', 'lock_'))) == [], ('a task of the round was handed out again', again)
    ref = ledger(base / 'f2')[ITEM]
    assert states(it) == states(ref) and it['open_reason']['class'] == ref['open_reason']['class'] and it['reopen_label']['seen']['against']['by'] == ref['reopen_label']['seen']['against']['by'], \
        ('the item did not end as in the scene without a stop', states(it), states(ref))
    print('stop       killed at the first call of settle: the round\'s record was written (the same bytes: true), nothing settled (%s was %s by %s); started again: left by '
          'reopen on that record (the same states as in f2: %s), the record not written again, no task of the round made again'
          % (ITEM, was['state'], was.get('by'), ' > '.join('%s by %s' % x for x in states(it)[-2:])), flush=True)


for name, text in FAILED:
    print('FAILED %s\n%s' % (name, text), flush=True)
assert not FAILED, [name for name, _ in FAILED]
print('reopen_against ok')
