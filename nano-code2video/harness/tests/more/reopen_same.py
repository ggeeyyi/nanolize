# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The same bytes in every picture of a finding's views (lanework/reopen.py: Reopen.seen, Reopen.trial, Reopen.watch,
Reopen.stays; checks/owner_views.py marks the case itself: `same`, with the sha256 of what it read of each lock).

That is not "could not be checked". It was checked, by the tree, at that moment, and it proves one thing: nothing
in those pictures differs between the two versions. It is never evidence of a cure and closes nothing.

   Before a round is ordered (the first question). An item said of an earlier version, while another goes on:
     first      the finding's own frames are the same bytes in both: what was seen in the earlier version is in
                the one that goes on. Nobody is asked; the item is ordered, and the order's record names its
                ground (`seen.how`: same bytes; `sighting`: who saw it, of which version; the pictures and their
                sha256 in both locks); the round is kept and the finding closed on seats that are not the round's
     plantfirst a planted fault: the check does not mark the case. What `first` asserts must FAIL on it
                (a finding whose frames are NOT all the same bytes is asked as before: reopen_seen.py `earlier`)
   Inside a round (two findings of its order, one on each shot):
     kept       the round cures the finding of S1; every picture of the views of the finding of S2 is the same
                bytes in the new lock as in the lock before. That is no ground against the round: it is kept. The
                finding of S2 is not settled: its state, by, why stay as they were; `reopen` says round, record,
                decision kept, outcome unchanged, credit none, the two locks and the sha256 of each picture in
                both; the stage's record lists it under `unchanged`; the delivery says it stays open
     keptstop   the same scene, stopped once after the fix stage and once right after the reopen stage: the
                finding of S2 has the state, the by, the why, the reason and the history it had before the stage,
                with `reopen` beside them
     plantkept  a planted fault: the check does not mark the case. What `kept` asserts must FAIL on it
     kepttwo    the scene of `kept` with TWO rounds allowed (`reopen_rounds: 2`): the stage keeps ONE round. No
                second round is tried for the finding the kept round did not change, no shot is locked a second
                time, and the name the stage's row gives as the version before it (`final.<shot>.reopen.of`) is
                the lock the mark says the round replaced (`reopen.replaced`), for every shot
     plantkepttwo  a planted fault: the line that ends the stage's loop of rounds at a kept round is taken out.
                What `kepttwo` asserts first must FAIL on it
     all        one finding, and its views are the same bytes in the new lock: nothing was cured, the round
                changed nothing its findings show. Not kept; the data untouched; left (class still)
     worse      the views of the finding of S2 are the same bytes, and the seats find the finding of S1 WORSE: the
                round is put back, as before; both left
   A finding the first question did not find in the version that goes on, whose lock a round for another finding
   replaces (watch):
     watch      its views are the same bytes in the new lock as in the version in which it was not found (the
                lock of the version it was said of is not there to be shown): no ground against the round, nobody
                asked; kept; it stays as it was, with `reopen.watch` and outcome unchanged
     back       its views are the same bytes in the new lock as in the version it WAS found in: the finding is
                back, by the pictures themselves. The round is not kept; the data untouched
"""
import hashlib
import json
import signal
import traceback
from concurrent.futures import ThreadPoolExecutor

from _revise import root, rj
from _reopen import ITEM, scene, scenes, ended, journal, st, ledger, going, farm, untouched, last_line, credited, close_tasks

SEAT, TWO = 'review:S1:sway', 'review:S2:motion1'
WORDS = 'identical views give no evidence of a cure'      # (checks/owner_views.py)
base = root('reopen_same')
ON = dict(reopen_rounds=1)
EARLIER = 'nolabel seatlabel seatearlier samefix'
CASES = dict(first=EARLIER, plantfirst=EARLIER + ' plantsame', kept='both sameS2 sawmark', plantkept='both sameS2 plantsame', all='sameS1', worse='both sameS2 worse',
             watch='both seatlabel seatbare verifycured sameS1', back='both seencured firstonly samefoundS1')
JOBS = {n: (base / n, dict(config=dict(ON, reopen_report=True) if n in ('kept', 'plantkept', 'watch') else ON, case=case)) for n, case in CASES.items()}
JOBS['kepttwo'] = (base / 'kepttwo', dict(config=dict(reopen_rounds=2), case='both sameS2'))
PLANTED = dict(plantkepttwo=(base / 'plantkepttwo', dict(config=dict(reopen_rounds=2), case='both sameS2 plantkeeptwo')))      # (how such a scene ends is not held)


def stopped(run, case, kills=('before_5-fix', 'before_5-reopen')):
    """One scene, stopped after the fix stage and again right after the reopen stage: [(exit code, output, the ledger at that stop)]."""
    out = []
    for kill in kills:
        rc, text = scene(run, ON, kill=kill, case=case)
        out.append((rc, text, ledger(run)))
    return out


with ThreadPoolExecutor(1) as pool:
    twice = pool.submit(stopped, base / 'keptstop', CASES['kept'])
    got = scenes(dict(JOBS, **PLANTED), width=9)
    STOPS = twice.result()
for n in JOBS:
    ended(base / n, *got[n])
FAILED = []


def check(fn):
    try:
        fn()
    except Exception:
        FAILED.append((fn.__name__, traceback.format_exc()))
    return fn


def read(n):
    run = base / n
    return run, st(run, '5-reopen'), ledger(run), journal(run)


def elected(run, sid='S1'):
    return st(run, '4-shots')['shots'][sid]['winner']


def strip(run, name):
    """The sha256 of the view of a lock, read off the lock itself."""
    return hashlib.sha256((run / 's' / ('lock_' + name) / 'work/out/check/strip.png').read_bytes()).hexdigest()


def same_views(run, views, original, trial):
    """The record of a comparison names every picture it read and the sha256 of its bytes in both locks: equal, and
    the bytes the two locks hold."""
    assert views and all(v['original'] == v['trial'] and len(v['original']) == 64 for v in views), views
    assert [v['view'] for v in views] == ['strip.png'] and views[0]['original'] == strip(run, original) == strip(run, trial), (views, original, trial)
    return views


# ---- the first question
def ordered_on_same(n):
    """What must hold of a scene whose item was said of the elected version while the fix goes on, with the same
    bytes in the finding's own frames in both: [what does not]."""
    run, re_, led, t = read(n)
    it, bad = led[SEAT], []
    seen = (it.get('reopen_label') or {}).get('seen') or {}
    of, on = elected(run), going(run)['S1']
    if [x for x in t if x.startswith('reopenseen')]:
        bad.append('a seat was asked the first question (%s)' % ' '.join(x for x in t if x.startswith('reopenseen')))
    if (seen.get('how'), seen.get('seen'), seen.get('of'), seen.get('on')) != ('same bytes', True, of, on):
        bad.append('the item does not say that it was ordered on the same bytes: %s' % {k: seen.get(k) for k in ('how', 'seen', 'of', 'on', 'outcome')})
    if not (seen.get('sighting') or {}).get('by') or (seen.get('sighting') or {}).get('version') != of:
        bad.append('the order names no sighting of %s: %s' % (of, seen.get('sighting')))
    if re_['ordered'] != [SEAT] or not re_['trials']:
        bad.append('no round was ordered for it (ordered %s, not seen: %s)' % (re_['ordered'], re_.get('not_seen')))
    if (re_.get('first') or {}).get('same_bytes') != 1:
        bad.append('the record of the stage does not count it: %s' % {k: v for k, v in (re_.get('first') or {}).items() if k != 'items'})
    if it.get('state') == 'left':
        bad.append('the item is left: %s' % str(it.get('why'))[:200])
    return bad


@check
def first():
    lost = ordered_on_same('first')
    assert not lost, lost
    run, re_, led, t = read('first')
    it, of, on = led[SEAT], elected(run), going(run)['S1']
    seen, tr = it['reopen_label']['seen'], re_['trials'][0]
    ground = dict(version=of, field='reach_of', by=['another check, author named none'], source='review')      # (the stand-in item of another writer: _reopen_scene.py said_by)
    assert seen['sighting'] == ground and seen['view'] == 'strip.png' and seen['frames'] and 'owner_views.checks' in seen['compared'] and 'nobody was asked' in seen['why'], seen
    same_views(run, seen['views'], of, on)
    assert 'outcome' not in seen and 'votes' not in seen and 'by' not in seen, ('nobody answered: the record names no answer', seen)
    f = re_['first']
    assert {k: v for k, v in f.items() if k not in ('items', 'not_asked')} == dict(first=1, asked=0, read=0, same_bytes=1, still_there=0, worse=0, cured=0, cannot_tell=0), f
    assert f['items'][SEAT] == dict(of=of, on=on, how='same bytes', outcome=None, ground=None, sighting=ground), f['items']
    assert tr['seen'][SEAT] == dict(of=of, on=on, how='same bytes', outcome=None, sighting=ground, frames=seen['frames'], view='strip.png'), tr['seen']
    assert tr['kept'] is True and tr['order'] == [SEAT] and 'unchanged' not in tr and re_['unchanged'] == [] and farm(run)['S1'] == on + 're1', (tr['why'], re_['unchanged'])
    done = credited(run, SEAT)
    assert done['reopen_credit']['shown'] == dict(original=of, trial=on + 're1') and [x for x in t if x.startswith('reopencheck1_')], done['reopen_credit']['shown']
    print('first      %s was said of %s and %s goes on; its frames %s of %s are the same bytes in both (%s): nobody is asked, it is ordered on the sighting of %s; '
          'the round is kept and it is closed on %s' % (SEAT, of, on, seen['frames'], seen['view'], seen['views'][0]['original'][:12], ground['by'][0], ' '.join(done['closing']['by'])), flush=True)


@check
def plantfirst():
    lost = ordered_on_same('plantfirst')
    run, re_, led, t = read('plantfirst')
    it = led[SEAT]
    assert re_['trials'] == [] and it['state'] == 'left' and WORDS in it['why'] and not [x for x in t if x.startswith('reopenseen')], ('the plant did not take', it['state'], it.get('why'))
    untouched(run)
    assert len(lost) >= 4 and any('no round was ordered' in x for x in lost) and any('does not say that it was ordered on the same bytes' in x for x in lost), lost
    print('plantfirst with the check not marking the case, the finding is left as "unverified" and no round is ordered: %d of the assertions of first fail on it' % len(lost), flush=True)


# ---- inside a round
def kept_with_unchanged(n):
    """What must hold of a scene whose round cures the finding of S1 and leaves every picture of the finding of S2
    as it was: [what does not]."""
    run, re_, led, t = read(n)
    two, bad = led[TWO], []
    tr = re_['trials'][0] if re_['trials'] else {}
    if tr.get('kept') is not True:
        bad.append('the round was not kept: %s' % str(tr.get('why'))[:240])
    if re_.get('unchanged') != [TWO] or tr.get('unchanged') != [TWO]:
        bad.append('the records do not list %s under `unchanged` (stage %s, round %s)' % (TWO, re_.get('unchanged'), tr.get('unchanged')))
    r = two.get('reopen') or {}
    if (r.get('decision'), r.get('outcome'), r.get('credit')) != ('kept', 'unchanged', 'none'):
        bad.append('%s does not say kept, unchanged, credit none: %s' % (TWO, {k: r.get(k) for k in ('decision', 'outcome', 'credit')}))
    if two.get('by') == 'reopen':
        bad.append('%s was settled by the stage (%s by %s): it does not stay as it was' % (TWO, two.get('state'), two.get('by')))
    if (led[ITEM].get('state'), led[ITEM].get('by')) != ('repair', 'reopen'):
        bad.append('the cure of %s was lost: %s by %s' % (ITEM, led[ITEM].get('state'), led[ITEM].get('by')))
    if (rj(run / 'data/choice.json') or {}).get('version') != 2:
        bad.append('the new version of the data is not in use')
    return bad


@check
def kept():
    lost = kept_with_unchanged('kept')
    assert not lost, lost
    run, re_, led, t = read('kept')
    go, tr = going(run), re_['trials'][0]
    two, c = led[TWO], tr['checks'][TWO]
    assert farm(run) == {sid: v + 're1' for sid, v in go.items()} and sorted(tr['order']) == sorted([ITEM, TWO]) and re_['pending'] == [ITEM] and re_['cured'] == [], (tr['order'], re_['pending'])
    assert (c['outcome'], c['reason'], c['votes'], c['same']) == ('unverified', WORDS, [], True) and not [x for x in t if x.startswith('reopencheck1_2_')], (c, 'a seat was asked of identical views')
    same_views(run, c['views'], go['S2'], go['S2'] + 're1')
    r = two['reopen']
    assert {k: v for k, v in r.items() if k not in ('says', 'views')} == dict(round=1, record='reopen/r1/round.json', decision='kept', outcome='unchanged', credit='none',
                                                                             lock=go['S2'] + 're1', replaced=go['S2']), r
    assert r['views'] == c['views'] and 'no evidence of a cure and closes nothing' in r['says'] and 'no ground against the round' in r['says'], r
    # not settled by the stage (keptstop reads it right after the stage; here the scene's end has had its say about an open item)
    assert two.get('by') != 'reopen' and not [h for h in two.get('history') or [] if h.get('by') == 'reopen'], (two['state'], two.get('by'), two.get('why'))
    assert not {'closing', 'round_cure', 'reopen_credit'} & set(two) and two['reopen_checks'][0]['same'] is True, sorted(two)
    assert tr['checked']['items'][TWO]['outcome'] == 'unchanged' and tr['checked']['items'][ITEM]['outcome'] == 'cured' and '1 finding(s) show the same bytes' in tr['why'], tr['why']
    assert TWO not in (rj(run / 'reopen/restated.json')['result'].get('credit') or {}) and TWO not in rj(run / 'reopen/restated.json')['result']['items'], 'nobody outside was asked about it, and its words were not restated'
    # the mark is on the item BEFORE the checks of the ledger's other package are called for the new locks (their door reads it there)
    saw = rj(run / 'reopen/hook_saw.json')
    assert sorted(x[0] for x in saw['shots']) == sorted(go) and saw['items'][TWO]['reopen'] == r and saw['items'][TWO]['by'] != 'reopen', (saw['shots'], saw['items'][TWO])
    assert saw['items'][ITEM]['reopen']['credit'] == 'pending' and (saw['items'][ITEM]['state'], saw['items'][ITEM]['by']) == ('open', 'reopen'), saw['items'][ITEM]
    # ... and so is the stage's record: whoever reads "what goes on" at that call (stage/5-reopen.json `final`) reads the round's locks
    assert saw['stage'] == dict(written=True, final={sid: v + 're1' for sid, v in go.items()}), ('the checks were called before the stage\'s record named the round\'s locks', saw['stage'])
    it = credited(run, ITEM)
    d = rj(run / 'film/delivery.json')                # it stays open with its reach, and the delivery says so
    row = next(x for x in d['upstream']['items'] if x['id'] == TWO)
    assert row['class'] == 'still' and row['reason'] == r['says'] and row['tried']['outcome'] == 'unchanged' and ITEM not in json.dumps(d['upstream']) and last_line(run)[0] >= 1, row
    print('kept       the round cures %s (closed on %s) and every picture of %s is the same bytes in %s as in %s (%s): kept; the stage does not settle %s, '
          'and the delivery names it (class %s); at the scene\'s end it is %s by %s' % (ITEM, ' '.join(it['closing']['by']), TWO, r['lock'], r['replaced'], r['views'][0]['trial'][:12], TWO,
                                                                                    row['class'], two['state'], two.get('by')), flush=True)


def one_round(n):
    """What must hold first of a scene in which two rounds are allowed and the first is kept: the stage tried no
    second round. [what does not]; read from the folder of the second round and the tasks, so that it is said
    whatever became of the scene."""
    run = base / n
    t = journal(run)
    second = sorted(x for x in t if x.startswith(('sim_re2', 'simrun_re2', 'reask2_', 'reopencheck2_')) or (x.startswith('lock_') and x.endswith('re2')))
    kept = ((rj(run / 'reopen/r1/round.json') or {}).get('result') or {}).get('kept')
    bad = [] if kept is True else ['round 1 was not kept (%r): the scene does not test the rule' % (kept,)]
    if (run / 'reopen/r2').exists() or second:
        bad.append('a second round was tried after a kept one (the folder reopen/r2 is there: %s; its tasks: %s)' % ((run / 'reopen/r2').exists(), ' '.join(second[:8]) or 'none'))
    return bad


@check
def kepttwo():
    lost = one_round('kepttwo')                     # ONE round, though two were allowed and a finding of its order is still there
    assert not lost, lost
    lost = kept_with_unchanged('kepttwo')
    assert not lost, lost
    run, re_, led, t = read('kepttwo')
    go, r = going(run), led[TWO]['reopen']
    tr, = re_['trials']
    assert tr['kept'] is True and tr['round'] == 1, tr['why']
    assert farm(run) == {sid: v + 're1' for sid, v in go.items()} and not [x for x in t if x.startswith('lock_') and x.endswith('re2')], ('a shot was locked a second time', farm(run))
    final = re_['final']
    assert {sid: final[sid]['reopen']['of'] for sid in go} == go and all(tr['locks'][sid]['replaces'] == go[sid] for sid in go), ({sid: final[sid].get('reopen') for sid in go}, tr['locks'])
    assert r['replaced'] == final['S2']['reopen']['of'] == go['S2'] and r['lock'] == final['S2']['version'] == go['S2'] + 're1' and (r['round'], final['S2']['reopen']['round']) == (1, 1), \
        ('the mark and the stage\'s row do not name the same lock as replaced', r, final['S2']['reopen'])
    print('kepttwo    two rounds allowed: the stage keeps one (round %d) and tries no second for %s, which it did not change; no shot is locked twice; `final.<shot>.reopen.of` '
          '(%s) is the lock the mark names as replaced (%s)' % (tr['round'], TWO, final['S2']['reopen']['of'], r['replaced']), flush=True)


@check
def plantkepttwo():
    lost = one_round('plantkepttwo')
    assert lost and lost[0].startswith('a second round was tried after a kept one'), ('the plant did not take', lost, got['plantkepttwo'][1][-1500:])
    print('plantkepttwo  with the line that ends the loop at a kept round taken out, the first assertion of kepttwo fails: %s' % lost[0][:200], flush=True)


@check
def keptstop():
    run = base / 'keptstop'
    for rc, out, _ in STOPS:
        assert rc == -signal.SIGKILL and 'KILL' in out, (rc, out[-3000:])
    was, two, one = STOPS[0][2][TWO], STOPS[1][2][TWO], STOPS[1][2][ITEM]
    tr = rj(run / 'reopen/r1/round.json')['result']
    assert tr['kept'] is True and tr['unchanged'] == [TWO] and not (run / 'stage/5-reopen.json').exists() and 'reopen' not in was, (tr['why'], tr.get('unchanged'), sorted(was))
    # as it was before the stage: the state, who gave it, the words, the reason and the history; the stage wrote `reopen`, its label and its check beside them
    same = ('state', 'by', 'why', 'open_reason', 'history', 'reach', 'reach_by', 'text', 'version', 'frames')
    assert {k: two.get(k) for k in same} == {k: was.get(k) for k in same} and was['state'] == 'open' and was['by'] is None, ({k: two.get(k) for k in same}, {k: was.get(k) for k in same})
    assert (two['reopen']['outcome'], two['reopen']['credit']) == ('unchanged', 'none') and {'reopen', 'reopen_checks', 'reopen_label'} <= set(two) - set(was), (two['reopen'], sorted(set(two) - set(was)))
    assert not {'closing', 'round_cure', 'reopen_credit', 'evidence'} & set(two), sorted(two)
    assert (one['state'], one['by'], one['reopen']['credit']) == ('open', 'reopen', 'pending') and not close_tasks(journal(run)), (one['state'], one['by'], one['reopen'])
    print('keptstop   right after the stage %s is %s by %s, as it was after the fix stage (state, by, why, reason, history); beside them `reopen` says unchanged, credit none; '
          '%s waits (pending)' % (TWO, two['state'], two['by'], ITEM), flush=True)


@check
def plantkept():
    lost = kept_with_unchanged('plantkept')
    run, re_, led, t = read('plantkept')
    tr = re_['trials'][0]
    assert tr['kept'] is False and 'could not be checked' in tr['why'] and TWO in tr['why'] and (led[ITEM]['state'], led[TWO]['state']) == ('left', 'left'), ('the plant did not take', tr['why'])
    untouched(run)
    assert len(lost) >= 5 and any('the round was not kept' in x for x in lost) and any('the cure of %s was lost' % ITEM in x for x in lost), lost
    print('plantkept  with the check not marking the case, the same bytes read as "could not be checked": the round is put back and the cure of %s is lost: '
          '%d of the assertions of kept fail on it' % (ITEM, len(lost)), flush=True)


@check
def all_same():
    run, re_, led, t = read('all')
    tr, it, go = re_['trials'][0], led[ITEM], going(run)
    untouched(run)
    assert tr['kept'] is False and tr['why'].startswith('nothing was cured: every picture of the views of %s is the same bytes' % ITEM) and tr['unchanged'] == [ITEM], tr['why']
    assert re_['unchanged'] == [] and re_['pending'] == [] and re_['shots'] == {} and farm(run) == go and not [x for x in t if x.startswith(('reopencheck', 'reopenclose'))], (re_['unchanged'], re_['shots'])
    same_views(run, tr['checks'][ITEM]['views'], go['S1'], go['S1'] + 're1')
    assert (it['state'], it['by'], it['open_reason']['class']) == ('left', 'reopen', 'still') and 'the earlier version kept' in it['why'] and 'nothing was cured' in it['why'], it
    assert it['reopen'] == dict(round=1, record='reopen/r1/round.json', decision='reverted', outcome='unchanged') and 'closing' not in it, it['reopen']
    print('all        the one finding of the round shows the same bytes in the new lock: nothing was cured; not kept, the data untouched; %s left (class still)' % ITEM, flush=True)


@check
def worse():
    run, re_, led, t = read('worse')
    tr = re_['trials'][0]
    untouched(run)
    assert tr['kept'] is False and tr['why'].startswith('a fault worsened or could not be checked') and ITEM in tr['why'] and TWO not in tr['why'] and tr['unchanged'] == [TWO], tr['why']
    assert tr['checks'][ITEM]['outcome'] == 'worse' and tr['checks'][TWO]['same'] is True and re_['unchanged'] == [] and farm(run) == going(run), tr['checks']
    for fid in (ITEM, TWO):
        it = led[fid]
        assert (it['state'], it['by'], it['open_reason']['class'], it['reopen']['decision']) == ('left', 'reopen', 'worse', 'reverted') and 'closing' not in it, (fid, it['state'], it['open_reason'])
    assert led[TWO]['reopen']['outcome'] == 'unchanged' and led[ITEM]['reopen']['outcome'] == 'worse', (led[TWO]['reopen'], led[ITEM]['reopen'])
    print('worse      %s shows the same bytes and the seats find %s worse: the round is put back, as before; both left (class worse)' % (TWO, ITEM), flush=True)


# ---- a finding the first question did not find in the version that goes on
@check
def watch():
    run, re_, led, t = read('watch')
    tr, go = re_['trials'][0], going(run)
    w, seat = tr['watch'][SEAT], led[SEAT]
    assert tr['kept'] is True and tr['unchanged'] == sorted([ITEM, SEAT]) == re_['unchanged'] and re_['pending'] == [TWO] and re_['seen_cured'] == [SEAT], (tr['why'], tr.get('unchanged'), re_['pending'])
    assert (w['same'], w['found_in'], w['before'], w['votes']) == (True, False, go['S1'], []) and 'back' not in tr and not [x for x in t if x.startswith('reopenwatch')], w
    same_views(run, w['views'], go['S1'], go['S1'] + 're1')
    r = seat['reopen']
    assert (r['outcome'], r['credit'], r['decision'], r['watch'], r['lock'], r['replaced']) == ('unchanged', 'none', 'kept', True, go['S1'] + 're1', go['S1']) and r['views'] == w['views'], r
    # as it was before the stage: left by the seat that gave it its reach, with that seat's words; the first question's answer stays in its label
    assert (seat['state'], seat['by']) == ('left', 'label') and seat['why'].startswith('still there on the version that goes on') and 'restated' not in seat, (seat['state'], seat['by'], seat['why'])
    assert seat['reopen_label']['seen']['outcome'] == 'cured' and not {'closing', 'round_cure', 'reopen_credit'} & set(seat), seat['reopen_label']['seen']
    assert led[ITEM]['reopen']['outcome'] == 'unchanged' and 'watch' not in led[ITEM]['reopen'] and led[ITEM].get('by') != 'reopen', led[ITEM]['reopen']
    credited(run, TWO)
    print('watch      %s was not found in %s; a round for %s replaced that lock and every picture of its views is the same bytes in %s: no ground against the '
          'round, nobody asked; kept; it stays %s by %s' % (SEAT, go['S1'], TWO, r['lock'], seat['state'], seat['by']), flush=True)


@check
def back():
    run, re_, led, t = read('back')
    tr, go, of = re_['trials'][0], going(run), elected(run)
    w = tr['watch'][ITEM]
    untouched(run)
    assert tr['kept'] is False and tr['back'] == {ITEM: 'still there'} and 'the same bytes as in %s, the version it was found in' % of in tr['why'], (tr['why'], tr.get('back'))
    assert (w['same'], w['found_in'], w['before']) == (True, True, of) and 'unchanged' not in tr and not [x for x in t if x.startswith('reopenwatch')], w
    same_views(run, w['views'], of, go['S1'] + 're1')
    assert farm(run) == go and (led[TWO]['state'], led[TWO]['open_reason']['class']) == ('left', 'worse') and (led[ITEM]['state'], led[ITEM]['by']) == ('note', 'reopen'), (led[TWO]['open_reason'], led[ITEM]['state'])
    print('back       %s was not found in %s; the new lock of a round for %s shows the same bytes as %s, the version it was found in: it is back; not kept, '
          'the data untouched' % (ITEM, go['S1'], TWO, of), flush=True)


for n, text in FAILED:
    print('FAILED %s\n%s' % (n, text), flush=True)
assert not FAILED, 'what does not hold: %s' % ', '.join(n for n, _ in FAILED)
print('reopen_same ok')
