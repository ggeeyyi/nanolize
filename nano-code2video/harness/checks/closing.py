# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""A finding is closed on evidence, and one that is not stays open with its reason.

closure.py keeps the ledger and settles what the checks find. This module says what a settlement is worth and adds
the looks that were missing. Everything here is off by default: without its keys no function of this module is
called, and a scene's tasks, prompts and records are what they were.

The standard. A finding is CLOSED only by a closing record that names

    (i)   the finding's own question (not "which frame is better", not a question about another finding),
    (ii)  the result the question was asked of: the version, and the frames or pictures of it,
    (iii) who answered: a judge seat or a rule of the harness, never the session that made the change,
    (iv)  the answer with its margin: how many answered, how many each way, and `flip`, the least number of
          answers that would have to be different for the answer to be another.

Everything else is OPEN, with a reason of a closed list (REASONS):

    bounds                 it could be worked on in this scene's reach, and the scene's bounds ended the work
    upstream_not_offered   a cure needs a result that an earlier stage locked, and no stage was offered it
    upstream_refused       ... and the stage it was offered to refused (the record says who and why)
    unverified             a change was made for it; its question was not answered on the new result
    worse                  the change made for it made something worse and was not kept
    still                  its question was asked of the new result and the answer is: still there
    unexamined             nobody looked: no seat, no time, a seat that was not shown it
    undelivered            a look found it cured in a version that was not delivered (closure_refused_cures)

Two things follow for every kind of finding and scene.
- The problem and one cure of it are two things. "This cure is out of reach" (the label a fix session writes,
  `DATA FIXED:`) says nothing about the problem: the problem is settled when its own question is answered on the
  delivered result, or when a seat other than the author finds no cure in the session's reach.
- A seat that was asked one question about many findings, or was not shown the finding, or was shown another
  finding of the same kind, did not look at it: its word is no closing (`single_seat`, `proxy`), and one seat's
  word against the judges who raised a finding closes it only with facts on record (data_facts).
- The record that a check was NOT MADE (not_made(): the checks' kinds `unobserved` and `not checked`, the ledger's
  source `unverified`) is no finding about the picture. (A finding whose cure nobody verified also stands as
  `unverified`, and is a finding: its question can be put to a picture.) No look at a picture
  closes it: with closure_standard "act" it is not put to a triage seat, a seat's dismissal of it does not stand,
  and it is closed only by the check's own record (a rule that reads the check made after all).

Config keys (all absent by default):

    closure_standard  "off" | "report" | "act". report: the ledger's last entry gains `standard`, the settlements
                      of the scene counted by kind (classify), the findings of the judges and reviews apart from
                      the measures and session notes; every item gets its `closing` or `open_reason` record.
                      act: as report, and at the end of the scene a settlement that is no closing does not stand:
                      the item is `left` with its reason (enforce). A settlement that the stage of a kept
                      round wrote and that is a closing stays exactly as that stage wrote it; one that is no
                      closing becomes `left` by `closure` with "act" (what did not stand is kept under
                      `no_closing`, the round's own fields stay), and from then on it is the standard's item, an
                      open finding like every other the standard left, not the round's (round_item is False)
    closure_cure      "flag" (default) | "drop" | "clear": when a second look cures a finding. flag: the look does
                      not raise it (one judge fewer can be enough). drop: at least `closure_drop` judges fewer
                      reject it and as many more pass it (the margin "worse" needs). clear: no judge rejects it
    closure_repeat    0 | 1: a cure that fewer than `closure_drop` judges decide is put to a second panel of the
                      same size (the same question, the same pictures, fresh sessions); it is cured only when the
                      two panels together do not raise it
    closure_second_judges  judges per family in the look at a fix version (default: as the first look,
                      `pilot_close_judges`); the two looks are then compared by shares
    closure_label     "off" | "report" | "act": the label "this needs a change upstream" of a fix session is
                      checked: by what the requested change would have to touch (reach, label_facts), and by a
                      seat that is not the author (judge/LABEL.md). act: the item's reason says what the check
                      found; a label that is not upheld leaves the item open as `unverified` or `bounds`.
                      A finding that is still there in the version that goes on and of which nobody said what a
                      cure needs is put to one seat as it stands (judge/REACH.md): what the seats of
                      closure_verify found still there after a kept fix, and every note of a shot of which no
                      fix was kept. The answer is the version's (closure/<shot>/reach_<version>.json), written
                      once, and never over a settlement another stage made since. What an item says
                      of its reach (`reach`, `needs`, and `reach_of`: the version it was asked of) is the answer
                      about the version that goes on: when a later version goes on and its seat cannot tell, is
                      silent or is not asked, the item says no reach, and the earlier answer stays in the record
                      of its own version, named in the item's reason. That holds with this key alone: whether
                      closure_verify is off, only reports, or its seats could not tell. A question carries at most
                      12 findings; a shot with more is asked in several questions, each finding in one
    closure_label_min 6: minutes of the label seat (waited for at most twice that and a minute)
    closure_verify    "off" | "report" | "act": after a fix is kept, each stated problem that went to the author
                      and has no second look of its own is asked of the new version, with its own question, by
                      seats that are not the author (judge/VERIFY.md). act: the answer is the item's `after`,
                      written once for a version (on a finding of the close look or the target probe `after`
                      stays that look's, which alone writes it, and the seats' answer is the item's `verify`).
                      A closing by rule that is carried on that version stands when
                      the seats cannot tell (the record says both); seats who find it still there reopen it.
                      A cure that only the seats of a round saw (a round that changed a locked result and was
                      kept on their answer) closes nothing: the item waits, open, for an answer about the version
                      that goes on by seats that are not the round's (`reopen.credit` "pending", the round's seats'
                      record under `round_cure`). It is asked like every other stated problem, and of such an
                      item the seats' answer is written as its `verify` and nothing else: the stage that made
                      the round reads it and is the one writer of the item's state. An item that stage has
                      written since (credited as repaired, or left again) is put to no seat of this module
                      again, and no reach is taken off it (round_item).
                      An item that a kept round left as it stood (the round changed no byte of what it shows,
                      and its stage says so on it: `reopen.outcome` "unchanged", with the version it replaced,
                      the lock it made and both digests of every view) keeps what it had: where the pictures of
                      its question are the same bytes nobody is asked and nothing is written on it, an earlier
                      answer of the seats is carried as for every item, no reach is taken off it, and no seat
                      says again what a cure of it needs. Where the pictures of its question are NOT the same
                      bytes the seats are asked as of every changed item, and the record says that the two
                      comparisons disagree. A cure seen on the version the round replaced then holds for the
                      version it made by the round's record of the digests (classify, stood_over), never
                      against this key's own evidence; the record names whose comparison it rests on.
                      An answer is the version's: a later version is asked again unless every picture the
                      answer was given on is the same there, byte for byte. Pictures that are the same bytes
                      show no change, whoever answered before: nobody is asked. An answer given on a problem's
                      own frames that did not see it cured stands where those frames are the same and the
                      strips are not; a "cured" does not, and none stands for a lock without those frames. A
                      problem's own frame is a reel frame INSIDE the frames it names. Nothing is seen cured on a question
                      that did not show the frames the problem names: a question carries the own frames of at
                      most 6 problems and at most 12 problems, a shot with more is asked in further questions
                      of the same seats, each problem in one; the record says what each was asked on. A problem
                      whose named frames the locks keep no picture of is asked on the strips: a frame of its own
                      that both strips hold counts as shown (the record says how many of the named frames each
                      strip holds and the size of a tile; the seats are told that size), else the seats are told
                      that their pictures do not hold it and their "cured" is no cure
    closure_verify_min 6, closure_verify_seats 2
    closure_refuse_repeat  0 | 1 | 2: a fix version is kept or dropped whole, and one element that passes fewer
                      judges than before drops it. With 1 the look at that element of the fix version is asked
                      again (fresh sessions) before the version is refused, and the refusal stands only when the
                      two panels together still show the drop by the same rule. With 2 the look at that element
                      of the version before is asked again as well: two looks are compared with two looks
    closure_refused_cures  "off" | "report" | "act": what a fix version that was looked at and not kept had
                      cured is not lost silently: the finding carries `undelivered` (the version, the judges'
                      counts, why the version was refused). act: its reason at delivery says so
    closure_triage_load  0 (no bound) | n: a triage question carries at most n findings; the others are not put
                      to that seat and say so
    closure_data_facts  false | true: what the scene's locked data says about the frames of a finding (events,
                      positions, distances) is given to the seats with the finding and kept on the item

Standard library only. No session is started here except through the caller's `ask` (pilots.asker).
"""
import copy
import hashlib
import json
import math
import re
import struct
import time
import zipfile
from pathlib import Path

import c2vtree
from fileio import read_json as read

HERE = c2vtree.ROOT
MODES = ('off', 'report', 'act')
CURES = ('flag', 'drop', 'clear')
REASONS = ('bounds', 'upstream_not_offered', 'upstream_refused', 'unverified', 'worse', 'still', 'unexamined', 'undelivered')
MEASURES = ('compose', 'session', 'kit')        # measures of a build and notes of sessions about their own work: counted apart
NOT_MADE = ('unobserved', 'not checked')         # the kinds the checks give to a record that a check or a measure was not made
MEASURED = 'measured_on'                        # on a finding that says what was measured of each version's file: {the name it was measured under: the finding as measured there}
REACH_BY = 'label seat, author named none'      # `reach_by` of a finding whose reach a seat named because its author named none
NOT_MADE_WHY = ('this records that a check was not made: no look at a picture closes it, only the record of the check made after all '
                '(closure_standard)')
LOAD = 12                                       # closure.MAX_PICTURES: more findings than this in one question cannot all be shown
FRAMES = 6                                      # problems with pictures of their own frames in one verify question (two pictures each: LOAD)
STRIP_SHOWS = True                              # a frame that both locks' strips hold inside the frames a problem names is a picture of it. False: no cure on
                                                # the strips for a problem that names frames (the stricter reading; the one-line switch)
STRIP_COLS = dict(take=3, shot=2)               # the tiles in a row of a lock's strip: a long take's stills (kit/reel.py STRIP_COLS), else four moments, two
                                                # rows of two (kit/shotcheck.py)
LENS_ROOM = .3                                  # kit/shotcheck.py, rule lens_ok: the lens within this share of the plan's lens_mm
ZONE_ROOM = .3                                  # kit/shotcheck.py, rule camera_zone_ok: metres around the plan's camera zone
LABEL_SCHEMA, VERIFY_SCHEMA = 'label_schema.json', 'verify_schema.json'
# the fix session's own knobs, as roles/FIX.md names them for every scene; the word a request uses -> the row of reach()
KNOBS = (('lens', 'lens'), ('focal', 'lens'), ('focus', 'focus'), ('aperture', 'focus'), ('f-stop', 'focus'), ('light', 'light'), ('lamp', 'light'),
         ('exposure', 'look'), ('camera', 'place'))


def validate(cfg):
    for key in ('closure_standard', 'closure_label', 'closure_verify', 'closure_refused_cures'):
        if cfg.get(key, 'off') not in MODES:
            raise ValueError('%s must be off, report or act' % key)
    if cfg.get('closure_cure', 'flag') not in CURES:
        raise ValueError('closure_cure must be flag, drop or clear')
    for key, minimum in (('closure_repeat', 0), ('closure_second_judges', 0), ('closure_triage_load', 0), ('closure_verify_seats', 1),
                         ('closure_refuse_repeat', 0)):
        if key in cfg and (type(cfg[key]) is not int or cfg[key] < minimum):
            raise ValueError('%s must be an integer >= %d' % (key, minimum))
    for key in ('closure_label_min', 'closure_verify_min'):
        if key in cfg and (type(cfg[key]) not in (int, float) or cfg[key] < 0 or not math.isfinite(cfg[key] * 120)):
            raise ValueError('%s must be finite nonnegative minutes' % key)
    if 'closure_data_facts' in cfg and type(cfg['closure_data_facts']) is not bool:
        raise ValueError('closure_data_facts must be true or false')


def wants(cfg, key):
    return (cfg or {}).get(key, 'off') in ('report', 'act')


def not_made(it):
    """Is this item the record that a check was not made, and no finding about the picture? The kinds the checks
    give such records (compose_report.py and the sessions' notes: `unobserved`; the intake: `not checked`) and the
    ledger's own source for what a look could not verify. The reason class `unverified` alone does not make an
    item one: a finding whose cure was tried and not verified (a fix nobody asked about, a cure seen on a revision
    before the lock) stands as unverified too, and a look at the delivered picture is what it waits for."""
    return it.get('kind') in NOT_MADE or it.get('source') == 'unverified'


def triage_aside(todo):
    """For closure.triage_begin() with closure_standard "act": (what goes to the seat, the records that a check was
    not made, which no judge of pictures is asked about)."""
    return [it for it in todo if not not_made(it)], [it for it in todo if not_made(it)]


# ---------------------------------------------------------------- the margin of a look
def flip(rec):
    """The least number of judges of a close look who would have to reject (more) for the flag rule to raise the
    element (pilots.outcome: a majority of one family, or one item of the card failed by two judges). None when
    nobody answered."""
    if not rec or rec.get('status') != 'examined':
        return None
    need = []
    for v in (rec.get('votes') or {}).values():
        a, f = v.get('answered', 0), v.get('fail', 0)
        if a:
            need.append(max(0, a // 2 + 1 - f))
    need.append(max(0, 2 - max([it.get('fail', 0) for it in (rec.get('items') or {}).values()] or [0])))
    return min(need)


def cure(rule, before, after, drop=2, scale=None):
    """Does a second look that does not raise a finding cure it? before, after: [judges that passed, judges that
    rejected] in the look at the version it was raised on and in the look at the version that goes on. scale: the
    size of the first panel over the size of the second, when they differ by design (closure_second_judges).
    Returns None when it does, else the sentence why not."""
    if rule == 'flag':
        return None
    if not before or not after:
        return 'the look does not raise it, and the votes of one of the two looks are not on record: nothing to measure a change by'
    k = scale or 1.0
    less, more = before[1] - after[1] * k, after[0] * k - before[0]
    said = '%d of %d judges reject it, before %d of %d' % (after[1], sum(after), before[1], sum(before))
    if rule == 'drop' and min(less, more) < max(1, int(drop)):
        return ('the look does not raise it (%s), but fewer than %d judges changed their answer: that is what the same judges do '
                'on an element nobody touched' % (said, max(1, int(drop))))
    if rule == 'clear' and (after[1] or sum(after) * k < sum(before)):
        return 'the look does not raise it (%s), but %s' % (said, 'a judge still rejects it' if after[1] else 'fewer judges answered than before')
    return None


def scale(cfg):
    """The first panel's size over the second's when `closure_second_judges` makes them differ, else None."""
    n = int(cfg.get('closure_second_judges', 0))
    first = int(cfg.get('pilot_close_judges', 3))
    return first / n if n > 0 and n != first else None


def second_cfg(cfg):
    """The config of the look at a fix version: more judges per family when `closure_second_judges` says so."""
    n = int(cfg.get('closure_second_judges', 0))
    return dict(cfg, pilot_close_judges=n) if n > 0 else cfg


def holds(cfg):
    """For closure.follow(): a function (item, what the look at the next version found) that says why an open finding
    of a close look is not taken back by that look (cure()), or None when it is. None when `closure_cure` is flag."""
    rule, drop, k = cfg.get('closure_cure', 'flag'), cfg.get('closure_drop', 2), scale(cfg)
    if rule == 'flag':
        return None
    return lambda it, f: cure(rule, it.get('passes'), f['item'].get('passes'), drop, k) if it.get('source') == 'close' else None


def repeat_file(run, sid, tag):
    return Path(run) / 'closure' / str(sid) / ('repeat_%s.json' % tag)


def after_follow(run, cfg, sid, tag):
    """After closure.follow(): what `closure_cure` and a repeat panel make of the cures the look at `tag` gave. A
    cure that the rule does not accept is `unverified`, with the reason; one that the two panels together raise
    is `still`. With a repeat panel the rule measures the two panels together, brought to the size of the first.
    Returns the ids it changed. The same call again changes nothing more."""
    import closure
    rule, drop = cfg.get('closure_cure', 'flag'), cfg.get('closure_drop', 2)
    again = (read(repeat_file(run, sid, tag)) or {}).get('result') or {}
    if rule == 'flag' and not again:
        return []
    out = []
    with closure.ledger(run) as d:
        for it in d['items']:
            if it.get('shot') != sid or it.get('source') != 'close' or it.get('after') != 'cured' or it.get('after_version') != tag:
                continue                            # closure.follow() has just said what the look says: only its cures are measured
            new, r = {}, again.get(str(it['id']).split(':', 2)[-1])
            before, both, k = it.get('passes'), it.get('after_passes'), scale(cfg)
            if r:
                new['repeat'] = dict(judges=r['judges'], level=r['level'], passes=r['passes'])
                if r['level'] == 'unconfirmed':
                    new.update(after='unverified', cure_rule='repeat', after_why='the second panel gave no answer: a cure that fewer than %d judges '
                               'decide is not confirmed' % max(1, int(drop)))
                elif r['level'] != 'none':
                    new.update(after='still', after_level=r['level'], cure_rule='repeat',
                               after_why='two panels together: ' + ('; '.join(r.get('findings') or []) or 'not accepted'))
                elif r['passes'] and before and sum(r['passes']):
                    both, k = r['passes'], sum(before) / sum(r['passes'])
            if 'after' not in new:
                why = cure(rule, before, both, drop, k)
                if why:
                    new.update(after='unverified', after_why=why, cure_rule=rule)
            if new and any(it.get(k) != v for k, v in new.items()):
                it.update(new, at=time.time())
                out.append(it['id'])
    return out


def repeat_begin(run, cfg, sid, tag, ask=None, log=print):
    """config closure_repeat: the cures of the look at `tag` that fewer than closure_drop judges decide go to a
    second panel: the same question and pictures, fresh sessions (`closeb_<tag>_<k>_<family><j>`). The question is
    written down before it is asked. Returns the state."""
    import closure
    import pilots
    f = repeat_file(run, sid, tag)
    st = read(f)
    if st and st.get('stage') != 'asking':
        return st
    if not st:
        st = dict(sid=sid, tag=tag, stage='done', elements=[], at=time.time())
        if int(cfg.get('closure_repeat', 0)) > 0 and float(cfg.get('closure_wait_min', 10)) > 0:
            look = read(pilots.state_file(run, sid, tag)) or {}
            recs = (pilots.load(run)['looks'].get(tag) or {}).get('close') or {}
            mine = {x['id']: x for x in closure.items(run, sid) if x.get('source') == 'close'}
            strip = Path(look['strip']) if look.get('strip') else Path(look.get('lock') or '.') / 'check' / 'strip.png'
            drop = max(1, int(cfg.get('closure_drop', 2)))
            for e in look.get('elements') or []:
                it, rec = mine.get('close:%s:%s' % (sid, e['k'])), recs.get(e['k'])
                b, a = (it or {}).get('passes'), closure.seats(rec)
                called = it and it.get('after_version') == tag and (it.get('after') == 'cured' or it.get('cure_rule') in CURES)
                if not called or not b or not a or rec.get('level') != 'none' or not e.get('picture'):
                    continue                        # only what the look at this version does not raise: a cure, or one the margin rule held back
                if b[1] - a[1] >= drop and (flip(rec) or 0) >= drop:
                    continue                        # a cure that a margin of closure_drop decides is not asked about again
                pics = [[str(e['picture']), 'CROP.png']] + ([[str(strip), 'SHOT.png']] if strip.is_file() else [])
                more = [dict(name='closeb_%s_%s_%s%d' % (tag, e['k'], m, j), family=m) for m in pilots.families(cfg)
                        for j in range(int(cfg.get('pilot_close_judges', 3)))]
                st['elements'].append(dict(k=e['k'], element=e, prompt=pilots.question(e), pictures=pics, judges=more))
            if st['elements']:
                st['stage'] = 'asking'
        closure.write(f, st)
        if st['stage'] == 'done':
            return st
    for e in st['elements']:
        for j in e['judges']:
            pilots.asker(ask)(j['name'], e['prompt'], [(Path(p), n) for p, n in e['pictures']], 'close_schema.json',
                              minutes=cfg.get('judge_min', 6), model=j['family'])
    st['stage'] = 'asked'
    closure.write(f, st)
    return st


def repeat_step(run, cfg, sid, tag, answer=None, finished=None, final=False, log=print):
    """Move the repeat panel on without waiting. True when it is done: its answers and the first panel's are
    counted together by the pilots' own rule (pilots.outcome) and after_follow() says what became of the cures."""
    import closure
    import lib
    import pilots
    f = repeat_file(run, sid, tag)
    st = read(f)
    if not st or st.get('stage') == 'done':
        return True
    if st['stage'] == 'asking':
        return False
    schema = json.loads((HERE / 'judge' / 'close_schema.json').read_text())
    is_done = finished or (lambda n: (lib.C.Q / 'done' / (n + '.json')).exists())
    got, waiting = {}, 0
    for e in st['elements']:
        for j in e['judges'] + (e['element'].get('judges') or []):
            a = (answer or lib.answer)(j['name'])
            if isinstance(a, dict) and lib.valid_answer(a, schema):
                got[j['name']] = a
            elif j in e['judges'] and not is_done(j['name']):
                waiting += 1
    if waiting and not final:
        return False
    st['result'] = {}
    for e in st['elements']:
        both = pilots.outcome(dict(e['element'], judges=(e['element'].get('judges') or []) + e['judges']), got, pilots.families(cfg), pilots.sat(cfg))
        ps = closure.seats(both)
        st['result'][e['k']] = dict(level=both['level'] if ps else 'none', passes=list(ps) if ps else None, findings=both['findings'],
                                    judges=[j['name'] for j in e['judges'] if j['name'] in got])
        if not st['result'][e['k']]['judges']:      # nobody of the second panel answered: the first look's word is not confirmed
            st['result'][e['k']].update(level='unconfirmed', findings=['the second panel gave no answer'])
    st.update(stage='done', open=waiting)
    closure.write(f, st)
    after_follow(run, cfg, sid, tag)
    return True


def repeat_wait(run, cfg, pairs, sleep=time.sleep, log=print, **kw):
    """Wait for the repeat panels of these (shot, version): at most closure_wait_min minutes from the first."""
    live = [(s, t) for s, t in pairs if (read(repeat_file(run, s, t)) or {}).get('stage') == 'asked']
    if not live:
        return
    limit = min((read(repeat_file(run, s, t)) or {}).get('at') or time.time() for s, t in live) + 60 * float(cfg.get('closure_wait_min', 10))
    while True:
        late = time.time() >= limit
        live = [(s, t) for s, t in live if not repeat_step(run, cfg, s, t, final=late, log=log, **{k: v for k, v in kw.items() if k != 'ask'})]
        if late or not live:
            return
        sleep(5)


# ---------------------------------------------------------------- a fix version that is about to be refused
def refuse_file(run, sid, tag):
    return Path(run) / 'closure' / str(sid) / ('refuse_%s.json' % tag)


def refuse_begin(run, cfg, sid, t0, t1, judged, ask=None, log=print):
    """config closure_refuse_repeat: the fix version t1 is about to be refused because an element passes fewer
    judges than in the version before, t0 (closure.regression). That one look decides for everything else the
    version changed, and judges asked twice about an element nobody touched differ by one or two of six often
    enough. So the look at each such element of t1 is asked again: the same question and pictures, fresh sessions
    (`closew_<t1>_<k>_<family><j>`), a panel of the size the look at a fix version has. judged: [(k, the rule's
    sentence)]. The question is written down before it is asked. Returns the state.
    closure_refuse_repeat 2: the count of the version before is one look as well, and it moves the same way, so
    the look at that element of t0 is asked again too (`closev_<t1>_<k>_<family><j>`: its own question and
    pictures), and the rule compares two looks with two looks."""
    import closure
    import pilots
    f = refuse_file(run, sid, t1)
    st = read(f)
    if st and st.get('stage') != 'asking':
        return st
    if not st:
        st = dict(sid=sid, before=t0, tag=t1, stage='done', elements=[], at=time.time())
        look = read(pilots.state_file(run, sid, t1)) or {}
        looks = pilots.load(run)['looks']
        r0, r1 = (looks.get(t0) or {}).get('close') or {}, (looks.get(t1) or {}).get('close') or {}
        strip = Path(look['strip']) if look.get('strip') else Path(look.get('lock') or '.') / 'check' / 'strip.png'
        mine = {x['id'] for x in closure.items(run, sid)}
        by_k = {e['k']: e for e in look.get('elements') or []}
        size = int(second_cfg(cfg).get('pilot_close_judges', 3))
        look0 = (read(pilots.state_file(run, sid, t0)) or {}) if int(cfg.get('closure_refuse_repeat', 0)) >= 2 else {}
        strip0 = Path(look0['strip']) if look0.get('strip') else Path(look0.get('lock') or '.') / 'check' / 'strip.png'
        by_k0 = {e['k']: e for e in look0.get('elements') or []}
        for k, sentence in judged:
            e = by_k.get(k)
            if not e or not e.get('picture') or float(cfg.get('closure_wait_min', 10)) <= 0:
                continue                            # nothing to show, or nobody waits: the first look's word stands
            pics = [[str(e['picture']), 'CROP.png']] + ([[str(strip), 'SHOT.png']] if strip.is_file() else [])
            more = [dict(name='closew_%s_%s_%s%d' % (t1, k, m, j), family=m) for m in pilots.families(cfg) for j in range(size)]
            fid = 'close:%s:%s' % (sid, k)
            st['elements'].append(dict(k=k, element=e, prompt=pilots.question(e), pictures=pics, judges=more, sentence=sentence,
                                       before=list(closure.seats(r0.get(k)) or []), first=list(closure.seats(r1.get(k)) or []),
                                       about=[fid] if fid in mine else []))      # the findings of the version before that are about this element
            e0 = by_k0.get(k)
            if e0 and e0.get('picture') and Path(e0['picture']).is_file() and closure.seats(r0.get(k)):
                st['elements'][-1]['look_before'] = dict(
                    element=e0, prompt=pilots.question(e0), pictures=[[str(e0['picture']), 'CROP.png']] + ([[str(strip0), 'SHOT.png']] if strip0.is_file() else []),
                    judges=[dict(name='closev_%s_%s_%s%d' % (t1, k, m, j), family=m) for m in pilots.families(cfg) for j in range(size)])
        if st['elements']:
            st['stage'] = 'asking'
        closure.write(f, st)
        if st['stage'] == 'done':
            return st
    for e in st['elements']:
        for x in (e, e.get('look_before')):
            for j in (x or {}).get('judges') or []:
                pilots.asker(ask)(j['name'], x['prompt'], [(Path(p), n) for p, n in x['pictures']], 'close_schema.json',
                                  minutes=cfg.get('judge_min', 6), model=j['family'])
    st['stage'] = 'asked'
    closure.write(f, st)
    return st


def refuse_step(run, cfg, sid, t1, answer=None, finished=None, final=False, log=print):
    """Move that panel on without waiting. True when it is done. A drop HOLDS when the two panels of the fix
    version together, brought to the size of the look before, still show it by the same rule and the same
    closure_drop (closure.regression). When nobody of the second panel answered, the first look's word stands, as
    it does without the key. With closure_refuse_repeat 2 the version before is two panels as well, brought to the
    size of its first look; when nobody of its second panel answered, its first look stands alone."""
    import closure
    import lib
    import pilots
    f = refuse_file(run, sid, t1)
    st = read(f)
    if not st or st.get('stage') == 'done':
        return True
    if st['stage'] == 'asking':
        return False
    schema = json.loads((HERE / 'judge' / 'close_schema.json').read_text())
    is_done = finished or (lambda n: (lib.C.Q / 'done' / (n + '.json')).exists())
    got, waiting = {}, 0
    for e in st['elements']:
        b = e.get('look_before') or {}
        new = e['judges'] + (b.get('judges') or [])
        for j in new + (e['element'].get('judges') or []) + ((b.get('element') or {}).get('judges') or []):
            a = (answer or lib.answer)(j['name'])
            if isinstance(a, dict) and lib.valid_answer(a, schema):
                got[j['name']] = a
            elif j in new and not is_done(j['name']):
                waiting += 1
    if waiting and not final:
        return False
    r0 = ((pilots.load(run)['looks'].get(st['before']) or {}).get('close') or {})
    fams, sat = pilots.families(cfg), pilots.sat(cfg)
    st['result'] = {}
    for e in st['elements']:
        first = e['element'].get('judges') or []
        answered = [j['name'] for j in e['judges'] if j['name'] in got]
        both = pilots.outcome(dict(e['element'], judges=first + e['judges']), got, fams, sat)
        only = pilots.outcome(dict(e['element'], judges=e['judges']), got, fams, sat)
        k = (scale(cfg) or 1.0) * len(first) / max(1, len(first) + len(e['judges']))
        b = e.get('look_before') or {}
        first0, again0 = (b.get('element') or {}).get('judges') or [], [j for j in b.get('judges') or [] if j['name'] in got]
        before, k0, twice = r0.get(e['k']) or {}, None, {}
        if again0:                                  # two looks at the version before: both panels, at the size of its first look
            before = pilots.outcome(dict(b['element'], judges=first0 + b['judges']), got, fams, sat)
            k0 = len(first0) / max(1, len(first0) + len(b['judges']))
            twice = dict(before_second=list(closure.seats(pilots.outcome(dict(b['element'], judges=b['judges']), got, fams, sat)) or []),
                         before_both=list(closure.seats(before) or []), before_judges=[j['name'] for j in again0])
        if not answered:
            verdict, said = 'unconfirmed', e['sentence'] + ' (asked again, and the second panel gave no answer)'
        else:
            said = closure.regression(before, both, cfg.get('closure_drop', 2), k, k0)
            verdict = 'held' if said else 'not_held'
            said = (said + (' (two looks at the fix, two at the version before)' if again0 else ' (two looks at the fix)')) if said else None
        st['result'][e['k']] = dict(verdict=verdict, sentence=said, before=e['before'], first=e['first'], second=list(closure.seats(only) or []),
                                    both=list(closure.seats(both) or []), judges=answered, about=e['about'], **twice)
    st.update(stage='done', open=waiting)
    closure.write(f, st)
    return True


def refuse_check(run, cfg, sid, st2, ask=None, answer=None, finished=None, sleep=time.sleep, log=print):
    """For closure.Closure.second(). st2: the saved comparison of a fix version with the version before (`worse`:
    the rule's sentences; `judged`: [(k, sentence)] for those that are judges' counts). Asks the look again, waits
    within closure_wait_min, and returns the sentences that stand: what a measure found (an element that left the
    frame, a target the probe lost) and every drop that held or could not be asked about again."""
    judged = [tuple(x) for x in st2.get('judged') or []]
    if not judged:
        return list(st2['worse'])
    st = refuse_begin(run, cfg, sid, st2['before'], st2['after'], judged, ask=ask, log=log)
    if st.get('stage') == 'asked':
        _wait([lambda final: refuse_step(run, cfg, sid, st2['after'], answer=answer, finished=finished, final=final, log=log)],
              (st.get('at') or time.time()) + 60 * float(cfg.get('closure_wait_min', 10)), sleep)
    res = (read(refuse_file(run, sid, st2['after'])) or {}).get('result') or {}
    out = []
    for w in st2['worse']:
        r = res.get(next((k for k, said in judged if said == w), None))
        if r is None:
            out.append(w)
        elif r['verdict'] != 'not_held':
            out.append(r['sentence'])
        else:
            log('shot', sid, 'the fix', st2['after'], ': "%s" did not hold when the look was asked again (second panel %s, both %s; before %s)'
                % (w, r['second'], r['both'], r['before']))
    return out


def undelivered(run, cfg, sid, last, refused, log=print):
    """config closure_refused_cures: what a fix version that was not delivered had cured is not lost silently.
    last: the tag of the delivered version. refused: [dict(tag, why)] of the fix versions of this shot that were
    looked at and not kept. A finding that is not closed and that the look at such a version does not raise (with
    an answer, inside the frames the plan gives it) gets `undelivered`: the version, the judges' counts of both
    looks, whether the margin is one the rule for "worse" would count, and why the version was refused. With "act"
    its settlement says so: `left`, class `undelivered`. Returns the ids."""
    import closure
    mode, out = cfg.get('closure_refused_cures', 'off'), []
    if mode not in ('report', 'act') or not refused:
        return out
    looks = [(r, closure.look_of(run, sid, r['tag'])) for r in refused]
    with closure.ledger(run) as d:
        for it in d['items']:
            if it.get('shot') != sid or it.get('state') in ('dismissed', 'explained') or it.get('undelivered'):
                continue
            if it.get('after') == 'cured' and it.get('after_version') == last:
                continue                            # cured in the version that is delivered
            for r, found in looks:
                f = found.get(it['id'])
                if not f or not f['examined'] or not f['verified'] or f['raised']:
                    continue
                p0, p1 = it.get('passes'), f['item'].get('passes')
                counts = ' (%d of %d judges pass it there, %d of %d in the delivered version)' % (p1[0], sum(p1), p0[0], sum(p0)) if p0 and p1 else ''
                said = 'cured in a version that was not delivered: the look at %s does not raise it%s; that version was not kept (%s)' % (r['tag'], counts, r['why'])
                new = dict(undelivered=dict(version=r['tag'], passes=p1, before=p0, refused=r['why'],
                                            margin=cure('drop', p0, p1, cfg.get('closure_drop', 2), scale(cfg)) if it.get('source') == 'close' else None))
                if mode == 'act' and it.get('state') in ('note', 'repair', 'left'):
                    closure._past(it)
                    new.update(state='left', by='closure', why=said, open_reason={'class': 'undelivered', 'detail': said})
                it.update(new, at=time.time())
                out.append(it['id'])
                break
    if out:
        log('shot', sid, ': %d finding(s) were cured in a version that was not delivered: %s' % (len(out), sorted(out)))
    return out


def undelivered_close(cfg, d):
    """At the end of the scene, inside the ledger's lock, with closure_refused_cures "act": a finding that stood open
    until now and was cured in a version that was not delivered says so in its reason."""
    for it in d['items']:
        u = it.get('undelivered')
        if u and it.get('state') == 'left' and (it.get('open_reason') or {}).get('class') != 'undelivered':
            p0, p1 = u.get('before'), u.get('passes')
            counts = ' (%d of %d judges pass it there, %d of %d in the delivered version)' % (p1[0], sum(p1), p0[0], sum(p0)) if p0 and p1 else ''
            said = 'cured in a version that was not delivered: the look at %s does not raise it%s; that version was not kept (%s)' % (u['version'], counts, u['refused'])
            it.update(open_reason={'class': 'undelivered', 'detail': said}, why='%s. %s' % (said, it.get('why') or ''), at=time.time())


def undelivered_list(d):
    """For the scene's summary: the findings a version that was not delivered had cured."""
    return [dict(id=it['id'], shot=it.get('shot'), text=it.get('text'), **it['undelivered'])
            for it in sorted(d['items'], key=lambda x: x['id']) if it.get('undelivered')]


# ---------------------------------------------------------------- a triage question that can be looked at
def triage_cut(todo, load):
    """config closure_triage_load: the findings one triage question carries, and those it does not. Findings of
    the judges and the reviews go before measures and session notes, `address` before `report`; the order among
    equals is kept."""
    if load <= 0 or len(todo) <= load:
        return todo, []
    rank = sorted(range(len(todo)), key=lambda i: (todo[i].get('source') in MEASURES, todo[i].get('level') != 'address', i))
    keep = set(rank[:load])
    return [it for i, it in enumerate(todo) if i in keep], [it for i, it in enumerate(todo) if i not in keep]


def load_why(load):
    return 'a triage question carries at most %d findings (closure_triage_load): this one was put to no seat' % load


# ---------------------------------------------------------------- what the locked data says about a moment
def data_dir(run):
    run = Path(run)
    return next((p for p in (run / 'hand' / 'data', run / 'data' / 'chosen' / 'data') if (p / 'META.json').is_file()), None)


def _npy(blob):
    """(shape, values row by row) of a .npy file of little-endian floats in C order (what the data programs save)."""
    if blob[:6] != b'\x93NUMPY':
        raise ValueError('not a .npy file')
    n = struct.unpack('<H', blob[8:10])[0] if blob[6] == 1 else struct.unpack('<I', blob[8:12])[0]
    at = 10 if blob[6] == 1 else 12
    head = blob[at:at + n].decode('latin1')
    m = re.search(r"'descr':\s*'([<|=]?)f(4|8)'", head)
    shape = tuple(int(x) for x in re.findall(r'\d+', re.search(r"'shape':\s*\(([^)]*)\)", head).group(1)))
    if not m or 'True' in re.search(r"'fortran_order':\s*(\w+)", head).group(1):
        raise ValueError('not little-endian floats in C order')
    return shape, m.group(2), at + n


def _rows(blob, rows):
    shape, size, at = _npy(blob)
    width = 1
    for s in shape[1:]:
        width *= s
    step = int(size) * width
    fmt = '<%d%s' % (width, 'f' if size == '4' else 'd')
    return {r: struct.unpack_from(fmt, blob, at + r * step) for r in rows if 0 <= r < (shape[0] if shape else 1)}


def _said(v):
    """A value of an event as a seat can read it: numbers to four digits, lists of numbers too."""
    if isinstance(v, float):
        return '%.4g' % v
    if isinstance(v, (list, tuple)):
        return '[%s]' % ', '.join(_said(x) for x in v)
    return str(v)


def _is_place(chan, width):
    """Are the first three columns of a channel a place in metres? Read from the unit the data itself declares
    (`m m m ...`, `m, rad`, or `m` for three columns), never from the channel's name."""
    unit = [u for u in re.split(r'[\s,]+', str((chan or {}).get('unit') or '')) if u]
    return width >= 3 and bool(unit) and unit[0] == 'm' and (len(unit) < 3 or unit[:3] == ['m', 'm', 'm'])


def data_facts(run, frames, names=(), text='', limit=10):
    """What the scene's locked data says about frames [a, b] of the scene's clock (frame f covers the seconds
    (f - 1) / fps to f / fps, as qcsort.planned counts): the events in them and in the frame on either side, and
    of each channel in `names` (or named in `text`, by its own name or the name of what it moves) the value at the
    first and the last of the frames, with the speed of a pose and the distance between two poses. Lines of text,
    [] when the scene has no data or the frames are not known. Nothing here knows what a channel is a channel of."""
    d = data_dir(run)
    if not d or not frames:
        return []
    meta = read(d / 'META.json') or {}
    try:
        fps, rate, t0 = float(meta.get('fps') or 24), float(meta['rate']), float(meta.get('t0') or 0)
        a, b = int(frames[0]), int(frames[1])
    except (KeyError, TypeError, ValueError, IndexError):
        return []
    lines, lo, hi = [], (a - 2) / fps, (b + 1) / fps
    try:
        ev = [json.loads(ln) for ln in (d / 'events.jsonl').read_text().splitlines() if ln.strip()]
    except (OSError, ValueError):
        ev = []
    near = [e for e in ev if isinstance(e, dict) and isinstance(e.get('t'), (int, float)) and lo <= e['t'] < hi]
    for e in near[:limit]:
        f = math.floor(e['t'] * fps) + 1
        more = ', '.join('%s %s' % (k, _said(v)) for k, v in e.items() if k not in ('t', 'kind'))
        lines.append('event "%s" at %.4f s: frame %d, %.2f of a frame after it begins%s' % (e.get('kind'), e['t'], f, e['t'] * fps - (f - 1), ' (%s)' % more if more else ''))
    if len(near) > limit:
        lines.append('(%d more events in these frames are not listed)' % (len(near) - limit))
    if not near:
        lines.append('the data has no event in frames %d to %d or in the frame before and after' % (a, b))
    chans = meta.get('channels') or {}
    con = (read(Path(run) / 'hand' / 'contracts.json') or {}).get('data') or {}
    moved = {c.get('name'): c.get('to') for c in con.get('channels') or [] if isinstance(c, dict)}
    told = set(_named(text, [dict(id=n, names=[n, moved.get(n)]) for n in chans])) if text else set()
    want = [n for n in chans if n in names or n in told][:4]
    if want:
        ia, ib = round(((a - 1) / fps - t0) * rate), round((b / fps - t0) * rate)
        dt = max(1, round(rate / fps / 4))
        try:
            with zipfile.ZipFile(d / 'channels.npz') as z:
                got = {n: _rows(z.read('c_%s.npy' % n), (ia, ia + dt, ib - dt, ib)) for n in want}
        except (OSError, KeyError, ValueError, zipfile.BadZipFile, struct.error, AttributeError):
            got = {}
        pos = {}
        for n, rows in got.items():
            if ia not in rows or ib not in rows:
                continue
            unit = (chans[n] or {}).get('unit') or ''
            what = ' '.join(str((chans[n] or {}).get('what') or '').split())[:120]
            head = 'channel %s (%s%s)' % (n, unit, '; ' + what if what else '')
            va, vb = rows[ia], rows[ib]
            if _is_place(chans[n], len(va)):
                pos[n] = (va[:3], vb[:3])
                sp = [math.dist(rows[i][:3], rows[j][:3]) * rate / dt for i, j in ((ia, ia + dt), (ib - dt, ib)) if i in rows and j in rows]
                lines.append('%s: at the start of frame %d at (%.4f, %.4f, %.4f), at the end of frame %d at (%.4f, %.4f, %.4f)%s'
                             % (head, a, *va[:3], b, *vb[:3], ', speed %.3f then %.3f per second' % tuple(sp) if len(sp) == 2 else ''))
            elif len(va) > 1:
                lines.append('%s: %s at the start of frame %d, %s at the end of frame %d' % (head, _said(list(va[:6])), a, _said(list(vb[:6])), b))
            else:
                lines.append('%s: %.6g at the start of frame %d, %.6g at the end of frame %d' % (head, va[0], a, vb[0], b))
        ns = sorted(pos)
        for i, n in enumerate(ns):
            for m in ns[i + 1:]:
                lines.append('distance between the centres of %s and %s: %.4f at the start of frame %d, %.4f at the end of frame %d'
                             % (n, m, math.dist(pos[n][0], pos[m][0]), a, math.dist(pos[n][1], pos[m][1]), b))
    return lines


def with_facts(run, todo, ids, text):
    """config closure_data_facts: the facts of the locked data for the findings of a question, as a last section of
    its text, and kept on each item (`facts`). ids: {F1: item id}."""
    import closure
    by, blocks = {v: k for k, v in ids.items()}, []
    for it in todo:
        if it['id'] not in by or not it.get('frames'):
            continue
        facts = data_facts(run, it['frames'], text=str(it.get('text') or ''))
        if facts:
            blocks.append('%s: %s' % (by[it['id']], '; '.join(facts)))
            with closure.ledger(run) as d:
                x = next((x for x in d['items'] if x['id'] == it['id']), None)
                if x is not None and x.get('facts') != facts:
                    x['facts'] = facts
    if not blocks:
        return text
    return text + ('\n\nWhat the scene\'s data says about the frames of these findings. The data is what moves the things of the shot; it '
                   'was measured, not judged, and a picture cannot contradict it:\n\n' + '\n'.join(blocks))


# ---------------------------------------------------------------- what a change in a shot would have to touch
def reach(run, sid, lock_out=None):
    """The table of what holds a shot, from the run's own records: rows dict(id, kind, locked, names, what, rule,
    ...). kind: data (a channel of the locked data, `data#ch:<name>`), set (a package of the set, `set:<id>`), plan
    (a field of the shot's contract that a lock rule holds, `plan#<field>`), shot (what the shot's own session may
    change, `shot:<sid>#<knob>`, with its bound where a rule gives one). Three different things can forbid a
    change (the data's pin, the plan's contract, the set); the table says which, and by how much where a number
    decides (the lens)."""
    run = Path(run)
    con = read(run / 'hand' / 'contracts.json') or {}
    shot = next((s for s in con.get('shots') or [] if str(s.get('id')) == str(sid)), {})
    data = con.get('data') or {}
    check = (read(Path(lock_out) / 'check' / 'check.json') if lock_out else None) or {}
    rows = []
    for c in data.get('channels') or []:
        if isinstance(c, dict) and c.get('name'):
            rows.append(dict(id='data#ch:%s' % c['name'], kind='data', locked=True, names=[n for n in (c['name'], c.get('to')) if n],
                             what=c.get('what'), rule='data_match_ok'))
    for m in con.get('medium') or []:
        if isinstance(m, dict) and m.get('part') and m.get('shot') in (None, sid):
            rows.append(dict(id='data#medium:%s' % m['part'], kind='data', locked=True, names=[m['part']], what=m.get('what'), rule='the bake\'s pin'))
    for r in read(run / 'hand' / 'regions.json') or []:
        if isinstance(r, dict) and r.get('id'):
            rows.append(dict(id='set:%s' % r['id'], kind='set', locked=True, names=[r['id']], what=r.get('title'), rule='the set is built before the shot'))
    for field, rule in (('frames', 'frames_ok'), ('must_see', 'must_see_ok'), ('subject', 'subject_in_frame_ok'), ('shutter', 'the contract'),
                        ('camera_kind', 'camera_kind_ok')):
        if shot.get(field) is not None:
            rows.append(dict(id='plan#%s' % field, kind='plan', locked=True, names=[], what=shot.get(field) if not isinstance(shot.get(field), (list, dict)) else None, rule=rule))
    if shot.get('lens_mm') is not None:
        rows.append(dict(id='plan#lens_mm', kind='plan', locked=True, names=[], what='the plan\'s lens, %s mm: the shot\'s lens stays within %d %% of it'
                         % (shot['lens_mm'], LENS_ROOM * 100), rule='lens_ok'))
    if shot.get('camera_zone') is not None:
        rows.append(dict(id='plan#camera_zone', kind='plan', locked=True, names=[], what='where the plan lets the camera stand', rule='camera_zone_ok'))
    ride = next((r.get('on') for r in data.get('rides') or [] if isinstance(r, dict) and str(r.get('object')) in ('CAM_%s' % sid, 'CAM')), None)
    rows.append(dict(id='shot:%s#place' % sid, kind='data' if ride else 'shot', locked=bool(ride), names=[],
                     what='where the camera stands and points', rule='data_match_ok' if ride else 'camera_zone_ok',
                     **({'by': 'data#ch:%s' % ride} if ride else {'bound': 'the plan\'s camera zone and %.1f m around it' % ZONE_ROOM})))
    lens0 = shot.get('lens_mm')
    now = next((p.get('equivalent_mm') or p.get('lens') for p in check.get('camera_path') or [] if isinstance(p, dict)), None) or lens0
    row = dict(id='shot:%s#lens' % sid, kind='shot', locked=False, names=[], what='the lens', rule='lens_ok')
    if isinstance(lens0, (int, float)) and lens0 > 0 and isinstance(now, (int, float)) and now > 0:
        row.update(plan_mm=lens0, now_mm=now, longer_pct=round(((1 + LENS_ROOM) * lens0 / now - 1) * 100, 1),
                   shorter_pct=round((1 - (1 - LENS_ROOM) * lens0 / now) * 100, 1),
                   bound='within %d %% of the plan\'s %g mm: from here up to %.0f %% longer or %.0f %% shorter' % (
                       LENS_ROOM * 100, lens0, ((1 + LENS_ROOM) * lens0 / now - 1) * 100, (1 - (1 - LENS_ROOM) * lens0 / now) * 100))
    rows.append(row)
    for knob, what in (('focus', 'the focus and the depth of field'), ('light', 'the light of the shot'), ('look', 'the exposure and the look of the picture'),
                       ('things', 'the shot session\'s own secondary things')):
        rows.append(dict(id='shot:%s#%s' % (sid, knob), kind='shot', locked=False, names=[], what=what, rule=None))
    return rows


def reach_text(rows):
    out = []
    for r in rows:
        out.append('- `%s` %s: %s%s' % (r['id'], 'LOCKED (%s)' % r['kind'] if r['locked'] else 'the fix session may change it',
                                       ' '.join(str(r.get('what') or ', '.join(r.get('names') or [])).split())[:160],
                                       '. %s' % r['bound'] if r.get('bound') else ('. It rides %s' % r['by'] if r.get('by') else '')))
    return '\n'.join(out)


def _name_pattern(name):
    """A name of the run's records as a text may write it: `RIG_ballA` is also "ballA", "ball A", "ball_a". None for
    a name too short to be told from a word of the language."""
    bare = re.sub(r'^[A-Z]+_', '', str(name))
    parts = re.findall(r'[A-Z]?[a-z]+|[A-Z]+(?![a-z])|\d+', bare)
    if sum(len(x) for x in parts) < 4:
        return None
    return r'(?<![a-z0-9])%s(?![a-z0-9])' % r'[\s_-]?'.join(re.escape(x.lower()) for x in parts)


def _named(text, rows):
    """The rows whose own names a text uses (a channel, the thing it moves, a package): whole words, any case. A
    name that is also a word of the language is found where the word is: this is a hint for a seat, no verdict."""
    low, out = str(text).lower(), []
    for r in rows:
        for n in r.get('names') or []:
            pat = _name_pattern(n)
            if pat and re.search(pat, low):
                out.append(r['id'])
                break
    return out


def problem_number(text):
    m = re.match(r'^\s*(\d+)[.):]\s', str(text or ''))
    return int(m.group(1)) if m else None


def acted_on(notes, n):
    """Do a fix session's notes name problem n of its review among what it changed (outside its `DATA FIXED` lines)?
    Read by the numbers at the head of a line or after "problem", never by the words."""
    if n is None:
        return False
    for ln in str(notes or '').splitlines():
        s = ln.strip().lstrip('-*> ')
        if s.upper().startswith('DATA FIXED'):
            continue
        head = re.match(r'^\**\s*((?:\d+\s*(?:,|and|&)?\s*)+)\**\s*(?:[—\-:.)]|\*\*)', s)
        if head and n in {int(x) for x in re.findall(r'\d+', head.group(1))}:
            return True
        if re.search(r'\b(?:problem|issue|point|item|no\.?|#)\s*%d\b' % n, s, re.I):
            return True
    return False


def label_facts(rows, problem, asked='', notes='', sid=None, number=None):
    """What can be said of a label "this needs a change upstream" without a judge. problem: the words of the
    labelled problem (with its number in the review, or the number as `number`); asked: the change its reviewer
    suggested; notes: the fix session's notes. Returns dict(locked: ids of locked rows the request names by their own names, free: ids of the
    session's own knobs it names, lens: what a stated change of the lens comes to against the plan's bound, acted:
    the author's notes name the problem among what was changed, verdict, why). The verdict is `refused` when a
    stated change of the lens is within the plan's bound, or the author worked on the problem (both are numbers
    of the records, not words); otherwise `unchecked`: the names a request uses are a hint for the seat, that a
    cure is locked does not settle the problem, and what no record names is not decided here."""
    text = '%s %s' % (problem or '', asked or '')
    low = text.lower()
    locked = _named(text, [r for r in rows if r['locked']])
    free = []
    by_knob = {r['id'].split('#', 1)[-1]: r for r in rows if r['id'].startswith('shot:')}
    for word, knob in KNOBS:
        r = by_knob.get(knob)
        if r and re.search(r'(?<![a-z])%s' % re.escape(word), low) and r['id'] not in free and r['id'] not in locked:
            (locked if r['locked'] else free).append(r['id'])
    lens = None
    r = by_knob.get('lens')
    m = re.search(r'lens[^.;]{0,40}?([+-]?\d+(?:\.\d+)?)\s*%|([+-]?\d+(?:\.\d+)?)\s*%\s*(?:longer|shorter|tighter|wider)\s+lens', low)
    if r and m and r.get('longer_pct') is not None:
        pct = abs(float(m.group(1) or m.group(2)))
        room = r['longer_pct']
        lens = dict(asked_pct=pct, in_reach_pct=room, over_by=round(max(0.0, pct - room), 1),
                    says='a lens %g %% longer is %s' % (pct, 'in the fix session\'s reach' if pct <= room else
                                                       'over the plan\'s bound by %g points (rule lens_ok); up to %g %% longer is in its reach' % (round(pct - room, 1), room)))
    acted = acted_on(notes, number if number is not None else problem_number(problem))
    if acted:
        verdict, why = 'refused', ('the fix session\'s own notes name this problem among what it changed: it was worked on in the shot, and its '
                                   'question was not asked of the new version')
    elif lens and lens['in_reach_pct'] >= 1:
        verdict, why = 'refused', 'a part of what was asked is the fix session\'s own to change: ' + lens['says']
    elif locked or free:
        verdict, why = 'unchecked', 'the change that was asked names %s; whether the problem has a cure in the shot is not decided by that' % '; '.join(
            x for x in ('what is locked (%s)' % ', '.join(locked) if locked else '', 'what the fix session may change (%s)' % ', '.join(free) if free else '') if x)
    else:
        verdict, why = 'unchecked', 'no record of the run names what the request would have to change'
    return dict(locked=locked, free=free, lens=lens, acted=acted, verdict=verdict, why=why)


# ---------------------------------------------------------------- one question to seats that are not the author
def _panel_begin(run, f, st, schema, ask=None, log=print):
    """Write the question down, then ask each seat. st: sid, tag, seats [{name, model}], prompt, pictures, minutes.
    A seat that has a `prompt` (and `pictures`) of its own is asked that one (several questions of one kind, side
    by side)."""
    import closure
    import lib
    import pilots
    old = read(f)
    if old and old.get('stage') != 'asking':
        return old
    st = old or dict(st, stage='asking', at=time.time())
    closure.write(f, st)
    asked = []
    for s in st['seats']:
        try:
            pilots.asker(ask)(s['name'], s.get('prompt') or st['prompt'], [(Path(p), n) for p, n in s.get('pictures') or st['pictures']], schema, minutes=st['minutes'],
                              model=s['model'])
            asked.append(s['name'])
        except lib.QuestionChanged:
            raise
        except Exception as e:                      # no prepared home to spare, a picture that is gone
            log('seat', s['name'], 'not asked:', repr(e)[:200])
    st.update(stage='asked' if asked else 'done', asked=asked, **({} if asked else {'unasked': 'no seat could be asked'}))
    closure.write(f, st)
    return st


def _panel_step(run, f, schema, answer=None, finished=None, final=False):
    """(done, {seat: answer}) of a question that was asked. A seat that ended without a valid answer is not asked
    again: what it was asked about is not verified."""
    import lib
    import pilots
    st = read(f)
    if not st or st.get('stage') == 'done':
        return True, (st or {}).get('answers') or {}
    if st['stage'] == 'asking':
        return False, {}
    form = json.loads((HERE / 'judge' / schema).read_text())
    is_done = finished or (lambda n: (lib.C.Q / 'done' / (n + '.json')).exists())
    got, waiting = {}, 0
    for s in st['seats']:
        if s['name'] not in st.get('asked', []):
            continue
        a = answer(s['name']) if answer else pilots.checked_ballot(run, s['name'], s.get('prompt') or st['prompt'], [(Path(p), n) for p, n in s.get('pictures') or st['pictures']],
                                                                   schema, s['model'])
        if isinstance(a, dict) and lib.valid_answer(a, form):
            got[s['name']] = a
        elif not is_done(s['name']):
            waiting += 1
    if waiting and not final:
        return False, got
    return True, got


def _wait(steps, limit, sleep):
    """steps: callables(final) -> done."""
    live = list(steps)
    while live:
        late = time.time() >= limit
        live = [s for s in live if not s(late)]
        if late:
            return
        if live:
            sleep(5)


def _shot_pictures(lock_out):
    ck = Path(lock_out) / 'check'
    return [(p, n) for p, n in ((ck / 'strip.png', 'SHOT.png'), (ck / 'mid_small.jpg', 'MID.jpg')) if p.is_file()]


def _families(cfg):
    import pilots
    return list(pilots.families(cfg))


# ---------------------------------------------------------------- the label "this needs a change upstream"
def label_file(run, sid):
    return Path(run) / 'closure' / str(sid) / 'label.json'


def note_ids(cfg):
    """config closure_standard or closure_label "act": the notes a fix author gets carry the ids of their findings
    (closure.notes_text), so that what the author says of a finding is joined to its item by the id and not by a
    reader of its words."""
    return cfg.get('closure_standard', 'off') == 'act' or cfg.get('closure_label', 'off') == 'act'


def note_answers(run, sid, notes=None, session=None):
    """What the author of a shot's fix wrote about a finding by its id: a line of its notes that carries the id of
    an item of the shot in square brackets, at its head or after the words `DATA FIXED:`. The item gains
    `author_says` (by, words, upstream: the line is one of the author's `DATA FIXED` lines). A problem that the stage
    entered from such a line (label_items) and that names an id gains `of`, the id of the finding it is about. This
    is a record of what the author said, joined by the id; it is evidence of nothing and no closing reads it.
    notes: the text (read from the fix session's folder when None). Returns {id: author_says}."""
    import closure
    if notes is None:
        try:
            import lib
            notes = (lib.C.S / (str(sid) + 'fix') / 'work' / 'out' / 'FIXNOTES.md').read_text(errors='replace')
        except (OSError, AttributeError, TypeError):
            notes = ''
    ids = {it['id'] for it in closure.items(run, sid)}
    said = {}
    for ln in str(notes).splitlines()[:400]:
        m = re.match(r'^[\s>*-]*(DATA FIXED:\s*)?\[([^\]\s]+)\][\s:,.-]*(.*)$', ln, re.I)
        if m and m.group(2) in ids and m.group(2) not in said:
            words = ' '.join(m.group(3).split())
            up = bool(m.group(1)) or bool(re.match(r'DATA FIXED\b', words, re.I))
            said[m.group(2)] = dict(by=session or '%sfix' % sid, words=re.sub(r'^DATA FIXED:\s*', '', words, flags=re.I)[:300], upstream=up)
    twins = {}
    for it in label_items(run, sid):
        m = re.match(r'^\s*\[([^\]\s]+)\]', str(it.get('text') or ''))
        if m and m.group(1) in ids and m.group(1) != it['id']:
            twins[it['id']] = m.group(1)
    if said or twins:
        with closure.ledger(run) as d:
            for it in d['items']:
                new = {}
                if it['id'] in said and it.get('author_says') != said[it['id']]:
                    new['author_says'] = said[it['id']]
                if it['id'] in twins and it.get('of') != twins[it['id']]:
                    new['of'] = twins[it['id']]
                if new:
                    it.update(new, at=time.time())
    return said


def label_items(run, sid):
    """The items of a shot that stand on a fix session's own label (sched.motion_noted): left by the stage, or,
    where the stage leaves such an item open for a later round to act on, the open item (its record is written and
    its state is that round's to decide; the tree alone never leaves one open). Not an item that a kept round has
    acted on since (round_item): the label was the reason for that round, and what the round made of it is asked
    of the version that goes on, not the label again."""
    import closure
    return [it for it in closure.items(run, sid) if it.get('source') == 'review' and (it.get('by') in ('sched', 'label') or it['state'] == 'open')
            and not round_item(it) and re.match(r'^motion\d+$', str(it['id']).split(':', 2)[-1])]


def review_problem(run, sid, text):
    """(the words, the suggested change, the number) of the problem of a shot's review that a label is about: by its
    number, else by its words. ('', '', None) when the review does not have it."""
    try:
        lines = (Path(run) / 'reviews' / ('%s.md' % sid)).read_text(errors='replace').splitlines()
    except OSError:
        return '', '', None
    n, found, best = problem_number(text), [], (0.0, None)
    for i, ln in enumerate(lines):
        m = re.match(r'^(\d+)\. (.*)$', ln)
        if m:
            nxt = lines[i + 1] if i + 1 < len(lines) else ''
            change = re.sub(r'^\s+(Suggested change:|The viewer needs to see)\s*', '', nxt).strip() if re.match(r'^\s+(Suggested change:|The viewer needs to see)', nxt) else ''
            found.append((int(m.group(1)), m.group(2).strip(), change))
    words = lambda s: set(re.findall(r'[a-z]{4,}', str(s).lower()))  # noqa: E731
    for k, t, c in found:
        s = len(words(t) & words(text)) / max(1, len(words(t)))
        if k == n and s >= .5:
            return t, c, k
        if s > best[0]:
            best = (s, (t, c, k))
    return best[1] if best[0] >= .6 else ('', '', None)


def label_begin(run, cfg, sid, lock_out, ask=None, log=print, notes=None, author=None, kept=None):
    """config closure_label: the labels of a shot's fix session are checked. First by the records (label_facts);
    then one seat that is not the author is asked about every label the records do not refuse: what the requested
    change would have to touch (ids of reach()), and whether the problem has a cure in the fix session's reach.
    lock_out: the lock folder of the version the review saw. notes: the fix session's notes (read from its folder
    when None). author: the family of the fix session, when known: the seat is of another family where the run
    has one. kept: False when the fix of the session that wrote the labels was thrown away (the delivered version
    is then the one the review was written about, and the items say so). Returns the state."""
    import closure
    f = label_file(run, sid)
    st = read(f)
    if st and st.get('stage') != 'asking':
        return st
    if not st:
        if notes is None:
            try:
                import lib
                notes = (lib.C.S / (str(sid) + 'fix') / 'work' / 'out' / 'FIXNOTES.md').read_text(errors='replace')
            except (OSError, AttributeError, TypeError):
                notes = ''
        rows = reach(run, sid, lock_out)
        todo, facts, ids, blocks = label_items(run, sid), {}, {}, []
        named = {x['id']: x for x in closure.items(run, sid)}
        for it in todo:
            words, asked, number = review_problem(run, sid, it.get('text'))
            reason = it.get('text')
            of = named.get(it.get('of'))             # the label names a finding by its id (note_answers): the problem is that finding's
            if of:
                words, asked, number = ' '.join(str(x) for x in (of.get('text'), of.get('note')) if x), '', None
            facts[it['id']] = dict(label_facts(rows, words or it.get('text'), asked, notes, sid, number), problem=words or it.get('text'), asked=asked, author_says=reason,
                                   **({'of': of['id']} if of else {}))
            if facts[it['id']]['verdict'] != 'refused':
                key = 'L%d' % (len(ids) + 1)
                ids[key] = it['id']
                more = data_facts(run, it.get('frames') or _frames_in(words), text='%s %s' % (words, asked)) if cfg.get('closure_data_facts', False) else []
                blocks.append('%s. The problem: %s\nThe change its reviewer suggested: %s\nThe author of the fix left it, with these words: %s%s'
                              % (key, words or it.get('text'), asked or '(none)', reason, '\nWhat the scene\'s data says: ' + '; '.join(more) if more else ''))
        st = dict(sid=sid, tag=closure.tag_of(lock_out), stage='done', facts=facts, ids=ids, at=time.time(), seats=[], kept=kept, **pinned(lock_out))
        pics = _shot_pictures(lock_out)
        minutes = float(cfg.get('closure_label_min', 6))
        if ids and pics and minutes > 0:
            fams = _families(cfg)
            model = next((m for m in fams if m != author), None) or closure.seat_model(cfg)
            text = ((HERE / 'judge' / 'LABEL.md').read_text().replace('@TABLE@', reach_text(rows)).replace('@ITEMS@', '\n\n'.join(blocks)))
            st.update(seats=[dict(name='label_%s' % sid, model=model)], prompt=text, pictures=[[str(p), n] for p, n in pics], minutes=minutes)
            return _panel_begin(run, f, st, LABEL_SCHEMA, ask=ask, log=log)
        if ids:
            st['unasked'] = 'closure_label_min is 0' if minutes <= 0 else 'there is no picture of the shot to show a seat'
        closure.write(f, st)
        return st
    return _panel_begin(run, f, st, LABEL_SCHEMA, ask=ask, log=log)


def _frames_in(text):
    m = re.search(r'[Ff]rames? (\d+)(?: (?:to|and|-) ?(\d+))?', str(text or ''))
    return [int(m.group(1)), int(m.group(2) or m.group(1))] if m else None


def _label_verdict(rows, fact, a):
    """The verdict on one label from the records and the seat's answer a (None: no answer)."""
    table = {r['id']: r for r in rows}
    out = dict(mechanical={k: fact[k] for k in ('locked', 'free', 'lens', 'acted')}, verdict=fact['verdict'], why=fact['why'], needs=[], reach=None, cure=None)
    if fact['verdict'] == 'refused':
        return out
    if not a:
        return dict(out, verdict='unchecked', why=fact['why'] + '; no seat answered')
    needs = [n.strip().strip('`') for n in a.get('needs') or [] if str(n).strip().strip('`').lower() != 'none']
    known = [n for n in needs if n in table and table[n]['locked']]
    said = ' '.join(str(a.get('reason') or '').split())
    if a.get('in_reach') == 'yes':
        return dict(out, verdict='refused', why='a seat finds a cure in the fix session\'s reach: %s (%s)' % (' '.join(str(a.get('cure') or '').split()), said),
                    cure=' '.join(str(a.get('cure') or '').split()), needs=known)
    if a.get('in_reach') == 'no' and known and len(known) == len(needs):
        kinds = sorted({table[n]['kind'] for n in known})
        return dict(out, verdict='upheld', needs=known, reach=kinds[0] if len(kinds) == 1 else kinds,
                    why='a seat finds no cure in the fix session\'s reach; a cure needs %s (%s)' % (', '.join(known), said))
    return dict(out, verdict='unchecked', needs=known,
                why='the seat\'s answer names %s (%s)' % ('nothing that the run\'s records lock' if a.get('in_reach') == 'no' else 'no decision', said))


def label_step(run, cfg, sid, answer=None, finished=None, final=False, log=print):
    """Move the label check of a shot on without waiting. True when it is done: every label has its verdict
    (label_result), and the items say so (`label`; with closure_label "act" also their reason, and for a label that
    the seat upheld the version the seat was shown, `reach_of`). Nothing is written
    of an answer about a version that was made again under its name since the seat was asked (_remade): the record
    keeps it and says so (`remade`)."""
    import closure
    f = label_file(run, sid)
    st = read(f)
    if not st:
        return True
    if st.get('stage') != 'done':
        done, got = _panel_step(run, f, LABEL_SCHEMA, answer=answer, finished=finished, final=final)
        if not done:
            return False
        st.update(stage='done', answers=got)
    if 'result' not in st:
        rows = reach(run, sid)
        name, a = next(iter((st.get('answers') or {}).items()), (None, None))
        said = {' '.join(str(x.get('id')).split()).strip('.:').upper(): x for x in (a or {}).get('items') or []}
        by = {v: k for k, v in st['ids'].items()}
        st['result'] = {}
        for fid, fact in st['facts'].items():
            r = _label_verdict(rows, fact, said.get(by.get(fid)))
            r.update(seat=name if fid in by and said.get(by.get(fid)) else None, family=next((s['model'] for s in st['seats']), None) if fid in by else None)
            if fact.get('of'):
                r['of'] = fact['of']
            st['result'][fid] = r
        closure.write(f, st)
    if st.get('applied'):
        return True                                 # written once: what another door made of an item since is not written over
    act = cfg.get('closure_label', 'off') == 'act'
    overtaken, remade = {}, _remade(st)
    with closure.ledger(run) as d:
        for it in d['items']:
            r = st['result'].get(it['id'])
            if not r:
                continue
            late = remade or (_round_since(it) and (_settled_since(it) or _round_since(it)))
            if late:                                # the seat was shown another file than the one of that name now, or the item is a kept round's now: nothing of its answer is written
                overtaken[it['id']] = late
                continue
            fact = st['facts'][it['id']]
            gone = st.get('kept') is False
            new = dict(label=dict(claim='upstream', by='%sfix' % sid, words=fact.get('author_says'), **({'fix_kept': False} if gone else {}), check=dict(
                mechanical=r['mechanical'], seat=r['seat'], family=r['family'], verdict=r['verdict'], why=r['why'], needs=r['needs'], reach=r['reach'])))
            since = _settled_since(it)
            if since:                               # the second guard: its state and its reason are another door's now, and stand
                overtaken[it['id']] = since
            elif act and it['state'] == 'left':
                tail = ' The fix of that session was not kept: the delivered version is the one this problem was found in.' if gone else ''
                if r['verdict'] == 'upheld':
                    # (`reach_of`: the version the seat was shown, the one the review was written about. What a cure needs was said of
                    # that version, as a seat's reach says of which it was said; with a kept fix it is not the version that goes on)
                    new.update(by='label', why='a cure needs a change of %s, which no session after its stage may make (the label of the fix session, '
                               'confirmed by %s).%s' % (', '.join(r['needs']), r['seat'], tail),
                               open_reason=dict({'class': 'upstream_not_offered'}, detail=r['why'], needs=r['needs']), reach_of=st.get('tag'))
                else:
                    # the reason says what happened to the problem, not what its author called it: worked on and thrown away with
                    # the fix (worse), worked on and not asked about (unverified), in the session's reach and not worked on (bounds)
                    cls = ('worse' if r['mechanical']['acted'] else 'bounds') if gone else (
                        'unverified' if r['mechanical']['acted'] or r['verdict'] == 'unchecked' else 'bounds')
                    new.update(by='label', why='the fix session filed it as needing a change upstream; that label is %s: %s.%s' % (
                        'not confirmed' if r['verdict'] == 'unchecked' else 'refused', r['why'], tail), open_reason=dict({'class': cls}, detail=r['why'], needs=r['needs']))
            if any(it.get(k) != v for k, v in new.items()):
                if 'why' in new and it.get('why') != new['why']:
                    closure._past(it)
                it.update(new, at=time.time())
    for fid, words in overtaken.items():
        st['result'][fid]['overtaken'] = words
    if remade:
        st['remade'] = remade
    _applied(f, st)
    return True


def _applied(f, st):
    """An answer is written into the ledger once: it speaks of the version it was asked of, at the time it was given.
    A step that is called again (a stage that locks the shot again asks the checks once more) writes nothing."""
    import closure
    st['applied'] = time.time()
    closure.write(f, st)


def pinned(lock_out):
    """What the record of a seat's question says its pictures are of, beside the version's name: {pin: the SHA-256
    of the lock's saved file, as the lock's own check states it (check.json, `blend_sha256`), pin_of: that record}.
    {} where the check states none. A name alone says nothing of the file: a version that is locked again under its
    name is another file, and an answer about the first is not an answer about the second."""
    f = Path(lock_out) / 'check' / 'check.json'
    r = read(f)
    h = r.get('blend_sha256') if isinstance(r, dict) else None
    return dict(pin=str(h), pin_of=str(f)) if h else {}


def _remade(st):
    """In words, that the version a seat's record is about was made again under its name since the seat was asked:
    the lock's check states another file now than it stated then (pinned()). None while it states the same one, and
    where the record carries no hash or the check states none any more: there is nothing to compare."""
    if not st.get('pin') or not st.get('pin_of'):
        return None
    now = pinned(Path(st['pin_of']).parents[1]).get('pin')
    if not now or now == st['pin']:
        return None
    return ('%s was made again under its name since the seats were asked (they were asked of the file %s; the file of that name is %s now): '
            'their answer is not about it' % (st.get('tag'), st['pin'][:12], now[:12]))


def _overtaken(st, it):
    """What another door made of a finding since it was asked about, in words; None while it is as it was then."""
    was = (st.get('was') or {}).get(it['id'])
    return '%s by %s since it was asked about' % (it['state'], it.get('by')) if was and [it['state'], it.get('by')] != was else None


def _settled_since(it):
    """The second guard of the label seat's answer, which needs no mark: the item is no longer one that stands on its
    author's label (label_items: left by the stage or by this check, or left open for a later round). Another door
    has settled it since, with its own evidence. In words; None while the item is the label's."""
    return None if (it['state'] == 'open' and not round_item(it)) or it.get('by') in ('sched', 'label') else '%s by %s since the label was written' % (it['state'], it.get('by'))


def _answered_since(run, sid, st, it):
    """The second guard of the verify seats' answer, which needs no mark: the item already carries their answer
    about another version of the shot whose question was asked after this one. In words; None while this record's
    answer is the latest the item has."""
    v = it.get('verify') if isinstance(it.get('verify'), dict) else {}
    if v.get('version') and v['version'] != st.get('tag') and ((read(verify_file(run, sid, v['version'])) or {}).get('at') or 0) > (st.get('at') or 0):
        return 'answered of %s since' % v['version']
    return None


def _reach_gone(run, sid, it, tag, known, cls):
    """What an item says of its reach is the answer about the version that goes on, and no answer is no reach. The
    item carries what a seat said a cure needs (REACH_BY), said of another version than `tag`, and of `tag`, which
    goes on now, nobody has said it: the fields that take the reach off the item. The earlier answer stays where it
    was given, in the record of its version (still_file), and the item's reason names that version. known: what is
    known of the finding in `tag`, in words; cls: the class of its reason then (still, unverified). {} where the
    item carries no such reach."""
    if it.get('reach_by') != REACH_BY or (it.get('reach') is None and not it.get('needs')) or it.get('reach_of') == tag:
        return {}
    of = it.get('reach_of') or next((r.get('tag') for r in reversed(still_records(run, sid))
                                     if r.get('tag') != tag and ((r.get('result') or {}).get(it['id']) or {}).get('seat')), None)
    was = ', '.join(str(x) for x in it.get('needs') or []) or str(it.get('reach'))
    words = ('of %s, the version that goes on, %s, and nobody has said what a cure of it needs there. What a seat said of %s (%s) is the record of that version, '
             'not of this one' % (tag, known, of or 'an earlier version', 'a cure in the reach of a fix of the shot' if it.get('reach') == 'shot' else 'a cure needs ' + was))
    out = dict(reach=None, needs=[], reach_of=tag)
    if it['state'] == 'left':
        out['open_reason'] = {'class': cls, 'detail': words, 'needs': []}
        if it.get('by') == 'label':                 # the label seat's own words about the earlier version: they are not the reason any more
            out['why'] = words
    return out


def label_result(run, sid):
    """{item id: dict(verdict upheld|refused|unchecked, needs, reach, why, seat, family, mechanical)}; {} when the
    check did not run or has not ended. `unchecked` is not `upheld`. The rows of the findings whose reach a seat
    named because their author named none (still_begin) are among them, with `reach_by` and the version they were
    asked of (`asked_of`); where a finding was asked of two versions, the later answer."""
    st = read(label_file(run, sid)) or {}
    out = dict(st.get('result') or {} if st.get('stage') == 'done' else {})
    for more in still_records(run, sid):
        if more.get('stage') == 'done':
            out.update({k: dict(v, asked_of=more.get('tag')) for k, v in (more.get('result') or {}).items()})
    return out


# ---------------------------------------------------------------- found still there, and nobody said what a cure needs
def still_file(run, sid, tag):
    """The record of that question for one version of a shot: the answer belongs to the version it was asked of."""
    return Path(run) / 'closure' / str(sid) / ('reach_%s.json' % tag)


def still_records(run, sid):
    """Every such record of a shot, the oldest first."""
    return sorted((st for st in (read(p) for p in (Path(run) / 'closure' / str(sid)).glob('reach_*.json')) if st), key=lambda st: st.get('at') or 0)


def still_items(run, sid, tag, kept=True):
    """The findings of a shot that are still there in the version `tag` that goes on, and for which nobody said what
    a cure needs: the author of the fix left no label on them, and no check gave them a reach. kept: the fix was
    kept, and they are the ones that the seats who were asked their question of `tag` found still there (or worse).
    Not kept (the fix was refused or thrown away, `tag` is the version they were found in): they are still there by
    that alone, every note that went to the author of that fix."""
    import closure
    labelled = {it['id'] for it in label_items(run, sid)} | {it['of'] for it in label_items(run, sid) if it.get('of')}
    free = lambda it: (it['id'] not in labelled and it.get('reach_by') in (None, REACH_BY)  # noqa: E731
                       and not (isinstance(it.get('label'), dict) and it['label'].get('claim')))
    if not kept:
        return [it for it in closure.items(run, sid, 'note') if free(it) and not (it['source'] == 'critic' and it.get('version') == 'round1')]
    return [it for it in closure.items(run, sid)        # (not an item of a kept round: the round's stage writes it, round_item)
            if isinstance(it.get('verify'), dict) and it['verify'].get('version') == tag and it['verify'].get('outcome') in ('still there', 'worse') and free(it)
            and not round_item(it)]


REACH_FOUND = {True: 'Some problems of a shot were found again, by judges who were asked about them, in the version of the shot that goes\non.',
               False: 'Some problems of a shot went to the author of a fix, and no fix of the shot was kept: the version of the shot that goes\n'
                      'on is the one the problems were found in, and they are in it as they were.'}
REACH_GIVEN = {True: 'For each problem below you get the problem as it was stated, the question that was asked of the version that goes on,\n'
                     'and what the judges who answered it said.',
               False: 'For each problem below you get the problem as it was stated.'}


def _depends(pics, rows):
    """The hash of what an answer about a shot's reach depends on: the pictures the seat is shown and the table of
    what holds the shot."""
    h = hashlib.sha256()
    for p, n in pics:
        h.update(str(n).encode() + b'\0' + hashlib.sha256(Path(p).read_bytes()).digest())
    h.update(reach_text(rows).encode())
    return h.hexdigest()


def _asked_after(run, sid, tag, of):
    """Was the reach that a seat said of the version `of` said after the version `tag` was asked about? (A stage that
    is run again asks the checks for an earlier version once more: what a later version was answered is not that
    version's to take away.) By the time of the two records; False where either is missing. A LIMIT: the record of
    `tag` that is read is the one of the seats of closure_verify. With closure_label alone there is none, and a
    version that had nothing to ask leaves no record of the label key either: a stage that is run again for an
    earlier version then takes the reach of the later version off. The direction is strict (the item stays open and
    says no reach; nothing is closed), and tests/more/closing_label.py pins it as it is (lone_again)."""
    said, mine = (read(still_file(run, sid, of)) or {}).get('at') if of else None, (read(verify_file(run, sid, tag)) or {}).get('at')
    return bool(said and mine and said > mine)


def _reach_since(g, it):
    """The second guard of a reach that leaves an item, which needs no mark: the reach on the item is no longer the one
    this record saw (a seat has said one of another version since). In words; None while it is."""
    return None if it.get('reach_of') == g.get('of') else 'a reach of %s was written since' % it.get('reach_of')


def _reach_stale(run, sid, tag, asked=()):
    """The findings of a shot that carry what a seat said a cure needs (REACH_BY) of another version than `tag`, which
    goes on now, and that the seat is not asked about of `tag` (asked: the ids it is asked about): {id: dict(known:
    what is known of the finding in `tag`, in words; cls: the class of its reason then; of: the version the reach was
    said of; was: [state, by])}. Their reach is not the answer about `tag` (_reach_gone), whether or not the seats of
    closure_verify were asked, acted or could tell. A reach that does not say of which version it was said (no
    `reach_of`) is not taken as said of `tag`: it is read as said of another version, and is among them. A reach that
    was said of a version asked after `tag` (a stage that is run again for an earlier version) is not among them
    (_asked_after, with its limit). Nor is the reach on an item of a kept round (round_item)."""
    import closure
    out = {}
    for it in closure.items(run, sid):
        if it['id'] in asked or it.get('reach_by') != REACH_BY or (it.get('reach') is None and not it.get('needs')) or it.get('reach_of') == tag or round_item(it):
            continue
        if _asked_after(run, sid, tag, it.get('reach_of')):
            continue
        v = it['verify'] if isinstance(it.get('verify'), dict) and it['verify'].get('version') == tag else {}
        known = ('the seats that were asked found it %s' % v['outcome'] if v.get('outcome') in ('still there', 'worse') else
                 'the seats that were asked saw it cured, which is reported and not acted on' if v.get('outcome') == 'cured' else
                 'it is not known whether it is still there (%s)' % (v.get('why') or 'the seats that were asked could not tell') if v else
                 'nobody was asked whether it is still there')
        out[it['id']] = dict(known=known, cls='still' if v.get('outcome') in ('still there', 'worse') else 'unverified', of=it.get('reach_of'), was=[it['state'], it.get('by')])
    return out


def still_begin(run, cfg, sid, lock_out, ask=None, log=print, author=None, kept=True):
    """config closure_label: the label question does not hang on the author's word. A finding that is still there
    in the version that goes on (lock_out), and of which nobody said what a cure needs, is put to one seat that is
    not the author as it stands: what would a cure have to touch (ids of reach()), and is a cure in the reach of a
    fix of the shot? kept: the fix was kept, and "still there" is the word of the seats that closure_verify asked;
    not kept: the fix was refused or thrown away, and what went to its author is still there by that alone
    (still_items). The record is the version's (still_file): a later version of the shot is asked for itself,
    unless what the answer depends on (_depends) is the same there, by its hash: then the answer stands.
    A question carries at most LOAD findings, as a triage question: a shot with more is asked in several
    questions of the same seat kind, every finding in exactly one, and the record says which (`questions`).
    Returns the state ({} when there is nothing to ask)."""
    import closure
    tag = closure.tag_of(lock_out)
    f = still_file(run, sid, tag)
    st = read(f)
    if st and st.get('stage') != 'asking':
        return st
    if not st:
        todo = still_items(run, sid, tag, kept)
        # what carries the reach of an earlier version and is not asked about here: the reach leaves the item (still_step)
        gone = _reach_stale(run, sid, tag, {it['id'] for it in todo}) if cfg.get('closure_label', 'off') == 'act' else {}
        if not todo and not gone:
            return {}
        rows, facts, ids, blocks, carried = reach(run, sid, lock_out), {}, {}, {}, {}
        pics = _shot_pictures(lock_out)
        depends = _depends(pics, rows) if pics else None
        before = still_records(run, sid)
        for it in todo:
            text = ' '.join(str(it.get('note') or it.get('text') or '').split())
            facts[it['id']] = dict(label_facts(rows, text, '', '', sid), problem=text, asked='', author_says=None)
            if facts[it['id']]['verdict'] == 'refused':
                continue
            said = next(((r['tag'], r['result'][it['id']]) for r in reversed(before) if r.get('stage') == 'done' and depends and r.get('depends') == depends
                         and ((r.get('result') or {}).get(it['id']) or {}).get('seat')), None)
            if said:                                # a seat answered it of a version whose pictures and table are these, byte for byte
                carried[it['id']] = dict(said[1], seen_on=said[1].get('seen_on') or said[0])
                continue
            key = 'L%d' % (len(ids) + 1)
            ids[key] = it['id']
            more = data_facts(run, it.get('frames') or _frames_in(text), text=text) if cfg.get('closure_data_facts', False) else []
            if kept:
                votes = '; '.join(v['reason'] for v in it['verify'].get('votes') or [] if v.get('reason')) or '(no words)'
                words = '\nThe question that was asked of the version that goes on: %s\nWhat the judges who answered it said: %s' % (
                    it['verify'].get('question') or question_of(it), votes[:800])
            else:
                words = '\nNo fix of the shot was kept: the version that goes on, %s, is the one it was found in.' % tag
            blocks[key] = '%s. The problem: %s%s%s' % (key, text[:600], words, '\nWhat the scene\'s data says: ' + '; '.join(more) if more else '')
        # what each finding was when it was asked about: an answer is not written over what another door made of it since
        st = dict(sid=sid, tag=tag, kept=bool(kept), stage='done', facts=facts, ids=ids, at=time.time(), seats=[], depends=depends,
                  was=dict({it['id']: [it['state'], it.get('by')] for it in todo}, **{k: g['was'] for k, g in gone.items()}),
                  **({'carried': carried} if carried else {}), **({'gone': gone} if gone else {}), **pinned(lock_out))
        minutes = float(cfg.get('closure_label_min', 6))
        if ids and pics and minutes > 0:
            fams = _families(cfg)
            model = next((m for m in fams if m != author), None) or closure.seat_model(cfg)
            text = (HERE / 'judge' / 'REACH.md').read_text().replace('@FOUND@', REACH_FOUND[bool(kept)]).replace('@GIVEN@', REACH_GIVEN[bool(kept)]).replace(
                '@TABLE@', reach_text(rows))
            # one seat a version: the first version of a shot that is asked keeps the plain name
            base = 'label_%s_still' % sid if not before else 'label_%s_still_%s' % (sid, tag)
            keys, questions = list(ids), []
            for k in range(0, len(keys), LOAD):
                part = keys[k:k + LOAD]
                name = base if not k else '%s_q%d' % (base, k // LOAD + 1)
                st['seats'].append(dict(name=name, model=model, prompt=text.replace('@ITEMS@', '\n\n'.join(blocks[x] for x in part))))
                questions.append(dict(seat=name, keys=part, findings=[ids[x] for x in part]))
            st.update(prompt=st['seats'][0]['prompt'], questions=questions, pictures=[[str(p), n] for p, n in pics], minutes=minutes)
            return _panel_begin(run, f, st, LABEL_SCHEMA, ask=ask, log=log)
        if ids:
            st['unasked'] = 'closure_label_min is 0' if minutes <= 0 else 'there is no picture of the shot to show a seat'
        closure.write(f, st)
        return st
    return _panel_begin(run, f, st, LABEL_SCHEMA, ask=ask, log=log)


def still_step(run, cfg, sid, tag, answer=None, finished=None, final=False, log=print):
    """Move that question about the version `tag` on without waiting. True when it is done. Every finding then says
    on its item what the seat found (`label`, with `claim` None: no author claimed anything, and `reach_by`). With
    closure_label "act" the item also carries its reach as the stage after it reads it (`reach`, `needs`,
    `reach_by`): a finding whose cure needs what is locked is left with the reason upstream_not_offered and those
    needs; one with a cure in the shot's reach keeps its state and says so. The answer is written once, and not on
    a finding that another door has settled since it was asked about (the row then says `overtaken`), nor where the
    version was made again under its name since the seat was asked (_remade; the record says `remade`)."""
    import closure
    f = still_file(run, sid, tag)
    st = read(f)
    if not st:
        return True
    if st.get('stage') != 'done':
        done, got = _panel_step(run, f, LABEL_SCHEMA, answer=answer, finished=finished, final=final)
        if not done:
            return False
        st.update(stage='done', answers=got)
    if 'result' not in st:
        rows = reach(run, sid)
        held = {k: q['seat'] for q in st.get('questions') or [] for k in q['keys']}        # which question held which finding
        said = {}
        for name, a in (st.get('answers') or {}).items():
            for x in (a or {}).get('items') or []:
                key = ' '.join(str(x.get('id')).split()).strip('.:').upper()
                if held.get(key, name) == name:     # a seat answers for the findings of its own question, and for no other
                    said[key] = (name, x)
        by = {v: k for k, v in st['ids'].items()}
        st['result'] = {}
        for fid, fact in st['facts'].items():
            if fid in (st.get('carried') or {}):
                st['result'][fid] = dict(st['carried'][fid])
                continue
            name, x = said.get(by.get(fid), (None, None))
            r = _label_verdict(rows, fact, x)
            if r['verdict'] == 'refused':
                r['reach'] = 'shot'
            r.update(seat=name, family=next((s['model'] for s in st['seats']), None) if fid in by else None, reach_by=REACH_BY,
                     **({'question': held[by[fid]]} if by.get(fid) in held else {}))
            st['result'][fid] = r
        closure.write(f, st)
    if st.get('applied'):
        return True                                 # written once: the answer speaks of the version it was asked of
    act = cfg.get('closure_label', 'off') == 'act'
    overtaken, remade = {}, _remade(st)
    with closure.ledger(run) as d:
        for it in d['items']:
            r = st['result'].get(it['id'])
            if not r:
                continue
            since = remade or _overtaken(st, it) or _round_since(it)
            if since:
                overtaken[it['id']] = since
                continue                            # another door settled it meanwhile, with its own evidence: that stands (or the file is another, or a kept round left it as it stood)
            new = dict(label=dict(claim=None, by=None, reach_by=REACH_BY, check=dict(
                mechanical=r['mechanical'], seat=r['seat'], family=r['family'], verdict=r['verdict'], why=r['why'], needs=r['needs'], reach=r['reach'], cure=r['cure'],
                **({'seen_on': r['seen_on']} if r.get('seen_on') else {}))))
            found = ('the seats that were asked of %s found it still there' % st.get('tag') if st.get('kept', True) else
                     'no fix of the shot was kept, and it is in the version that goes on, %s, as it was' % st.get('tag'))
            if act and r['verdict'] == 'upheld':
                why = '%s; a cure needs a change of %s, which no session after its stage may make (%s; the author of the fix named nothing)' % (
                    found, ', '.join(r['needs']), r['seat'])
                new.update(state='left', by='label', why=why, reach=r['reach'], needs=r['needs'], reach_by=REACH_BY, reach_of=st.get('tag'),
                           open_reason=dict({'class': 'upstream_not_offered'}, detail=r['why'], needs=r['needs']))
            elif act and r['verdict'] == 'refused':
                new.update(reach='shot', reach_by=REACH_BY, reach_of=st.get('tag'))
                if it['state'] == 'left' and it.get('reach_by') == REACH_BY:
                    # it was left with what a seat said of an earlier version: of this one the seat finds a cure in the shot's reach
                    words = '%s; a cure is in the reach of a fix of the shot (%s: %s)' % (found, r['seat'], r['why'])
                    new.update(needs=[], open_reason={'class': 'still', 'detail': words, 'needs': []}, **({'why': words} if it.get('by') == 'label' else {}))
            elif act:
                # the seat could not tell, or nobody answered: no answer is no reach. What the item carries from an earlier
                # version is not the answer about this one
                new.update(_reach_gone(run, sid, it, st.get('tag'), 'the seats that were asked found it still there' if st.get('kept', True) else
                                       'no fix was kept and it is as it was', 'still'))
            if any(it.get(k) != v for k, v in new.items()):
                if 'why' in new and it.get('why') != new['why']:
                    closure._past(it)
                it.update(new, at=time.time())
        for it in d['items'] if act else []:
            g = (st.get('gone') or {}).get(it['id'])
            if not g:
                continue
            # the second guard, which needs no mark: the item is what it was when this record was made, and so is its reach
            since = remade or _overtaken(st, it) or _reach_since(g, it) or _round_since(it)
            if since:
                g['overtaken'] = since
                continue
            new = _reach_gone(run, sid, it, st.get('tag'), g['known'], g['cls'])
            if new and any(it.get(k) != v for k, v in new.items()):
                if 'why' in new and it.get('why') != new['why']:
                    closure._past(it)
                it.update(new, at=time.time())
    for fid, words in overtaken.items():
        st['result'][fid]['overtaken'] = words
    if remade:
        st['remade'] = remade
    _applied(f, st)
    return True


def label_check(run, cfg, sid, lock_out, ask=None, answer=None, finished=None, log=print, sleep=time.sleep, **kw):
    """The whole check of a shot's labels, waited for at most twice closure_label_min minutes and a minute. {} with
    `closure_label` off."""
    if not wants(cfg, 'closure_label'):
        return {}
    st = label_begin(run, cfg, sid, lock_out, ask=ask, log=log, **kw)
    limit = (st.get('at') or time.time()) + 120 * float(cfg.get('closure_label_min', 6)) + 60
    _wait([lambda final: label_step(run, cfg, sid, answer=answer, finished=finished, final=final, log=log)], limit, sleep)
    return label_result(run, sid)


# ---------------------------------------------------------------- a problem's own question, asked of the new version
def verify_file(run, sid, tag):
    return Path(run) / 'closure' / str(sid) / ('verify_%s.json' % tag)


def question_of(it):
    """The finding's own question: the one its check or its reviewer asked, else the finding itself as a question."""
    return ' '.join(str(it.get('question') or 'Is this still to be seen: "%s"' % ' '.join(str(it.get('note') or it.get('text') or '').split())[:400]).split())


def unchanged(it):
    """An item that a kept round left as it stood: the stage of the round found that the round did not change one
    byte of what the item shows, did not settle it, and says so on it (`reopen.decision` kept, `reopen.outcome`
    "unchanged"). What stood about the version before that round stands about the version that goes on, the same
    pictures: nobody is asked about them again, and nothing an earlier answer gave it is taken off."""
    ro = it.get('reopen') if isinstance(it.get('reopen'), dict) else {}
    return ro.get('decision') == 'kept' and ro.get('outcome') == 'unchanged'


def round_wrote(it):
    """An item whose last word is the stage of a kept round (by reopen, of a round that was kept): it waits for an
    answer (round_cure), is credited as repaired, or was left again after the answer. Not one that the round left
    as it stood (unchanged), whoever wrote it before: a finding that the stage's first question closed, by reopen
    too, and whose shot a round for another finding locked again with the same bytes in its views, is such a one.
    And not one whose settlement by that stage the standard did not let stand at the end of the scene (enforce with
    "act": left by `closure`): the last word on it is the standard's, the round's record stays on it as history,
    and it is an open finding like every other the standard left."""
    ro = it.get('reopen') if isinstance(it.get('reopen'), dict) else {}
    return it.get('by') == 'reopen' and ro.get('decision') == 'kept' and ro.get('outcome') != 'unchanged'


def round_item(it):
    """An item of a kept round: one that the stage of the round writes (round_wrote: the last word on it is that
    stage's, whether it waits for an answer, is credited as repaired, or was left again after the answer), or one
    that the round left as it stood because it changed nothing of what the item shows (unchanged). That stage is
    the ONE writer of the first kind's state and reason, and the second kind keeps what it had: the doors of this
    module record what seats answer about an item that waits (`verify`) and write nothing else on either, so that
    a stage that is run again finds the ledger as it left it. (Of the second kind one thing more is written: the
    answer of the seats of closure_verify where the pictures of their question differ, or where they had answered
    before, as for every item.) An item of the first kind that the standard left at the end of the scene (enforce
    with "act": left by `closure`) is no item of the round any more (round_wrote is False for it). One of the
    second kind stays one whoever settles it later, the standard included: the mark is on it, so no label seat and
    no reach seat is asked about it at a later lock, and the seats of closure_verify are asked by what it is."""
    return round_wrote(it) or unchanged(it)


def _round_since(it):
    """The guard of every seat's answer that is written late (computed before a round, not yet applied when the
    round was kept), which needs no mark: the item is a kept round's now, and the answer is not written on it. In
    words; None for every other item."""
    if not round_item(it):
        return None
    ro = it.get('reopen') or {}
    return ('round %s was kept since it was asked about and changed nothing of what it shows: it stays as it stood' % ro.get('round') if unchanged(it) else
            '%s by reopen since it was asked about' % it['state'])


def round_cure(it):
    """The record of a round's own seats on a finding the round was kept for: a round that changed a locked result,
    whose seats were asked the finding's question on the round's lock and saw it cured (the item's field
    `round_cure`, in the shape of a closing: question, asked_of.version, by, answer). The round closes nothing by
    that. The item is open (by reopen, `reopen.decision` kept, `reopen.credit` "pending") until seats that are not
    the round's have answered about the version that goes on, and the stage that made the round is the ONE writer of
    its state: nothing in this module settles such an item. None for every other item, a credited one included."""
    c = it.get('round_cure') if isinstance(it.get('round_cure'), dict) else {}
    ro = it.get('reopen') if isinstance(it.get('reopen'), dict) else {}
    of = c.get('asked_of') if isinstance(c.get('asked_of'), dict) else {}
    if it.get('state') != 'open' or it.get('by') != 'reopen' or ro.get('decision') != 'kept' or ro.get('credit') != 'pending':
        return None
    return c if c.get('answer') == 'cured' and of.get('version') else None


def round_versions(run, sid, it):
    """The versions of a shot of which a round's cure is asked again, and whose answer speaks about it: the one the
    round's seats saw and the one that goes on (delivered). An answer about a version that was replaced before the
    round says nothing of the round's cure."""
    c = round_cure(it) or {}
    of = c.get('asked_of') if isinstance(c.get('asked_of'), dict) else {}
    return {v for v in (of.get('version'), delivered(run).get(sid)) if v}


def to_verify(run, sid, tag):
    """The stated problems of a shot that a kept fix `tag` was to cure and that no look of their own answers: the
    notes that went to the author (not the close looks and targets, which the second look asks again, unless that
    look could not verify them), the problems the author left with a label and those a seat left with what a cure
    needs (their question stands whatever the label says: a later version may have cured them all the same), the
    repairs of an owner's order that were confirmed on the owner's own trial version (not those whose own look was
    made again of `tag` and answered, own_look: that answer is theirs, as for a note of that look), and the
    findings that wait for an answer after a round that changed a locked result was kept (round_cure): the round's
    seats decided on their own answer whether the round was kept, so the version that goes on is asked by seats
    that are not the round's, whichever version those saw; such an item is read by that field alone, before every
    other clause, and an item of a kept round that does not wait (round_wrote: credited, or left again by the round's
    stage) is not asked again by anyone here. An item that a kept round left as it stood (unchanged) is on the list
    by what it is (a note, a left finding with a seat's reach, an owner's repair), like every other: what is done
    with it is verify_begin's (the same bytes: nobody asked, nothing written; other bytes: asked). A finding that
    states what was measured of each version's file (MEASURED) is on the list like every other: it is asked, and
    the seats' answer is written on it (`verify`). That answer does not close it: such a finding closes on a
    measurement of the version that goes on (a rule's report), so the door writes no "cured" from the seats' word
    (verify_step) and the standard follows none (measured_there, measured_owed); the item says what is owed."""
    import closure
    out, labelled = [], {it['id'] for it in label_items(run, sid)}
    for it in closure.items(run, sid):
        if it.get('version') == tag:
            continue
        if round_wrote(it):
            if round_cure(it) and tag in round_versions(run, sid, it):
                out.append(it)                      # seen cured by the seats of the round that made the version: the round does not close it alone
            continue                                # (credited, or left again: the round's stage has written it, and it is not asked again)
        if it['state'] == 'note' and not (it['source'] == 'critic' and it.get('version') == 'round1'):
            if it['source'] not in ('close', 'targets') or it.get('after') in (None, 'unverified'):
                out.append(it)
        elif it['id'] in labelled or (it['state'] == 'left' and it.get('reach_by') == REACH_BY):
            out.append(it)                          # (a seat said what a cure needs, of an earlier version: the question stands for this one)
        elif it['state'] == 'repair' and it.get('by') == 'owner' and it.get('question') and str(it.get('why') or '') != 'confirmed on %s' % tag:
            if not own_look(it, tag):
                out.append(it)                      # confirmed on the owner's trial: that says nothing of the version a later fix makes
    return out


def outcome(answers):
    """What several seats' answers about one problem come to: `cured` only when every seat that was asked answered
    and says cured; `worse` or `still there` when one says so; else `unverified`. answers: the outcomes, None for a
    seat that gave none."""
    if not answers or any(a not in ('cured', 'still there', 'worse') for a in answers):
        return 'worse' if 'worse' in answers else 'still there' if 'still there' in answers else 'unverified'
    return 'worse' if 'worse' in answers else 'still there' if 'still there' in answers else 'cured'


def _strip_frames(lock_out):
    """The frames a lock's strip holds (check.json: proofs, strip.png), or []."""
    fr = (((read(Path(lock_out) / 'check' / 'check.json') or {}).get('proofs') or {}).get('strip.png') or {}).get('frames')
    return [f for f in fr or [] if type(f) is int]


def _strip_tile(lock_out):
    """The size in pixels of one tile of a lock's strip, [w, h]: the strip's own size by its tiles in a row and its
    rows. None where the strip is no picture whose size can be read, or holds no frames."""
    ck, n = Path(lock_out) / 'check', len(_strip_frames(lock_out))
    try:
        with (ck / 'strip.png').open('rb') as f:
            head = f.read(24)
    except OSError:
        return None
    if not n or len(head) < 24 or head[:8] != bytes.fromhex('89504e470d0a1a0a') or head[12:16] != b'IHDR':
        return None
    w, h = struct.unpack('>II', head[16:24])
    cols = STRIP_COLS['take' if ((read(ck / 'check.json') or {}).get('take') or {}).get('grid') else 'shot']
    return [w // cols, h // -(-n // cols)]


def _held(v):
    return 'holds %d (frame%s %s)' % (len(v), 's' if len(v) > 1 else '', ', '.join(str(x) for x in v)) if v else 'holds none'


def verify_begin(run, cfg, sid, before_out, after_out, ask=None, log=print):
    """config closure_verify: the fix of a shot is kept. Each of its stated problems (to_verify) is asked of the
    new version by closure_verify_seats seats that are not the author: the problem's own question, the shot before
    and after (BEFORE.png, AFTER.png: the locks' strips) and, where the problem names frames, the reel's picture
    nearest to them in both. Pictures that are the same bytes in both versions are no evidence of a cure: such a
    problem is `unverified` and no seat is asked about it. A problem the seats answered of the version before
    (a stage locked the shot again) is asked again, unless every picture that answer was given on is the same in
    the new version, byte for byte: then the answer stands for it (`carried`, with the version it was seen on and
    the hashes). Where the seats of the version before saw it cured on its own frames, and those frames are the same
    bytes in the new version under another strip, that "cured" does not stand and the seats are asked of the new
    version on those frames (`again`): what they say closes it or leaves it. Not verified with nobody asked is then
    left for a version of which no picture of the named frames can be shown (its lock keeps none) and whose strip is
    the same bytes: the record says so (`same_why`). The record carries the file the seats are asked of (pinned()).

    Nothing is seen cured on a question that did not show the seats the frames the problem names. A question
    carries the pictures of at most FRAMES problems' own frames and at most LOAD problems; a shot with more is asked
    in further questions of the same seats (`_q2`, ...), every problem in exactly one, with its own frames, and the
    record says which (`panels`). What each problem was asked on is on record (`shown`): its own frames; the
    strips, because it names no frames; the strips, because both hold a frame it names (STRIP_SHOWS: the record
    says how many of the named frames each strip holds, which, and the size of a tile, and the seats are told the
    tile's size and to answer "cannot tell" when the problem is smaller than such a tile can show); or the strips
    although they do not hold a frame it names in both versions (the locks keep no picture of them): then the
    seats are told so, and their "cured" is no cure (verify_step). Returns the state."""
    import closure
    tag = closure.tag_of(after_out)
    f = verify_file(run, sid, tag)
    st = read(f)
    if st and st.get('stage') != 'asking':
        return st
    if not st:
        st = dict(sid=sid, tag=tag, before=closure.tag_of(before_out), stage='done', ids={}, same=[], carried={}, questions={}, shown={}, at=time.time(), seats=[],
                  **pinned(after_out))
        todo = to_verify(run, sid, tag)
        strips = [Path(o) / 'check' / 'strip.png' for o in (before_out, after_out)]
        minutes = float(cfg.get('closure_verify_min', 6))
        if todo and all(p.is_file() for p in strips) and minutes > 0:
            same_shot = strips[0].read_bytes() == strips[1].read_bytes()
            both, held = [[str(strips[0]), 'BEFORE.png'], [str(strips[1]), 'AFTER.png']], []
            in_strips, tiles = [_strip_frames(o) for o in (before_out, after_out)], [_strip_tile(o) for o in (before_out, after_out)]
            for it in todo:
                q = question_of(it)
                frames = it.get('frames') or _frames_in(it.get('text'))
                near = [closure.reel_picture(o, frames) for o in (before_out, after_out)] if frames else [None, None]
                # its own frames: in each lock a picture of a frame the problem names. The reel's frame nearest to them is no
                # picture of them where it lies outside them: such a problem is asked on the strips, by their rule
                own = bool(all(near)) and all(frames[0] <= x[1] <= frames[1] for x in near)
                same_own = own and Path(near[0][0]).read_bytes() == Path(near[1][0]).read_bytes()
                # the seats answered it of the version before: the answer is that version's, and it is about the pictures that
                # showed them the problem. Where every picture it was given on is the same here, byte for byte, it stands. Given
                # on the problem's own frames, an answer that did NOT see it cured stands as well where those frames are the same
                # and the strips are not (OWN_CARRIES); a "cured" does not: it would close this version on pictures of which one
                # is another now. Given on own frames, it never stands for a lock that does not hold them. Else the question is
                # asked again
                prev = it['verify'] if isinstance(it.get('verify'), dict) and it['verify'].get('version') == st['before'] and it['verify'].get('votes') else None
                on_own = bool(prev) and str(prev.get('shown') or '').startswith(OWN_WORDS)
                if prev and ((same_own and (same_shot or (OWN_CARRIES and prev.get('outcome') != 'cured'))) if on_own else (same_shot and (same_own or not own))):
                    st['carried'][it['id']] = dict(outcome=prev.get('outcome'), votes=prev['votes'], question=prev.get('question') or q, seen_on=prev.get('seen_on') or prev['version'],
                                                   pictures=[hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in ([strips[1]] if same_shot else []) + ([near[1][0]] if own else [])],
                                                   **({} if same_shot else {'strips': 'differ'}), **{k: prev[k] for k in ('shown', 'said') if prev.get(k)})
                    continue
                # ... also where the seats of the version before saw it cured on its own frames, and those frames are the same
                # bytes here under another strip (OWN_AGAIN). The same bytes are no reason to ask nobody there: the picture before
                # is one the problem was seen cured in, not one it was stated of, and the shot was changed elsewhere. The seats are
                # asked of this version, on its own frames, and what they say closes it or leaves it
                again = OWN_AGAIN and on_own and same_own and not same_shot and prev.get('outcome') == 'cured'
                if (same_own if own else same_shot) and not again and unchanged(it):
                    # a kept round left it as it stood, and the pictures that would show it are the same bytes here too: nobody
                    # is asked and nothing is written on the item (no "not verified": what stood about the version before
                    # stands). The record keeps what was compared
                    st.setdefault('stood', {})[it['id']] = dict(
                        of=st['before'], pictures=[hashlib.sha256(Path(x).read_bytes()).hexdigest() for x in ([strips[1]] if same_shot else []) + ([near[1][0]] if own else [])],
                        **({} if same_shot else {'strips': 'differ'}))
                    continue
                if (same_own if own else same_shot) and not again:      # the pictures that would show it are the same bytes: no evidence, whoever answered before
                    st['same'].append(it['id'])
                    if on_own and not own:          # ... and the pictures the answer before was given on cannot be shown of this version: the record says so
                        st.setdefault('same_why', {})[it['id']] = NO_FRAMES % (closure.span(frames), tag, st['before'], st['before'])
                    continue
                key = 'V%d' % (len(st['ids']) + 1)
                st['ids'][key], st['questions'][it['id']] = it['id'], q
                names, tell = [], ''
                if unchanged(it):                   # the round's stage found its views the same bytes; the pictures of this question are not: asked like every item
                    st.setdefault('differ', {})[it['id']] = DIFFER % ((it.get('reopen') or {}).get('round'), 'its own frames' if own and not same_own else 'the strips')
                if again:
                    st.setdefault('again', {})[it['id']] = dict(seen_on=prev.get('seen_on') or prev['version'], said='cured')
                    tell = ('\nThe two pictures of its frames are the same, byte for byte: the version before is not the one this problem was stated of '
                            '(the shot was changed since, and changed again elsewhere). Answer the question of the new version by what its picture shows.')
                if own:
                    names = ['%s_%s%s' % (key, side, Path(p).suffix.lower()) for (p, _), side in zip(near, ('before', 'after'))]
                    shown = dict(how='frames', words='%s (%s) and the strips' % (OWN_WORDS, ', '.join(names)))
                elif not frames:
                    shown = dict(how='strips', words='asked on the strips: the problem names no frames')
                else:                               # frames named, and the locks keep no picture of them: what the two strips hold of them
                    held_in = [[x for x in s if frames[0] <= x <= frames[1]] for s in in_strips]
                    inside = [x for x in held_in[1] if x in held_in[0]]
                    count = frames[1] - frames[0] + 1
                    of = 'of the %d frame%s the problem names (%s) the strip before %s and the strip after %s' % (
                        count, '' if count == 1 else 's', closure.span(frames), _held(held_in[0]), _held(held_in[1]))
                    px = ['%d x %d px' % tuple(x) for x in tiles if x]
                    if STRIP_SHOWS and inside and len(px) == 2:
                        size = 'each on a tile of %s' % px[0] if px[0] == px[1] else 'on a tile of %s before and of %s after' % tuple(px)
                        shown = dict(how='strips', words='asked on the strips: %s, %s' % (of, size), tile=tiles)
                        tell = ('\nThe strips show frame%s %s of the frames this problem names (%s), %s. If the problem is smaller than a tile of that size can '
                                'show, answer "cannot tell".' % ('s' if len(inside) > 1 else '', ', '.join(str(x) for x in inside), closure.span(frames), size))
                    elif not held_in[0] and not held_in[1]:
                        shown = dict(how='none', words='asked on the strips, which hold none of the frames the problem names (%s): the locks keep no picture of them' % closure.span(frames))
                        tell = '\nThe pictures you have do not hold the frames this problem names (%s). If they do not show it, answer "cannot tell".' % closure.span(frames)
                    else:
                        why = ('no frame it names is shown in both versions' if not inside else 'the size of a tile of the strips cannot be read' if len(px) < 2 else
                               'a tile of a strip is not taken as a picture of a problem that names frames')
                        shown = dict(how='none', words='asked on the strips: %s: %s' % (of, why))
                        tell = ('\nThe pictures you have do not hold a frame this problem names (%s) in both versions. If they do not show it, answer "cannot tell".'
                                % closure.span(frames))
                    shown.update(named=list(frames), strips=dict(before=held_in[0], after=held_in[1]))
                st['shown'][it['id']] = shown
                more = data_facts(run, frames, text=str(it.get('text') or '')) if cfg.get('closure_data_facts', False) and frames else []
                block = '%s. The problem as it was stated: %s\nThe question: %s%s%s%s' % (
                    key, ' '.join(str(it.get('text') or '').split())[:600], q,
                    '\nIts frames before and after: %s' % ', '.join(names) if names else '', tell,
                    '\nWhat the scene\'s data says: ' + '; '.join(more) if more else '')
                # the first question with room: the pictures of at most FRAMES problems' own frames, at most LOAD problems
                h = next((h for h in held if len(h['keys']) < LOAD and (not own or h['own'] < FRAMES)), None)
                if h is None:
                    h = dict(keys=[], own=0, pics=[list(p) for p in both], blocks=[])
                    held.append(h)
                h['keys'].append(key)
                h['blocks'].append(block)
                if own:
                    h['own'] += 1
                    h['pics'] += [[str(p), n] for (p, _), n in zip(near, names)]
            if st['ids']:
                fams, n = _families(cfg), int(cfg.get('closure_verify_seats', 2))
                text, st['panels'] = (HERE / 'judge' / 'VERIFY.md').read_text(), []
                for k, h in enumerate(held, 1):
                    seats = [dict(name='verify_%s_%s%d%s' % (tag, fams[j % len(fams)], j // len(fams), '' if k == 1 else '_q%d' % k), model=fams[j % len(fams)]) for j in range(n)]
                    prompt = text.replace('@ITEMS@', '\n\n'.join(h['blocks']))
                    if k == 1:
                        st.update(prompt=prompt, pictures=h['pics'], minutes=minutes)
                    else:                           # a further question of the same seats: its own problems, its own pictures
                        seats = [dict(s, prompt=prompt, pictures=h['pics']) for s in seats]
                    st['seats'] += seats
                    st['panels'].append(dict(seats=[s['name'] for s in seats], keys=h['keys'], findings=[st['ids'][x] for x in h['keys']], pictures=[x for _, x in h['pics']]))
                return _panel_begin(run, f, st, VERIFY_SCHEMA, ask=ask, log=log)
        elif todo:
            st['unasked'] = 'closure_verify_min is 0' if minutes <= 0 else 'a lock has no strip of the shot to show'
            st['unverified'] = [it['id'] for it in todo if not unchanged(it)]      # (an item a kept round left as it stood keeps what it had: nothing is written on it)
        closure.write(f, st)
        return st
    return _panel_begin(run, f, st, VERIFY_SCHEMA, ask=ask, log=log)


OWN_WORDS = 'asked on its own frames of both versions'       # how the record of a question says that a problem was shown on its own frames
OWN_CARRIES = True      # an answer given on a problem's own frames that did not see it cured stands for a later version that has the same bytes in them
                        # and another strip (False: such a version is not verified, as where nobody answered before)
OWN_AGAIN = True        # a "cured" given on a problem's own frames does not stand for such a version, and the seats are asked of it again, on those
                        # frames (False: nobody is asked and the version is not verified)
DIFFER = ('the stage of round %s found the views of this item the same bytes in the two versions and left it as it stood; the pictures of this question (%s) '
          'are not the same bytes in them: the seats were asked as of every changed item, and the two comparisons disagree')
NO_FRAMES = ('no picture of the frames the problem names (%s) can be shown of %s: its lock keeps none, and its strip is the same bytes as the strip of %s. '
             'Nobody was asked; the answer about %s was given on those frames and is not this version\'s')
AGAIN = ('the seats that were asked of %s saw it cured on its own frames; those frames are the same bytes in this version and its strip is another: '
         'that answer does not stand for it, and the seats were asked of this version')
NOT_SHOWN = 'the seats said "cured" on pictures that do not hold a frame the problem names in both versions: that is no cure seen'


def verify_step(run, cfg, sid, tag, answer=None, finished=None, final=False, log=print):
    """Move the verification of a kept fix on without waiting. True when it is done; every problem then has its
    outcome on its item (`verify`), and with closure_verify "act" that outcome is what the ledger says of it:
    `after` cured, still or unverified, as a second look would have set it (not on an item that has a look of its
    own, OWN_LOOKS: there `after` is that look's, written by closure.follow alone and again after this step, and
    the seats' answer is read from `verify`, classify). One exception: a finding that a rule
    closed on this very version (rule_closing) keeps that closing when the seats could not tell; it is reopened
    only by seats who find it still there. A finding that was left with a label (an author's, or a seat's with what
    a cure needs) and that every seat sees cured becomes a note, and says what was left before (`was`); any other
    outcome leaves it left. Of a finding that waits for this answer after a kept round (round_cure) the step writes
    `verify` and NOTHING else, whatever the outcome and whatever the key says: not its state, not its reason, not
    `after`, not its reach. The stage that made the round reads `verify` and writes the item. A problem is answered
    by the seats of its own question (`panels`). A "cured" of seats
    that were not shown the frames the problem names is no cure: the outcome is `unverified`, and the record keeps
    what they said (`said`). The outcome is written once, with the file the seats were asked of (`pin`), and not at
    all where the version was made again under its name since they were asked (_remade): the answer is about a file
    that is not the one of that name any more, and the record says so (`remade`)."""
    import closure
    f = verify_file(run, sid, tag)
    st = read(f)
    if not st:
        return True
    if st.get('stage') != 'done':
        done, got = _panel_step(run, f, VERIFY_SCHEMA, answer=answer, finished=finished, final=final)
        if not done:
            return False
        st.update(stage='done', answers=got)
    if 'result' not in st:
        res = {}
        seats = [s['name'] for s in st.get('seats') or []]
        held = {k: p['seats'] for p in st.get('panels') or [] for k in p['keys']}       # which question held which problem
        for key, fid in st['ids'].items():
            votes = []
            for name in held.get(key, seats):       # the seats of the problem's own question, and no other
                x = next((x for x in ((st.get('answers') or {}).get(name) or {}).get('items') or []
                          if ' '.join(str(x.get('id')).split()).strip('.:').upper() == key), None)
                votes.append(dict(name=name, outcome=(x or {}).get('outcome'), reason=' '.join(str((x or {}).get('reason') or '').split())[:400]))
            sh = (st.get('shown') or {}).get(fid) or {}
            res[fid] = dict(outcome=outcome([v['outcome'] for v in votes]), votes=votes, question=st['questions'].get(fid), **({'shown': sh['words']} if sh else {}))
            if sh.get('how') == 'none' and res[fid]['outcome'] == 'cured':
                res[fid].update(outcome='unverified', said='cured', why=NOT_SHOWN)
            if fid in (st.get('again') or {}):
                res[fid]['again'] = AGAIN % st['again'][fid]['seen_on']
            if fid in (st.get('differ') or {}):
                res[fid]['disagree'] = st['differ'][fid]
        for fid in st.get('same') or []:
            res[fid] = dict(outcome='unverified', votes=[], why=(st.get('same_why') or {}).get(fid) or 'the pictures of the two versions are the same bytes: no evidence of a change')
        for fid, c in (st.get('carried') or {}).items():
            res[fid] = dict(outcome=c['outcome'], votes=c['votes'], question=c['question'], seen_on=c['seen_on'], pictures=c['pictures'],
                            why=(NOT_SHOWN + '; ' if c.get('said') else '') + (
                                'the frames of the problem that the seats answered on (of %s) are the same in this version, byte for byte; the strips are not: '
                                'their answer stands for it' if c.get('strips') == 'differ' else
                                'the pictures the seats answered on (of %s) are the same in this version, byte for byte: their answer stands for it') % c['seen_on'],
                            **{k: c[k] for k in ('shown', 'said') if c.get(k)})
        for fid in st.get('unverified') or []:
            res[fid] = dict(outcome='unverified', votes=[], why=st.get('unasked'))
        st['result'] = res
        closure.write(f, st)
    if st.get('applied'):
        return True                                 # written once: the answer speaks of the version it was asked of
    act = cfg.get('closure_verify', 'off') == 'act'
    overtaken, remade = {}, _remade(st)
    with closure.ledger(run) as d:
        for it in d['items']:
            r = st['result'].get(it['id'])
            if not r:
                continue
            since = remade or _answered_since(run, sid, st, it)
            if not since and round_cure(it) and tag not in round_versions(run, sid, it):
                # a round was kept for it since this question was asked, on a version that replaced this one: the answer is not about that round's cure
                since = 'round %s was kept for it on %s since' % ((it.get('reopen') or {}).get('round'), ((round_cure(it).get('asked_of') or {}).get('version')))
            if not since and not round_cure(it) and not (unchanged(it) and str(tag) == str((it.get('reopen') or {}).get('lock'))):
                # a kept round's item that does not wait (credited, left again), or one a round left as it stood and this is
                # not the record of the version that round made: the answer was computed before the round. Which version the
                # round made is the item's own word (the mark, `reopen.lock`), not the record of the stage that says what goes
                # on: that record may be written before these checks are called or after them, and an answer the seats gave
                # about the round's lock is written on the item in either order
                since = _round_since(it)
            if since:                               # the second guard: the seats of a later version have answered it meanwhile, and that stands
                overtaken[it['id']] = since
                continue
            new = dict(verify=dict(version=tag, before=st.get('before'), **({'pin': st['pin']} if st.get('pin') else {}), **r))
            if round_cure(it):
                pass                                # it waits for this answer after a kept round: the record of the answer, and the round's stage writes the rest
            elif act and _stands(run, it, tag, r['outcome']):
                pass                                # closed by rule on this very version: seats that could not tell add nothing and undo nothing
            elif act:
                said = r['why'] if r.get('said') else '; '.join('%s: %s' % (v.get('name') or 'a seat with no name', v['reason']) for v in r['votes'] if isinstance(v, dict) and v.get('reason')) or r.get('why')
                # a finding that states what was measured of each version's file closes on a measurement only (measured_owed). The seats were
                # asked and their answer is on the item (`verify`); this door writes no "cured" from it, so that the count of the ledger without
                # the standard reads none either: "still" where the item states the finding as measured of this very version, else not verified,
                # with what is owed. Nothing else of the item changes by that answer (a left one stays left, a reach stays)
                measured = it.get(MEASURED) is not None and r['outcome'] == 'cured'
                if measured and it.get('source') not in OWN_LOOKS:
                    under = measured_under(it, tag, st.get('pin'))
                    names = ', '.join(str(v.get('name')) for v in r['votes'] if isinstance(v, dict)) or 'the seats that were asked'
                    new.update(after='still' if under else 'unverified', after_version=tag, after_level=None, after_passes=None, after_why=(
                        'cured on %s by %s; the item itself states the finding as measured of that version (`%s.%s`): an answer does not stand against the '
                        'measurement of the same version' % (tag, names, MEASURED, under) if under else
                        '%s (%s): cured on %s by %s; that answer is kept and does not close a finding that states its measurement (`%s`). Owed: a measurement '
                        'of that version that no longer finds it (a rule\'s report made of it)' % (OWED, tag, tag, names, MEASURED)))
                elif it.get('source') not in OWN_LOOKS:
                    new.update(after={'cured': 'cured', 'still there': 'still', 'worse': 'still'}.get(r['outcome'], 'unverified'),
                               after_version=tag, after_why=None if r['outcome'] == 'cured' else said, after_level=None, after_passes=None)
                if measured:
                    pass
                elif it['state'] == 'left' and r['outcome'] == 'cured' and (it.get('source') == 'review' or it.get('reach_by') == REACH_BY):
                    closure._past(it)               # left with a label (the author's, or a seat's of an earlier version), and cured all the same
                    new.update(state='note', by='verify', why='its question was asked of %s: cured' % tag, open_reason=None,
                               was=dict(state='left', by=it.get('by'), why=it.get('why'),
                                        **{k: it[k] for k in ('open_reason', 'reach', 'needs', 'reach_by', 'reach_of') if it.get(k) is not None}))
                    if it.get('reach_by') == REACH_BY and (it.get('reach') is not None or it.get('needs')):
                        new.update(reach=None, needs=[], reach_of=tag)      # what a cure needed is what was left (`was`), not what the item says now
                    elif it.get('reach_of') is not None:
                        new.update(reach_of=None)   # an author's label that a seat upheld of the reviewed version: that too is what was left
                elif r['outcome'] != 'cured' and unchanged(it):
                    pass                            # a kept round left it as it stood: the reach it has stays on it, whatever this answer is (the round's stage does not order
                                                    # another round for it, and the seat that says what a cure needs is not asked about it again)
                elif r['outcome'] != 'cured':
                    # a reach is the answer about the version that goes on: what a seat said of an earlier version leaves the item
                    # with this answer (found still there: the seat is asked of this version next, still_begin)
                    there = r['outcome'] in ('still there', 'worse')
                    gone = _reach_gone(run, sid, it, tag, 'the seats that were asked found it still there' if there else
                                       'it is not known whether it is still there (%s)' % (r.get('why') or 'the seats that were asked could not tell'), 'still' if there else 'unverified')
                    if gone.get('why'):
                        closure._past(it)
                    new.update(gone)
                elif it.get('reach_by') == REACH_BY and (it.get('reach') is not None or it.get('needs')) and it.get('reach_of') != tag and 'reach' not in new:
                    new.update(reach=None, needs=[], reach_of=tag)      # seen cured in this version: what a seat said of an earlier one is that version's record
            if round_cure(it):
                it.update(new)                      # `verify` and nothing else, not even the time of the item's last change
            elif any(it.get(k) != v for k, v in new.items()):
                it.update(new, at=time.time())
    for fid, words in overtaken.items():
        st['result'][fid]['overtaken'] = words
    if remade:
        st['remade'] = remade
    _applied(f, st)
    return True


def rule_closing(run, it, now):
    """The closing that a rule wrote on a finding, where it is evidence about the version `now` of its shot: the
    rule put the finding's question to a result and read a fact (the closing names both), and that result is `now`
    or is what the records say `now` was built from, by its hash (carried_on). Returns (closing, what ties it to
    `now` or None), or None: no such closing, or one that speaks of something else (another hash, no pin)."""
    c = it.get('closing') if isinstance(it.get('closing'), dict) else {}
    of = c.get('asked_of') if isinstance(c.get('asked_of'), dict) else {}
    if not str(c.get('by') or '').startswith('rule:') or c.get('answer') != 'cured' or not c.get('question') or not of.get('version'):
        return None
    if not (c.get('evidence') or of.get('proof')) or not now:
        return None
    holds, tie = carried_on(run, it.get('shot'), of['version'], now, of)
    return (c, tie) if holds else None


def _stands(run, it, tag, outcome):
    """A closing by rule that is carried on the version `tag` is evidence on that version. Seats who looked at
    pictures of it and could not tell (or were shown the same pictures twice, or were not asked) add no evidence and
    undo none: the closing stands. Seats who find the thing still there, or worse, are evidence against it. (Not so
    for what the seats of a round saw on this very version: that was never a closing, round_cure.)"""
    return outcome == 'unverified' and rule_closing(run, it, tag) is not None


def verify_result(run, sid, tag):
    st = read(verify_file(run, sid, tag)) or {}
    return st.get('result') or {} if st.get('stage') == 'done' else {}


def checks(run, cfg, shots, ask=None, answer=None, finished=None, sleep=time.sleep, log=print, author=None):
    """After the fix stage has chosen. shots: [(shot id, lock folder of the version the review saw, lock folder of
    the delivered version)]. With closure_label the labels of each shot are checked; with closure_verify the
    problems of each shot whose fix was kept are asked of the new version. Both are started side by side and waited
    for within their minutes. With closure_label, what is then still there in the version that goes on and nobody
    gave a reach is put to the label seat (still_begin): with a kept fix what the seats of closure_verify found
    still there (both keys), with no fix kept every note that went to its author. Each version of a shot is asked
    once: a later call for the same version writes nothing. Returns {shot: dict(labels, verified)}."""
    steps, starts = [], []
    for sid, before, after in shots:
        if note_ids(cfg):
            note_answers(run, sid)                  # what the author said of each finding, joined by the id its note carried
        if wants(cfg, 'closure_label'):
            st = label_begin(run, cfg, sid, before, ask=ask, log=log, author=author, kept=str(before) != str(after))
            starts.append((st.get('at') or time.time()) + 120 * float(cfg.get('closure_label_min', 6)) + 60)
            steps.append(lambda final, sid=sid: label_step(run, cfg, sid, answer=answer, finished=finished, final=final, log=log))
        if wants(cfg, 'closure_verify') and str(before) != str(after):
            import closure
            st = verify_begin(run, cfg, sid, before, after, ask=ask, log=log)
            starts.append((st.get('at') or time.time()) + 120 * float(cfg.get('closure_verify_min', 6)) + 60)
            steps.append(lambda final, sid=sid, tag=closure.tag_of(after): verify_step(run, cfg, sid, tag, answer=answer, finished=finished, final=final, log=log))
    if steps:
        _wait(steps, max(starts), sleep)
    import closure
    if wants(cfg, 'closure_label'):
        # what is still there in the version that goes on, and nobody said what a cure needs. A fix that was kept:
        # what the seats of closure_verify found still there. No fix kept: what went to its author, as it was
        steps, starts = [], []
        for sid, before, after in shots:
            kept = str(before) != str(after)
            st = still_begin(run, cfg, sid, after, ask=ask, log=log, author=author, kept=kept)
            if st:
                starts.append((st.get('at') or time.time()) + 120 * float(cfg.get('closure_label_min', 6)) + 60)
                steps.append(lambda final, sid=sid, tag=closure.tag_of(after): still_step(run, cfg, sid, tag, answer=answer, finished=finished, final=final, log=log))
        if steps:
            _wait(steps, max(starts), sleep)
    return {sid: dict(labels=label_result(run, sid), verified=verify_result(run, sid, closure.tag_of(after))) for sid, _, after in shots}


# ---------------------------------------------------------------- what each settlement of a scene is worth
def reason_class(it):
    """The class of the reason an item was left with (REASONS), 'label' for a fix session's own label that nobody
    checked, 'other' when the words are none this module knows."""
    why, by = str(it.get('why') or '').lower(), str(it.get('by') or '')
    # the fix session's own label, as the stage left it (a check that acts rewrites `by` and the reason): it is a label
    # nobody confirmed until the item's record of a check says upheld, whatever reason was written beside it since
    if by == 'sched' and why.startswith('the data is fixed') and (((it.get('label') or {}).get('check') or {}).get('verdict') != 'upheld'):
        return 'label'
    if isinstance(it.get('open_reason'), dict) and it['open_reason'].get('class') in REASONS:
        return it['open_reason']['class']
    if re.search(r'no seat settled it|after the scene had ended|is 0: no triage seat|was not asked|gave no (unambiguous )?answer|did not answer within|no picture of the shot to show'
                 r'|belongs to no delivered shot|unknown owner or package|was put to no seat', why):
        return 'unexamined'
    if re.search(r'no author session left|closure_sessions|closure_rounds|more round\(s\) of fixing|no round of fixing follows|cannot start another round'
                 r'|below the severity floor|clock expired|no repair round|found after the last author session|answered after', why):
        return 'bounds'
    if re.search(r'fixed since stage 2|needs its own author|lead must resolve|shot fixes are off', why):
        return 'upstream_not_offered'
    if re.search(r'was reopened and the earlier version kept|round .{0,40}was not kept', why):
        return 'upstream_refused'
    if re.search(r'no fix was kept \(rejected: the close look|worsened', why):
        return 'worse'
    if re.search(r'no fix was kept|still reject|still there|finds it again|still finds it', why) or it.get('owner_result') == 'still there':
        return 'still'
    if it.get('source') == 'unverified' or it.get('owner_result') == 'unverified' or re.search(
            r'could not tell|cannot tell|not verified|could not be checked|not a still in the lock|could not see|did not lock cleanly|no picture|probe did not'
            r'|could tell nothing|outside the frames|nobody asked its question', why):
        return 'unverified'
    return 'bounds' if 'reads it as a fault' in why else 'other'


PLAN = 'farm/plan.json'                               # the farm's plan: what is rendered, and so what the film is cut from


def _stamp(x):
    """The time a record says it was written at, or None where it says none that can be compared."""
    return float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) else None


def _row_version(f):
    """The version a row names: the name of the lock whose folder it gives (`dir`), else its `version`; None where
    it names neither by a word."""
    import closure
    if isinstance(f, dict) and isinstance(f.get('dir'), str) and f['dir']:
        try:
            return closure.tag_of(f['dir']) or None
        except IndexError:                          # (no folder of a lock: too short a path)
            return None
    return f['version'] if isinstance(f, dict) and isinstance(f.get('version'), str) and f['version'] else None


def _handed(rec):
    """{shot: row} in which a stage's record hands on the versions of its shots, whoever the stage is: the rows of
    what the scheduler holds as the scene's result after the stage (`fx`, sched.py main()), which the record keeps
    as `final` where it has one and else is itself; the rows are its `shots`, or `final` itself where that has
    none. A row names the lock's folder (`dir`) or the version by a word. No stage is known here by its name and no
    flow by a list: a record of any stage in this form is read."""
    f = rec.get('final') if isinstance(rec.get('final'), dict) else rec
    rows = f.get('shots') if isinstance(f.get('shots'), dict) else f if f is not rec else None
    return {str(k): v for k, v in rows.items() if _row_version(v)} if isinstance(rows, dict) else {}


def _elsewhere(rec, sid, depth=0):
    """The versions of shot `sid` that a record names anywhere else by a whole row (a `version` and the lock's
    folder `dir`, both words) under the shot's id: [(the place, the version)]. For a record that hands nothing on
    in the form of _handed(): what it says of the shot is not read as what goes on, and is not passed over."""
    out = []
    if isinstance(rec, dict) and depth <= 4:
        f = rec.get(sid)
        if isinstance(f, dict) and isinstance(f.get('version'), str) and f['version'] and isinstance(f.get('dir'), str) and f['dir']:
            out.append(('', f['version']))
        for k, v in rec.items():
            if not str(k).startswith('_'):
                out += [(('%s.%s' % (k, at)).rstrip('.'), ver) for at, ver in _elsewhere(v, sid, depth + 1)]
    return out


def what_goes_on(run):
    """What goes on, ONE answer for a shot: ({shot: version}, {shot: the row of the stage that named it}, {shot: why
    it cannot be told, in words}). A shot is in the first two or in the third, never in both; a shot that no record
    names is in none.

    The answer comes from the records of the run that name the version of a shot as what is filmed, and from no
    list of flows:
    - the farm's plan (farm/plan.json, `groups`: `sid`, `version`; written at `created`). stage_farm writes it for
      every flow from the rows the scheduler holds, the farm renders it and the film is cut from the farm's frames:
      where the plan names a shot, that is the version that goes on. The scene's end (Closure.end) comes after the
      farm and the film, so the reading at the end has it.
    - before there is a plan (a reading while the stages still decide, a report of a run that waits): the record of
      the stage that handed the shot's version on LAST (stage/*.json in the form of _handed(), written at `_end`,
      which the scheduler's stage() puts into every record). Each flow of the scheduler has one such stage at its
      end, and a stage this module does not know is read by the same form.
    A missing piece is never read as agreement, and an earlier version is never taken in silence:
    - records that all name one version: that version, whatever their times;
    - a plan that names two versions of one shot: it cannot be told;
    - the plan and a stage's record that name two versions: the plan, where the stage's record was written before
      it (the stage is its source). Where that record was written AFTER the plan, or says no time, the shot was
      locked again after the farm was planned, or may have been: which of the two is filmed is not on record and
      the answer is that it cannot be told;
    - no plan, and stages' records that name two versions: the one written last, where every record that differs
      from it says its time; else it cannot be told;
    - a stage's record, written after the one that decides or with no time, that hands nothing on in the known form
      and yet names another version of the shot by a whole row (_elsewhere): it cannot be told.
    The row: of the record of the last stage that named that version (its `dir`, and what the stage wrote beside
    it), {} where only the plan names it."""
    run, said, recs = Path(run), {}, []
    plan = read(run / 'farm' / 'plan.json')
    if isinstance(plan, dict) and isinstance(plan.get('groups'), list):
        for g in plan['groups']:
            if isinstance(g, dict) and isinstance(g.get('sid'), str) and isinstance(g.get('version'), str) and g['version']:
                said.setdefault(g['sid'], []).append((_stamp(plan.get('created')), g['version'], None, PLAN))
    stage = run / 'stage'
    for f in sorted(stage.glob('*.json')) if stage.is_dir() else ():
        rec = read(f)
        if f.name.startswith('.') or not isinstance(rec, dict):
            continue
        rows = _handed(rec)
        recs.append((_stamp(rec.get('_end')), 'stage/' + f.name, rec, rows))
        for sid, row in rows.items():
            said.setdefault(sid, []).append((_stamp(rec.get('_end')), _row_version(row), row, 'stage/' + f.name))
    versions, rows, cannot = {}, {}, {}
    when = lambda t: 'written at %.0f' % t if t is not None else 'which says no time it was written at'      # noqa: E731
    for sid, names in said.items():
        planned = next((x for x in names if x[3] == PLAN), None)
        timed = [x for x in names if x[0] is not None]
        last = planned or (max(timed, key=lambda x: x[0]) if timed else names[0])
        ver, t = last[1], last[0]
        other = [x for x in names if x[1] != ver and (x[3] == PLAN or x[0] is None or t is None or x[0] > t or (x[0] == t and not planned))]
        if other:
            o = other[0]
            cannot[sid] = ('the farm\'s plan (%s) names %d versions of %s as what is rendered (%s): which of them the film is cut from is not on record'
                           % (PLAN, len({x[1] for x in names if x[3] == PLAN}), sid, ', '.join(sorted({x[1] for x in names if x[3] == PLAN}))) if o[3] == PLAN else
                           'the farm\'s plan (%s, %s) names %s as the version of %s that is rendered, and %s (%s) names %s: whether the shot was locked again '
                           'after the farm was planned is not on record' % (PLAN, when(t), ver, sid, o[3], when(o[0]), o[1]) if planned else
                           'the stages\' records name %d versions of %s as what goes on (%s) and which of them was written last is not on record'
                           % (len({x[1] for x in names}), sid, '; '.join('%s: %s, %s' % (x[3], x[1], when(x[0])) for x in names)))[:600]
            continue
        for at, name, rec, handed in recs:              # a later record that speaks of the shot in another form
            if sid in handed or not (at is None or t is None or at > t):
                continue
            stray = next(((place, v) for place, v in _elsewhere(rec, sid) if v != ver), None)
            if stray:
                cannot[sid] = ('%s (%s) names %s as the version of %s that goes on, and %s (%s) names version %s of that shot at `%s`, which is not the form in which a '
                               'stage hands on what goes on: whether that one goes on instead is not on record' % (last[3], when(t), ver, sid, name, when(at), stray[1], stray[0]))[:600]
                break
        if sid in cannot:
            continue
        mine = [x for x in names if x[1] == ver and x[2] is not None]
        versions[sid] = ver
        rows[sid] = (max([x for x in mine if x[0] is not None], key=lambda x: x[0]) if any(x[0] is not None for x in mine) else mine[-1])[2] if mine else {}
    return versions, rows, cannot


NOTHING_GOES = 'no record of the run names the version of a shot that goes on (the farm\'s plan, %s; a stage\'s record of what it hands on, stage/*.json)' % PLAN


def delivered(run):
    """{shot: the version that goes on} (what_goes_on()); a shot of which that cannot be told is not in it."""
    return what_goes_on(run)[0]


def _decided(run):
    """{shot: the row of the stage that named the version that goes on} (what_goes_on())."""
    return what_goes_on(run)[1]


def file_of(run, shot, now):
    """What the run's records state as the saved file of the version `now` of `shot`: [(its SHA-256, the record)].
    Two records can state it: the lock's own check (check.json, `blend_sha256`; of the lock folder that the deciding
    stage names for the shot where that is `now`, else of s/lock_<now>) and the composition's record of what it
    measured as that lock (compose.py begin(): `sha256`). [] where neither states one."""
    import closure
    run = Path(run)
    f = _decided(run).get(shot)
    named = isinstance(f, dict) and f.get('dir') and closure.tag_of(f['dir']) == str(now)
    recs = [((Path(f['dir']) if named else run / 's' / ('lock_%s' % now) / 'work' / 'out') / 'check' / 'check.json', 'blend_sha256'),
            (run / 'compose' / 'shots' / ('lock_%s' % now) / ('%s.json' % shot), 'sha256')]
    out = []
    for p, key in recs:
        h = (read(p) or {}).get(key) if p.is_file() else None
        if h:
            out.append((str(h), str(p.relative_to(run)) if run in p.parents else str(p)))
    return out


def ancestry(run, shot, now):
    """What the records of the version `now` of `shot` say it was built from, nearest first: [{name, is, record}].
    The record read is the chain of the composition records (checks/compose.py begin(): every version is compared
    with its predecessor and is held to the predecessor's saved assembly by hash). `is`: the hash of that
    predecessor as the version after it was held to it (None where that record names none); `record`: the
    predecessor's own record. [] where the run has no such record of `now`."""
    run, out, seen = Path(run), [], set()

    def of(name):
        for area in ('shots', 'sets'):
            p = run / 'compose' / area / str(name) / ('%s.json' % shot)
            if p.is_file():
                r = read(p)
                return p, r if isinstance(r, dict) else {}
        return None, {}
    p, r = of('lock_%s' % now)
    if p is None:
        p, r = of(now)
    while p is not None and r.get('previous') and str(r['previous']) not in seen and len(out) < 64:
        name = str(r['previous'])
        seen.add(name)
        q, prior = of(name)
        out.append({'name': name, 'is': r.get('before_sha256'), 'record': str(q.relative_to(run)) if q else None})
        p, r = q, prior
    return out


def _digest(x):
    """The form of a SHA-256 as hashlib writes it: 64 hexadecimal characters, lower case."""
    return isinstance(x, str) and re.fullmatch(r'[0-9a-f]{64}', x) is not None


def stood_over(run, it, now, row=None):
    """For an item that a kept round left as it stood (unchanged): (what ties a cure seen on the version that round
    replaced to the version `now` that goes on, None), or (None, why the round's record carries nothing, in words);
    (None, None) for every other item. The stage of the round compared the bytes of every picture of the item's
    views in both locks and wrote both digests of each on the item (`reopen.views`: [{view, original, trial}], with
    `reopen.replaced`, the version before the round, and `reopen.lock`, the one it made). The carry is held to that
    record and to nothing less: the round made `now`; it names the version it replaced, and the record of the stage
    that decided last (row: its `reopen.of`), where it names one, names the same; the list has rows, every row has
    both digests (each 64 hexadecimal characters: the form is held, so a word in their place carries nothing; that
    they ARE the digests of the pictures' bytes is the word of the stage that wrote them, and is not made again
    here), and the two are equal. And never against this module's own evidence: where the seats of
    closure_verify were asked about the item of `now` because the pictures of their question are not the same bytes
    in the two versions (the record of that question, `differ`), nothing is carried. Nor by the NAME of the round's
    lock alone where a file is known: the round's mark names the lock and no file of it; the record of the door of
    closure_verify names the file its pictures are of (pinned()), and where a record of the run states another file
    for `now` (file_of()), the lock was made again under its name since and nothing is carried. What of that no
    record lets check is said in the tie (`not_checked`: no file named by the door, none stated by the run, or the
    door compared nothing itself, so that the round's comparison alone is of a lock it names no file of).

    The tie: dict(version, of, round, record, views: how many were compared, door: what the door of closure_verify
    made of the item of `now` (None where it did not look at it; where it looked before the round's mark was on
    the item, it acted as for any item, and what it wrote then stands: the words say so), rests_on: whose
    comparison of bytes the carry rests on, [{by, compared, record}]: always the round's stage (`reopen`), and
    beside it the door of closure_verify where that compared the pictures of the item's question itself and found
    them the same bytes, or carried its own seats' answer on the pictures that answer was given on; not_checked:
    in words, only where something of the lock's file could not be held)."""
    ro = it.get('reopen') if isinstance(it.get('reopen'), dict) else {}
    if not now or not unchanged(it):
        return None, None

    def no(words):
        return None, 'round %s left it as it stood, which carries nothing here: %s' % (ro.get('round'), words)
    made = row['reopen'] if isinstance(row, dict) and isinstance(row.get('reopen'), dict) else {}
    views = ro.get('views')
    if str(ro.get('lock')) != str(now):
        return no('that round made %s, and the version that goes on is %s' % (ro.get('lock'), now))
    if not ro.get('replaced') or str(ro['replaced']) == str(now):
        return no('its record does not name the version the round replaced')
    if made.get('of') and str(made['of']) != str(ro['replaced']):
        return no('its record names %s as the version the round replaced, and the record of the stage names %s' % (ro['replaced'], made['of']))
    if not isinstance(views, list) or not views:
        return no('no digests of its views in the two versions are on record')
    bad = [v for v in views if not isinstance(v, dict) or not _digest(v.get('original')) or not _digest(v.get('trial')) or v['original'] != v['trial']]
    if bad:
        return no('%d of the %d views on record lack a digest or have two that differ' % (len(bad), len(views)))
    f = verify_file(run, it.get('shot'), now)
    st = read(f) or {}
    name = str(f.relative_to(run)) if Path(run) in f.parents else str(f)
    if it['id'] in (st.get('differ') or {}):
        return no('the pictures of the question that was asked of %s are not the same bytes in the two versions (%s): the two comparisons disagree' % (now, name))
    if it['id'] in (st.get('ids') or {}).values():
        # the order is not assumed: the seats were asked about it of `now` when the round's mark was not on it yet. They are asked only where
        # the pictures of their question are not the same bytes, so the two comparisons disagree here too, and what the seats said stands
        return no('the seats of closure_verify were asked about it of %s before the mark of the round was on it (%s): the pictures of their question are not the same bytes '
                  'in the two versions, and what they answered stands on the item' % (now, name))
    # the file of the round's lock: an answer is about a file, and so is a comparison of bytes. The door wrote the file its pictures are of
    # into its record; a record of the run that states another for the lock now says it was made again under its name since
    pin, stated = st.get('pin'), file_of(run, it.get('shot'), now)
    other = next(((h, rec) for h, rec in stated if h != str(pin)), None) if pin else None
    if other:
        return no('the door of closure_verify looked at %s as the file %s (%s); the records state another file for the version of that name now (%s, by %s): it was made '
                  'again under its name since, and no comparison on record is of that one' % (now, str(pin)[:12], name, other[0][:12], other[1]))
    stood, carried, same = it['id'] in (st.get('stood') or {}), (st.get('carried') or {}).get(it['id']), it['id'] in (st.get('same') or [])
    since = 'that %s was not made again under its name since its views were compared' % now
    unchecked = ('%s: the round\'s record names no file of it, and %s' % (since, 'the record of the door of closure_verify names none either' if st else
                                                                         'the door of closure_verify has no record of it') if not pin else
                 '%s: no record of the run states its file now' % since if not stated else
                 None if stood or same or carried else
                 'that the round\'s stage compared the file of %s that goes on (%s): its record names no file, and the door of closure_verify, which looked at that file '
                 'afterwards, compared nothing of the item' % (now, str(pin)[:12]))
    door = ('found the pictures it would show the same bytes and asked nobody (%s)' % name if stood else
            'carried the answer its seats gave of %s (%s)' % ((carried or {}).get('seen_on'), name) if it['id'] in (st.get('carried') or {}) else
            'found the pictures it would show the same bytes before the mark of the round was on it, asked nobody and wrote "not verified" on the item, which stands there (%s)' % name if same else
            'looked at it before the mark of the round was on it, compared nothing (%s) and wrote "not verified" on the item, which stands there (%s)' % (st.get('unasked'), name)
            if it['id'] in (st.get('unverified') or []) else None)
    # whose comparison of bytes: the round's stage, by its own record on the item; and the door of closure_verify where it compared too
    rests = [dict(by='reopen', compared='%d view%s of the item in %s and %s' % (len(views), '' if len(views) == 1 else 's', ro['replaced'], now), record=ro.get('record'))]
    if stood or same:
        rests.append(dict(by='closure_verify', compared='the pictures of its question in %s and %s' % (st.get('before'), now), record=name))
    elif carried:
        rests.append(dict(by='closure_verify', compared='the pictures its seats answered on, of %s, with those of %s' % (carried.get('seen_on'), now), record=name))
    return dict(version=str(now), of=str(ro['replaced']), round=ro.get('round'), record=ro.get('record'), views=len(views), door=door, rests_on=rests,
                **({'not_checked': unchecked} if unchecked else {})), None


def carried_on(run, shot, on, now, asked_of):
    """A cure was seen on `on`, and the version of `shot` that goes on is `now`: does the cure speak of `now`? Like is
    compared with like. Returns (True, record of what ties them) or (False, why not, in words).
    - `on` is a version of the shot (a lock): it speaks of that version alone (`lock_X` is the lock of version X).
      Where the closing says which file was asked (`asked_of.pin`) and a record of `now` states its saved file
      (file_of()), the two are compared: a version that was made again under its name is another file, and the name
      alone carries nothing across. Where either is missing the name is all there is to compare.
    - `on` is something `now` was built from (a set's assembly): it counts only where the closing says which one was
      measured (`asked_of.pin`: its hash, as the check's own record states it) and the records of `now` say that it
      was built from that very one (ancestry()). The name alone ties nothing: a thing of the same name that was made
      again since is another thing, and nobody asked the question of it."""
    on, now = str(on), str(now)
    pin = (asked_of or {}).get('pin')
    if on == now or on == 'lock_%s' % now:
        other = next(((h, rec) for h, rec in file_of(run, shot, now) if h != str(pin)), None) if pin else None
        if other:
            return False, ('cured on %s (%s); the version of that name that goes on is another file (%s, by %s): it was made again under its name since, '
                           'and nobody asked the question of that one' % (on, str(pin)[:12], other[0][:12], other[1]))
        return True, None
    chain = ancestry(run, shot, now)
    link = next((a for a in chain if a['name'] == on), None)
    lock = on.startswith('lock_') or any(a['name'] == 'lock_%s' % on for a in chain) or (Path(run) / 's' / ('lock_%s' % on)).is_dir()
    if lock or (link is None and not pin):
        return False, 'cured on %s; nobody asked its question of the version that goes on, %s' % (on, now)
    if not pin:
        return False, ('cured on %s, which %s was built from (%s); the closing does not say which %s was measured (no `pin` in `asked_of`), so no '
                       'record can say that it is the one %s was built from' % (on, now, link['record'] or 'by its records', on, now))
    if link is None:
        return False, 'cured on %s (%s); no record of the version that goes on, %s, says that it was built from it' % (on, str(pin)[:12], now)
    if not link['is']:
        return False, ('cured on %s (%s); the records of the version that goes on, %s, do not say which %s it was built from (no hash of it)'
                       % (on, str(pin)[:12], now, on))
    if link['is'] != pin:
        return False, ('cured on %s (%s); the version that goes on, %s, was built from another %s (%s): it was made again since, and nobody '
                       'asked the question of that one' % (on, str(pin)[:12], now, on, str(link['is'])[:12]))
    return True, dict(version=now, of=on, pin=pin, record=link['record'])


def _seat_states(run):
    """{(seat, item id): dict(load, own)}: what each triage seat was asked and shown."""
    run, out = Path(run), {}
    for f in sorted((run / 'closure').glob('*/pre.json')) + sorted((run / 'closure' / 'end').glob('*.json')):
        st = read(f)
        if not isinstance(st, dict) or not isinstance(st.get('ids'), dict):
            continue                                # no seat's question: the folder of the end also holds done.json and the record of a hold (hold); a file that is no record
        names = [x[1] for x in st.get('pictures') or [] if isinstance(x, (list, tuple)) and len(x) == 2 and isinstance(x[1], str)] if isinstance(st.get('pictures'), list) else []
        for key, fid in st['ids'].items():
            own = [n for n in names if re.fullmatch(re.escape(key) + r'[a-z]?\.(png|jpe?g)', n)]
            for name in (st.get('answered'), st.get('name')):
                if name and isinstance(name, str) and isinstance(fid, str):
                    out[(name, fid)] = dict(load=len(st['ids']), own=len(own))
    return out


def _seat_tags(run):
    """{(seat, item id): the version whose pictures that triage seat was shown} (`tag` of the question's own record),
    for the seats _seat_states() reads. A seat's look is a look at that version: the record of its closing names it."""
    run, out = Path(run), {}
    for f in sorted((run / 'closure').glob('*/pre.json')) + sorted((run / 'closure' / 'end').glob('*.json')):
        st = read(f)
        if not isinstance(st, dict) or not isinstance(st.get('ids'), dict) or not isinstance(st.get('tag'), str) or not st['tag']:
            continue
        for fid in st['ids'].values():
            for name in (st.get('answered'), st.get('name')):
                if name and isinstance(name, str) and isinstance(fid, str):
                    out[(name, fid)] = st['tag']
    return out


OWN_LOOKS = ('close', 'targets')     # the sources whose items have a look of their own, made again of every version that is looked at (closure.follow)


def own_look(it, tag):
    """What an item's own look said of the version `tag` of its shot, where that look was made again of it: the close
    look's card and the target probe, which closure.follow sets beside an item that was settled on an earlier
    version (`after`, `after_version`). On such an item those fields are that look's and nobody else writes them:
    what the picture seats said of a version is the item's `verify`. 'cured' or 'still'; None where the item has no
    such look, where the look was not made of `tag`, or where it could not verify the item there."""
    if it.get('source') not in OWN_LOOKS or not tag or it.get('after_version') != tag:
        return None
    return it['after'] if it.get('after') in ('cured', 'still') else None


def look_closing(it, drop=2):
    """The closing of an item whose own look was made again and does not raise it: (kind, record). The target probe
    is a rule. The close look's card is asked of judges: closed on evidence where `drop` fewer of them reject the
    element than before or two panels passed it, else decided by a margin of one."""
    of = dict(version=it.get('after_version'), frames=it.get('frames'))
    if it.get('source') == 'targets':
        return 'closed_rule', dict(closing=dict(question='is it visible where and when the contract says?', asked_of=of, by='rule:the target probe', answer='cured', margin=None))
    b, a = it.get('passes'), it.get('after_passes')
    less = b[1] - a[1] if b and a else None
    twice = isinstance(it.get('repeat'), dict) and it['repeat'].get('level') == 'none' and it['repeat'].get('judges')
    return ('closed_evidence' if (less is not None and less >= drop) or twice else 'margin_one',
            dict(closing=dict(question='the close look\'s card of %s' % (it.get('what') or 'the element'), asked_of=of,
                              by='the judges of the look at %s' % it.get('after_version'), answer='cured',
                              margin=dict(before=b, after=a, changed=less, **({'two_panels': it['repeat'].get('passes')} if twice else {})))))


def _restated_rows(it, v):
    """Answer rows in an item's `evidence.votes` that restate the votes of its `verify` record `v`: None where they
    are those votes (each by its name and its own outcome; none more, none fewer), and where the evidence holds no
    rows (names only: they say nothing of an outcome); else what differs, in words. A row's name is its `session`,
    else its `name`; its answer is its `answer`."""
    ev = it.get('evidence') if isinstance(it.get('evidence'), dict) else {}
    rows = [x for x in ev.get('votes') or [] if isinstance(x, dict)]
    if not rows:
        return None
    got = sorted((str(x.get('session') or x.get('name') or ''), str(x.get('answer'))) for x in rows)
    want = sorted((str(x.get('name') or ''), str(x.get('outcome'))) for x in v.get('votes') or [] if isinstance(x, dict))
    return None if got == want else 'the rows its evidence restates (%s) are not the votes of the answer the item carries (%s)' % (
        ', '.join('%s: %s' % x for x in got), ', '.join('%s: %s' % x for x in want) or 'none')


def closing_names(it):
    """Every session an item's closing puts forward as having answered: the names in `closing.by` and the names of
    the answers beside it (`evidence.votes`: a row's `session`, else its `name`; or the name itself)."""
    c = it['closing'] if isinstance(it.get('closing'), dict) else {}
    ev = it['evidence'] if isinstance(it.get('evidence'), dict) else {}
    by = c.get('by')
    return [str(n) for n in (by if isinstance(by, (list, tuple)) else [by] if by else [])] + [
        str(x.get('session') or x.get('name') or '') if isinstance(x, dict) else str(x) for x in ev.get('votes') or [] if isinstance(x, (dict, str))]


def verify_names(it, names=None):
    """Those of `names` (default: closing_names) that are votes of the answer of the seats of closure_verify which
    the item carries (`verify`, of whatever version). A session answers once: a closing that names one of them
    puts that record forward again, whether or not its evidence says so, and is held against the record
    (restates). The names are compared, never their shape."""
    v = it.get('verify') if isinstance(it.get('verify'), dict) else {}
    theirs = {str(x.get('name')) for x in v.get('votes') or [] if isinstance(x, dict) and x.get('name')}
    return [n for n in dict.fromkeys(str(n) for n in (closing_names(it) if names is None else names) if n) if n in theirs]


def stage_asked(it):
    """Did the stage of a round put the finding's question to seats of its own, apart from the answer of the seats
    of closure_verify that the item carries? True for a note by `reopen` with a `closing` that names none of that
    answer's seats, in `by` or in its rows (verify_names): a closing names either the seats of a record, all of
    them, or the stage's own sessions, never a mix, and a mix is held against the record (restates; so is a
    closing whose evidence says that it restates the record, `evidence.record` "verify": it stands only where it
    names exactly the record's seats, and is then not this). Where this is true and the answer of the seats of
    closure_verify stands, classify() reads the stage's closing by itself (cure_worth) and, where it is a closing
    on evidence, lets it stand with that answer beside it; and hears a seat of the stage's that did not say cured
    (own_against). (A rule's closing needs no word here: it has no answers of seats beside it, so it is no closing
    on evidence by cure_worth and holds nothing against.)"""
    return bool(it.get('state') == 'note' and it.get('by') == 'reopen' and isinstance(it.get('closing'), dict) and not verify_names(it))


def own_against(it, of):
    """The mirror of said_against, on a note where the stage of a round asked seats of its own (stage_asked) and
    the answer of the seats of closure_verify says cured: None, or (reason, words) that a seat the STAGE asked did
    not say cured of a version in `of` (the version the picture seats' answer is about, the one it was seen on,
    the one that goes on): an answer beside the stage's closing (`evidence.votes`) that says anything but cured,
    or that closing's own margin counting an answer against. Every seat that was asked of a version must say
    cured, whoever asked it: the cure of the picture seats is then no closing. The reason is `still` where a row
    says still there or worse, else `unverified`. A closing of the stage's about another version says nothing of
    this one, and rows that all say cured hold nothing back, however few they are."""
    c = it['closing'] if isinstance(it.get('closing'), dict) else {}
    on = c['asked_of'].get('version') if isinstance(c.get('asked_of'), dict) else None
    if not on or str(on) not in {str(x) for x in of if x}:
        return None
    ev = it['evidence'] if isinstance(it.get('evidence'), dict) else {}
    bad = [(str(x.get('session') or x.get('name') or 'a seat with no name'), x.get('answer')) for x in ev.get('votes') or [] if isinstance(x, dict) and x.get('answer') != 'cured']
    m = c['margin'] if isinstance(c.get('margin'), dict) else {}
    if not bad and not m.get('against'):
        return None
    said = ('%s: %s' % (', '.join('%s says %s' % x for x in bad), 'not every seat that was asked says cured') if bad else
            'its own margin counts %s against' % m['against'])
    return ('still' if any(a in ('still there', 'worse') for _, a in bad) else 'unverified',
            'two answers about one version: the seats that the stage of a round asked of %s (%s); the answer of the picture seats does not close it' % (on, said))


def measured_there(it, rec, now):
    """A cure against the finding's own measurement. None, or in words that the closing of the record `rec` says
    "cured" of a version of which the item itself states the finding as measured: the item says what was measured
    of each version's file (MEASURED: {the name it was measured under: the finding as measured there}) and holds an
    entry for the version the cure was seen on (the closing's `asked_of.version`, and `asked_of.seen_on` where the
    answer was given on the pictures of an earlier version), or for the version that goes on (`now`: a cure that is
    carried to it has to hold there), under that version's name or under the lock of that name (as the
    composition's records of a version are kept: file_of()). A measurement that states the finding is the
    finding's own evidence about that version: no seat's answer about pictures and no rule's report stands
    against it, whoever gave it and however many agreed. No closing, reason `still`.

    Like with like, for the version that was asked: where the closing names the file that was asked
    (`asked_of.pin`) and the entry names the file that was measured (`assembly`) and the two differ, the entry is
    of another file of that name (the version was made again under its name) and says nothing of the one that was
    asked. Where either names none, the name is all there is to compare, and the entry counts. An item with no
    entry for these versions is not touched: nothing was measured of them with this finding, or nothing at all."""
    seen, c = it.get(MEASURED), (rec or {}).get('closing')
    if not isinstance(seen, dict) or not isinstance(c, dict) or c.get('answer') != 'cured':
        return None
    of = c['asked_of'] if isinstance(c.get('asked_of'), dict) else {}
    on, pin = of.get('version'), of.get('pin')
    for v, what in ((on, 'that version'), (of.get('seen_on'), 'the version the answer was seen on, %s' % of.get('seen_on')), (now, 'the version that goes on, %s' % now)):
        for name in (str(v), 'lock_%s' % v) if v else ():
            if name not in seen:
                continue
            f = seen[name].get('assembly') if isinstance(seen[name], dict) else None
            if v == on and pin and f and str(pin) != str(f):
                continue                            # measured on another file of that name than the one that was asked
            by = c.get('by')
            return ('cured on %s by %s; the item itself states the finding as measured of %s (`%s.%s`): an answer does not stand against the measurement of '
                    'the same version' % (on, ', '.join(str(x) for x in by) if isinstance(by, (list, tuple)) else by, what, MEASURED, name))
    return None


OWED = 'measured finding: no measurement of the version that goes on'


def measured_owed(it, rec, now, kind):
    """A finding that states what was measured closes on a measurement only. None, or in words that the closing of
    the record `rec` says "cured" by the answer of seats on an item that carries MEASURED: the picture seats of
    closure_verify, the seats the stage of a round asked itself, an owner's check, one seat or many. The evidence
    that matches a measurement is a measurement: the report of a rule made of the version that goes on (a closing of
    the kind `closed_rule`, held like every rule's closing), where the item states no measurement of that version
    with the finding (measured_there). The item cannot tell "measured again and gone" from "not measured again", so
    an answer about pictures does not stand in for it, however many agreed. The answer is not lost: it stays on the
    item where its writer put it, the record keeps it (`was`), and the reason says what is owed. No closing, reason
    `unverified`, in the words of OWED. An item carries MEASURED where the field is there and is not None, whatever
    it holds: a table with no entry, or a word in place of a table, still says that the finding was measured."""
    c = (rec or {}).get('closing')
    if it.get(MEASURED) is None or not isinstance(c, dict) or c.get('answer') != 'cured' or kind == 'closed_rule':
        return None
    of, by = c['asked_of'] if isinstance(c.get('asked_of'), dict) else {}, c.get('by')
    return ('%s (%s): cured on %s by %s; that answer is kept and does not close a finding that states its measurement (`%s`). Owed: a measurement of that '
            'version that no longer finds it (a rule\'s report made of it)' % (
                OWED, now or of.get('version'), of.get('version'), ', '.join(str(x) for x in by) if isinstance(by, (list, tuple)) else by, MEASURED))


def measured_under(it, v, pin=None):
    """The name under which the item states the finding as measured of the version `v` (MEASURED: under that
    version's name or the lock of that name), or None. Like with like: an entry that names another file
    (`assembly`) than the one that was asked (`pin`) is of another file of that name and is passed over."""
    seen = it.get(MEASURED)
    for name in (str(v), 'lock_%s' % v) if v and isinstance(seen, dict) else ():
        if name in seen:
            f = seen[name].get('assembly') if isinstance(seen[name], dict) else None
            if not (pin and f and str(pin) != str(f)):
                return name
    return None


def said_against(it, on, now=None):
    """Two answers about one version. None, or in words what the seats of closure_verify said that stands against
    a cure of the version `on` which somebody else states: the item carries their answer (`verify`) about that
    version, or about the version that goes on (`now`: a cure that is carried to it has to hold there), by the
    version it names or the one it was seen on (`seen_on`), and its outcome, or any one vote, is "still there" or
    "worse". The finding then stands by a seat's word, whoever else saw it cured: no closing, reason `still`.
    Seats who could not tell hold nothing back (the record of the closing says both: `picture_seats`), and an
    answer about another version says nothing of this one."""
    v = it.get('verify') if isinstance(it.get('verify'), dict) else {}
    of = {x for x in (on, now) if isinstance(x, str) and x}
    if not v or not of & {str(x) for x in (v.get('version'), v.get('seen_on')) if x}:
        return None
    bad = ('still there', 'worse')
    votes = [(str(x.get('name') or 'a seat with no name'), x['outcome']) for x in v.get('votes') or [] if isinstance(x, dict) and x.get('outcome') in bad]
    if v.get('outcome') not in bad and not votes:
        return None
    return 'two answers about one version: the seats of closure_verify that were asked of %s%s found it %s%s; the finding stands by a seat\'s word' % (
        v.get('version'), ', on the pictures of %s,' % v['seen_on'] if v.get('seen_on') else '', v['outcome'] if v.get('outcome') in bad else votes[0][1],
        ' (%s)' % ', '.join('%s: %s' % x for x in votes) if votes else '')


def restates(it, c):
    """A closing that puts forward the answer of the seats of closure_verify which the item carries (the first
    question of a round's stage where it was read from that record: its evidence says so, `evidence.record`
    "verify"; and any closing by the stage of a round that names one of that record's seats, verify_names, with
    or without that mark) is held
    against that record, and closes nothing where the record does not say what the closing says. None where it
    does; else what differs, in words. Held: the item carries `verify` of the version the closing names (or
    carried to a later one from it: `verify.seen_on`); its outcome is cured; every vote is named, the names are
    distinct and are the seats the closing names; every vote's own outcome is cured; the closing and the record
    name the same file (or neither names one); and where the evidence holds answer rows, they are those votes
    (_restated_rows). Without this a writer could put any names, margin or rows beside a record that says
    otherwise. Where the record does say it, classify() reads the record itself, as for every note those seats
    saw cured. (A round's cure under the credit "verify" is read from the record in classify() too, and its
    rows are held the same way.)"""
    v = it.get('verify') if isinstance(it.get('verify'), dict) else {}
    of = c.get('asked_of') if isinstance(c.get('asked_of'), dict) else {}
    on = of.get('version')
    who = [str(x) for x in (c['by'] if isinstance(c.get('by'), (list, tuple)) else [c['by']] if c.get('by') else [])]
    if not v or not on or str(on) not in (str(v.get('version')), str(v.get('seen_on'))):
        return 'the item carries no answer of those seats about %s%s' % (on, ' (the one it carries is about %s)' % v.get('version') if v else '')
    rows = [x for x in v.get('votes') or [] if isinstance(x, dict)]
    names = [str(x.get('name') or '') for x in rows]
    if v.get('outcome') != 'cured' or not rows or any(x.get('outcome') != 'cured' for x in rows):
        return 'the answer the item carries about %s is not "cured" by every seat (%s)' % (
            on, ', '.join('%s: %s' % (n or 'no name', x.get('outcome')) for n, x in zip(names, rows)) if rows else 'no answer of a seat is on record')
    if not all(names) or len(set(names)) != len(names):
        return 'the answer the item carries about %s has a vote with no name, or one seat twice (%s)' % (on, ', '.join(n or 'no name' for n in names))
    if sorted(names) != sorted(who):
        return 'the seats its closing names (%s) are not the seats of the answer the item carries about %s (%s)' % (', '.join(who) or 'none', on, ', '.join(names))
    if of.get('pin') != v.get('pin'):
        return 'its closing is of %s, and the answer the item carries is about %s' % (
            'the file %s' % str(of['pin'])[:12] if of.get('pin') else 'no named file', 'the file %s' % str(v['pin'])[:12] if v.get('pin') else 'no named file')
    return _restated_rows(it, v)


NOT_READ = ('that the answer in each session\'s folder is the answer on record here, and that each session was asked this finding\'s question: '
            'the sessions are held by the run\'s records of their start and their end only')


def stage_sessions(run):
    """{session: the stage record that names it}: the sessions that the stage records of a run list as their own
    (`sessions` of stage/*.json). They are the sessions that MADE a version (an author's, a fix session's): a
    session that made a version is no seat that judged it, whether or not a closing names its author."""
    out = {}
    for f in sorted((Path(run) / 'stage').glob('*.json')):
        d = read(f)
        for n in (d['sessions'] if isinstance(d, dict) and isinstance(d.get('sessions'), dict) else {}):
            out.setdefault(str(n), 'stage/' + f.name)
    return out


def named_tasks(run, names, seats=True, said='its closing names', did='said cured'):
    """Are the sessions that a closing names tasks of the run, by the run's own records? None where they are; else
    what is missing, in words, and the closing is then no closing. Held for every closing that the stage of a
    round wrote (classify: a note by `reopen` that reads as closed on the answers of seats, and a repair by
    `reopen` under any credit): each name in `closing.by`, each name in `evidence.votes` (a row's `session`, else
    its `name`; or the name itself), and the seats the record of the closing counts (under the credit "verify"
    and where the closing restates the item's `verify`: the names of its votes). Read, for each name:
      - `RUN/tasks/<name>.json`, the journal the scheduler writes when it hands a task out (lib.submit: always,
        before any answer), whose `name` is that name. No such record: nobody of that name was started. A run
        with no task record at all (no folder `tasks`, or no file in it) shows nothing of the kind, and that is
        not "all named": no closing;
      - where the names are counted as seats that said cured (`seats`; not under the credit of a rule, where
        the one name is the program's task), the seat is a JUDGING seat: the record's `kind` is a session's, not
        "cmd" (a program's report closes only under the credit of a rule); the record carries the form the
        session answers by, `schema` and `answer` (lib._ask writes both for every seat that judges; a session
        that works on the film has neither); and no stage record of the run names it among the sessions that
        made a version (stage_sessions): a session that made the change is held out, whether or not the closing
        names an author. Under the credit of a rule none of the three is read;
      - the record that it ended, `RUN/q/done/<name>.json`: `rc` the number 0, not lost, no error, and the same
        `question` as the task's record (what the library asks of a completion, lib.submit and evidence.admit,
        before any answer or report is read; a record of an end is also written for a task nobody ran, one its
        node gave up, an error and any exit code). A seat that never ended cannot have said cured, and a
        program that never ended made no report: held for every name that is counted as a seat, and for the
        program's task under the credit of a rule (the program that makes a rule again reads its report only
        after that record: drivers/proofrun.py again());
      - where the one name is the task of a program (not `seats`: a rule's closing on a note, a repair under the
        credit of a rule), the record's `kind` is a program's, "cmd" (lib.code_task writes it; every session has
        the kind of its model): only the report of a program stands behind a rule. A judging seat's session, a
        session that made a version and a task with no kind on record do not, whether or not they ended.
    The same is read of who SETTLED an item where that is a seat: the triage seat and the seat of the quality
    check (the one name in `by`), and the seats of an owner's check (the names of its votes). And of the two
    closings that are read from other records of the item, whoever settled it: the seats of the item's `verify`,
    where a note, or an owner's repair that was confirmed on another version, reads as closed on their answer alone
    (verify_seats: the names of its votes); and the program that a rule's closing names on a note that none of the
    scheduler's own rules settled (rule_task: the name after "rule:", read as the program's task under the credit
    of a rule).
    said: who names them, for the words (the closing; the answer of the seats of closure_verify, where the record
    is read from that; who settled the item; the owner's check); did: what a seat that never ended cannot have
    done. A name that cannot be the name of a file in `tasks` (a path) is no task's name. What a name stands for
    is read from the run's records only, never from the shape of the name. NOT held: that the task's question was
    the finding's (the record's `question` is a digest of the session's files), that the answer in the session's
    folder is the answer a row states (the closing says both: `not_checked`), and the names of the round's own
    seats (`round_cure.by`)."""
    names = list(dict.fromkeys(str(n) for n in names if n))
    if not names:
        return None
    journal = Path(run) / 'tasks'
    if not journal.is_dir() or not any(journal.glob('*.json')):
        return '%s %s, and the run has no task record at all (`tasks/`): nothing on record shows that a session was started' % (said, ', '.join(names))
    recs = {n: read(journal / (n + '.json')) if Path(n).name == n and n not in ('.', '..') else None for n in names}
    gone = [n for n in names if not isinstance(recs[n], dict) or recs[n].get('name') != n]
    if gone:
        return '%s %s, and the run has no task of %s' % (said, ', '.join(gone), 'that name' if len(gone) == 1 else 'those names')
    if seats:
        made = stage_sessions(run)

        def no_seat(n):
            t = recs[n]
            if not isinstance(t.get('kind'), str) or t['kind'] in ('', 'cmd'):
                return 'a program\'s task' if t.get('kind') == 'cmd' else 'no kind of session is on record'
            if not t.get('schema') or not t.get('answer'):
                return 'a session with no form to answer by (%s)' % ', '.join('no `%s`' % k for k in ('schema', 'answer') if not t.get(k))
            return 'a session that made a version (%s, `sessions`)' % made[n] if n in made else None
        off = [n for n in names if no_seat(n)]
        if off:
            return '%s %s among the seats that answered, and the run\'s records say of %s: %s: a seat is a session that judges by a form and made no version' % (
                said, ', '.join(off), 'that task' if len(off) == 1 else 'those tasks', ', '.join(no_seat(n) for n in off))
    else:
        made = stage_sessions(run)
        off = [n for n in names if no_program(recs[n], made.get(n))]
        if off:
            return '%s %s as the task of the program, and the run\'s records say of %s: %s: only the report of a program stands behind a rule' % (
                said, ', '.join(off), 'that task' if len(off) == 1 else 'those tasks', ', '.join(no_program(recs[n], made.get(n)) for n in off))
    ends = {n: read(Path(run) / 'q' / 'done' / (n + '.json')) for n in names}

    def no_end(n):
        d = ends[n]
        return ('no record' if not isinstance(d, dict) else 'lost' if d.get('lost') else 'an error' if d.get('is_error') else
                'rc %s' % json.dumps(d.get('rc')) if not (type(d.get('rc')) is int and d['rc'] == 0) else
                'the end of another question than the task\'s' if d.get('question') != recs[n].get('question') else None)
    never = [n for n in names if no_end(n)]
    if never:
        how = ', '.join(no_end(n) for n in never)
        if not seats:
            return '%s %s as the task of the program, and the run has no record that %s ended with a report (`q/done/`: %s): a program that never ended made no report' % (
                said, ', '.join(never), 'that task' if len(never) == 1 else 'those tasks', how)
        return '%s %s among the seats that answered, and the run has no record that %s ended with an answer (`q/done/`: %s): a seat that never ended cannot have %s' % (
            said, ', '.join(never), 'that session' if len(never) == 1 else 'those sessions', how, did)
    return None


def report_asked(run, it, of):
    """A closing that was asked of a REPORT (`asked_of.report`: the path of a report in the run, with `asked_of.pin`,
    the SHA-256 of its bytes at the reading that closed the finding): None where it is followed, else the lack, in
    words. Followed only where the item itself names that report (its field `report`, a path the program that made
    the item wrote when the item was born: the one source of the path; nothing here reads the item's id, its
    phase or its evidence for it), the closing names the same path, the path is relative and of plain parts and
    resolves to a file inside the run (a link that leads out of the run is not followed, and no file outside the
    run is opened), the file is there, and its bytes are the bytes that were read (`asked_of.pin`). A report that
    was made again under its path since is another file: nobody read that one. The very same bytes made again read
    as followed: it is the same report."""
    rel, pin, own = of.get('report'), of.get('pin'), it.get('report')
    if not isinstance(own, str) or not own:
        return 'its closing was asked of a report (%s), and the item names no report of its own (`report`)' % str(rel)[:120]
    if not isinstance(rel, str) or rel != own:
        return 'its closing was asked of the report %s; the report of the item is %s' % (str(rel)[:120], own[:120])
    if rel.startswith('/') or '\\' in rel or any(p in ('', '.', '..') for p in rel.split('/')):
        return 'the report its closing names (%s) is no plain path inside the run' % rel[:120]
    home = Path(run).resolve()
    try:
        real = (home / rel).resolve()
    except (OSError, RuntimeError):
        return 'the report its closing names (%s) cannot be found' % rel[:120]
    if home not in real.parents:
        return 'the report its closing names (%s) leads out of the run: it is not read' % rel[:120]
    if not real.is_file():
        return 'the report its closing names (%s) is not there' % rel[:120]
    if not _digest(pin):
        return 'its closing was asked of the report %s and does not name the file that was read (`asked_of.pin`)' % rel[:120]
    now = hashlib.sha256(real.read_bytes()).hexdigest()
    if now != pin:
        return 'its closing was asked of the report %s as the file %s; the run holds another file there now (%s): it was made again since, and nobody read that one' % (
            rel[:120], pin[:12], now[:12])
    return None


def asked_on(run, it, rec, goes_on, cannot=None):
    """ONE rule for every reading of classify() that comes out as a closing (CLOSED or WEAK), whoever wrote the
    closing or the record it was read from: None where what it was ASKED OF is named and is what GOES ON; else the
    lack, in words, and the reading is then no closing (not followed, `unverified`).

    What it was asked of is `asked_of` of the record's closing: a version of the item's shot by name (`version`, a
    word), or every version of the scene (`version`, a list), or a report in the run (`report`, report_asked). What
    goes on is `goes_on`, {shot: version}, and `cannot`, {shot: why it cannot be told}: the ONE answer of what_goes_on()
    for each shot. A missing piece is never read as agreement:
    - a closing that names neither a version nor a report was asked of nothing that can be held;
    - where no record says what goes on, or the records do not let tell it for the item's shot (for any shot, where
      the closing speaks of the whole scene), no version is the one that goes on;
    - ONE version: the item is of a shot of the scene (its `shot` is a word, and a shot of which the records say what goes on) and
      the name is that shot's version that goes on (or `lock_<that>`), or the record carries what ties the two
      (`built_from`, `same_views`: carried_on, stood_over). An item of no shot of the scene, whatever stands in the
      field, is not closed by an answer about one version: which of the versions that go on would it speak of?
    - a LIST: the item is of no one shot, and the names are exactly the versions that go on, each once, none
      missing and none more (a finding about the scene as a whole is about everything that goes on). An item of one
      shot is not closed by a list.
    - a report, with or without a version beside it: report_asked; where a version is named too, it is held as
      above."""
    c = rec.get('closing') if isinstance(rec, dict) else None
    of = c['asked_of'] if isinstance(c, dict) and isinstance(c.get('asked_of'), dict) else {}
    v, shot = of.get('version'), it.get('shot')
    if of.get('report') is not None:
        words = report_asked(run, it, of)
        if words or not v:
            return words
    if not v:
        return 'its closing names neither a version nor a report that it was asked of'
    said = ', '.join(str(x) for x in v)[:200] if isinstance(v, (list, tuple)) else str(v)[:120]
    cannot = cannot or {}
    if isinstance(shot, str) and shot in cannot:
        return 'asked of %s; what goes on of %s cannot be told: %s' % (said, shot, cannot[shot])
    if isinstance(v, (list, tuple)) and cannot:
        return 'asked of the versions %s; what goes on cannot be told of %s: %s' % (said, ', '.join(sorted(cannot)), cannot[sorted(cannot)[0]])
    if not goes_on:
        return 'asked of %s; %s' % (said, NOTHING_GOES)
    one = isinstance(shot, str) and shot in goes_on
    going = sorted(str(x) for x in goes_on.values())
    if isinstance(v, (list, tuple)):
        names = sorted(str(x) for x in v)
        if one:
            return 'asked of %d versions (%s); the item is of one shot, %s, whose version that goes on is %s' % (len(names), said, shot, goes_on[shot])
        if names != going:
            off, short = [n for n in names if n not in going], [n for n in going if n not in names]
            return 'asked of the versions %s; what goes on is %s%s%s%s' % (
                said, ', '.join(going), ': %s is not among it' % ', '.join(off) if off else '', ': %s goes on too and was not asked' % ', '.join(short) if short else '',
                ': a name stands twice' if not off and not short else '')
        return None
    if not isinstance(v, str):
        return 'what its closing was asked of is no version by name (%s)' % said
    if not one:
        return ('asked of the one version %s, and the item is of no shot of the scene (its `shot`: %s): which of the versions that go on (%s) the answer speaks of is not '
                'known; an answer about the scene as a whole names every version that goes on' % (said, repr(shot)[:40], ', '.join(going)))
    now = str(goes_on[shot])
    if v in (now, 'lock_%s' % now):
        return None
    for tie in (rec.get('built_from'), rec.get('same_views')):
        if isinstance(tie, dict) and str(tie.get('version')) == now and str(tie.get('of')) == v:
            return None
    return 'asked of %s; the version of %s that goes on is %s, and nothing on record ties the two' % (said, shot, now)


def cure_worth(it, c, drop=2, now=None):
    """What a record of a cure that a program wrote on an item is worth by the standard: (kind, record). It reads
    the record `c` (question; asked_of.version; by: who answered; author: who made the change; answer; margin)
    and the item's `evidence` (votes: [{session, answer}]), and `now`: the version that goes on for the item's
    shot (None: not known, or the item has no shot). Closed on evidence only when the seats that were asked, none
    of them the author, all say cured of the version that goes on, and at least `drop` of them; one seat:
    one_seat_check. Everything else is no closing: note_not_followed with the reason in words. The record is read
    as the answers of SEATS, whatever raised the finding: the report of a rule made again is never read here (it
    closes a finding only under the credit of a rule, rule_credit, which holds every field of the report), so a
    closing that names a program's task and no answers counts nothing, and seats that saw a rule's finding
    cured are counted as seats. How many were asked and how many said cured is READ, never
    assumed, and read from the answers on record only (`evidence.votes`: one row for each seat the closing
    names, `session` and `answer`). A closing that names seats and has no such rows counts nothing, whatever
    margin it states: a margin is the writer's word of how many said cured, and names alone are no answers.
    (Where a closing restates the answer of the seats of closure_verify, the rows are the votes of the item's
    `verify`, and classify() reads that record.) And one seat is one answer: one row for each seat it names. A
    margin never adds an answer, and one that counts answers `against` where every row says cured is a record that
    does not agree with itself: no closing, and the reason says that, not how many said cured."""
    def lack(words):
        return 'note_not_followed', dict(was=c or None, open_reason={'class': 'unverified', 'detail': words})
    if not c:
        return lack('carried as cured with no record of who saw it cured')
    of = c.get('asked_of') if isinstance(c.get('asked_of'), dict) else {}
    if c.get('answer') != 'cured':
        return lack('its record does not say cured: %s' % c.get('answer'))
    if not c.get('question') or not of.get('version'):
        return lack('carried as cured with no %s on record' % ('question' if not c.get('question') else 'version that was asked'))
    if now and it.get('shot') and of['version'] != now:
        return lack('cured on %s; nobody asked its question of the version that goes on, %s' % (of['version'], now))
    who = [str(x) for x in (c['by'] if isinstance(c.get('by'), (list, tuple)) else [c['by']] if c.get('by') else [])]
    ev = it.get('evidence') if isinstance(it.get('evidence'), dict) else {}
    votes = [v for v in ev.get('votes') or [] if isinstance(v, dict)]
    if not who:
        return lack('no seat that answered is on record')
    if c.get('author') and str(c['author']) in who:
        return lack('the session that made the change (%s) is among those who answered' % c['author'])
    if votes:
        # the answers on record are those of the seats the closing names: one row each, by the name of its session (the
        # seat a session stood for, `seat`, is not a name of who answered)
        named = [str(v.get('session') or v.get('name') or '') for v in votes]
        if not all(named) or len(set(named)) != len(named) or sorted(named) != sorted(who):
            return lack('the answers on record (%s) are not one for each seat its closing names (%s)' % (', '.join(x or 'a row with no name' for x in named), ', '.join(who)))
    else:                                           # no rows: a margin is the writer's word of how many said cured, and names alone are no answers
        return lack('its closing names %s as having answered, and no answer of theirs is on record (`evidence.votes`): seats are counted from their answers, and a margin '
                    'alone counts nothing' % ', '.join(who))
    m = c.get('margin') if isinstance(c.get('margin'), dict) else {}
    asked, cured = len(votes), sum(1 for v in votes if v.get('answer') == 'cured')
    if asked != len(who) or cured != asked:
        return lack('%s of the %s seats that were asked say cured' % (cured, asked))
    if m.get('against'):        # every answer on record says cured, and the writer's own count says that somebody did not
        return lack('the %s on record %s cured, and the closing\'s own margin counts %s against: the record does not agree with itself' % (
            '1 answer' if asked == 1 else '%d answers' % asked, 'says' if asked == 1 else 'all say', m['against']))
    return ('closed_evidence' if asked >= drop else 'one_seat_check'), dict(closing=c)


def no_program(t, made=None):
    """Why the task whose journal is `t` (tasks/<name>.json) is no program's task, in words; None where it is one: its
    `kind` is "cmd" (lib.code_task writes it; every session has the kind of its model). made: the stage record that
    lists the task among the sessions that made a version, where one does (stage_sessions)."""
    if t.get('kind') == 'cmd':
        return None
    return ('a session that made a version (%s, `sessions`)' % made if made else
            'a session (kind `%s`)' % t['kind'] if isinstance(t.get('kind'), str) and t['kind'] else 'no kind of task is on record')


def verify_seats(run, votes):
    """A closing that is read from the item's `verify` alone (a note that the seats of closure_verify saw cured; an
    owner's repair that they saw cured in the version that goes on): are the seats it counts seats of the run, by
    the run's own records? None where they are; else the lack, in words, and their answer is then no closing. Every
    vote names its seat, no seat is named twice (one seat is one answer), and each is a judging seat of the run that
    was started and ended with its question (named_tasks). An answer of no seat at all is no answer."""
    names = [str(v.get('name') or '') if isinstance(v, dict) else '' for v in votes or []]
    if not names:
        return 'the answer of the seats of closure_verify that the item carries says cured, and no answer of a seat is on record in it (`verify.votes`)'
    if not all(names) or len(set(names)) != len(names):
        return 'the answers of the seats of closure_verify that the item carries are not one for each seat (%s): one seat is one answer' % ', '.join(
            n or 'an answer with no name' for n in names)
    return named_tasks(run, names, said='the answer of the seats of closure_verify that the item carries names')


OWN_RULES = ('rule', 'qcact', 'qcsort', 'closure', 'lock')     # the scheduler's own rules, by the name each signs a settlement with in the ledger (`by`)


def rule_task(run, c, by='reopen'):
    """A rule's closing on a note, read by who settled the note (`by`, the item's): a note that one of the scheduler's
    own rules settled (OWN_RULES, the one list the settlements of a rule are read by) keeps its closing as that rule
    wrote it, and every other note closes on a rule only by the report of a program that is a task of the run. Such
    a closing names the program after "rule:" (`by` of the closing); the run's records show that this task was
    handed out, that it is a program's task and that it ended with a report (named_tasks, as for the one name of a
    repair under the credit of a rule). None where the closing stands; else the lack, in words, and the closing is
    then no closing: a name that never ran is no report, and a check named in words and no task is such a name. The
    words say who settled the note (the stage of a round: the item is by `reopen`). NOT held: that the report says
    what the closing says, and the limits it was made with (a repair under the credit of a rule states both,
    rule_credit; a note does not); and of a note that one of the scheduler's own rules settled, anything but its
    question and the fact it read."""
    if by in OWN_RULES:
        return None
    name = str(c.get('by') or '')[len('rule:'):].strip()
    said = ('its closing is a rule\'s (`%s`) on a note that the stage of a round settled, which closes on a rule only by the report of a program' % c.get('by') if by == 'reopen' else
            'its closing is a rule\'s (`%s`) on a note settled by %s, which is not a rule of the scheduler\'s own: such a note closes on a rule only by the report of a program' % (
                c.get('by'), '`%s`' % by if by else 'no name on record'))
    if not name:
        return '%s; the closing names no program' % said
    return named_tasks(run, [name], seats=False, said='%s; it names' % said)


def rule_credit(it, c, now, run=None, goes_on=None):
    """What the cure of a kept round is worth where it is credited to a rule (`reopen.credit` "rule"): (kind,
    record). The finding was raised by a rule, and the program that raised it was made again of the version that
    goes on. A closing (closed_rule) only where the item alone shows all of it: a rule raised the finding
    (`verify_by.rule` names one, not "seat"; or its source is the proof and it names no `verify_by`), never a seat;
    the report is cured, with the question, of `now`, and names the file it is about (`asked_of.pin`); the task of
    the program is named (`by`) and the round's record with the report (`evidence.record`); the rule made again
    is the one that raised it (`closing.rule`); the record that raised it is named (`closing.raised.record`); and
    it was made again with the limits it was raised with (`closing.limits` == `closing.raised.limits`, both
    written, neither empty; where the item states limits itself, `verify_by.limits`, those too, and the record says
    which were compared). Everything else is no closing. The ground is the report: what `closing.by` names is
    never read (it must name something), nor is `round_cure` (under this credit the program's task is the round's
    own measurement, and the two name the same); the record of the closing says so (`ground`).

    An item of the data itself (no shot) is closed by a report about every lock the round made, and by no other
    form (as an item of a shot is by none but one name with its file): `asked_of.version`
    is then a list of names with the file of each (`asked_of.pins`: {name: its hash}; `asked_of.pin`: the
    fingerprint of that map, made again here and held, lib.fingerprint). It is held against the locks IN USE of
    the scene (goes_on: {shot: version}): every name is a version that goes on, every version that goes on is
    named (a finding about the data as a whole is about the data as every lock in use holds it), every name has
    its file, and a record of the run states that very file for it (file_of(); no record: no closing). That the
    locks in use are the locks the round made is NOT checked here (the round's own record is not read)."""
    def lack(words):
        return 'note_not_followed', dict(was=c or None, open_reason={'class': 'unverified', 'detail': words})
    vb = it.get('verify_by') if isinstance(it.get('verify_by'), dict) else None
    rule = vb.get('rule') if vb else 'proof' if it.get('source') == 'proof' and it.get('verify_by') is None else None
    if not rule or rule == 'seat':
        return lack('its cure is credited to the report of a program, and no rule raised it: a program\'s report closes only what a program raised')
    of = c.get('asked_of') if isinstance(c.get('asked_of'), dict) else {}
    ev = it.get('evidence') if isinstance(it.get('evidence'), dict) else {}
    raised = c.get('raised') if isinstance(c.get('raised'), dict) else {}
    if c.get('answer') != 'cured' or not c.get('question') or not of.get('version'):
        return lack('the report of %s made again does not say cured of a named version with its question' % rule)
    several = isinstance(of['version'], (list, tuple))
    if several:
        # an item of the data itself: the report is about every lock the round made, each with its file
        names, pins = [str(x) for x in of['version']], of.get('pins') if isinstance(of.get('pins'), dict) else {}
        going = {}
        for sid, v in (goes_on or {}).items():
            going.setdefault(str(v), []).append(sid)
        if it.get('shot'):
            return lack('the report of %s made again is of %d versions (%s); the item is of one shot, whose version that goes on is %s' % (rule, len(names), ', '.join(names), now))
        if sorted(pins) != sorted(names) or not all(isinstance(pins[n], str) and pins[n] for n in names):
            return lack('the report of %s made again is of %s, and does not name the file of each (`asked_of.pins` names %s)' % (rule, ', '.join(names), ', '.join(sorted(pins)) or 'none'))
        import lib
        if of.get('pin') != lib.fingerprint(pins):  # the one name of several files, as the round's stage writes it
            return lack('the report of %s made again names %s as the fingerprint of its files; the files it names (%s) come to %s' % (
                rule, str(of['pin'])[:12] if of.get('pin') else 'nothing', ', '.join(names), lib.fingerprint(pins)[:12]))
        off = [n for n in names if n not in going]
        if off:
            return lack('the report of %s made again is of %s; %s is not a version that goes on' % (rule, ', '.join(names), ', '.join(off)))
        short = sorted(n for n in going if n not in names)
        if short:                                   # a finding about the data as a whole: the report is about the data as every lock in use holds it
            return lack('the report of %s made again is of %s; %s go%s on too, and the report is not about it' % (rule, ', '.join(names), ', '.join(short), 'es' if len(short) == 1 else ''))
        for n in names:
            for sid in going[n]:
                stated = file_of(run, sid, n) if run is not None else []
                if not stated:
                    return lack('the report of %s made again is of the file %s as %s; no record of the run states the file of %s, so the two cannot be held together' % (
                        rule, pins[n][:12], n, n))
                if all(h != pins[n] for h, _ in stated):
                    return lack('the report of %s made again is of the file %s as %s; the records state another for it (%s: %s): it was made again under its name' % (
                        rule, pins[n][:12], n, stated[0][1], stated[0][0][:12]))
    elif not it.get('shot'):
        return lack('the report of %s made again is of %s; the item is of no shot, and a report about it names every lock in use with its file' % (rule, of['version']))
    elif now and of['version'] != now:
        return lack('the report of %s made again is of %s; the version that goes on is %s' % (rule, of['version'], now))
    if not of.get('pin'):
        return lack('the report of %s made again does not name the file it is about' % rule)
    if not c.get('by') or not ev.get('record'):
        return lack('the report of %s made again names no %s' % (rule, 'task of the program' if not c.get('by') else 'record of the round that holds it'))
    if c.get('rule') != rule:
        return lack('raised by %s; the program that was made again is %s' % (rule, c.get('rule') or 'not named'))
    stated = lambda d: 'limits' in d and d['limits'] not in (None, {}, [], '')      # noqa: E731  (written, and not empty: null and {} say nothing)
    if not stated(c) or not stated(raised) or c['limits'] != raised['limits']:
        return lack('%s was made again with %s; it was raised with %s' % (rule, 'limits that are not written' if not stated(c) else 'the limits %s' % json.dumps(c['limits'], sort_keys=True),
                                                                          'limits that are not written' if not stated(raised) else 'the limits %s' % json.dumps(raised['limits'], sort_keys=True)))
    if not raised.get('record'):
        return lack('the report of %s made again does not name the record that raised the finding' % rule)
    if vb and stated(vb):
        if vb['limits'] != c['limits']:
            return lack('%s was made again with the limits %s; the item states %s' % (rule, json.dumps(c['limits'], sort_keys=True), json.dumps(vb['limits'], sort_keys=True)))
        limits = 'the limits of the closing, of the record that raised it and of the item are the same'
    else:
        limits = 'limits as written in the closing; the item states none'
    # the ground is the report, whatever `by` names: the rule that raised it, made again with the same limits, of the named file(s)
    ground = 'the report of %s made again of %s (%s), with the limits it was raised with (%s); the record of the round: %s' % (
        rule, ', '.join(str(x) for x in of['version']) if several else of['version'],
        'the files %s' % ', '.join('%s: %s' % (n, of['pins'][n][:12]) for n in sorted(of['pins'])) if several else 'the file %s' % str(of['pin'])[:12],
        raised['record'], ev['record'])
    return 'closed_rule', dict(closing=c, limits=limits, ground=ground, **({'not_checked': 'that the locks that go on are the locks the round made'} if several else {}))


def classify(run, d=None, drop=2):
    """Every item of the ledger with what its settlement is worth: [dict(id, kind, group, why, record)]. kind:

    closed_evidence   closed with question, result, an independent answer and a margin of at least `drop`
    closed_rule       closed by a rule of the harness on a recorded fact
    one_seat_check    closed on one seat's answer to the finding's own question on the new result (margin one)
    one_seat_look     dismissed or explained by one seat that was shown it, in a question it could look at
    margin_one        cured, or taken back, by a second look that fewer than `drop` judges decide
    raised_again      closed as cured, and a later review of the same version raised the same thing again
    single_seat       closed by one seat that was not shown it, or in a question about more findings than can be
                      shown, or against `drop` or more judges without a fact on record
    proxy             closed by an answer that was given about another finding
    note_not_followed handed to an author; nobody asked its question of the delivered version, or the answer is
                      not "cured"
    label_unchecked   left on a fix session's own label
    unexamined        left, and nobody looked
    open_reason       left with a reason of the closed list
    open              not settled
    group: 'measures' for the measures of a build and the notes of sessions (MEASURES), else 'findings'.

    Two kinds of item bring their own record and are read from it:
    - a finding named before there was a locked shot (a look at the motion before the lock): fields `raised_by`,
      `cure` (a closing record whose asked_of.version is a revision before the lock), `fact`, `open_reason`. The
      earlier cure is never a closing: until a locked version was asked the item is unverified. A triage seat's
      "no fault" on the locked shot is one_seat_look when the earlier cure and its fact are on record, and
      single_seat when nothing cured it and `drop` or more seats, or a rule, had raised it.
    - a repair by a round that reopened a locked result (state repair, by reopen): fields `closing`, `evidence`
      (votes, record), `verify_by`, `reopen` (decision, credit), `round_cure` (what the round's own seats saw). A
      round closes nothing on the answer of its own seats: its repair is a closing only where it is credited
      (`reopen.credit`) to an answer about the version that goes on by others: "verify", the seats of
      closure_verify, read from the item's `verify` of that version; "seats", the stage's own question to seats
      that are not the round's, read from `closing` (cure_worth); "rule", for a finding a rule raised, the report
      of that rule made again of that version with the limits it was raised with (rule_credit: the ground is
      the report's own fields, never what `closing.by` names). No credit, no closing. Under "verify" and "seats"
      the item must name the round's own seats (`round_cure.by`): where it names none, the seats a cure is
      credited to cannot be told from them, and it is no closing. Under "seats" the answers on record are one row
      for each seat the closing names, by the name of its session. Under "verify" the closing must be of the
      version and the file the answer is about (no file named on either side: the name is all there is). A
      round that was not kept cured nothing: upstream_refused. (A finding that still waits for the answer is
      open, by reopen: round_cure.)
    - a finding that the first question of a round's stage closed (a note by reopen with a `closing` that is not
      a rule's): read from that closing as every cure a program records (cure_worth). Where the item also carries
      the answer of the seats of closure_verify and it says cured, that answer is the record that is read (below);
      and where it stands and the stage asked seats of its own, none of them a seat of that answer (stage_asked),
      whose answers are a closing on evidence by themselves (`drop` of them or more, every one cured, of the version
      that goes on), the closing that stands is the stage's, as it wrote it, with that answer beside it
      (`picture_seats`): one answer of the seats of closure_verify does not stand in front of two of the stage's.
      An answer that does not stand is not passed over this way, and fewer answers of the stage's own leave the
      answer of the seats of closure_verify as the record. The other way round, a seat the stage asked of that
      version that did not say cured (a row beside its closing, or its closing's own margin) keeps the finding
      against the cure of the picture seats (own_against): every seat that was asked of a version must say cured.
    - a note with a rule's closing: where one of the scheduler's own rules settled the note (OWN_RULES), the
      closing is read as that rule wrote it, by its question and fact; on every other note (the stage of a round,
      a seat, a session, another program) it stands only where the name after "rule:" is a program's task of the
      run that ended with a report (rule_task): a check named in words and no task, a name that never ran, a
      seat's session and a session that made a version are not followed there.
    - a note, or an owner's repair confirmed on another version, that reads as closed on the answer of the seats
      of closure_verify alone (the item's `verify` says cured of the version that goes on): the answer stands
      only where its votes are one for each seat and each is a judging seat of the run that ended, by the run's
      own records (verify_seats). Without that it is not followed, and nothing else on the item is read in its
      place.
    - a finding that states what was measured of each version's file (MEASURED): a closing that says "cured" of a
      version of which the item itself states the finding as measured (the version the cure was seen on, or the
      one that goes on) is no closing, whoever gave it: reason `still` (measured_there).
    - an item that a kept round left as it stood (unchanged): a cure seen on the version that round replaced (the
      first question's, an owner's check, the seats of closure_verify where their door did not look at the item
      of the new version) holds for the version the round made, held to the round's record on the item
      (stood_over): the record then carries `same_views`, which names whose comparison of bytes it rests on.

    A cure speaks of what it was seen on (the closing's `asked_of.version`), and is compared with the version of the
    item's shot that goes on (delivered()) like with like (carried_on): a cure seen on another version of the shot
    is not followed; a cure seen on something the shot was built from (a set's assembly) holds only where the closing
    names which one was measured (`asked_of.pin`, its hash) and the records of the version that goes on name the
    same hash as what it was built from (ancestry()); the record then carries `built_from`. A cure seen on the
    version of that very name holds unless the closing names the file that was asked (`asked_of.pin`; the seats of
    closure_verify state it, pinned()) and a record of the version that goes on states another (file_of()): that
    version was made again under its name, and nobody asked the question of the file that goes on."""
    import closure
    items = (d or closure.load(run))['items']
    seats, rows = _seat_states(run), []
    goes_on, decided, cannot = what_goes_on(run)        # ONE answer for a shot: its version, the row of the stage that named it, or why it cannot be told
    tags = _seat_tags(run)

    def started(kind, rec, it, seats=True):
        # a closing that the stage of a round wrote stands only where the sessions it names are tasks of the run, by the
        # run's own records (named_tasks): the names of the closing and of the rows beside it. (The seats of the item's
        # `verify`, where the record is read from that, are held before this is asked: seats_of_verify.)
        if kind not in CLOSED + WEAK:
            return kind, rec
        c = it['closing'] if isinstance(it.get('closing'), dict) else {}
        ev = it['evidence'] if isinstance(it.get('evidence'), dict) else {}
        listed = lambda x: [str(n) for n in (x if isinstance(x, (list, tuple)) else [x] if x else [])]      # noqa: E731
        names = listed(c.get('by')) + [str(x.get('session') or x.get('name') or '') if isinstance(x, dict) else str(x) for x in ev.get('votes') or [] if isinstance(x, (dict, str))]
        words = named_tasks(run, names, seats)
        if words:
            return 'note_not_followed', dict(was=c or None, open_reason={'class': 'unverified', 'detail': words})
        # what the run's records of those sessions do not let this reading check is said in the record, never left silent
        return kind, (dict(rec, not_checked=NOT_READ) if seats and 'closing' in (rec or {}) else rec)

    def seats_of_verify(kind, rec, votes):
        # a closing read from the item's `verify` alone stands only where its seats are seats of the run, by the run's own records
        # (verify_seats); what those records do not let this reading check is said in the record, as for every closing that counts seats
        words = verify_seats(run, votes)
        if words:
            return 'note_not_followed', dict(was=rec['closing'], open_reason={'class': 'unverified', 'detail': words})
        return kind, dict(rec, not_checked=NOT_READ)

    def held(kind, rec, shot, same=None, unsame=None):
        # a cure is a cure of the version it was seen on: when that is not the version that goes on (a later round
        # locked the shot again, or the version it was seen on was not kept), nobody has asked the delivered one.
        # Like with like (carried_on): a cure seen on something the shot was built from holds while the records
        # say that the version that goes on was built from that very one, by its hash; a cure seen on a version of
        # that name holds unless the closing names another file than the records of that version do. One more tie
        # (same: stood_over): a cure seen on the version that a kept round replaced, of an item whose views that
        # round left the same bytes, holds for the version that round made; the record says on what that rests
        of = ((rec or {}).get('closing') or {}).get('asked_of') or {}
        on, now = of.get('version'), goes_on.get(shot)
        if on and now and 'closing' in (rec or {}) and (on != now or of.get('pin')):
            holds, tie = carried_on(run, shot, on, now, of)
            if not holds and same and str(on) == same['of']:
                holds, tie = carried_on(run, shot, on, on, of)      # like with like there too: the file that was asked is the file of that version
                if holds:
                    return kind, dict(rec, same_views=same)
            if not holds:
                return 'note_not_followed', dict(was=rec['closing'], open_reason={'class': 'unverified', 'detail': '%s%s' % (tie, '; ' + unsame if unsame else '')})
            if tie:
                rec = dict(rec, built_from=tie)
        return kind, rec
    later = {}
    for it in items:
        if it.get('source') == 'relock' and it['state'] != 'dismissed':
            later.setdefault(it['shot'] if isinstance(it.get('shot'), str) else None, []).append(it)
    for it in items:
        state, by, why = it['state'], str(it.get('by') or ''), str(it.get('why') or '')
        kind, rec = 'closed_other', None
        shot = it['shot'] if isinstance(it.get('shot'), str) else None      # a shot is a word: anything else in the field is the shot of no version (asked_on)
        # an item that a kept round left as it stood: what ties a cure seen on the version that round replaced to the one
        # that goes on (same), or why the round's record of it carries nothing (unsame)
        same, unsame = stood_over(run, it, goes_on.get(shot), decided.get(shot))
        early = it['cure'] if isinstance(it.get('cure'), dict) and it['cure'].get('answer') == 'cured' else None      # a cure on a revision before the lock
        if state == 'open':
            kind = 'open'
        elif state == 'left':
            cls = reason_class(it)
            kind = 'label_unchecked' if cls == 'label' else 'unexamined' if cls == 'unexamined' else 'open_reason'
            rec = dict(open_reason=it['open_reason'] if isinstance(it.get('open_reason'), dict) and it['open_reason'].get('class') in REASONS else
                       {'class': 'unverified' if cls in ('label', 'other') else cls, 'detail': why[:300]})
            if it.get('reach_of'):                  # the version of the shot of which a seat was asked what a cure needs (still_step, verify_step)
                rec['reach_of'] = it['reach_of']
        elif state == 'note':
            after, now, mine = it.get('after'), goes_on.get(shot), False
            ruled = it['closing'] if isinstance(it.get('closing'), dict) and str(it['closing'].get('by') or '').startswith('rule:') and it['closing'].get('answer') == 'cured' else None
            # the stage of a round put the question to seats of its own (stage_asked; not a rule's closing): what that closing is worth by
            # itself, by its own answers, asked of what goes on, held like every cure, its names tasks of the run. It is read FIRST: where
            # it is a closing on evidence, no answer of other seats that the item carries beside it stands in its place (below)
            staged = stage_asked(it) and not str(it['closing'].get('by') or '').startswith('rule:')
            own = None
            if staged:
                asked = str((it['closing'].get('asked_of') or {}).get('version')) if isinstance(it['closing'].get('asked_of'), dict) else None
                own = cure_worth(it, it['closing'], drop, same['of'] if same and asked == same['of'] else now)
                own = held(own[0], own[1], shot, same, unsame) if own[0] in CLOSED else own
                own = started(own[0], own[1], it) if own[0] in CLOSED else own
            # what the seats of closure_verify said of it, where they were asked of the version that goes on
            seen = it['verify'] if isinstance(it.get('verify'), dict) and (not now or it['verify'].get('version') == now) else {}
            # an item with a look of its own: `after` is that look's. Where it gave no answer about the version the picture
            # seats were asked of (it was not made there, or could not verify the item), their answer is the one there is
            sat = seen.get('version') if it.get('source') in OWN_LOOKS and seen.get('outcome') in ('cured', 'still there', 'worse') and not own_look(it, seen.get('version')) else None
            if sat:
                after = 'cured' if seen['outcome'] == 'cured' else 'still'
            # (a finding that states its measurement and that the picture seats saw cured: the door wrote no "cured" on it, verify_step. Their
            # answer is read like every answer of theirs, and what it is worth is said in its own words below: measured_there, measured_owed)
            unwritten = it.get(MEASURED) is not None and after != 'cured' and it.get('source') not in OWN_LOOKS + ('critic',) and seen.get('outcome') == 'cured' \
                and it.get('after_version') == seen.get('version')
            if it.get('source') == 'critic' or (after != 'cured' and not unwritten):
                kind = 'note_not_followed'
                rec = dict(open_reason={'class': 'still' if after == 'still' else 'unverified', 'detail': (
                    'the look at %s could not verify it; the seats that were asked of %s found it %s' % (it.get('after_version') or sat, sat, seen['outcome']) if sat else
                    'the look at %s still finds it' % it.get('after_version') if after == 'still' else
                    'the look at %s could not verify it: %s' % (it.get('after_version'), it.get('after_why')) if after == 'unverified' else
                    'it went to an author; nobody asked its question of the delivered version')}, **({'was': ruled} if ruled else {}))
            elif by == 'reopen' and isinstance(it.get('closing'), dict) and (
                    (isinstance(it.get('evidence'), dict) and it['evidence'].get('record') == 'verify') or verify_names(it)) and restates(it, it['closing']):
                # the stage of a round did not ask anybody: its closing restates the answer of the seats of closure_verify that the item carries
                # (its evidence says so, or it names a seat of that record: the mark is the writer's, the names are checked), and that record
                # does not say what the closing says. Where it does, the record itself is read (below). The reason is `still` where the
                # record itself says that a seat found it there
                marked = isinstance(it.get('evidence'), dict) and it['evidence'].get('record') == 'verify'
                seen_on = (it['closing'].get('asked_of') or {}).get('version') if isinstance(it['closing'].get('asked_of'), dict) else None
                kind, rec = 'note_not_followed', dict(was=it['closing'], open_reason={'class': 'still' if said_against(it, seen_on, now) else 'unverified', 'detail': (
                    'its closing restates the answer of the seats of closure_verify (`evidence.record`), and %s' % restates(it, it['closing']) if marked else
                    'its closing names %s, of the answer of the seats of closure_verify that the item carries: it restates that answer, and %s' % (
                        ', '.join(verify_names(it)), restates(it, it['closing'])))})
            elif by == 'reopen' and isinstance(it.get('closing'), dict) and not str(it['closing'].get('by') or '').startswith('rule:') and said_against(
                    it, (it['closing'].get('asked_of') or {}).get('version') if isinstance(it['closing'].get('asked_of'), dict) else None, now):
                # other seats than those of closure_verify saw it cured (the first question of a round's stage), and the seats of
                # closure_verify that were asked of that version, or of the version that goes on, found it there: two answers
                # about one version, and the finding stands by a seat's word
                kind, rec = 'note_not_followed', dict(was=it['closing'], open_reason={'class': 'still', 'detail': said_against(
                    it, (it['closing'].get('asked_of') or {}).get('version') if isinstance(it['closing'].get('asked_of'), dict) else None, now)})
            elif isinstance(it.get('verify'), dict) and it['verify'].get('outcome') == 'cured' and not (it.get(MEASURED) is not None and ruled):
                # (not where a finding that states its measurement carries a rule's closing: the report of a rule is the evidence that matches a
                # measurement, and it is read below, in front of the answer of seats about pictures)
                votes, v = it['verify'].get('votes') or [], it['verify']
                kind, mine = 'closed_evidence' if len(votes) >= drop else 'one_seat_check', True
                seen = dict(seen_on=v['seen_on'], same_pictures=v.get('pictures')) if v.get('seen_on') else {}      # answered of an earlier version with these very pictures
                seen.update({'shown': v['shown']} if v.get('shown') else {})        # its own frames, or the strips and why
                seen.update({'pin': v['pin']} if v.get('pin') else {})              # the file they were asked of (pinned())
                rec = dict(closing=dict(question=v.get('question'), asked_of=dict(version=v.get('version'), **seen), by=[x.get('name') if isinstance(x, dict) else None for x in votes],
                                        answer='cured', margin=dict(asked=len(votes), cured=len(votes), flip=1)))
                if isinstance(it.get('was'), dict) and it['was'].get('state') == 'left':
                    rec['was'] = it['was']          # it was left with a label (an author's, or a seat's with what a cure needs) before the seats saw it cured
            elif by == 'reopen' and isinstance(it.get('closing'), dict) and not str(it['closing'].get('by') or '').startswith('rule:'):
                # the stage of a round put the finding's question to seats of its own before it ordered a round, and they saw it
                # cured in the version that goes on: read from the closing that stage wrote, as every cure a program records
                seen_on = str((it['closing'].get('asked_of') or {}).get('version')) if isinstance(it['closing'].get('asked_of'), dict) else None
                kind, rec = cure_worth(it, it['closing'], drop, same['of'] if same and seen_on == same['of'] else now)
                if unsame and kind == 'note_not_followed' and seen_on and now and seen_on != str(now):
                    rec['open_reason']['detail'] = '%s; %s' % (rec['open_reason']['detail'], unsame)
                v = it['verify'] if isinstance(it.get('verify'), dict) else {}
                if 'closing' in rec and v.get('outcome') == 'unverified' and str(v.get('version')) in (seen_on, str(now)):
                    # the seats of closure_verify who could not tell add nothing and undo nothing: the record says both
                    rec['picture_seats'] = dict(version=v.get('version'), outcome='could not tell', seats=[x.get('name') for x in v.get('votes') or [] if isinstance(x, dict)],
                                                why=v.get('why'), says='seen cured on %s by the seats the stage of a round asked; the picture seats that were asked of %s could not tell' % (
                                                    seen_on, v.get('version')))
            elif it.get('source') == 'targets':      # (before the next branch: a second pass reads the record written here the same way)
                kind, rec = look_closing(it, drop)
            elif isinstance(it.get('closing'), dict) and str(it['closing'].get('by') or '').startswith('rule:') and it['closing'].get('answer') == 'cured':
                # a rule put the item's question to a later result and wrote the closing itself (a check that was made
                # again, a check that was made after all): its record stands as it is when it names the question and the
                # fact it read; a rule's word without the fact is no closing
                c = it['closing']
                fact = c.get('evidence') or (c.get('asked_of') or {}).get('proof')
                if c.get('question') and fact and seen.get('outcome') in ('still there', 'worse'):
                    kind = 'note_not_followed'      # seats who find it still there are evidence against the rule's closing
                    rec = dict(was=c, open_reason={'class': 'still', 'detail': 'closed by %s on %s; the seats that were asked of %s found it %s' % (
                        c.get('by'), (c.get('asked_of') or {}).get('version'), seen.get('version'), seen['outcome'])})
                elif c.get('question') and fact and rule_task(run, c, by):
                    # on a note that none of the scheduler's own rules settled (OWN_RULES), the program that the rule's closing names is a
                    # program's task of the run that ended, or it is no closing (a name that never ran is no report)
                    kind, rec = 'note_not_followed', dict(was=c, open_reason={'class': 'unverified', 'detail': rule_task(run, c, by)})
                elif c.get('question') and fact:
                    kind, rec = 'closed_rule', dict(closing=c)
                    if seen.get('outcome') == 'unverified':     # seats who could not tell add nothing and undo nothing: the record says both
                        rec['picture_seats'] = dict(version=seen.get('version'), outcome='could not tell', seats=[v.get('name') for v in seen.get('votes') or []],
                                                    why=seen.get('why'), says='closed by %s on %s; the picture seats that were asked of %s could not tell' % (
                                                        c.get('by'), (c.get('asked_of') or {}).get('version'), seen.get('version')))
                else:
                    kind = 'note_not_followed'
                    rec = dict(was=c, open_reason={'class': 'unverified', 'detail': 'closed by %s with no %s on record' % (
                        c.get('by'), 'question' if not c.get('question') else 'fact that it read')})
            elif early or it.get('source') == 'look':
                # a finding named before there was a locked shot (it carries its own question): a cure on a revision
                # before the lock is a cure of that revision; nobody has asked its question of a locked version
                kind = 'note_not_followed'
                rec = dict(open_reason={'class': 'unverified', 'detail': (
                    'cured on %s before the lock; nobody asked its question of the version that goes on%s' % (
                        (early.get('asked_of') or {}).get('version'), ', %s' % goes_on[shot] if goes_on.get(shot) else '') if early else
                    'carried as cured; nobody asked its question of the version that goes on')}, **({'was': early} if early else {}))
            else:
                kind, rec = look_closing(it, drop)
            seen_of = str((((rec or {}).get('closing') or {}).get('asked_of') or {}).get('version'))
            if mine and same and same.get('door') and seen_of == same['of']:
                # an answer of the seats of closure_verify about the version the round replaced, and their door looked at the
                # item of the version that goes on and did not carry it: it is not carried against that door's own evidence
                kind, rec = held(kind, rec, shot, None, 'the seats of closure_verify answered it of %s, and their door did not carry that answer to %s (%s)' % (
                    same['of'], same['version'], same['door']))
            else:
                kind, rec = held(kind, rec, shot, same, unsame)
                if mine and same and seen_of == same['version'] and it['verify'].get('seen_on') == same['of'] and 'closing' in (rec or {}) and 'same_views' not in rec:
                    rec = dict(rec, same_views=same)      # the door carried its own seats' answer to the version that goes on: the record says on whose comparison
            if mine and kind in ('closed_evidence', 'one_seat_check'):
                # read from the item's `verify`, whoever settled the item and whatever else it carries: at least one answer, one for each
                # seat, each a judging seat of the run that ended (also on a note of a round's stage that carries a closing of that stage's
                # own seats: the record is `verify` there too, and the names of that closing are held below)
                kind, rec = seats_of_verify(kind, rec, it['verify'].get('votes'))
            if by == 'reopen' and isinstance(it.get('closing'), dict) and kind in ('closed_evidence', 'one_seat_check'):
                kind, rec = started(kind, rec, it)  # the first question of a round's stage, asked or read from a record: the seats it names were started and ended
            if staged and mine:
                # the item carries an answer of the seats of closure_verify that says cured, and the stage of a round had put the question
                # to seats of its own, none of them a seat of that record (stage_asked)
                v = it['verify']
                asked = str((it['closing'].get('asked_of') or {}).get('version')) if isinstance(it['closing'].get('asked_of'), dict) else None
                if own[0] in CLOSED:
                    # the stage's own answers are a closing on evidence by themselves (cure_worth: the number or more, one row for each
                    # seat, every one cured, of the version that goes on; held like every cure): the closing that stands is the stage's,
                    # as that stage wrote it, whatever became of the reading of the record. The record stays beside it (`picture_seats`):
                    # cured too where it stands by itself, else why it is not followed. A record that is no record, or one about another
                    # version, never takes an item away that the stage's own seats closed on what goes on
                    stage_by = ', '.join(str(n) for n in it['closing'].get('by') or [])
                    if kind in CLOSED + WEAK:
                        of = (rec.get('closing') or {}).get('asked_of') or {}
                        theirs = [str(n) for n in (rec.get('closing') or {}).get('by') or []]
                        beside = dict(version=of.get('version'), outcome='cured', seats=theirs, asked_of=of, says=(
                            'seen cured on %s by the seats the stage of a round asked (%s); the picture seats that were asked of %s saw it cured too (%s)' % (
                                asked, stage_by, of.get('version'), ', '.join(theirs))))
                    else:
                        lack = ((rec or {}).get('open_reason') or {}).get('detail')
                        beside = dict(version=v.get('version'), outcome='not followed', seats=[x.get('name') if isinstance(x, dict) else None for x in v.get('votes') or []],
                                      why=lack, says='seen cured on %s by the seats the stage of a round asked (%s); the answer of the picture seats that the item carries '
                                                     'is not followed: %s' % (asked, stage_by, lack))
                    prior = it['was'] if isinstance(it.get('was'), dict) and it['was'].get('state') == 'left' else None
                    kind, rec = own[0], dict(own[1], picture_seats=beside, **({'was': prior} if prior else {}))
                elif kind in CLOSED + WEAK:
                    # the stage's own answers are no closing by themselves, and the record that was read stands by itself. A seat that stage
                    # asked of the same version (or of the one that goes on) and that did not say cured, by a row beside its closing or by
                    # that closing's own margin, is heard: the cure of the picture seats is then no closing
                    split = own_against(it, (v.get('version'), v.get('seen_on'), now))
                    if split:
                        kind, rec = 'note_not_followed', dict(was=rec.get('closing'), open_reason={'class': split[0], 'detail': split[1]})
        elif by.startswith('triage_'):
            ss = seats.get((by, it['id'])) or {}
            raised = (it.get('passes') or [0, 0])[1]
            # a finding named before there was a locked shot: who raised it then (`raised_by`: seats, or 'rule' for a
            # number of a program), and the fact on record when a revision before the lock cured it (`cure`, `fact`)
            named = [str(n) for n in it.get('raised_by') or []] if not it.get('passes') else []
            fact = it.get('facts') or (it.get('fact') if early else None)
            stood = not early and (len([n for n in named if n != 'rule']) >= drop or 'rule' in named)
            # who settled it is a name in the ledger: the seat is a judging seat of the run that ended with its question, by the run's own
            # records (named_tasks), and one of its questions held this finding (the question's own record, _seat_states). Without either,
            # nothing on record shows that anybody looked
            unseated = named_tasks(run, [by], said='it was settled by', did='looked at it')
            weak = [w for w, bad in (('it records that a check was not made: no look at a picture closes it', not_made(it)),
                                    (unseated, bool(unseated)),
                                    ('no question of that seat that held this finding is on record (`closure/`)', not ss and not unseated),
                                    ('the seat was shown no picture of it', ss.get('own') == 0 and not fact),
                                    ('its question carried %s findings' % ss.get('load'), (ss.get('load') or 0) > LOAD),
                                    ('it stands against %d judges who rejected the element' % raised, raised >= drop and not fact),
                                    ('it was raised before the lock by %s and no revision cured it' % ', '.join(named), stood)) if bad]
            kind = 'single_seat' if weak else 'one_seat_look'
            rec = dict(closing=dict(question='would a viewer who watches the film once see a fault? (the triage seat\'s question)', asked_of=dict(version=tags.get((by, it['id'])) or it.get('version'), frames=it.get('frames')),
                                    by=[by], answer='no fault' if state == 'dismissed' else state, margin=dict(asked=1, flip=1, against=raised or len(named) if stood or raised else 0),
                                    lacks=weak, **({'evidence': fact} if fact else {}), **({'earlier': early} if early else {})))
        elif state == 'repair' and by == 'reopen':
            # a round that changed a locked result and locked the shot again says it cured the item: the same standard
            # as for every cure, read from the record the round wrote; a round that was not kept cured nothing
            c, ro = it.get('closing') if isinstance(it.get('closing'), dict) else {}, it.get('reopen') if isinstance(it.get('reopen'), dict) else {}
            if ro.get('decision') and ro['decision'] != 'kept':
                kind = 'note_not_followed'
                rec = dict(was=c or None, open_reason={'class': 'upstream_refused', 'detail': (
                    'the round that was to cure it (round %s) was not kept (%s): the version that goes on is the one before it' % (ro.get('round'), ro['decision']))})
            else:
                # the round was kept. Who answered for the cure, other than the round's own seats? (`reopen.credit`)
                now, credit = goes_on.get(shot), ro.get('credit')
                own = it.get('round_cure') if isinstance(it.get('round_cure'), dict) else {}
                theirs = {str(x) for x in (own['by'] if isinstance(own.get('by'), (list, tuple)) else [own['by']] if own.get('by') else [])}
                cof = c.get('asked_of') if isinstance(c.get('asked_of'), dict) else {}
                who = [str(x) for x in (c['by'] if isinstance(c.get('by'), (list, tuple)) else [c['by']] if c.get('by') else [])]
                said = 'round %s was kept on the answer of its own seats%s' % (ro.get('round'), ' (%s)' % ', '.join(sorted(theirs)) if theirs else '')

                def lack(words):
                    return 'note_not_followed', dict(was=c or None, open_reason={'class': 'unverified', 'detail': words})
                if credit in ('verify', 'seats') and not theirs:
                    # who the round's own seats were is known from the item alone (`round_cure.by`). Where it names none, seats
                    # that a cure is credited to cannot be told from them: a round closes nothing on its own seats' answer
                    kind, rec = lack('%s; the item does not name those seats (no `round_cure.by`), so the seats its cure is credited to cannot be told from them' % said)
                elif credit == 'verify':
                    # the seats of closure_verify: what they said is the item's `verify` of the version that goes on, and nothing
                    # else is read for it (the closing the round's stage built from it must name the same seats)
                    v = it['verify'] if isinstance(it.get('verify'), dict) and now and it['verify'].get('version') == now else {}
                    asked = [x for x in v.get('votes') or [] if isinstance(x, dict)]
                    names = [str(x.get('name')) for x in asked]
                    if not v:
                        kind, rec = lack('%s; its cure is credited to the seats of closure_verify, and the item carries no answer of theirs about %s, the version that goes on' % (said, now))
                    elif v.get('outcome') != 'cured' or not asked or any(x.get('outcome') != 'cured' for x in asked):
                        kind, rec = lack('%s; the seats that were asked of %s, the version that goes on, did not see it cured (%s)' % (
                            said, now, v.get('outcome') if asked else 'no answer of a seat is on record'))
                    elif not v.get('pin'):
                        # what the record was asked of is a file, and it names none: a closing that names none either agrees with nothing
                        kind, rec = lack('%s; the answer of the seats of closure_verify about %s does not name the file they were asked of (`verify.pin`)' % (said, now))
                    elif theirs & set(names) or sorted(names) != sorted(who):
                        kind, rec = lack('%s; the seats its closing names (%s) are not the seats that answered about %s (%s), or are the round\'s' % (
                            said, ', '.join(who) or 'none', now, ', '.join(names)))
                    elif cof.get('version') != now or cof.get('pin') != v.get('pin'):
                        # the stage's closing stays on the item as its record (enforce): it must name the result the answer is about
                        kind, rec = lack('%s; its closing is of %s%s, and the answer it is credited to is about %s%s' % (
                            said, cof.get('version'), ' (the file %s)' % str(cof['pin'])[:12] if cof.get('pin') else ', naming no file', now,
                            ' (the file %s)' % str(v['pin'])[:12] if v.get('pin') else ', naming no file'))
                    elif len(set(names)) != len(names) or _restated_rows(it, v):
                        # one seat is one answer; and answer rows beside the closing restate this record: a row that says other is no restatement
                        kind, rec = lack('%s; %s' % (said, _restated_rows(it, v) or 'one seat is named twice among those who answered about %s (%s)' % (now, ', '.join(names))))
                    else:
                        kind = 'closed_evidence' if len(asked) >= drop else 'one_seat_check'
                        rec = dict(closing=dict(question=v.get('question'), asked_of=dict(version=now, **{k: v[k] for k in ('shown', 'pin') if v.get(k)}),
                                                by=names, answer='cured', margin=dict(asked=len(asked), cured=len(asked), flip=1)), round=own or None)
                elif credit == 'seats':
                    answered = [x for x in ((it.get('evidence') or {}).get('votes') or [] if isinstance(it.get('evidence'), dict) else []) if isinstance(x, dict)]
                    if not who or theirs & set(who):
                        kind, rec = lack('%s; its cure is credited to other seats, and %s' % (said, 'a seat of the round is among those its closing names (%s)' % ', '.join(who)
                                                                                           if who else 'its closing names none'))
                    elif verify_names(it) and restates(it, c):
                        # seats "the stage asked itself" that are seats of the answer of closure_verify on the item: that record is what
                        # they said, and the closing is held against it (restates), as a first question's closing that names them is
                        kind, rec = lack('%s; its closing names %s, of the answer of the seats of closure_verify that the item carries: it restates that answer, and %s' % (
                            said, ', '.join(verify_names(it)), restates(it, c)))
                        if said_against(it, cof.get('version'), now):       # the record itself says that a seat found it there
                            rec['open_reason']['class'] = 'still'
                    elif not answered:
                        # one answer row for each seat, whatever raised the finding (a rule, or a seat is to verify it: `verify_by.rule`).
                        # A program's report is no seat's answer: it closes only under the credit of a rule (rule_credit)
                        kind, rec = lack('%s; its cure is credited to other seats (%s), and no answer of theirs is on record' % (said, ', '.join(who)))
                    else:
                        kind, rec = cure_worth(it, c, drop, now)
                elif credit == 'rule':
                    kind, rec = rule_credit(it, c, now, run, goes_on)
                elif not ro.get('decision') and not credit:
                    kind, rec = lack('a repair by the stage of a round: it names no round and no credit, so nobody is on record as having asked its question of the version that goes on')
                else:
                    kind, rec = lack('%s, and no answer about the version that goes on by anyone else is credited to it' % said)
                two = said_against(it, cof.get('version'), now) if credit in ('seats', 'rule') else None
                if two and ((rec or {}).get('open_reason') or {}).get('class') != 'still':
                    # two answers about one version: other seats, or the rule made again, say cured, and the seats of closure_verify
                    # that were asked of it found it there. The finding stands by a seat's word (under the credit "verify" their
                    # answer is the one that is read, above)
                    kind, rec = 'note_not_followed', dict(was=c or None, open_reason={'class': 'still', 'detail': (
                        'the report of the rule made again says cured of %s; %s' % (cof.get('version'), two) if credit == 'rule' else '%s; %s' % (said, two))})
                kind, rec = held(kind, rec, shot)
                kind, rec = started(kind, rec, it, seats=credit != 'rule')      # (under the credit of a rule the one name is the program's task: started and ended)
        elif by.startswith('qcj_'):
            unseated = named_tasks(run, [by], said='it was settled by', did='looked at it')     # the seat is a judging seat of the run that ended with its question
            kind = 'proxy' if it.get('proxy') else 'single_seat' if not_made(it) or unseated else 'one_seat_look'
            lacks = (['the seat was shown another finding: %s' % it['proxy']] if it.get('proxy') else []) + (
                ['it records that a check was not made: no look at a picture closes it'] if not_made(it) else []) + ([unseated] if unseated else [])
            rec = dict(closing=dict(question='is this planned? (the quality check\'s seat)', asked_of=dict(version=it.get('version'), frames=it.get('frames')), by=[by],
                                    answer=state, margin=dict(asked=1, flip=1), **({'lacks': lacks} if lacks else {})))
        elif by == 'owner' and state == 'repair':
            votes = [v if isinstance(v, dict) else {} for c in (it.get('owner_checks') or [])[-1:] for v in c.get('votes') or []]      # (a vote that is no record: a vote with no name and no answer)
            cured = [v for v in votes if (v.get('answer') or {}).get('outcome') == 'cured']
            key = str(it['id']).split(':', 2)[-1]
            again = next((x['id'] for x in later.get(shot, []) if (x.get('element') and x.get('element') == it.get('element')) or
                          (not key.rsplit('_', 1)[-1].isdigit() and str(x['id']).split(':', 2)[-1] == key)), None)
            kind = 'raised_again' if again else 'closed_evidence' if len(votes) >= drop and len(cured) == len(votes) and it.get('question') else 'one_seat_check'
            on, now = re.sub(r'^confirmed on ', '', why) if why.startswith('confirmed on ') else None, goes_on.get(shot)
            rec = dict(closing=dict(question=it.get('question'), asked_of=dict(version=on, frames=it.get('frames')),
                                    by=[v.get('name') for v in votes], answer='cured', margin=dict(asked=len(votes), cured=len(cured), flip=1 if votes else 0),
                                    **({'lacks': ['the review of the new version raised it again: %s' % again]} if again else {})))
            # the owner's check is a closing by the seats of its last check, counted from their votes: at least one, every one cured, one
            # vote for each seat, and each a judging seat of the run that ended with its question (named_tasks). A seat that found it
            # there keeps the finding; anything else is not verified. (Where it was confirmed on another version than the one that goes
            # on, the answer about that version is read below, and this check is what it `was`.)
            names = [str(v.get('name') or '') for v in votes]
            there = ['%s says %s' % (n or 'a seat with no name', (v.get('answer') or {}).get('outcome')) for n, v in zip(names, votes)
                     if (v.get('answer') or {}).get('outcome') in ('still there', 'worse')]
            unsound = None if again else (
                ('unverified', 'an owner\'s repair that no seat confirmed: no vote is on record') if not votes else
                ('still', '%d of the %d seats that were asked say cured; %s: the finding stands by a seat\'s word' % (len(cured), len(votes), ', '.join(there))) if there else
                ('unverified', '%d of the %d seats that were asked say cured' % (len(cured), len(votes))) if len(cured) != len(votes) else
                ('unverified', 'the votes of its owner\'s check are not one for each seat (%s): one seat is one answer' % ', '.join(n or 'a vote with no name' for n in names))
                if not all(names) or len(set(names)) != len(names) else
                (lambda words: ('unverified', words) if words else None)(named_tasks(run, names, said='its owner\'s check names')))
            elsewhere = on and now and on != now and not (same and str(on) == same['of'])     # confirmed on another version, and nothing carries it
            if unsound and not elsewhere:
                kind, rec = 'note_not_followed', dict(was=rec['closing'], open_reason={'class': unsound[0], 'detail': unsound[1]})
            elif not again and on and now and same and str(on) == same['of']:
                rec = dict(rec, same_views=same)    # confirmed on the version a kept round replaced, and that round left the views of this item the same bytes
            elif not again and on and now and on != now:    # confirmed on a version that is not the one that goes on: no evidence about that one
                v = it['verify'] if isinstance(it.get('verify'), dict) and it['verify'].get('version') == now else {}
                # its own look, where it was made again of the version that goes on (closure.follow), is its answer about that
                # version as it is for a note of that look; the picture seats are asked only where there is none (to_verify)
                asked, own, there = v.get('votes') or [], own_look(it, now), v.get('outcome') in ('still there', 'worse')
                if v.get('outcome') == 'cured' and own != 'still':
                    kind = 'closed_evidence' if len(asked) >= drop else 'one_seat_check'
                    rec = dict(closing=dict(question=v.get('question') or it.get('question'), asked_of=dict(version=now, frames=it.get('frames'), **({'pin': v['pin']} if v.get('pin') else {})),
                                            by=[x.get('name') for x in asked], answer='cured', margin=dict(asked=len(asked), cured=len(asked), flip=1)))
                    kind, rec = held(kind, rec, shot)
                    if kind in ('closed_evidence', 'one_seat_check'):
                        kind, rec = seats_of_verify(kind, rec, asked)
                elif own == 'cured' and not there:
                    confirmed = rec['closing']
                    kind, rec = look_closing(it, drop)
                    rec['confirmed'] = confirmed    # what the owner's own check saw on its trial version, beside it
                    if v:                           # picture seats who could not tell add nothing and undo nothing: the record says both
                        rec['picture_seats'] = dict(version=now, outcome='could not tell', seats=[x.get('name') for x in asked], why=v.get('why'),
                                                    says='closed by the look at %s; the picture seats that were asked of it could not tell' % now)
                else:
                    kind = 'note_not_followed'
                    rec = dict(was=rec['closing'], open_reason={'class': 'still' if there or own == 'still' else 'unverified', 'detail': (
                        'confirmed on %s; the look at the version that goes on, %s, still finds it' % (on, now) if own == 'still' and not there else
                        'confirmed on %s; asked of the version that goes on, %s: %s%s' % (on, now, v.get('outcome'), '; ' + unsame if unsame else '') if v else
                        'confirmed on %s; nobody asked its question of the version that goes on, %s%s' % (on, now, '; ' + unsame if unsame else ''))})
        elif by == 'rule' and 'does not raise it on the version that goes on' in why:
            kind = 'margin_one'
            rec = dict(closing=dict(question='the close look\'s card', asked_of=dict(version=(re.search(r'\((\S+)\)$', why) or [None, None])[1]), by='the judges of that look', answer='not raised'))
        elif by in OWN_RULES:
            kind = 'closed_rule'
            rec = dict(closing=dict(question=None, asked_of=dict(version=it.get('version')), by='rule:%s' % by, answer=state, margin=None))
        against = measured_there(it, rec, goes_on.get(shot)) if kind in CLOSED + WEAK else None
        if against:                                 # a cure of a version of which the item itself states the finding as measured: whatever path read it
            kind, rec = 'note_not_followed', dict(was=rec['closing'], open_reason={'class': 'still', 'detail': against})
        owed = measured_owed(it, rec, goes_on.get(shot), kind) if kind in CLOSED + WEAK else None
        if owed:                                    # seats said cured of a finding that states its measurement, and no measurement of what goes on is on record: whoever they are
            kind, rec = 'note_not_followed', dict(was=rec['closing'], open_reason={'class': 'unverified', 'detail': owed})
        lacking = asked_on(run, it, rec, goes_on, cannot) if kind in CLOSED + WEAK else None
        if lacking:                                 # ONE rule, whatever path read it: a closing was asked of what goes on, and says of what it was asked
            kind, rec = 'note_not_followed', dict(was=(rec or {}).get('closing'), open_reason={'class': 'unverified', 'detail': lacking})
        rows.append(dict(id=it['id'], kind=kind, group='measures' if it.get('source') in MEASURES else 'findings', state=state, record=rec))
    return rows


CLOSED = ('closed_evidence', 'closed_rule')                             # closings that meet the standard
WEAK = ('margin_one', 'one_seat_check', 'one_seat_look')               # a look at the finding, decided by one answer
NOT_MET = ('single_seat', 'proxy', 'raised_again', 'note_not_followed', 'label_unchecked')     # carried as settled, and no closing


def standard(run, cfg, d=None):
    """config closure_standard: the settlements of a scene counted by what they are worth, the findings of judges
    and reviews apart from the measures and session notes, and the ids of those that are no closing."""
    rows = classify(run, d, int(cfg.get('closure_drop', 2)))
    out = dict(findings={}, measures={}, not_met=[r['id'] for r in rows if r['kind'] in NOT_MET][:200],
               weak=[r['id'] for r in rows if r['kind'] in WEAK][:200])
    for r in rows:
        out[r['group']][r['kind']] = out[r['group']].get(r['kind'], 0) + 1
    return out


READ = 'closing_read'       # on an item: this reader's mark on a `closing` that it wrote itself, the digest of that closing (_mark). Only enforce() writes it
READ_AS = 'read_as'         # on an item whose `closing` a writer wrote: the reader's own reading, where that is another record than the writer's closing


def _mark(c):
    """The digest of a closing as it stands on an item: what the reader's mark (READ) holds of the closing it wrote."""
    return hashlib.sha256(json.dumps(c, sort_keys=True, default=str).encode()).hexdigest()


def enforce(run, cfg, d):
    """config closure_standard, at the end of the scene, inside the ledger's lock: every item gets its record
    (`closing` or `open_reason`); with "act" a settlement that is no closing does not stand and the item is `left`
    with its reason. A note that a look confirmed as cured, a rule's settlement and a seat's look at a finding it
    was shown stay as they are. An item that the stage of a kept round wrote (round_wrote) and that reads as a
    closing is not touched: that stage is its one writer.

    The reader never writes over a closing it did not write, with "report" as with "act". A `closing` on an item
    is this reader's own only where the item carries the reader's mark of that very closing (READ: its digest,
    written here and by nothing else); every other closing is its writer's and stays byte for byte, also one that a
    writer put on an item after this reader had written and marked one. Where the reading that stands is another
    record than the writer's closing (it was read from the answer of other seats that the item carries), it goes
    into a field of its own (READ_AS) beside that closing; what else the record holds (`picture_seats`,
    `not_checked`, the tie to the version that goes on) is written beside it as before.

    On an item of a round's stage that is no closing, what did not stand is kept under `no_closing` (`was` is that
    stage's own field: the item before the round). The enforcement at the end of the scene is the standard's: with
    "act" such an item becomes left by `closure`, and is no longer the round's (round_item).

    One item, one reading: what this wrote can change what the next reading finds (an item that was left is no
    longer what another item's reading counted on), so the ledger is read again until a reading writes nothing.
    The only state this ever writes is `left`, and an item that is left is never read as a closing again: the
    passes can only leave more, so they end within the number of items. The reading that the scene then counts
    (closure.summary, of the items as this left them) is the one whose states the delivery carries. A ledger whose
    readings do not come to rest within that bound is not settled: it raises (with "act": a hold).
    Returns the ids whose state changed."""
    changed = []
    for _ in range(len(d['items']) + 2):
        left, wrote = _enforce(run, cfg, d)
        changed += left
        if not wrote:
            return changed
    raise ValueError('the standard\'s reading of the %d findings did not come to rest in %d passes: each reading wrote what the next one read otherwise' % (
        len(d['items']), len(d['items']) + 2))


def _enforce(run, cfg, d):
    """One pass of enforce(): (the ids whose state changed, whether anything was written)."""
    import closure
    act, changed, wrote = cfg.get('closure_standard', 'off') == 'act', [], False
    by_id = {it['id']: it for it in d['items']}
    for r in classify(run, d, int(cfg.get('closure_drop', 2))):
        it = by_id[r['id']]
        if round_wrote(it) and r['kind'] in CLOSED + WEAK:
            continue                                # written by the stage of a kept round, and a closing: it stays exactly as that stage wrote it, its one writer
        new = dict(r['record'] or {})
        theirs = isinstance(it.get('closing'), dict) and it.get(READ) != _mark(it['closing'])      # a closing on the item that this reader did not write
        if act and r['kind'] in ('note_not_followed', 'single_seat', 'proxy', 'raised_again') and it['state'] != 'left':
            if r['kind'] == 'note_not_followed':
                reason = new['open_reason']
            else:
                lacks = (new.get('closing') or {}).get('lacks') or []
                reason = {'class': 'still' if r['kind'] == 'raised_again' else 'unverified' if not_made(it) else 'unexamined',
                          'detail': '%s by %s: %s (%s)' % (it['state'], it.get('by'), ' '.join(str(it.get('why') or '').split())[:200], '; '.join(lacks))}
                prior = it.get('open_reason') if isinstance(it.get('open_reason'), dict) and it['open_reason'].get('class') in REASONS else None
                if prior and r['kind'] == 'single_seat':     # it was open with a reason before the seat's word: that reason, with what it needs, stands again
                    reason = dict(prior, detail='; '.join(x for x in (prior.get('detail'), reason['detail']) if x))
                new = dict(was=new.get('closing'))
            new.update(state='left', by='closure', open_reason=reason, why='the settlement is no closing on evidence (closure_standard): ' + reason['detail'])
            closure._past(it)
            changed.append(it['id'])
        if 'was' in new and r['kind'] in NOT_MET and (it.get('by') == 'reopen' or isinstance(it.get('reopen'), dict)):
            # a closing that did not stand: on an item of a round's stage `was` is that stage's name for the item before the round.
            # (On a closing, `was` in the record is the item's own field, what was left before it was seen cured: it stays where it is)
            new['no_closing'] = new.pop('was')
        if isinstance(new.get('closing'), dict):
            if theirs:
                mine = new.pop('closing')           # the writer's closing stays byte for byte; a reading that is another record goes beside it
                if mine != it['closing']:
                    new[READ_AS] = mine
            else:
                new[READ] = _mark(new['closing'])
        if READ_AS in it and READ_AS not in new:
            del it[READ_AS]                         # the reading of an earlier pass that is no longer the reading
            it['at'], wrote = time.time(), True
        if new and any(it.get(k) != v for k, v in new.items()):
            it.update(new, at=time.time())
            wrote = True
    return changed, wrote


# ---------------------------------------------------------------- a settlement that did not run
#
# The scheduler's hook guards the settlement at the end of the scene (closure.Closure.end): an error in it is logged,
# the step is left out and the scene goes on. Nothing is closed then, and nothing is said: the ledger is not closed,
# no item got its record, the delivery names nothing that stays open. With the standard acting that is a pass in
# silence, so the hook asks here. "act": the scene is HELD as not settled (hold). "report": this module's reading
# must not take the scene's own close away (enforced, counted). Without the key nothing here is called.

HOLD = 'settlement'                                 # the key of the delivery's sentence (deliver.lack)
HELD, WAS_HELD = 'held.json', 'was_held.json'       # RUN/closure/end/: the hold as it stands; the last hold of a scene that was settled since


def error_text(e, most=300):
    """An error as one line of at most `most` printable ASCII characters (anything else is written as its escape),
    for the log, the delivery and the record."""
    try:
        s = str(repr(e))
    except Exception:                               # an error whose own words raise
        s = '%s (its words could not be read)' % type(e).__name__
    s = ' '.join(s.split())
    return ''.join(c if c.isascii() and c.isprintable() else c.encode('unicode_escape', 'backslashreplace').decode('ascii') for c in s)[:most]


def error_where(e):
    """The place an error was raised at, as `file:line in function`; None where it carries none."""
    import traceback
    try:
        fr = traceback.extract_tb(e.__traceback__)[-1]
        return '%s:%d in %s' % (Path(fr.filename).name, fr.lineno, fr.name)
    except Exception:
        return None


def passes(e):
    """An error that is not this module's to hold: a changed question stops the scene, as everywhere."""
    import lib
    return isinstance(e, lib.QuestionChanged)


def unread(e):
    """The word that the standard could not be read, in place of its count."""
    return dict(unread=error_text(e), where=error_where(e))


def enforced(run, cfg, d):
    """enforce, for the ledger's close (closure._close). Returns (the ids whose state changed, None), or with
    "report" and an error of this reading ([], the word that it could not be read): a report changes no state, and
    it must not take the scene's own close away either, so every item is put back as it stood before the reading.
    With "act" the error leaves the close, nothing is written, and the scene is held (hold)."""
    if cfg.get('closure_standard', 'off') == 'act':
        return enforce(run, cfg, d), None
    was = copy.deepcopy(d['items'])
    try:
        return enforce(run, cfg, d), None
    except Exception as e:
        if passes(e):
            raise
        d['items'][:] = was
        return [], unread(e)


def counted(run, cfg, d=None):
    """standard, for the ledger's summary (closure.summary): with "report" an error of this reading is the word that
    the count could not be read, not the loss of the summary. With "act" it is raised."""
    try:
        return standard(run, cfg, d)
    except Exception as e:
        if cfg.get('closure_standard', 'off') == 'act' or passes(e):
            raise
        return unread(e)


def hold(run, e, log=print):
    """config closure_standard "act": the settlement at the end of the scene raised `e` and did not run to its end.
    That is never a pass. The scene is HELD as not settled:

      the delivery   one sentence under the key `settlement` (deliver.lack): that it did not run, the error, how many
                     findings are not settled. Written first. Once the record is written the sentence is told again
                     with the place where every finding is listed (`listed`: closure/end/held.json, its
                     `not_settled`): the delivery's own rows are cut to a length and cannot name them all.
      the record     RUN/closure/end/held.json: when, the error and its place, how often in a row (`times`, `first`),
                     the findings by state, their ids (`not_settled`). No done.json is written by a settlement that
                     did not run. (The folder also holds the records of the triage seats at the end, one for each
                     shot, and they are read by their keys: the record of a hold has none of those keys.)
      the ledger     not touched: what the steps before the error wrote under their own locks stands, the close
                     wrote nothing (the lock writes nothing when its block is left by an error), the ledger is not
                     closed. A later start settles it as it stands.
      the log        the hook's line as ever ("... left out: <error>") and the line that the scene is held.

    Returns for the scheduler what a summary would be, as far as it can be made: `mode` "act", `held` (`error`,
    `where`, `record`: the record's place under the run, closure/end/held.json, the words of the delivery's `listed`,
    so that a run folder that was moved reads the same; None where it could not be written; only a hold carries this key), `tally`
    (closure.tally of the ledger as it stands) and `left`: one row for EVERY finding of the ledger, those that are
    left with their reasons first, then those that are open, then those the ledger carries as settled, which the
    standard did not read (by id within each). A row has the keys `id`, `shot`, `frames`, `text`, `by`, `state`,
    `why` and no other (not the finding's source, version, owner, kind or tier: a reader that needs those reads the
    ledger by the id). None where the ledger cannot be read. Whoever is handed this after the hook (the scheduler's
    row `closure`, the notice of `compose`) gets every finding, not only those in state `left`: none was judged.
    Each step is tried on its own and none raises: a hold that cannot write its record still stands in the delivery,
    and one that cannot write the delivery still stands in the record and in the log."""
    run, text, where = Path(run), error_text(e), error_where(e)
    said = 'the settlement at the end of the scene did not run'
    rows, states, tally, unreadable = [], {}, None, None
    try:
        import closure
        d = closure.load(run)
        order = lambda x: (0 if x.get('state') == 'left' else 1 if x.get('state') == 'open' else 2, str(x.get('id')))  # noqa: E731
        for x in sorted(d['items'], key=order):
            st = x.get('state')
            states[st] = states.get(st, 0) + 1
            rows.append(dict(id=x['id'], shot=x.get('shot'), frames=x.get('frames'), text=x.get('text'), by=x.get('by'), state=st,
                             why=x.get('why') if st == 'left' else said if st == 'open' else
                             '%s: it is carried as %s by %s, and the closing standard did not read it' % (said, st, x.get('by'))))
        tally = closure.tally(run, d)
    except Exception as x:
        rows, states, tally, unreadable = [], {}, None, error_text(x)
    what = '%s: %s' % (said, 'the ledger of the findings could not be read' if unreadable else
                       '%d finding(s) of the checks are not settled' % len(rows) if rows else 'nothing is settled')
    why = 'the error: %s%s. With closure_standard "act" a settlement that did not run is no pass: the scene is held as not settled%s. A later start of the scene settles it.' % (
        text, ' (%s)' % where if where else '',
        ' (%s)' % ', '.join('%d %s' % (n, s) for s, n in sorted(states.items(), key=lambda kv: str(kv[0]))) if states else '')
    told = None
    try:
        import deliver
        deliver.told(HOLD, what, why, where=run / 'film', error=text, place=where, findings=None if unreadable else len(rows))
        told = True
    except Exception as x:
        told = error_text(x)
    f, written = run / 'closure' / 'end' / HELD, None
    try:
        import closure
        prev, done, now = read(f), read(f.with_name('done.json')), time.time()      # (a file that is missing or is no record: None)
        prev, done = prev if isinstance(prev, dict) else {}, done if isinstance(done, dict) else {}
        times = prev.get('times') if isinstance(prev.get('times'), int) else 0
        f.parent.mkdir(parents=True, exist_ok=True)
        closure.write(f, dict(at=now, first=prev.get('first') or now, times=times + 1, error=text, where=where,
                              findings=len(rows), states=states, not_settled=[r['id'] for r in rows], ledger=unreadable,
                              settled_before=done.get('at'), delivery=told))
        written = True
    except Exception as x:
        written = error_text(x)
    if told is True and written is True and rows:
        try:                                        # the record is written: the sentence gains the place where every finding is listed (the delivery's rows are cut)
            deliver.told(HOLD, what, '%s The findings are listed in closure/end/%s (`not_settled`).' % (why, HELD), where=run / 'film', error=text, place=where,
                         findings=len(rows), listed='closure/end/%s' % HELD)
        except Exception:
            pass                                    # the sentence without the place stands
    try:
        log('the settlement at the end of the scene', 'left out:', text)
        log('the scene is HELD as not settled (closure_standard "act"):', what, '; at', where, '; the delivery says so' if told is True else
            '; the delivery could NOT be told: %s' % told, '; the record is closure/end/%s' % HELD if written is True else '; the record could NOT be written: %s' % written)
    except Exception:
        pass
    if unreadable:
        return None
    return dict(mode='act', held=dict(error=text, where=where, record='closure/end/%s' % HELD if written is True else None), left=rows, tally=tally)


def unhold(run, log=print):
    """The settlement at the end of the scene ran to its end: a hold of an earlier start is taken back. Its record
    is kept beside done.json under another name (was_held.json; a later hold that is taken back replaces it), and
    the delivery's sentence goes. Without a hold nothing is written. Never raises."""
    run = Path(run)
    f = run / 'closure' / 'end' / HELD
    try:
        if f.is_file():
            f.replace(f.with_name(WAS_HELD))
            log('the settlement at the end of the scene ran: the hold of an earlier start is taken back (its record is kept as closure/end/%s)' % WAS_HELD)
    except Exception as e:
        log('the record of the hold of an earlier start could not be put aside:', error_text(e))
    try:
        import deliver
        deliver.told(HOLD, where=run / 'film')
    except Exception as e:
        log('the hold of an earlier start could not be taken out of the delivery:', error_text(e))


def held_of(run):
    """The hold of a scene as it stands, for a reader after the scene's end (closure.report): None where
    RUN/closure/end/held.json is missing or is no record of a hold; else what that record says (`at`, `first`, `times`,
    `error`, `where`, `findings`: how many are not settled, `states`, `ledger`: the word that the ledger could not be
    read, where it could not) and `record`, the record's place under the run, which lists every finding
    (`not_settled`). Never raises."""
    rec = read(Path(run) / 'closure' / 'end' / HELD)
    if not isinstance(rec, dict) or not isinstance(rec.get('error'), str) or not isinstance(rec.get('times'), int):
        return None
    return dict({k: rec.get(k) for k in ('at', 'first', 'times', 'error', 'where', 'findings', 'states', 'ledger')}, record='closure/end/%s' % HELD)


def held_line(h, scene=''):
    """The line of the report for a hold (held_of). It stands before the counts: under a hold they are the states the
    ledger carries as the error left it, and no count of settled findings."""
    states = h.get('states') if isinstance(h.get('states'), dict) else {}
    n = h.get('findings') if isinstance(h.get('findings'), int) else 0
    return '%sHELD as not settled (closure_standard "act"): the settlement at the end of the scene did not run: %s%s%s. %s The counts below are the states the ledger carries as it stands: no finding was judged.' % (
        '%s ' % scene if scene else '', h.get('error'), ' (%s)' % h['where'] if h.get('where') else '',
        ', %d times in a row' % h['times'] if isinstance(h.get('times'), int) and h['times'] > 1 else '',
        'The ledger of the findings could not be read (%s).' % h['ledger'] if h.get('ledger') else
        '%d finding(s) of the checks are not settled%s; they are listed in %s (`not_settled`).' % (
            n, ' (%s)' % ', '.join('%s %s' % (c, st) for st, c in sorted(states.items(), key=lambda kv: str(kv[0]))) if states else '', h.get('record')) if n else
        'Nothing is settled.')
