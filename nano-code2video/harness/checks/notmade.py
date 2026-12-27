# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""notmade.py: a check that was asked for and was not made is a fact of the run, never silence and never a pass.

A check's task can end without a result for a reason that has nothing to do with the picture: the node had no
device the build asked for, a library was missing, the task ran out of its time, its node went away, a file it
reads was never made because an earlier task failed. The result is then not admitted (evidence.admit: one line in
the log, "rejecting evidence NAME task exit"), and what follows in the check's own module is written for a result
that says nothing: the scene goes on, and nothing durable says that the question was never put.

    state(run, source, shot, check, why, needs, task=..., because=..., ...)
        one record of it in the ledger of findings: an item of kind "not checked" that stands (left: unverified),
        with what was not checked, why, which task, and what would be needed. It is never open: no seat that looks
        at pictures is asked whether a measurement that was not made matters, and none can dismiss it.
    task_words(task)
        (how a task ended and what it said last, why in one word, the files that say so): from the task's record
        and the log of its attempt, in the words the delivery record uses for a failed task (deliver.reason).
    task(run, cfg, source, shot, check, name, ...)
        the one line for a check's caller that found no result of the task NAME: it records what the task's own
        record supports (not ended, lost, ended badly, refused) and nothing when the task ended well. Never raises.
    made(run, source, shot, check, version, evidence, pin=..., task=...)
        the same check of the same version was made after all: the record is taken back, and says on what record,
        of which file and by which task of the run.
    told(run, keep=None)
        the scene's last step: what stands of these records is one row `checks` of film/delivery.json, and so a
        part of the scene's last line.

The record's form and its one door are those of the ledger's intake (checks/intake.py, `intake.not_made`: id
`<source>:<shot>:not_made_<check>`, kind "not checked", `question`, `needs`, `because`, `task`, `cause`,
`open_reason`). Where an install has that module, state() is that call and nothing else. Where it has not, the same
item is written through closure.add and closure.settle, the only doors of the ledger, with the same fields; nothing
here groups, counts or follows anything.

Config `checks_record: true` switches it on. Without the key nothing is written here and nothing else changes. A
scene in which every check was made writes nothing either way.
"""
import inspect
import re
from pathlib import Path

import closure

BY = 'notmade'
RULE = 'rule:notmade'                                     # who closes such a record: the check itself, made after all; never a seat
_SAID = set()
BECAUSE = ('environment', 'input', 'time', 'program')      # the machine lacked something; a file it reads was not there; its clock; its own program


def on(cfg):
    return (cfg or {}).get('checks_record', False) is True


def validate(cfg):
    if 'checks_record' in (cfg or {}) and type(cfg['checks_record']) is not bool:
        raise ValueError('checks_record must be true or false')


def _key(text):
    return re.sub(r'[^A-Za-z0-9_.-]+', '_', str(text)).strip('_')[:60] or 'x'


def _intake():
    """The ledger's intake, where this install has it and it has the call."""
    try:
        import intake
    except ImportError:
        return None
    return intake if callable(getattr(intake, 'not_made', None)) else None


def task_words(task):
    """(words, because, evidence) for a task whose result is not there. Called in the scheduler's process."""
    import deliver
    import evidence
    import failure
    import lib
    rec = lib.read_json(lib.C.Q / 'done' / (task + '.json'), None)
    if not isinstance(rec, dict):
        return 'the task %s had not ended when its result was needed' % task, 'time', []
    t = deliver.reason(task, rec)
    files = ['q/done/%s.json' % task] + ([t['log']] if t.get('log') else [])
    if rec.get('lost'):
        return 'the task %s: %s' % (task, deliver.words(t)), 'environment', files
    if rec.get('rc') == 0:
        why = evidence.REJECTED.get(task)
        return 'the task %s ended well and what it left was not admitted%s' % (task, ' (%s)' % why if why else ''), 'program', files
    clock = rec.get('rc') in failure.CLOCK_RCS
    gpus = rec.get('gpus')
    where = ' on %s (%s)' % (rec['node'], 'no GPU' if not gpus else '%d GPU' % len(gpus)) if rec.get('node') else ''
    # The last line of its log is the cause more often than not, and it is the part that a short sentence must keep
    # (deliver.words keeps the last six lines; all of them are in the file named in `evidence`).
    said = str(t.get('said') or '').split(' | ')[-1].strip()
    ended = 'exit %s%s%s' % (t.get('rc'), ' after %s s' % t['seconds'] if t.get('seconds') is not None else '',
                             ': ' + said if said else ', and it left no word in its log')
    return 'the task %s%s: %s' % (task, where, ended), 'time' if clock else 'program', files


def task(run, cfg, source, shot, check, name, version=None, unusable=None, needs=None, pending=False, **more):
    """The caller of a check found no result of the task NAME that was to make it. One item says so, in the words
    of the task's own record: it was lost, it ended badly, or what it left was refused (evidence.admit). A task that
    ended well and was admitted is no loss: nothing is written, unless the caller says in `unusable` why it could
    not use what the task left. pending: a task that has not ended counts too (the caller waits no longer).
    Without config `checks_record` nothing is done. Never raises: a record that cannot be written is one line of
    the log. Returns the item or None."""
    try:
        if not on(cfg) or (str(run), source, shot, str(check), name) in _SAID:
            return None
        import evidence
        import lib
        rec = lib.read_json(lib.C.Q / 'done' / (name + '.json'), None)
        if not isinstance(rec, dict):
            if not pending or not (Path(run) / 'tasks' / (name + '.json')).is_file():
                return None
        elif rec.get('rc') == 0 and not rec.get('lost') and name not in evidence.REJECTED and not unusable:
            return None
        words, because, files = task_words(name)
        if isinstance(rec, dict) and rec.get('rc') == 0 and not rec.get('lost') and name not in evidence.REJECTED:
            words = 'the task %s ended well, and %s' % (name, unusable)
        it = state(run, source, shot, check, words, needs or ['the task %s to end well' % name], task=name, because=because, evidence=files,
                   version=version, **more)
        _SAID.add((str(run), source, shot, str(check), name))      # a caller that asks every few seconds reads the ledger once
        return it
    except Exception as e:                               # the record is advice about the run, never a reason for it to stop
        try:
            import lib
            lib.log('a check that was not made (%s) could not be recorded:' % check, repr(e)[:300])
        except Exception:
            pass
        return None


def state(run, source, shot, check, why, needs, task=None, because=None, cause=None, covers=(), evidence=(), version=None, station=None, **more):
    """A check that was asked for was not made: one item of kind "not checked", which stands. Returns the item.
    check: its name in words (the item's `question`); why: the cause in words; needs: what would make it possible
    ([words]); task: the task that failed, when one did; because: one of BECAUSE; cause: the name under which what
    follows from the same loss is counted (default: the task); covers: what it would have looked at.
    After the scene's end too. The ledger leaves whatever arrives then at once, under its own name and with its own
    words (closure.add: `by` "closure", "it arrived after the scene had ended"), and where this module writes the
    item it settles that one like any other: under its own name, as unverified. Left as the ledger left it, the
    record would have no `open_reason`, so a reader of reasons would not find it among what was never verified, and
    it would be the one kind of item on which the ledger still takes a seat's verdict after the end (closure._settle
    with a question takes what is open or was left by `closure`). The ledger's word stays in the item's history.
    (Where the ledger's intake writes the item, what arrives after the end is the intake's to settle.)"""
    if because is not None and because not in BECAUSE:
        raise ValueError('no such reason for a check that was not made: %r (one of %s)' % (because, ', '.join(BECAUSE)))
    intake = _intake()
    if intake is not None:
        return intake.not_made(run, source, shot, check, why, needs, task=task, because=because, cause=cause, covers=covers, evidence=evidence,
                               version=version, station=station, **more)
    needs = [str(n) for n in ([needs] if isinstance(needs, str) else needs or [])]
    covers = [str(c) for c in covers or []]
    key = 'not_made_' + _key(check)
    fid = closure.ident(source, shot, key)
    old = next((x for x in closure.load(run)['items'] if x['id'] == fid), None)
    if old is not None and (version is None or old.get('version') == version):
        return old                                       # a second start of a stage states nothing twice
    words = '%s Needed: %s.' % (str(why).rstrip('.') + '.', '; '.join(needs) or 'not said')
    fields = dict(kind='not checked', question=str(check), rank=0, needs=needs or None, task=task, because=because,
                  cause=cause or ('task:%s' % task if task else 'check:%s:%s' % (source, _key(check))),
                  evidence=[str(e) for e in evidence] or None, raised_by=[task] if task else None, station=station,
                  covers=covers[:12] or None, covers_count=len(covers) or None, **more)
    it = closure.add(run, source, shot, key, ' '.join(('The check "%s" was not made: %s' % (check, why)).split())[:600], level='report',
                     version=version, **{k: v for k, v in fields.items() if v is not None})
    # also when the scene has ended and the ledger has left it at once (by `closure`): it stands under this name, as unverified
    return closure.settle(run, fid, 'left', BY, words, open_reason={'class': 'unverified', 'detail': words})


def made(run, source, shot, check, version=None, evidence=(), pin=None, task=None):
    """The check was made after all, of the same version: the record that it was not made is taken back, with what
    says so (`evidence`: the check's own record; without it nothing is taken back: a rule closes on a fact that is
    on record, never on its word). Of the same version, exactly: a check of another version leaves the record as
    it is, whatever record and hash it brings, and a caller that names no version takes back only a record that
    names none. pin: WHICH thing the check read, by its content (the sha256 of the file that was
    measured, as the check's own record states it). `version` is only the check's name for it: a composition
    version such as "integration" names the set's assembly of that stage, not a version of the shot, and a thing
    of that name that was made again since is another thing. The closing carries `asked_of.pin` when the caller
    names one and no such field otherwise: none is made up.
    task: WHO looked, by a name the run's own records can be asked about: the task of this run, a program's, whose
    report the check's record was made of (for the composition check a shard of the measurement: handed out by
    code_task, ended, its report admitted by evidence.admit in the call that wrote the record). Given, the closing
    names that task after "rule:" (`closing.by`) and keeps this rule's own name in `closing.rule_words`. Not given,
    the closing is the rule's word alone (`closing.by` is "rule:notmade", and there is no `closing.rule_words`): a
    reader that asks which program of the run stands behind a rule's closing finds none there and is right not to
    follow it. No name is made up: a caller that looked by itself, in no task, passes none.
    Who can still pass none: in this tree made() has one caller, compose.state() (called by compose.end() alone),
    which names the first shard that the version's record says returned. It names none only for a version that
    was measured in full and has no shard, and that is a shot of no frames (compose.begin() hands out no shard for
    it). The other places that record a check as not made (the set's previews, a lock, a critic, the motion measure
    and the real check's measure, each through task()) take nothing back. So a take-back without a task comes from
    that one case or from a caller this tree does not have. It is a limit, and it is not cured here: under a
    standard that acts on what the reader does not follow (`closure_standard: "act"`, where a tree has it) such
    a note is left again, and told() counts the record as a check that was not made, although it was made.
    Where the ledger's intake writes the closing (intake.cure) the pin and the task are handed to it, and the note is
    the intake's from there. Where its `cure` cannot carry one of them, and where there is no intake, this module
    writes the closing in the same form and signs the note with its own name (`by`: "notmade"), whoever had left
    the item: one that arrived after the scene's end can stand as the ledger itself left it (`closure`, closure.add:
    where the ledger's intake wrote the item, or in a ledger written before state() settled such an item itself),
    and a note that kept that name would read as a settlement of the scheduler's own rule, which it is not.
    `left_by` keeps the name the item was left under. Returns the item, None when none stood.
    When this happens: in the flow of this tree, never. A check is lost to a task that ended badly or was lost,
    and such a task has a record in q/done and is not handed out again by a later start (lib.submit), so the same
    stage made again reads the same loss; redo.py goes back no further than the shots and starts from a ledger
    without the records of the versions it makes again. The call is here for whatever makes the task itself
    again: an operator who, between two starts of a run that stopped inside a stage, moves the journal and the
    end record of the failed task away (as redo.py does for the tasks of a stage it makes again), or a task that
    is tried again. It then closes nothing by its word: the reader of the closing asks the run's records for the
    task it names and compares the pin with what the delivered version was built from."""
    evidence = [str(e) for e in evidence or ()]
    if not evidence or not (Path(run) / closure.LEDGER).is_file():
        return None
    fid = closure.ident(source, shot, 'not_made_' + _key(check))
    it = next((x for x in closure.load(run)['items'] if x['id'] == fid), None)
    if it is None or it.get('state') != 'left' or it.get('kind') != 'not checked' or it.get('version') != version:
        return None
    intake = _intake()
    cure = getattr(intake, 'cure', None) if intake is not None else None
    more = {k: v for k, v in (('pin', pin), ('task', str(task) if task else None)) if v is not None}
    if callable(cure) and all(k in inspect.signature(cure).parameters for k in more):      # the intake's own door, where it can carry what is named
        return cure(run, it, str(check), version, RULE, evidence, **more)
    asked = dict(version=version, proof=None, **({'pin': pin} if pin is not None else {}))
    who = dict(by='rule:%s' % task, rule_words=RULE[len('rule:'):]) if task else dict(by=RULE)
    # signed with this module's own name, whoever had left the item (the ledger itself leaves what arrives after the scene's end,
    # by `closure`, and an intake can let that stand): a note keeps no name of a rule of the scheduler's own that did not write
    # it. left_by keeps that name.
    return closure.settle(run, fid, 'note', BY, it.get('why'), after='cured', after_version=version, after_why=None, open_reason=None, left_by=it.get('by'),
                          closing=dict(question=str(check), asked_of=asked, **who, author=None, answer='cured', evidence=evidence))


def standing(run, keep=None):
    """The checks that were not made and stand, in the order of their ids. keep(item): which of them speak of what
    is delivered (a check of a version that lost its vote is no loss of the film)."""
    out = []
    for it in closure.load(run)['items']:
        key = it['id'].split(':', 2)[2]
        if it.get('kind') == 'not checked' and key.startswith('not_made_') and it.get('state') == 'left' and (keep is None or keep(it)):
            out.append(it)
    return sorted(out, key=lambda x: x['id'])


def told(run, cfg=None, keep=None, where=None):
    """The scene's last step: the row `checks` of the delivery record says the checks that were asked for and were
    not made (and is taken back when there is none). An item counts what it stands for (`count`: an install with
    the ledger's intake counts what has one cause on one item). keep(item): False for a check of something that
    is not in the film (a version that lost its vote, a candidate that was dropped); those are counted in the row
    and not listed. Returns the items that are listed."""
    import deliver
    run = Path(run)
    if not on(cfg) or not (run / closure.LEDGER).is_file():
        return []
    every = standing(run)
    left = [x for x in every if x.get('scope') != 'candidate' and (keep is None or keep(x))]
    n = sum(int(x.get('count') or 1) for x in left)
    rest = len(every) - len(left)
    words = '; '.join('%s%s%s: %s' % (x.get('question'), ' (%s)' % x['shot'] if x.get('shot') else '',
                                      ', and %d more of the same cause' % (int(x['count']) - 1) if int(x.get('count') or 1) > 1 else '',
                                      str(x.get('why'))[:260]) for x in left)
    if rest:
        words += '%s%d more of candidates and versions that are not in the film (findings.json, kind "not checked")' % ('; and ' if words else '', rest)
    what = n and '%d check%s that the scene was asked to make %s not made' % (n, '' if n == 1 else 's', 'was' if n == 1 else 'were')
    if not n and rest:
        what = '%d check%s of candidates and versions that are not in the film %s not made' % (rest, '' if rest == 1 else 's', 'was' if rest == 1 else 'were')
    deliver.told('checks', what, words, where=where, ids=[x['id'] for x in left][:40] if left else None, others=rest or None)
    return left
