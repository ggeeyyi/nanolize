# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""A locked upstream result is reopened in a bounded round (config `reopen_rounds`, default 0: nothing here runs).

A finding of a check can need a change in something an earlier stage fixed and later results were built on. Its
ledger item says so with `reach`: the most upstream level its cure needs (LEVELS). Without this module such a
finding is written down and left (sched.motion_noted, owner_stage.record). With `reopen_rounds` N a scene whose
motion comes from data gets one more stage between the fix stage and the farm, `5-reopen`, with at most N rounds:

  order      the open items whose reach is a level a round can reopen (OPEN: the data, in this version), frozen
             once (RUN/reopen/input.json); the label of a fix author ("this needs the data") is put to a check
             first (labels(): checks/closing.py when the tree has it), and only an upheld label that names the
             data is ordered: a refused one goes back to the shot level, open, with the reason
  seen       a round changes locked data, and is ordered only for a finding SEEN IN THE VERSION THAT GOES ON
             (Reopen.seen). An item whose reach (`reach_of`, else its `version`) was said of that version is
             ordered as it stands; so is one that carries the answer of seats who were shown that version and
             found it still there (`verify`, checks/closing.py). Any other item is first asked of the version
             that goes on, by the seats that raised it, with the view of the version it was said of beside the
             same view of the version that goes on (owner_views.checks, `reopenseen0_<point>_<seat>`): still
             there orders it, cured closes it on that answer, cannot tell (or nothing to show) leaves it. Where
             every picture of the finding's own views is the same bytes in both versions, read then and there,
             nobody is asked: it is ordered on the sighting it has (`reopen_label.seen.how`: same bytes)
  change     ONE session of the lane that owns the result (roles/SIM_REOPEN.md: the simulation), started from the
             version in use, with the order (ORDERS.md) and the pictures of the versions that go on
  lock       the lane's own admission, unchanged: the scheduler's run of the handed-in program (simlane.Sim.rerun,
             the same command as in stage 2) and Sim.verdict; a version that changes no data is no version
  ask        the modules of the shots were written with the earlier version in view: what a session typed in
             from what it was shown follows no data. Before the locks are made again the author of each such
             module is asked again, one session per shot (roles/REOPEN_ASK.md, `reask<round>_<shot>`), with the
             module, the new version and what changed: it changes the module, or states that nothing in it
             depends on what changed (a statement, not a verification). `reopen_ask: false`, or no answer: the
             module goes on as it is, and the finding that says so is left at delivery (Reopen.unasked). With
             the dependency record (config deps) every other author it names is asked too, in the form of its
             kind, which is read off the record (Reopen.origins): an author the delivered module of a shot
             descends from about that module as it goes on (roles/REOPEN_ASK_ORIGIN.md), an author of other
             work about its own files (roles/REOPEN_ASK_WORK.md). An item goes into the order only where its
             cure can be checked on a trial version (Reopen.door)
  rebuild    on a trial copy of the set that holds the new version: every lock whose recorded inputs changed
             (attachments.json) is made again from its shot modules (unchanged, or as the author asked again
             handed them in), as lock_<name>re<round>; the lock it replaces is not touched
  gates      the new lock is a candidate by the same rules as every lock (sched.locked, Sim.eligible on the
             version on trial) and no rule that held before fails now (sched.fix_refusal)
  verify     per finding the seats that raised it see the picture before and after, same frames, and answer
             cured / still there / worse / unverified (owner_views.checks, judge/OWNER_CHECK.md); a finding they
             did not find in the version that goes on (seen) is put to them again on the new lock of its shot
             (Reopen.watch, `reopenwatch<round>_<point>_<seat>`); with closure "act" the close look compares the
             new lock with the one before (Closure.second). A finding a rule raised is not put to seats: the
             program that raised it makes the rule again on the trial version (Reopen.recheck, ruled)
  decide     kept only when every finding of the order is cured or unchanged and at least one is cured, no
             finding the seats did not find before is back in a new lock, and nothing came out worse or
             unverified. `unchanged`: the finding's views are the same bytes in the new lock as in the lock
             before, which is no cure and no ground against the round. Kept:
             the version becomes the one in use (Sim.adopt: the earlier one stays in RUN/data/versions/vN, the
             choice gets `version` and `history`), hand/ and set/ receive it, the new locks go on to the farm,
             and the dependency record is told what is locked now (recorded: common/deps.py after_change, where
             the tree has it and its key is on). Not kept: nothing was changed; the trial version, its locks and
             the seats' answers stay as evidence. A stage keeps ONE round
  close      a kept round closes NOTHING on the answer of its own seats, nor on its own look. A finding they saw
             cured WAITS: open by `reopen`, `reopen.credit: pending`, their record under `round_cure` (settle;
             restate for an item of the close look that the round's look no longer raises). After the stage's
             record is written the checks of the ledger's other package are made on the new locks, and each
             finding that waits is closed or left on an answer about the new lock by seats that are NOT the
             round's (Reopen.again, credit): the answer the item carries (`verify`, credit `verify`), else this
             stage's own question to new sessions (`reopenclose<round>_<point>_<seat>`, credit `seats`). A
             finding a rule raised is closed on the program's own report with the same list and contract as
             the report that raised it (credit `rule`). An `unchanged` finding is not settled at all. Every
             other one is settled `left` with the reason of the round that tried, and reaches
             film/delivery.json with the findings that stay open. A credit is about one version (Reopen.lapsed)

The stage ends at its clock (`reopen_min`, else the seats of the first question and the clocks of a round, with its
seats twice, times the rounds): what is not done by then is not kept. With `reopen_report` (default off, its own key) a finding that
stays open with an upstream reach gets the explicit record of the refusal: reach, reason, what a change would make
stale, an estimate of what a repair costs and what it would need, in its ledger item (`upstream`) and in the entry
`upstream` of film/delivery.json, BESIDE `lacks` (`lacks.upstream` names only what the ledger's end does not).

Records: RUN/reopen/input.json, RUN/reopen/seen/ (the pictures of the first question), RUN/reopen/r<k>/round.json
(+ ORDERS.md, version/, check<k>/), RUN/reopen/asked/ (what each author asked again answered),
stage/5-reopen.json (`pending`, `unchanged`, `cured`: closed on a rule), RUN/reopen/restated.json (the step after
the stage, with `credit`), RUN/reopen/credit/ (the pictures of the stage's own question), RUN/data/versions/,
RUN/data/choice.json (`version`, `history`). docs/REOPEN.md has the whole.
"""
import difflib
import hashlib
import json
import re
import shutil
import tempfile
import time
from pathlib import Path

import closure
import evidence
import lib
import owner
import owner_stage
import owner_views
import simlane
import take
from owner_stage import dependency, once, receipt


STAGE = '5-reopen'
LEVELS = ('plan', 'data', 'set', 'look', 'shot', 'finish', 'frames', 'sound', 'film')     # upstream first
UPSTREAM = LEVELS[:3]                               # what other results of the scene were built on
OPEN = ('data',)                                    # the levels a round can reopen in this version
NEEDS = dict(data='a reopen round of the data (config reopen_rounds): one simulation session, the scheduler\'s run of its program, '
                  'every lock that took the data made again, the seats that raised the finding',
             set='the owner of the package (config owner_rounds); a change of a thing the data moves needs the data and the set '
                 'changed together, which no round does in this version',
             plan='the lead: the contract is the input of every stage after the first, so the scene is made again from it')


ROUTES = dict(simulation='data', shared='set', plan='plan')     # the routes of the owner stage (owner_review.route) that end at a locked result


def levels(it):
    """The locked results the cure of an item needs as the item says it (`reach`: one level, or a list when a
    check named more than one), upstream first."""
    r = it.get('reach')
    r = [r] if isinstance(r, str) else list(r) if isinstance(r, (list, tuple)) else []
    return sorted({str(k) for k in r} & set(UPSTREAM), key=LEVELS.index)


def reach_of(it):
    """The most upstream locked result the cure of a ledger item needs, or None: what the item says itself (`reach`),
    else where the owner stage routed it for good (`owner`: the simulation, a shared module, the plan, a package)."""
    if levels(it):
        return levels(it)[0]
    who = it.get('owner')
    if it.get('reach') is None and it.get('provisional') is False and isinstance(who, str):
        return ROUTES.get(who) or ('set' if who.startswith('package:') else None)
    return None


def on(cfg):
    return bool(cfg.get('reopen_rounds', 0))


def reports(cfg):
    return bool(cfg.get('reopen_report', False))


def asks(cfg):
    """Is the author of each module that is locked again asked again on the new version (default with rounds on)?"""
    return on(cfg) and cfg.get('reopen_ask', True) is not False


ASK = 'REASK.md'                                    # what an author asked again says: a line NOTHING DEPENDS: ..., CHANGED: ... or DEPENDS: ...
OWN = ('.py', '.json', '.md', '.txt')               # the files of its own work an author of the set, the look or the plan is shown when it is asked again
SURE = ('hash', 'record', 'path')                   # how a link of the dependency record is known, where it is not only assumed (deps.BASES without name, time, said)
GOES = ('film', 'gate', 'film?')                    # the record's `use` (deps.invalid) of a result that goes on: the film is made of it, it checked it, it may be a piece
STATEMENT = 'the author\'s statement, not a verification'                    # what the delivery record says of every author kept on an answer (gate())
WRITTEN_AGAIN = 'that the module was written again for the new version'      # ... and of an answer `changed` or `rewritten`
LOOK = 'close_look'                                 # in `open_reason.needs` of an item a round left: a module was written again in the round, and only a look
                                                    # at the whole new lock (the close look of closure "act") can verify that; `open_reason.config` names the key


ALSO_VERSIONS = (('motion_look', 'act'),)           # lanework/motionlook.py, where the tree has it: sim_look<k> before the data is kept


def validate(cfg):
    n, m = cfg.get('reopen_rounds', 0), cfg.get('reopen_min')
    if type(n) is not int or n < 0:
        raise ValueError('reopen_rounds must be a nonnegative integer, the number of rounds (it is %r): to switch the rounds off write 0 or leave the key out' % (n,))
    if m is not None and (isinstance(m, bool) or not isinstance(m, (int, float)) or not 0 < m < 100000):
        raise ValueError('reopen_min must be minutes above 0')
    if type(cfg.get('reopen_report', False)) is not bool:
        raise ValueError('reopen_report must be true or false')
    if type(cfg.get('reopen_ask', True)) is not bool:
        raise ValueError('reopen_ask must be true or false')
    if not n:
        return
    if not cfg.get('data') or cfg.get('mode', 'team') != 'team':
        raise ValueError('reopen_rounds reopens the data of a team scene whose motion comes from data ("data": true) in this version')
    if closure.mode(cfg) == 'off':
        raise ValueError('reopen_rounds needs the ledger of findings (closure "report" or "act")')
    for key in ('motion_review', 'owner_rounds', 'compose'):
        if cfg.get(key):
            raise ValueError('reopen_rounds is not for a scene with %s in this version' % key)
    if label_checked() and cfg.get(LABEL_KEY) != 'act':
        raise ValueError('reopen_rounds needs %s "act" in a tree that has the check of a fix author\'s label: a round changes the data, and without '
                         'the check it would be ordered on the author\'s word alone' % LABEL_KEY)
    for key, value in ALSO_VERSIONS:                # keys of other packages that make versions of the chosen data too
        if cfg.get(key) == value:
            raise ValueError('reopen_rounds and %s "%s" both make new versions of the chosen data, and no scene has been tested with both: '
                             'set one of them (%s "report" makes no version and goes with reopen_rounds)' % (key, value, key))


VERIFY_KEY = 'closure_verify'                       # the key of the seats that put a stated problem to a kept fix (checks/closing.py, where the tree has it)
ALONE = ('reopen_rounds with %s "act" and without %s "act": the reach of a finding is then said by the check of the label alone, of the version that '
         'check was made on. Where that check is made again for an earlier version of a shot, the reach that was said of a later one is taken off '
         'the item (checks/closing.py), and no round is ordered for it. The loop is whole only with both keys')


def limits(cfg):
    """What no round of this run can do, said once at the start of the scheduler: lines for the log, no refusal.
    Nothing without `reopen_rounds`."""
    out = []
    if asks(cfg) and closure.mode(cfg) != 'act':
        out.append('reopen_rounds without closure "act": a round that needs a module written again cannot be kept in this run (a module its author '
                   'changes is a new version of the shot, and only the close look of closure "act" looks at a whole new lock); a round that changes '
                   'the data alone can be kept')
    if on(cfg) and cfg.get(LABEL_KEY) == 'act' and cfg.get(VERIFY_KEY, 'off') != 'act':      # the label key alone, in a tree that has the check or not: said as it is set
        out.append(ALONE % (LABEL_KEY, VERIFY_KEY))
    return out


def minutes(cfg, locks=()):
    """The clock of the stage: the seats of the first question once (Reopen.seen), then every round waits for its
    session, the run of its program, its slowest lock and its seats, twice (the findings of its order, then the
    findings that must not come back: Reopen.watch); and once more the seats that are not a round's, after the
    round that is kept (Reopen.credit: a stage keeps at most one)."""
    if cfg.get('reopen_min') is not None:
        return cfg['reopen_min']
    longest = max(locks, default=cfg['lock_min'])
    look = float(cfg.get('closure_wait_min', 10)) if closure.mode(cfg) == 'act' else 0
    return 2 * cfg['judge_min'] + cfg['reopen_rounds'] * (cfg['sim_min'] + cfg['sim_run_min'] + (ask_min(cfg) if asks(cfg) else 0) + longest + 2 * cfg['judge_min'] + look)


def ask_min(cfg):
    """The minutes of an author who is asked again: those of a fix session (the same work on the same module)."""
    return cfg['fix_min'] if cfg.get('fix_min', 0) > 0 else cfg['judge_min']


def difference(old, new, names, most=60):
    """What changed between two versions of a locked result, file by file, in lines an author can act on: for a
    file of arrays every array that differs, with the rows (first axis) in which it differs and by how much at
    most; for a text file the changed lines. The earlier files themselves are not handed on: a session that is
    given them would stand on the earlier version once more."""
    lines = []
    for k in names:
        a, b = Path(old) / k, Path(new) / k
        if not (a.is_file() and b.is_file()):
            lines.append('- `%s`: %s' % (k, 'new in this version' if b.is_file() else 'no longer there'))
        elif k.endswith('.npz'):
            try:
                import numpy as np
                with np.load(str(a), allow_pickle=False) as x, np.load(str(b), allow_pickle=False) as y:
                    for n in sorted(set(x.files) | set(y.files)):
                        if n not in x.files or n not in y.files:
                            lines.append('- `%s`, `%s`: %s' % (k, n, 'new' if n in y.files else 'no longer there'))
                            continue
                        u, v = x[n], y[n]
                        if u.shape != v.shape or u.dtype != v.dtype:
                            lines.append('- `%s`, `%s`: %s %s -> %s %s' % (k, n, u.dtype, u.shape, v.dtype, v.shape))
                        elif u.tobytes() != v.tobytes() and u.dtype.kind in 'fiu' and u.ndim and u.shape[0]:
                            d = np.abs(v.astype(float) - u.astype(float)).reshape(u.shape[0], -1).max(axis=1)
                            rows = np.nonzero(~(d == 0))[0]
                            lines.append('- `%s`, `%s`: differs in rows %d to %d of %d (first axis); most at row %d, by %.6g' % (
                                k, n, rows[0], rows[-1], u.shape[0], int(np.nanargmax(d)) if not np.all(np.isnan(d)) else int(rows[0]), float(np.nanmax(d)) if not np.all(np.isnan(d)) else float('nan')))
                        elif u.tobytes() != v.tobytes():
                            lines.append('- `%s`, `%s`: changed' % (k, n))
            except Exception as e:                  # (no numpy, not that format: the file is named, without numbers)
                lines.append('- `%s`: changed (its arrays could not be compared: %s)' % (k, type(e).__name__))
        else:
            try:
                diff = list(difflib.unified_diff(a.read_text().splitlines(), b.read_text().splitlines(), 'before', 'now', lineterm='', n=1))
            except (OSError, UnicodeDecodeError):
                diff = None
            lines += ['- `%s`: changed' % k] if diff is None else ['- `%s`:' % k, '', '```'] + [ln[:200] for ln in diff[:most]] + \
                (['... (%d more lines)' % (len(diff) - most)] if len(diff) > most else []) + ['```', '']
    return lines


def source(name, cfg):
    """The version of the fix stage that a lock a round made again descends from. The new name is the lock's alone."""
    return re.sub(r'(?:re[1-9][0-9]*)+$', '', name) if on(cfg) else name


def writer(name, cfg, run, sid):
    """The session whose modules a version of a shot is built from (sched.locked, sched.shot_modules). A lock that a
    round made again uses the modules of the version it replaces, unless the author who was asked again in that
    round handed in changed ones (RUN/reopen/asked/reask<round>_<shot>.json, written once by the round): then they
    are that session's."""
    while on(cfg):
        m = re.fullmatch(r'(.+)re([1-9][0-9]*)', name)
        if not m or not relocked(run, m.group(1), m.group(2)):
            break
        task = 'reask%s_%s' % (m.group(2), sid)
        rec = lib.read_json(Path(run) / 'reopen' / 'asked' / (task + '.json')) or {}
        if (rec.get('result') or {}).get('answer') == 'changed' and (rec.get('result') or {}).get('of') == m.group(1):
            return task
        name = m.group(1)
    return name


def relocked(run, of, rnd):
    """Is `<of>re<rnd>` the name of a lock that round `rnd` of this run's reopen stage made again from the version
    `of`? Only where that round began (its folder RUN/reopen/r<rnd> is there) and `of` is a lock of the run: a
    version of a shot that merely has a name of that form is read by its own name."""
    run = Path(run)
    return (run / 'reopen' / ('r%s' % rnd)).is_dir() and (run / 's' / ('lock_' + str(of))).is_dir()


def files_of(folder):
    """The files the out folder of a lock holds, by name (counted from the folder; the cache of compiled modules
    that an import leaves is not one of them)."""
    folder = Path(folder)
    return sorted(str(q.relative_to(folder)) for q in folder.rglob('*') if (q.is_file() or q.is_symlink()) and '__pycache__' not in q.parts)


def claim(cfg):
    """sched.motion_noted: what the item of a problem the fix author left to the data says beside its text. {} with both keys off."""
    return dict(reach='data', reach_by='author') if on(cfg) or reports(cfg) else {}


def labels(run, cfg, sid, lock_out):
    """The check of a fix author's own label ("this needs the data"), for the items of one shot: is the cure really
    out of the author's reach, and which locked result does it hit? {item id: {"verdict": "upheld" | "refused" |
    "unchecked", "needs": [ids of what must change: "data#ch:<channel>", "set:<id>", "plan#<field>", ...],
    "reach": the kind(s) of those ("data", "plan", "set"; one or a list), "why": ...}} as checks/closing.py gives
    it (closing.label_check). None where the tree has no such check, {} where it is off or gave no answer."""
    try:
        import closing
    except ImportError:
        return None
    return closing.label_check(run, cfg, sid, lock_out, log=lib.log) or {}


TRIAL_SET = 'trialset.'                         # the copy of the set a trial locks from (RUN/reopen/trialset.*), gone when the locks are made
LABEL_KEY = 'closure_label'                     # the key of checks/closing.py (not a key of this module)


def label_checked():
    """Does this tree have the check of a fix author's label (checks/closing.py with `wants`)? Where it has, rounds
    are refused unless the check acts (validate). A tree without it (this package alone) orders on the author's
    word, and every record of the round says STAND-IN."""
    try:
        import closing
    except ImportError:
        return False
    return callable(getattr(closing, 'wants', None))


def label_on(cfg):
    """Is the check of the labels switched on? The module that makes the check answers for its own key
    (checks/closing.py `wants`: report or act); a tree without that module has no such check."""
    try:
        import closing
    except ImportError:
        return False
    wants = getattr(closing, 'wants', None)
    return bool(wants and wants(cfg or {}, LABEL_KEY))


def raised(it):
    """Is this an item a check raised with its reach and left for the lane that owns it (no author's label behind
    it)? Such an item is `left` with the reason class upstream_not_offered, says who gave the reach (`reach_by`,
    not the author) and how its cure is shown (`verify_by`: dict(rule, ...): the same check made again). The
    items of an early phase of the proof have this form (drivers/proofrun.py with config proof_at)."""
    return (it.get('state') == 'left' and (it.get('open_reason') or {}).get('class') == 'upstream_not_offered'
            and it.get('reach_by') not in (None, 'author', 'label check'))


def rule_of(it):
    """The rule that shows the cure of an item a check raised, in the two forms the ledger's standard reads a
    rule-raised finding by: the name in `verify_by.rule`, where it is not `seat` (a seat shows that one's cure);
    or an item of the proof that carries no `verify_by`: proof. None: no rule does, a look raised it and a look
    answers for it."""
    vb = it.get('verify_by')
    if isinstance(vb, dict) and vb:
        r = vb.get('rule')
        return str(r) if r and r != 'seat' else None
    return 'proof' if it.get('source') == 'proof' and vb is None else None      # (a `verify_by` that is there and says nothing names no rule)


def rechecks(it):
    """The program that can make again, on a trial version, the check that raised an item no author labelled: by
    the rule the item names (rule_of). rule proof -> drivers/proofrun.py `again`, where the tree has it. None: this
    tree has no such program."""
    if rule_of(it) != 'proof':
        return None
    try:
        import proofrun
    except ImportError:
        return None
    return getattr(proofrun, 'again', None)


SEEN = 'reopenseen'                             # the tasks of the first question: reopenseen0_<point>_<seat> (Reopen.seen)
THERE = ('still there', 'worse')                # the answers that say a finding is in the version it was asked of
ANSWERS = ('cured',) + THERE + ('unverified',)
# the first question (judge/OWNER_CHECK.md, QUESTION). Its last sentence is in no other question of the tree: the
# stand-in session answers by it (kit/fake.py)
FIRST = ('A reviewer of this shot found, in %s (the original view): "%s" The trial view is %s, the version of the shot that goes on to the film. '
         'It was made after that finding, and nothing has changed the motion data since. Is the finding still there in the trial view?')
ADDED = 'added'                                 # the name of a seat the first question adds to a finding's own: added<k> (further)


def first_number(cfg):
    """How many seats the first question takes to close a finding: `closure_drop` (the number the tree's closing
    takes; default 2), and NEVER FEWER THAN TWO, whatever the key says. Every one of them says `cured` of the
    version that goes on, or nothing is closed. In a run that sets `closure_drop` to 1 the first question is
    stricter than the tree's closing, and says so (docs/REOPEN.md; the delivery's entry `reopen_first`)."""
    return max(2, int(cfg.get('closure_drop', 2) or 2))


def one_tool(cfg):
    """THE ONE TOOL that sits on every seat of this run ("codex" or "claude"), or None in a run of both.
    A run is of one tool where its config says `models`: "codex" or "claude" (the key of the tree's models mode,
    where the tree has one: the door that makes a run of one tool writes it into that run's config; absent, null
    or "both": a run of both), and, without that, where it says `no_codex` (claude). The rule is the one the seam
    of sessions follows in a run that started (common/lib.py seat):
        models codex                  -> a Codex session, whatever the seat is named
        models claude, or no_codex    -> a Claude session
        else                          -> the session of the seat's name
    `models` IS READ UNDER ANOTHER NAME THAN `cfg`, ON PURPOSE. configref.py finds a setting by the name its holder
    goes by, and the reference of a tree without the models mode (docs/CONFIG.md) lists no `models`: no run of
    such a tree can carry the key (its mkrun refuses a key that nothing reads), and a row written here would stand
    against the row of the line that owns the key. In a tree that has the mode that line's row stands, and its
    reader column does not list this file."""
    cfg = cfg or {}
    made = dict(cfg)                                # (the run's config, under a name the reference does not read: above)
    mode = made.get('models')
    return mode if mode in ('codex', 'claude') else 'claude' if cfg.get('no_codex') else None


def families(cfg):
    """The model families a run has judges of, as this stage names the seats it ADDS (further): Codex, and Claude
    where the run has Claude sessions (`fable`). A run of ONE TOOL (one_tool: `no_codex`, or `models` codex or
    claude) has one family, that tool: a seat the stage adds is a new session it names itself, and it is named
    for the tool that sits on it, so that its answer row says the model that answered. (The rest of the tree
    keeps both panel names in a run made of one tool by `models`, and a seat the FINDING carries keeps the name
    it has: what sat on it is said by sits, and in words by seats_said.)"""
    tool = one_tool(cfg)
    return [tool] if tool else ['codex'] + (['claude'] if cfg.get('fable') else [])


def sits(model, cfg):
    """The kind of session that sits where a seat names `model` in this run (common/lib.py seat): in a run of one
    tool (one_tool) every seat is a session of that tool, and the records of votes go on calling the seats by
    their panel names."""
    tool = one_tool(cfg)
    return tool if model and tool else model


def cure_on_record(it, goes=None, run=None):
    """What an item carries of WHO SAW IT CURED, or None: a `closing` that says cured (a rule's: `by` "rule:...";
    or seats': the names that answered), or the answer `cured` of the seats of the ledger's other package
    (`verify`). {record: closing | verify, kind: rule | seats, version: the version the cure was seen on (a name,
    several names joined, or None where the record names none), on: those names as a list, by}.
    Such a record is another check's closing, about the version it names: this stage does not write over it
    (late), and says where it is about a version that no longer goes on (sentences: `reopen_restated`).
    goes: the version that goes on. Where the item carries two such records, the one that is about `goes` is
    given (the item WAS asked of it); else the closing before the answer of the seats.
    run: the run whose records say who a seat is (late, sentences give it). An answer `cured` in `verify` is a
    record of who saw the cure only where its votes name judging seats of the run that started and ended
    (record_lack): one that names nobody of the run is nobody's answer, and a note that carries nothing else is
    left at the scene's end like every note nobody asked (late). A `closing` is read as it is: what another
    package's closing is worth is that package's standard to say."""
    c, v, out = it.get('closing'), it.get('verify'), []
    if isinstance(c, dict) and c.get('answer') == 'cured':
        by, of = c.get('by'), c.get('asked_of') if isinstance(c.get('asked_of'), dict) else {}
        out.append(dict(record='closing', kind='rule' if isinstance(by, str) and by.startswith('rule:') else 'seats', version=of.get('version'),
                        by=[str(x) for x in (by if isinstance(by, (list, tuple)) else [by] if by else [])]))
    if isinstance(v, dict) and v.get('outcome') == 'cured' and (run is None or record_lack(run, v) is None):
        out.append(dict(record='verify', kind='seats', version=v.get('version'), by=[str(x.get('name')) for x in v.get('votes') or [] if isinstance(x, dict) and x.get('name')]))
    for x in out:
        x['on'] = [str(n) for n in (x['version'] if isinstance(x['version'], (list, tuple)) else [x['version']] if x['version'] else [])]
        x['version'] = ' '.join(x['on']) or None
    return next((x for x in out if goes and str(goes) in x['on']), out[0] if out else None)


def further(seats, cfg):
    """The seats of one point of the first question, FILLED UP to first_number: a finding whose own seats are fewer
    gets further seats (`added<k>`), each a new session under a name of its own that wrote nothing of the run (a
    judge the stage starts for this question: never the writer of the finding, of the shot or of the data), shown
    the same pairs and asked the same question. An added seat is of the family the point has fewest seats of (of
    two alike, Codex): where the run has two families a finding with one seat is asked of both, and where it has
    one, the seats are of one model and the closing says so (seats_said). No answer of another record counts for
    a seat here: a closing names either the seats of a record the item carries, all of them, or the sessions the
    stage asked, never a mix (sighting)."""
    out, kinds = list(seats), families(cfg)
    while len({(s['name'], s['model']) for s in out}) < first_number(cfg):
        used = [sits(s['model'], cfg) for s in out]
        out.append(dict(name='%s%d' % (ADDED, len(out) - len(seats) + 1), model=min(kinds, key=lambda m: (used.count(m), kinds.index(m)))))
    return out


def seats_said(rows, cfg=None):
    """In words, how many seats some answer rows are and of which models (rows: [{model, ...}]; the rows of a
    record the item carried name no model). Seats of ONE model are said as that, in these words: they are several
    answers of one model, and nothing here reads as two models agreeing. The model is the kind of session that
    answered (sits): in a run without Codex a seat called codex is a Claude session, and is said as one; in a run
    made of one tool by `models`, two seats called codex and claude are two sessions of that tool, and are said
    as "2 seats of one model (<tool>)"."""
    kinds = [sits(r.get('model'), cfg) for r in rows]
    known, n = sorted({k for k in kinds if k}), len(kinds)
    bare = kinds.count(None)
    if not known:
        return '%d seat%s whose model the record does not name' % (n, '' if n == 1 else 's')
    if len(known) == 1 and not bare:
        return '%d seat%s of one model (%s)' % (n, '' if n == 1 else 's', known[0])
    return '%d seats: %s' % (n, ', '.join(['%d of %s' % (kinds.count(k), k) for k in known] + (['%d whose model the record does not name' % bare] if bare else [])))


WATCH = 'reopenwatch'                           # the tasks of the same seats on a new lock: reopenwatch<round>_<point>_<seat> (Reopen.watch)
BACK = ('A reviewer of this shot found: "%s" The original view is %s, %s. The motion data was changed since, for another finding, and the trial view is '
        '%s, the shot made again with the new data. Does the trial view show the finding cured?')


CREDIT = 'reopenclose'                          # the tasks of the seats that are not a round's: reopenclose<round>_<point>_<seat> (Reopen.credit)
PENDING = 'pending'                             # `reopen.credit` of an item a kept round's own seats saw cured, until seats that are not the round's answer
WAITS = "its own seats saw this cured on %s; it is closed only on an answer about %s by seats that are not the round's, and waits for one"
ASKED = ('A reviewer of this shot found: "%s" The original view is %s, %s. The trial view is %s, the version of the shot that goes on to the film. '
         'Look at the trial view for the finding itself: is it cured there, or still there?')


LOOKED = ("the look of the round itself does not raise this on %s; it is closed only on an answer about %s by seats that are not the round's, "
          'and waits for one')                     # an item of the close look or the target probe that the round's own look no longer raises (Reopen.restate)


SAME = 'same bytes'                             # `reopen_label.seen.how`: the finding's own frames are the same bytes in the version it was said of and in the one that goes on (Reopen.seen)
UNCHANGED = 'unchanged'                         # `reopen.outcome` of an item whose views a kept round did not change: the same bytes in the new lock as in the lock before
STAYS = ('round %d was kept for another finding; every picture of the views of this one is the same bytes in %s as in %s: the round did not change what it '
         'shows. That is no evidence of a cure and closes nothing, and it is no ground against the round: the item stays as it was')


def outcome_of(c):
    """What a round's check says of one item: its outcome, and `unchanged` where the check itself marked the views
    as the same bytes in both locks (owner_views.checks `same`). That is neither a cure nor "could not be
    checked": it was checked, and the round did not change what the item shows."""
    return UNCHANGED if c.get('same') else c.get('outcome')


RULE = 'rule'                                   # `reopen.credit` of a finding a rule raised, closed on its program's own report (Reopen.ruled)
# What that credit says, and no more: the program's own report with the same list and contract. Never "the same test":
# no record holds the bytes of the program that ran, the numbers it has by itself, or how much it tested.
REPORT = 'the program\'s own report with the same list and contract'
CREDITS = ('seats', 'verify', RULE)             # the values of `reopen.credit` that say a cure was credited, and to whom


def rule_file(pins, shot):
    """What a rule's report is about, as its closing names it under `asked_of` (THE ONE PLACE of this form).
    pins: {name of a new lock: its saved file (pin_of)} of every lock the report read.
      a finding of a shot       dict(version: the name of the shot's new lock, pin: its file)
      a finding of the data     dict(version: [the names of every new lock of the round, sorted], pins: {name:
      itself (it names no shot) file}, pin: the fingerprint of that map: the SHA-256, in hex, of json.dumps(pins,
                                sort_keys=True, separators=(',', ':')) in UTF-8 (lib.fingerprint))
                                Those names are every lock in use: no credit is given where a lock in use is not a
                                lock of the round (ruled; held once more by settle)
    The form follows the item, not the number of locks: a list never stands on an item that has a shot."""
    if shot:
        (name, pin), = pins.items()
        return dict(version=name, pin=pin)
    return dict(version=sorted(pins), pins=dict(pins), pin=lib.fingerprint(pins))


def where(a, b, most=4):
    """Where two limits differ, in words: the keys (rows of a list by their number) down to the first value that
    is not the same on both sides, with both values; at most `most` places."""
    out = []

    def walk(x, y, path):
        if isinstance(x, dict) and isinstance(y, dict):
            for k in sorted(set(x) | set(y), key=str):
                walk(x.get(k), y.get(k), '%s.%s' % (path, k) if path else str(k))
        elif isinstance(x, (list, tuple)) and isinstance(y, (list, tuple)) and len(x) == len(y):
            for i, (p, q) in enumerate(zip(x, y)):
                walk(p, q, '%s[%d]' % (path, i))
        elif x != y:
            out.append('%s: raised with %s, made again with %s' % (path or 'the whole', json.dumps(x, sort_keys=True, default=str)[:60], json.dumps(y, sort_keys=True, default=str)[:60]))
    walk(a, b, '')
    return '; '.join(out[:most]) + (' and %d more' % (len(out) - most) if len(out) > most else '')


def written(x):
    """Is a limit written? Not where the key is missing or says nothing (None, an empty dict, list or string): two
    limits that say nothing are not "the same limits", and nothing is closed on them."""
    return x is not None and x != {} and x != [] and x != () and x != ''
ONLY = 'shown cured by the program of the round only, %s'      # a `cured` of that program the stage cannot credit


def pin_of(e):
    """The saved file of a lock, as the lock's own check states it (check.json, `blend_sha256`): what tells a lock
    from another one of the same name. None where the check states none."""
    return (e.get('check') or {}).get('blend_sha256') or None


STALE = ('closing', 'after', 'after_version', 'after_why', 'after_level', 'after_passes')      # what a settlement before, or a look at another version, set beside an item


def pend(run, fid, why, **more):
    """An item a kept round's own seats saw cured is not closed on their answer: it is OPEN, by `reopen`, with the
    reason that says what it waits for (Reopen.settle), until seats that are not the round's answer (Reopen.credit).
    The ledger's settle() takes the settled states only, so this is written through the ledger's own lock, and the
    settlement the item had is kept as the ledger keeps it (history). An item that waits carries no closing and
    no answer of a look: what was set beside it before (STALE) is taken away, and the round's own answer stands
    under `round_cure` alone."""
    with closure.ledger(run) as d:
        for x in d['items']:
            if x['id'] == fid:
                new = dict(state='open', by='reopen', why=why, **more)
                if any(x.get(k) != v for k, v in new.items()) or any(k in x for k in STALE):
                    if x['state'] != 'open':
                        x.setdefault('history', []).append({k: x.get(k) for k in ('state', 'by', 'why', 'version', 'at')})
                    for k in STALE:
                        x.pop(k, None)
                    x.update(new, at=time.time())
                return dict(x)
    return None


def waited(run, fid):
    """The ledger keeps the settlement an item had when it is settled otherwise, and not that it was open. That a
    finding waited for an outside answer (pend) is kept beside it in the same form, once, before it is settled."""
    with closure.ledger(run) as d:
        for x in d['items']:
            if x['id'] == fid and (x['state'], x.get('by')) == ('open', 'reopen'):
                row = {k: x.get(k) for k in ('state', 'by', 'why', 'version', 'at')}
                if (x.get('history') or [None])[-1] != row:
                    x.setdefault('history', []).append(row)


def said_of(it):
    """The version of its shot that an item's reach was said of: `reach_of` where its writer gave it (a seat that
    was shown that version, an author whose label a check upheld), else the version the finding itself was raised
    on (`version`). None: the item says neither."""
    return it.get('reach_of') or it.get('version') or None


def answered(it, version):
    """The answer an item carries to its own question, by seats that were shown `version` (the field `verify` of
    checks/closing.py: dict(version, before, outcome, votes, question, why, ...)): that record, or None where the
    item carries no answer in that form about that version. An answer about another version is no answer, and that
    there is a record never says what it answered: only its `outcome` does."""
    v = it.get('verify')
    return v if isinstance(v, dict) and v.get('version') == version and v.get('outcome') in ANSWERS else None


def vote_rows(rec):
    """The votes of an answer an item carries (`verify.votes` of checks/closing.py: [{name, outcome, reason}]),
    RESTATED as the answer rows a closing of this stage holds under `evidence.votes`: (names, rows, whole).
    rows: [{session: the vote's name, answer: the vote's own outcome}], one for each vote and none more, in the
    record's order, from that record and nothing else (they are no sessions of this stage: the closing's
    `evidence.record` says `verify`). whole: every vote has a name of its own (none without one, none twice) and
    its own outcome is `cured`: only then do the rows say what a record that says `cured` says. A `cured` record
    that is not whole is no answer (sighting, credit)."""
    votes = (rec or {}).get('votes') or []
    rows = [dict(session=str(v['name']) if isinstance(v, dict) and v.get('name') else None, answer=v.get('outcome') if isinstance(v, dict) else None) for v in votes]
    names = [r['session'] for r in rows if r['session']]
    return names, rows, bool(rows) and len(names) == len(rows) and len(set(names)) == len(names) and all(r['answer'] == 'cured' for r in rows)


def stage_sessions(run):
    """{session: the stage record that names it}: the sessions the stage records of a run list as their own
    (`sessions` of stage/*.json). They are the sessions that MADE a version (an author's, a fix session's): a
    session that made a version is no seat that judged it."""
    out = {}
    for f in sorted((Path(run) / 'stage').glob('*.json')):
        d = lib.read_json(f)
        for n in (d['sessions'] if isinstance(d, dict) and isinstance(d.get('sessions'), dict) else {}):
            out.setdefault(str(n), 'stage/' + f.name)
    return out


def seats_lack(run, names):
    """Are `names` JUDGING SEATS OF THE RUN that were started and ended, by the run's own records? None where every
    one is; else what is missing, in words. What a name stands for is read from the run's records only, never from
    the shape of the name. Read, for each name:
      - RUN/tasks/<name>.json, the journal the scheduler writes when it hands a task out (lib.submit), whose `name`
        is that name. No such record: nobody of that name was started. A name that cannot be the name of a file
        there (a path) is no task's name; a run with no task record at all shows no seat
      - it is a session that JUDGES: the record's `kind` is a session's, not "cmd" (a program's task); it carries
        the form the session answers by, `schema` and `answer` (lib._ask writes both for every seat that
        judges; a session that works on the film has neither); and no stage record of the run lists it among
        the sessions that made a version (stage_sessions)
      - the record that it ended, RUN/q/done/<name>.json: `rc` the number 0, not lost, no error, and the same
        `question` as the task's record (what the library asks of a completion before any answer is read; a
        record of an end is also written for a task nobody ran, one its node gave up, an error and any exit
        code). A seat that never ended answered nothing.
    THESE ARE, FIELD FOR FIELD, THE CRITERIA OF THE LEDGER'S OTHER PACKAGE for the seats a closing names
    (checks/closing.py named_tasks(seats=True), in a tree that has it), which reads this stage's closings by
    them. The two must stay alike: a seat this stage counts and that standard does not would be a closing the
    standard does not follow. This module does not import that function (a tree without the other package has
    no such file); a tree with both holds them alike by its own row.
    NOT held, here as there: that the task's question was the finding's (the record's `question` is a digest of
    the session's files), and that the answer in the session's folder is the answer a vote states."""
    names = list(dict.fromkeys(str(n) for n in names if n))
    if not names:
        return 'no seat is named'                   # (nobody is never "every one of them": the one difference to that standard, which reads no name as nothing to hold)
    journal = Path(run) / 'tasks'
    if not journal.is_dir() or not any(journal.glob('*.json')):
        return 'the run has no task record at all (`tasks/`): nothing on record shows that %s was started' % ', '.join(names)
    recs = {n: lib.read_json(journal / (n + '.json')) if Path(n).name == n and n not in ('.', '..') else None for n in names}
    gone = [n for n in names if not isinstance(recs[n], dict) or recs[n].get('name') != n]
    if gone:
        return 'the run has no task of %s (%s)' % ('that name' if len(gone) == 1 else 'those names', ', '.join(gone))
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
        return 'the run\'s records say of %s: %s: a seat is a session that judges by a form and made no version' % (', '.join(off), ', '.join(no_seat(n) for n in off))
    ends = {n: lib.read_json(Path(run) / 'q' / 'done' / (n + '.json')) for n in names}

    def no_end(n):
        d = ends[n]
        return ('no record' if not isinstance(d, dict) else 'lost' if d.get('lost') else 'an error' if d.get('is_error') else
                'rc %s' % json.dumps(d.get('rc')) if not (type(d.get('rc')) is int and d['rc'] == 0) else
                'the end of another question than the task\'s' if d.get('question') != recs[n].get('question') else None)
    never = [n for n in names if no_end(n)]
    if never:
        return 'the run has no record that %s ended with an answer (`q/done/`: %s): a seat that never ended answered nothing' % (
            ', '.join(never), ', '.join(no_end(n) for n in never))
    return None


def record_lack(run, rec):
    """A record this stage would take IN PLACE OF ITS OWN QUESTION (the item's `verify`: sighting, credit), or as
    the record of who saw a note cured (cure_on_record), names the seats that answered: at least one vote, every
    vote with a name of its own (none twice: one seat is one answer), and every name a judging seat of the run
    that was started and ended (seats_lack). None where it does; else the lack in words, and the record is then
    NO ANSWER: the stage asks its own seats, the full number, as if the item carried none, and keeps the record
    beside for the reader (`unseated`); it is named in no closing."""
    names, rows, _ = vote_rows(rec)
    if not rows:
        return 'it names no seat that answered (no vote on record)'
    if len(names) != len(rows) or len(set(names)) != len(names):
        return 'its votes are not one for each seat (%s): one seat is one answer' % ', '.join(r['session'] or 'a vote with no name' for r in rows)
    return seats_lack(run, names)


def reads_data(it):
    """Does the rule that shows an item's cure read the data alone, as the item says it (`verify_by.phase`, else
    `phase`: data)? Such a check speaks of the data in use, whichever version of a shot it names."""
    return str((it.get('verify_by') or {}).get('phase') or it.get('phase') or '') == 'data'


def beside(it, version, pin=None):
    """An answer the item carries UNDER THE NAME of `version` that says the finding is there, beside seats of this
    stage who were asked of that version: the record of `verify` under that version name whose outcome, or any
    vote, says still there or worse. The stage asks its seats in spite of such a record in two cases: the record
    names another saved file than the lock's own check (pin: that check's file; an answer about another file is
    no answer to the question, sighting and credit), or it says `cured` while its own votes do not all say so (no
    answer that closes). Seats that then answer `cured` close nothing: the ledger would say two things about one
    version name, and the ledger's standard reads `verify` by that name (checks/closing.py, where the tree has
    it). dict(record: verify, version, outcome, says: the answers of it that say the finding is there, votes:
    its votes restated as rows, pin: where it states one, why: which of the two cases, in words), or None."""
    v = it.get('verify')
    if not isinstance(v, dict) or v.get('version') != version:
        return None
    rows = vote_rows(v)[1]
    says = sorted({str(o) for o in [v.get('outcome')] + [r['answer'] for r in rows] if o in THERE})
    if not says:
        return None
    other = bool(v.get('pin') and pin and v['pin'] != pin)
    return dict(record='verify', version=version, outcome=v.get('outcome'), says=says, votes=rows, **({'pin': v['pin']} if v.get('pin') else {}),
                why='the record of verify under this version name is about another file' if other else
                    'the record of verify under this version name says %s, and of its own votes: %s' % (v.get('outcome'), ', '.join(says)))


BESIDE = ("the seats that were asked of %s answered cured (%s), and the item carries an answer under that version name that says %s (`verify`): %s; the seats' "
          "answer stands beside it and closes nothing")


AGAINST = ('its question was asked of %s, the version that goes on, before a round of the data was ordered (it was said of %s): cured, by %s; round %d, ordered for '
           'another finding, showed the same seats %s, every picture of this finding the same bytes as in %s, and %s saw it there (%s): two answers of the stage '
           'about the same pictures, nothing is closed. The round was not kept, the film goes on as %s, and no round was ordered for this finding: the order of a '
           'stage is taken once, before its first round')


def firsts(items, against=None):
    """What the first question did in a stage, counted off the items of its order (stage/5-reopen.json `first`):
    how many items were not ordered as they stood, and of them how many the stage asked (`asked`), how many
    carried a recorded answer about the version that goes on (`read`), for how many the tree found the finding's
    own frames to be the same bytes in both versions and asked nobody (`same_bytes`), what was answered (`still_there`, `worse`,
    `cured`, `cannot_tell`) and how many nobody could be asked about (`not_asked`: no lock of the version it was
    said of, neither field, a rule that was made on another version); `items`: per item the version it was said
    of, the version that goes on, how the answer came and the answer, and, only where the seats answered `cured`
    and the item is left all the same because it carries an answer under that version name that says the finding
    is there, `beside`: what that answer says (such an item is under `not_seen` of the stage's record and not
    under `seen_cured`; the counts here say what was answered); and, only where a round holds another answer about
    the same pictures that says the finding is there (against: {id: the round's record}; Reopen.against), `against`:
    that record (such an item is left too, under `not_seen` and not under `seen_cured`)."""
    rows = {it['id']: it['reopen_label']['seen'] for it in items if (it['reopen_label'].get('seen') or {}).get('how') in ('asked', 'record', 'not asked', SAME)}
    n = lambda how=None, **kw: sum(1 for s in rows.values() if (how is None or s['how'] == how) and all(s.get(k) in v for k, v in kw.items()))
    return dict(first=len(rows), asked=n('asked'), read=n('record'), same_bytes=n(SAME), still_there=n(outcome=('still there',)), worse=n(outcome=('worse',)),
                cured=n(outcome=('cured',)), cannot_tell=n(outcome=('unverified',)),
                not_asked={k: n('not asked', ground=(g,)) for k, g in (('no_lock', 'no lock'), ('neither', 'neither'), ('rule', 'rule'))},
                items={fid: dict({k: s.get(k) for k in ('of', 'on', 'how', 'outcome', 'ground')}, **({'sighting': s['sighting']} if s.get('sighting') else {}),
                                 **({'beside': s['beside']['says']} if s.get('beside') else {}), **({'against': against[fid]} if fid in (against or {}) else {}))
                       for fid, s in sorted(rows.items())})


def label(res, fid, cfg=None, it=None):
    """What the round makes of one item's label: `order` says whether a round may be ordered for it.
      upheld, and the cure hits a level a round can reopen    it is ordered
      upheld for another level (the set, the plan), for two
        levels, or naming no level                             not ordered: left, with the level it needs
      refused (a cure is in the shot author's reach)           not ordered: back to the shot level, open
      unchecked (the check ran and no seat answered; or the
        check is on and gave no answer for this item)          not ordered: it stays open, the label is not verified
      no check in the tree, or the check is switched off       STAND-IN: ordered on the author's word, and marked so
      no author's label at all (a check or a look raised the
        item with its reach: the FIELD `reach_by` is not the   no label check, and no stand-in.
        author, whatever the source)                           A rule shows its cure (`verify_by`): ordered where the
                                                               tree can make that check on a trial version (rechecks),
                                                               with or without a shot (an item without one belongs to
                                                               every shot that goes on); else left, saying so: a
                                                               round for it would be kept unverified.
                                                               No rule (a look raised it): ordered for its shot, and
                                                               the seats are asked of the new lock as for any finding
                                                               of a review; without a shot it is left, saying so"""
    row = (res or {}).get(fid)
    by = (it or {}).get('reach_by')
    if by not in (None, 'author'):
        vb = (it or {}).get('verify_by') or {}
        level = (levels(it) or ['data'])[0]
        out = dict(verdict='unlabelled', standin=False, level=level, needs=[str(x) for x in (it.get('needs') or [level])], raised_by=by, verify_by=vb or None)
        said = 'raised by %s with its reach: there is no author\'s label to check; ' % by
        if rule_of(it):                             # a rule shows its cure: the same check, made again
            again = rechecks(it)
            check = ' '.join(str(vb[k]) for k in ('rule', 'phase', 'test') if vb.get(k)) or rule_of(it)
            return dict(out, order=again is not None, verify='check',
                        why=said + 'its cure is shown by the same check made again (%s): %s' % (check, 'it is made on the trial version' if again else
                                    'this tree cannot make it on a trial version of the data, and a round kept without its answer would be kept unverified: no round is ordered for it'))
        # a look raised it (a judge of the motion, a seat): seats are shown the same frames of the lock before and of the new lock
        return dict(out, order=bool(it.get('shot')), verify='seats',
                    why=said + ('the seats are asked whether the new lock shows it cured' if it.get('shot') else
                                'it names no shot whose picture a seat could be shown, and no rule that shows its cure: no round is ordered for it'))
    if not isinstance(row, dict):
        if res is not None and label_on(cfg):
            return dict(verdict='unchecked', order=False, standin=False, level='data', needs=[],
                        why='the check of the labels is on (closure_label) and gave no answer for this item: no round is ordered on an unchecked word')
        return dict(verdict='unchecked', order=True, standin=True, level='data', needs=[],
                    why='STAND-IN: %s; the label was taken as it is' % ('this tree has no check of the author\'s label (checks/closing.py)' if res is None
                                                                       else 'the check of the author\'s label is off (closure_label)'))
    needs = [str(x) for x in row.get('needs') or []]
    kinds = row.get('reach') if isinstance(row.get('reach'), (list, tuple)) else [row['reach']] if row.get('reach') else [re.split('[#:]', n, 1)[0] for n in needs]
    hit = sorted({str(k) for k in kinds} & set(UPSTREAM), key=LEVELS.index)
    out = dict(verdict=row.get('verdict'), needs=needs, why=str(row.get('why') or ''), standin=False, seat=row.get('seat'), reach=row.get('reach'))
    if row.get('verdict') == 'upheld':             # more than one level: the lanes would have to change together, which no round does
        return dict(out, level=hit[0] if hit else 'data', levels=hit, order=bool(hit) and set(hit) <= set(OPEN))
    return dict(out, level='shot' if row.get('verdict') == 'refused' else 'data', order=False)


def stale(run, old, new=None):
    """The admitted results of a run whose recorded inputs hold a file of the version `old` that `new` does not
    have with the same bytes (new None: any file of `old`): {task: [files]}, from each task's attachments.json. A
    stand-in for the dependency module, with the grain the records have: a task that never took a changed file is
    not in it."""
    changed = {k: v for k, v in (old or {}).items() if new is None or new.get(k) != v}
    out = {}
    for p in sorted((Path(run) / 's').glob('*/attachments.json')):
        files = lib.read_json(p) or {}
        hit = sorted(k for k, v in changed.items() if files.get('out/' + k) == v)
        if hit:
            out[p.parent.name] = hit
    return out


def record():
    """The dependency module of the tree (common/deps.py), or None where the tree has none."""
    try:
        import deps
    except ImportError:
        return None
    return deps


def recorded(run, cfg, t, log=None):
    """This stage changes what the dependency record (common/deps.py, config deps) holds at two moments that no
    stage end follows for certain, and tells the record at each (deps.after_change: it is made again, and the film
    check with it, exactly as at a stage end), so that its last word is never older than the change:
      - a round is KEPT (t: the round's record): what is locked changed, after the last stage end the record has
        seen, and the scene may stop before the stage's own end;
      - the gate before the farm has recorded on what ground authors are kept (t: that, in words; Reopen.gate):
        the gate also runs outside every stage (a scene held before its farm, a start after the farm).
    dict(what: the change in words, lines: what the record wrote); None without the module, without its key, or
    with a module that has no such call: a tree without that module makes no call and needs no line from a join.
    As everywhere the record stops nothing: what goes wrong in it is said in the scheduler's log."""
    deps = record()
    fn = getattr(deps, 'after_change', None) if deps else None
    if not callable(fn) or not deps.on(cfg):
        return None
    what = t if isinstance(t, str) else 'round %d of the reopen stage was kept: version %s of the data is in use; %s' % (
        t['round'], t['to']['version'], '; '.join('%s replaces %s' % (x['by'], x['replaced']) for x in t.get('relocked') or []) or 'no lock was made again')
    try:
        return dict(what=what, lines=fn(run, what, cfg, log))
    except Exception as e:                          # (deps.after_change says its own failures in the delivery; this is a module that could not be called at all)
        if log:
            log(STAGE, 'the dependency record was not made again (%s):' % what[:120], repr(e))
        return dict(what=what, failed=repr(e))


def roots(sids):
    """The results the farm takes: the version of each shot that goes on (the ids of the dependency record)."""
    return ['shot:' + sid for sid in sorted(sids)]


def says_who(deps):
    """Does the dependency module itself say whose work goes on, and as what: deps.to_ask(roots, change=) with
    `use` (an origin with `origin_of`), deps.origins? A module without that field is read by this stage's own walk
    over its links (Reopen.viewers: `reading`)."""
    import inspect
    try:
        return callable(getattr(deps, 'origins', None)) and 'change' in inspect.signature(deps.to_ask).parameters
    except (AttributeError, TypeError, ValueError):
        return False


def takes(fn, name):
    """Does the function of the dependency module take this argument (a module of an earlier form does not)?"""
    import inspect
    try:
        return name in inspect.signature(fn).parameters
    except (AttributeError, TypeError, ValueError):
        return False


def passes(deps=None):
    """The words of the dependency record's verdict that are a pass (deps.PASSES): `holds`, and where the module
    has it `holds?` (nothing stale, no finding, but results on a replaced version are reached only through a link
    the record assumes: what it cannot tell is no failure and is said with its count, never passed in silence)."""
    deps = record() if deps is None else deps
    return tuple(getattr(deps, 'PASSES', None) or ('holds',))


def standing(run, cfg, sids, by=None, carry=(), statements=None, aside=None):
    """Before the farm, in a scene whose data was reopened: do the shots that go on stand on the versions in use,
    as the dependency record says it? The shots are followed back link by link (deps.film_stale with these roots:
    before the farm there is no master to follow back). A result that was made from a replaced version and not
    made again fails (superseded, mixed). An author who wrote with the earlier version in view (its files, or a
    result of that version it was shown) is said of its session, with what it was shown, and is kept in one of
    two ways, never as checked (deps.settle, deps.carry):
      statement    it was asked again in the round and said that nothing in its work depends on what changed
                   (`statements`: {result: dict(by, says, record)}): listed as carried, on the author's word
      unverified   it was not asked, or gave no answer: listed as unverified, and a FINDING (deps.findings)
    `carry`: the round's own list ([dict(result, why, checked_by)], Reopen.authors: authors whose programs read the
    data and ran again in the new lock): unverified too unless a statement is there. An entry with `about` (the
    inputs the decision is about) is an author the record has no row of its own for until a decision is recorded
    (Reopen.gate: an author from whose work a module that goes on descends); `asked`: the session that asked it
    again and got no answer.
    `aside`: {result: why} for sessions the record may name as kept without an answer and that are no finding of
    a round (Reopen.gate: a session the round itself started, whose work the round's own checks answer for; an
    author whose result does not go on). They are listed under `set_aside` with the record's own sentence, and
    `record` keeps the record's verdict and the number of its findings beside the gate's.
    dict(checked, ok, verdict, why, roots, failing, listed, carried, written, findings, set_aside, record, assumed). ok:
    nothing stale is below the shots (the farm may run); verdict: a pass (passes(): `holds`, or `holds?` where the
    record cannot tell of everything: `assumed` then has the count and the names, deps.assumed), `findings`
    (nothing stale, but authors kept unverified: never the same as a pass) or `stale`. checked False = the record
    was NOT CHECKED (the tree has no such module, an older one, or config deps is off: only with it can a decision
    be recorded): never the same as passed. `carried`: every decision the record holds below these roots, read
    back (the same list whenever the question is asked again); `written`: the ones THIS call recorded."""
    deps = record()
    if deps is None:
        return dict(checked=False, ok=None, why='this tree has no dependency record (common/deps.py)')
    if not deps.on(cfg):
        return dict(checked=False, ok=None, why='config deps is off: the decision to keep work that was written with the earlier version in view '
                                                'can be recorded only with it')
    if not all(callable(getattr(deps, k, None)) for k in ('findings', 'verdict')):
        return dict(checked=False, ok=None, why='the dependency record of this tree cannot say on what ground an author is kept (no deps.findings, '
                                                'deps.verdict): a round does not record its decisions with it')
    want = roots(sids)
    out = dict(checked=True, ok=False, verdict='stale', roots=want, failing=[], listed=[], carried=[], findings=[])
    g = deps.graph(run)
    unknown = [r for r in want if g.current(r) is None]
    if unknown or not want:                         # nothing to follow back is no answer: the check must not pass on it
        return dict(out, why='the dependency record does not know %s: nothing was followed back' % (', '.join(unknown) or 'any shot that goes on'))
    said = dict(statements or {})
    if by:
        out['carried'] = [c.get('id') for c in deps.settle(run, want, by, cfg, statements=said)['carried']]
        for c in carry:                             # (the record's rows about that session, where it has them: what it was shown is decided with it)
            about = [r for r in deps.film_stale(deps.graph(run), roots=want) if r['result'] == c['result'] and r['state'] == 'superseded' and r.get('shown')]
            st = said.get(c['result'])
            if deps.carry(run, c['result'], by, c['why'] + ('. Its author, asked again (%s), says: %s. That is %s' % (st.get('by'), st.get('says'), STATEMENT) if st else
                                                             '. Its author gave no answer when the round asked again (%s): not verified' % c['asked'] if c.get('asked') else
                                                             '. Its author was not asked again: not verified'),
                          c.get('checked_by') or (), cfg=cfg, ground='statement' if st else 'unverified', statement=st, **(dict(shown=about) if about else {}),
                          **(dict(about=list(c['about'])) if c.get('about') and takes(deps.carry, 'about') else {})):
                out['carried'].append(c['result'])
        res = deps.settle(run, want, by, cfg, statements=said)      # (read back; the reasons of what is left come with it)
        rows = list(res['left']) + list(res['listed'])
    else:
        rows = deps.film_stale(g, roots=want)
    g = deps.graph(run)
    rows = [r if r.get('class') else dict(r, **{'class': (g.current(r['result']) or {}).get('class')}) for r in rows]
    short = lambda r: {k: r.get(k) for k in ('result', 'on', 'state', 'class', 'basis', 'by', 'why', 'ground', 'statement', 'given', 'lapsed', 'open',
                                             'checked_by', 'check', 'shown', 'through', 'path') if r.get(k) is not None}
    out['failing'] = [short(r) for r in rows if r['state'] in ('superseded', 'mixed')]
    out['listed'] = [short(r) for r in rows if r['state'] not in ('superseded', 'mixed')]
    out['ok'] = bool(deps.ok(rows))
    aside, found = dict(aside or {}), list(deps.findings(rows))
    out['record'] = dict(verdict=deps.verdict(rows), findings=len(found))
    out['set_aside'] = [dict(result=str(f['result']), why=aside[str(f['result'])], says=f.get('says')) for f in found if str(f['result']) in aside]
    out['findings'] = [f for f in found if str(f['result']) not in aside]
    far = deps.assumed(rows) if callable(getattr(deps, 'assumed', None)) else None
    if far and far.get('n'):                        # what the record cannot tell: counted and named, no failure and never a pass in silence
        out['assumed'] = far
    passed = 'holds?' if far and far.get('n') and 'holds?' in passes(deps) else 'holds'      # (the record's word for "no failure, no finding")
    out['verdict'] = passed if out['record']['verdict'] == 'findings' and out['set_aside'] and not out['findings'] else out['record']['verdict']
    for r in out['listed']:
        if r['result'] in aside:
            r['set_aside'] = aside[r['result']]
    # (what THIS call wrote into the record, by itself: a question that is asked again writes nothing and says so)
    out['written'] = sorted(str(x) for x in out['carried'])
    # (the decisions, read back from the record: the same list whenever the question is asked again)
    out['carried'] = sorted(set(out['carried']) | {r['result'] for r in rows if r['state'] in ('carried', 'unverified')})
    out['why'] = 'results below the shots that go on stand on a replaced version: %s' % '; '.join('%s on %s (%s%s%s)' % (
        r['result'], r.get('on'), r['state'], ', it was shown %s' % ', '.join(r['shown'][:3]) if r.get('shown') else '', ': %s' % r['open'] if r.get('open') else '')
        for r in out['failing'][:6]) if not out['ok'] else \
        'nothing below the shots that go on stands on a replaced version, but NOT VERIFIED: %d author(s) who wrote with the earlier version in view were ' \
        'kept without being asked again (a finding each): %s' % (len(out['findings']), ', '.join(str(f['result']) for f in out['findings'][:8])) \
        if out['findings'] else 'every shot that goes on stands on the versions in use' + (
            '; NOT TOLD BY THE RECORD: %d result(s) on a replaced version are reached only through a link it assumes from the order of events (%s)' % (
                far['n'], ', '.join((list(far.get('stage') or []) + list(far.get('maker') or []))[:8])) if out['verdict'] == 'holds?' else '')
    if out['set_aside'] and out['ok']:
        out['why'] += '; not counted: %s' % '; '.join('%s (%s)' % (x['result'], x['why']) for x in out['set_aside'][:8])
    return out


def reason(t, clock=False):
    """The class of the reason a round's finding stays open (the closed list of checks/closing.py)."""
    outcomes = {outcome_of(c) for c in (t or {}).get('checks', {}).values()}
    if t is None or clock:
        return 'bounds'
    if t.get('unexplained'):                        # the record names an author and does not say what its work is to the film: nobody was asked
        return 'unverified'
    if t.get('depends'):                            # an author says its work depends on the version before, and the round could not write it again
        return 'upstream_not_offered' if t['depends'].get('others') else 'upstream_refused'
    if t.get('back'):                               # a finding the seats did not find in the version that goes on: in the new lock again, or they could not tell
        return 'worse' if set(t['back'].values()) & set(THERE) else 'unverified'
    looks = [str(v) for v in (t.get('worse') or {}).values()]          # the close look: an element came out worse, or could not be judged
    if looks and 'worse' not in outcomes:
        return 'worse' if [v for v in looks if v.startswith('rejected')] else 'unverified'
    return 'worse' if 'worse' in outcomes else 'unverified' if 'unverified' in outcomes else 'still' if outcomes & {'still there', UNCHANGED} \
        else 'bounds' if 'out of time' in str(t.get('why')) or 'deadline' in str(t.get('why')) else 'upstream_refused'


def follows(check):
    """The objects whose place the data gives in a lock, as the lock's own record of the data says it (check.json
    `data`): what a channel is bound to, and what rides one and was found in its place (the camera first of all)."""
    data = (check or {}).get('data') or {}
    names = {str(c['to']) for c in (data.get('channels') or {}).values() if isinstance(c, dict) and c.get('to')}
    return names | {str(r['object']) for r in data.get('rides') or [] if isinstance(r, dict) and r.get('object') and r.get('ok') is True}


def held(before, after):
    """A lock made again from the same modules on another version of the data: what of the shot must NOT have changed
    with the data, from the two locks' own reports. Returns the differences as texts ([]: nothing held changed).

    FOLLOWS the data and is not compared with the lock before: the place of what a channel moves or carries (a
    camera that rides a channel included) and the motion steps of what hangs on a channel. The new lock's data rules
    verify them against the NEW data (data_match_ok with its rides, data_sampling_ok), as they verified the lock
    before against the old. Asking them to equal the lock before would refuse every honest change of the data.
    HELD, value for value as the reports have them (no tolerance: the same code wrote both): the length and the
    size of the shot, the shutter and the aperture as they are set, the kind of the camera with its lens and its
    readout, the optics at every frame the lock reports, and the place of a camera that neither rides nor is bound.
    A value neither report has is not compared (the stand-in locks of the tests have none)."""
    a, b = before.get('check') or {}, after.get('check') or {}
    out = []

    def same(what, x, y):
        if x != y:
            out.append('%s is %s, was %s' % (what, json.dumps(y)[:140], json.dumps(x)[:140]))

    def kind(c):
        k = c.get('camera_kind')
        return {x: k.get(x) for x in ('want', 'kind', 'lens', 'roll')} if isinstance(k, dict) else k

    same('the length of the shot', before.get('frames'), after.get('frames'))
    same('the size', a.get('size'), b.get('size'))
    same('the shutter', (a.get('shutter') or {}).get('now'), (b.get('shutter') or {}).get('now'))
    same('the aperture', *({k: (c.get('dof') or {}).get(k) for k in ('use', 'fstop')} for c in (a, b)))
    same('the kind of the camera', kind(a), kind(b))
    pa, pb = a.get('camera_path') or [], b.get('camera_path') or []
    same('the frames the camera is reported at', [r.get('frame') for r in pa], [r.get('frame') for r in pb])
    free = 'CAM_%s' % b.get('shot') not in follows(b)
    for ra, rb in zip(pa, pb):
        for key in ('lens', 'projection', 'readout') + (('location',) if free else ()):
            same('the camera\'s %s at frame %s%s' % (key, rb.get('frame'), ' (it rides no channel)' if key == 'location' else ''), ra.get(key), rb.get(key))
    return out


def kinds(run, names):
    """The stale results by what has to happen to them: a lock or a finish is made again by its own program
    (derived); a session's work was written or judged against the old version (it is not repeated: the keep rule of
    the round covers it, or it is said)."""
    out = dict(locks=[], finishes=[], other_tasks=[], sessions=[])
    for name in names:
        kind = (lib.read_json(Path(run) / 'tasks' / (name + '.json')) or {}).get('kind')
        key = 'locks' if name.startswith('lock_') else 'finishes' if name.startswith('lk_') else 'other_tasks' if kind == 'cmd' else 'sessions'
        out[key].append(name)
    return out


def took(run, name):
    """The minutes a task of this run took, or None."""
    rec = lib.read_json(Path(run) / 'q' / 'done' / (name + '.json')) or {}
    if isinstance(rec.get('start'), (int, float)) and isinstance(rec.get('end'), (int, float)) and rec['end'] >= rec['start']:
        return (rec['end'] - rec['start']) / 60.0
    return None


def estimate(run, cfg, locks, seats=0):
    """What a reopen round of the data would cost in this scene, in minutes of the scene's clock: measured in this
    run where it was (the simulation session, the run of its program, the locks that are stale), else the clocks
    of the config. after_farm: what comes on top when the farm has run (frames, sound, film again). seats: the
    sessions that would look at the findings again."""
    run = Path(run)
    choice = (lib.read_json(run / 'data' / 'choice.json') or {}).get('chosen') or ''
    tag = choice[4:] if choice.startswith('sim_') else None
    parts, basis = {}, {}
    for key, name, clock in (('session', choice, cfg.get('sim_min')), ('program_run', 'simrun_%s' % tag if tag else '', cfg.get('sim_run_min'))):
        got = took(run, name) if name else None
        parts[key], basis[key] = round(got if got is not None else float(clock or 0), 1), 'measured' if got is not None else 'config clock'
    times = [took(run, n) for n in locks]
    parts['locks'] = round(max([t for t in times if t is not None], default=float(cfg.get('lock_min') or 0)), 1) if locks else 0.0
    basis['locks'] = 'measured' if locks and all(t is not None for t in times) else 'config clock'
    parts['seats'], basis['seats'] = float(cfg.get('judge_min') or 0), 'config clock'
    if locks and (asks(cfg) or not on(cfg)):        # the authors of the modules that are locked again, asked again side by side
        parts['authors_asked'], basis['authors_asked'] = float(ask_min(cfg)), 'config clock'
    ends = {n: lib.read_json(run / 'stage' / (n + '.json'), {}) or {} for n in ('6-farm', '7-film')}
    after = None
    if ends['6-farm'].get('_start') and ends['7-film'].get('_end'):
        after = round((ends['7-film']['_end'] - ends['6-farm']['_start']) / 60.0, 1)
    return dict(minutes=round(sum(parts.values()), 1), parts=parts, basis=basis, after_farm_minutes=after,
                sessions=1 + seats + (len(locks) if asks(cfg) or not on(cfg) else 0),
                note='one writer session, one seat per finding and raiser and (reopen_ask) one author session per shot that is locked again, of at most '
                     '%s minutes, side by side (with the dependency record, config deps: one more for every other author it names, not counted '
                     'here); the locks run side by side, without a session. A finding that was not said of the version that goes on is first asked of it '
                     '(its seats once more, judge_min minutes), and a finding they did not find there is put to them again on the new lock of a round that '
                     'another finding ordered (the same): not counted here' % ask_min(cfg))


class Reopen:
    def __init__(self, ns, seats):
        self.ns, self.run, self.cfg, self.set = ns, ns['RUN'], ns['CFG'], ns['SET']
        self.folder = self.run / 'reopen'
        self.path = self.run / 'stage' / (STAGE + '.json')
        self.o = seats                              # an owner_stage.Owner of its own: its seats and its waiting, with this stage's clock
        self.result = None
        self.rows = None                            # what stays open upstream, as report() found it (counted)
        self.items = []                             # the order as collect() froze it (stage)

    def on(self):
        return on(self.cfg)

    def require(self, ok, what):
        if not ok:
            raise self.ns['Refused'](what)

    # ------------------------------------------------------------ the stage
    def modules(self, sid):
        return self.ns['shot_modules'](self.current[sid]['name'], sid)

    def want(self, sid, folder=None):
        return owner.dependencies(self.ns['lock_files'](sid, self.modules(sid), folder=folder))

    def collect(self):
        """The order, taken once: the open items whose reach a round can reopen, each with what the check of its
        label said (labels(): one call per shot, on the lock of the version the label was written about), and the
        items a check left for the lane with its reach (raised())."""
        rows, res = [], {}
        late = sorted((it for it in closure.items(self.run, state='left') if raised(it)), key=lambda x: x['id'])
        for it in closure.open_items(self.run) + late:
            sid = it.get('shot')
            mine = bool(levels(it)) and set(levels(it)) <= set(OPEN)      # (a check that named two levels: no round changes two lanes together)
            if mine and it.get('reach_by') not in (None, 'author'):      # raised by a check with its reach: no label to ask about
                if sid is None or sid in self.current:       # (without a shot: a check of the data itself, it belongs to every shot that goes on)
                    rows.append(self.door(dict(it, reopen_label=label(None, it['id'], self.cfg, it))))
                continue
            if mine and sid in self.current:
                if sid not in res:
                    ver = it.get('version') or self.first[sid]['name']
                    res[sid] = labels(self.run, self.cfg, sid, self.ns['S'] / ('lock_' + ver) / 'work' / 'out')
                rows.append(self.door(dict(it, reopen_label=label(res[sid], it['id'], self.cfg, it))))
        return self.seen(rows)

    def sighting(self, it):
        """What the records say of one item that would be ordered, and of the version of its shot that goes on:
        dict(on: that version, of: the version the item was said of (said_of), how, ...).
          how `said of it`    the reach was said of the version that goes on: `seen` True, ordered as it stands
          how `no shot`       a rule raised it on the data itself (label()): the data in use is what goes on
          how `the data`      a rule that reads the data alone raised it and names no version: the same
          how `record`        it carries the answer of seats who were shown the version that goes on
                              (answered()): `outcome` is theirs, and nothing more is asked. A record that names
                              the file it was asked of (`pin`) is such an answer only where the lock's own check
                              states that file (pin_of): one about another file is none. And it is such an
                              answer, whatever it says, only where its votes name JUDGING SEATS OF THE RUN that
                              were started and ended, one for each vote (record_lack: the run's own records of
                              every name): a record that names nobody of the run closes nothing, orders
                              nothing and leaves nothing unasked: `ask` (the record stays beside for the
                              reader, `unseated`: its outcome, its names, and which of them is no seat). A `cured` is such
                              an answer only where every vote has a name of its own and says cured itself (it
                              closes the item, and a closing holds its answer rows: vote_rows); one that names
                              nobody, or whose votes do not all say so, is no answer. And it closes only where
                              its seats are as many as the first question takes (first_number): a whole `cured`
                              of fewer seats is NOT ENOUGH and its names are not counted: `ask` (the stage asks
                              its own seats, the full number; the record stays beside for the reader, `short`).
                              A record that does not say `cured` ORDERS BY ITS VOTES: one vote that says
                              still there or worse is a sighting, whatever the record's own outcome
                              (`record_outcome` keeps that where it says less; `saw`, `cannot_tell`: who)
          how `ask`           it was said of another version, whose lock is there to be shown: to be asked
          how `not asked`     nobody can be asked (`ground`): `rule`, a rule raised it on another version of the
                              shot (the program that makes the rule again answers for a trial version of the
                              data, not for the version in use); `neither`, the item names no version at all;
                              `no lock`, the lock of the version it was said of is not there to be shown"""
        sid, said = it.get('shot'), said_of(it)
        if sid is None:
            return dict(on=None, of=said, how='no shot', seen=True, why='it names no shot: the check that raised it read the data in use, which is what goes on')
        on = self.current[sid]['name']
        out = dict(on=on, of=said)
        if said == on:
            return dict(out, how='said of it', seen=True, why='it was said of %s, the version of %s that goes on' % (on, sid))
        if it['reopen_label'].get('verify') == 'check':
            if said is None and reads_data(it):
                return dict(out, how='the data', seen=True, why='the check that raised it reads the data alone and names no version of %s: the data in use is what goes on' % sid)
            return dict(out, how='not asked', ground='rule', seen=False,
                        why='the check that raised it %s, and %s goes on; the program that makes that check again answers for a trial version of the data, '
                            'not for the version in use' % ('was made on %s' % said if said else 'does not say which version of %s it was made on' % sid, on))
        rec = answered(it, on)
        if rec and rec.get('pin') and pin_of(self.current[sid]) and rec['pin'] != pin_of(self.current[sid]):
            rec = None                              # (the record of the question names another saved file than the lock's own check: no answer about what goes on, as in credit)
        votes = [v for v in (rec or {}).get('votes') or [] if isinstance(v, dict)]
        names, rows, whole = vote_rows(rec)
        # A `cured` closes the item (settle): it is read only where every vote has a name of its own and says cured itself, as
        # the credit step reads such a record (credit). A `cured` that names nobody, one name twice, or whose own votes do not
        # all say so, is no answer: the seats are asked, as if the item carried none
        need, short = first_number(self.cfg), ''
        # A record is taken in place of the stage's own question only where it names JUDGING SEATS OF THE RUN that started and ended (record_lack: the
        # run's own records of each name, never the shape of a name). One that names nobody of the run, whatever it says, is NO ANSWER: it closes
        # nothing, orders nothing and leaves nothing unasked. The stage asks its own seats, the full number, and the record stays beside (`unseated`)
        lack = record_lack(self.run, rec) if rec and (rec['outcome'] != 'cured' or whole) else None
        if lack:
            out['unseated'] = dict(record='verify', outcome=rec['outcome'], by=names, votes=rows, why=lack, question=rec.get('question'), **({'pin': rec['pin']} if rec.get('pin') else {}))
            short = 'it carries the answer %s about %s under the names %s, and %s: that is no answer of a seat of this run; no seat of the stage could be asked: ' % (
                rec['outcome'], on, ', '.join(names) or 'of nobody', lack)
        elif rec and rec['outcome'] == 'cured' and whole and len(names) < need:
            # A whole `cured` of FEWER SEATS than the first question takes is NOT ENOUGH, and its names are NOT COUNTED: the stage asks its own
            # seats, the full number, and closes only on those (seen). A closing names either a record's seats, all of them, or the sessions
            # the stage asked, never a mix: the ledger's other package reads a closing that names some seats of the record the item carries
            # and others beside them as no closing (checks/closing.py). The record stays beside, for the reader (`short`). Where nobody can
            # be asked, the item is left, and says this
            out['short'] = dict(record='verify', by=names, votes=rows, need=need, question=rec.get('question'), **({'pin': rec['pin']} if rec.get('pin') else {}))
            short = 'it carries the answer cured of %s about %s (%s), and the first question closes a finding only on %d seats; no seat of the stage could be asked: ' % (
                seats_said(rows, self.cfg), on, ', '.join(names), need)
        elif rec and (rec['outcome'] != 'cured' or whole):
            # (the outcome alone says what was answered: that seats were asked orders nothing. `votes`: the record's votes, restated)
            # THE ORDERING READS THE VOTES: a seat that says still there or worse saw the finding in the version that goes on, and
            # that is ground enough for a round, whatever the other seats say and whatever the record makes of them together
            there = [r['answer'] for r in rows if r['answer'] in THERE]
            outcome = rec['outcome'] if rec['outcome'] in THERE + ('cured',) or not there else 'worse' if 'worse' in there else 'still there'
            return dict(out, how='record', outcome=outcome, seen=outcome in THERE, record='verify',
                        reason=str(rec.get('why') or '; '.join('%s: %s' % (v.get('name'), v.get('reason')) for v in votes if v.get('reason')) or '')[:600],
                        by=names, votes=rows, question=rec.get('question'), **({'pin': rec['pin']} if rec.get('pin') else {}),
                        saw=[r['session'] for r in rows if r['answer'] in THERE], cannot_tell=[r['session'] for r in rows if r['answer'] not in THERE + ('cured',)],
                        **({'record_outcome': rec['outcome']} if outcome != rec['outcome'] else {}),
                        why='the seats that were asked of %s, the version that goes on, answered: %s%s' % (
                            on, outcome, '' if outcome == rec['outcome'] else ' (the record itself says %s; a seat of it saw the finding there)' % rec['outcome']))
        if said is None:
            return dict(out, how='not asked', ground='neither', seen=False,
                        why=short + 'the item does not say which version of %s it, or its reach, was said of; %s goes on, and there is no view of the finding in '
                                    'another version to put beside it' % (sid, on))
        try:
            e = self.ns['locked'](said, sid)
        except Exception as exc:                    # (a name that is no version of this shot)
            e = dict(valid=False, error=repr(exc))
        if not e.get('valid'):
            return dict(out, how='not asked', ground='no lock', seen=False,
                        why=short + 'it was said of %s, and %s goes on; the lock of %s is not there to be shown beside it' % (said, on, said))
        return dict(out, how='ask', lock=e)

    def seen(self, rows):
        """A round changes locked data. It is ordered only for a finding SEEN IN THE VERSION THAT GOES ON: every
        item the door would order is held against the version of its shot that goes on (sighting). An item that
        was not said of that version, and carries no answer about it, is asked first: the seats that raised it are
        shown the view of the version it was said of and the same view of the version that goes on, and answer
        the finding's own question (owner_views.checks, judge/OWNER_CHECK.md; tasks reopenseen0_<n>_<i>; the
        pictures in RUN/reopen/seen).
          still there, worse    it is in the film that goes on: ordered. THE ORDERING READS THE VOTES: one
                                seat that says so saw it there, and that is ground enough for a round, whatever
                                the other seats say (one that sees it and one that cannot tell: ordered).
                                `seen.saw`: the seats that saw it; `seen.cannot_tell`: those that gave no answer
                                or could not tell
          cured                 not ordered; it is closed on that answer (settle). THE CLOSING reads the votes
                                too, and is strict: EVERY seat says cured, and they are at least first_number
                                (`closure_drop`, never fewer than two). A finding whose own seats are fewer is
                                put to further seats (further: new sessions under names of their own, the same
                                pairs, the same question; `seen.added`); a whole `cured` record of fewer
                                seats that the item carries is not enough and is not counted (`seen.short`).
                                Fewer valid `cured` answers than that number (a seat that does not answer, one
                                that cannot tell, the clock) close nothing: left, as below. Every answer row
                                says its model, and `seen.seats_said` says in words how many of which models
                                answered (seats of one model are said as that). ONE more case closes nothing: the
                                item carries an answer under the name of the version that goes on that says
                                still there or worse, which the stage did not read as the answer (beside: it
                                is about another saved file, or its own votes do not all say what it says).
                                Then two answers stand under one version name: the item is left, class
                                still, with both named (`seen`: the seats'; `seen.beside`: the record's)
          unverified, no        not ordered: `reopen_label.not_seen` says why, and the item is left with that
          answer, not asked     reason (settle; where the stage's clock ended before a seat answered, it says so)
        Before a seat is started the tree puts the two views side by side itself (owner_views.checks reads the
        bytes of every picture of the finding's own views in both locks, then and there). Where they are ALL the
        same bytes, nobody is asked: what was seen in the version the item was said of is in the version that
        goes on, picture for picture, and the item is ordered on that sighting (`seen.how`: same bytes;
        `sighting`: who saw it, of which version, in which field of the item that is said; `frames`, `view`,
        `compared`). A finding with one picture that differs is asked as above.
        An answer the item carries about the version that goes on (`verify`) is read in the same way and nothing
        more is asked, whatever it says. `reopen_label.seen` keeps the version it was said of, the version it was
        asked of, the answer and who gave it."""
        held = {it['id']: self.sighting(it) for it in rows if it['reopen_label']['order']}
        groups = []                                 # [({shot: the lock of the version said of}, [points])]: one batch per group, one group as a rule
        for n, it in enumerate(rows, 1):
            s = held.get(it['id'])
            if not s or s['how'] != 'ask':
                continue
            sid, e = it['shot'], s.pop('lock')
            p = dict(self.point(n, it), question=FIRST % (s['of'], it['text'], s['on']))
            own = p['seats']
            p['seats'] = further(own, self.cfg)
            p['added'] = [x['name'] for x in p['seats'][len(own):]]
            g = next((g for g in groups if g[0].get(sid, e)['name'] == e['name']), None)
            if g is None:
                groups.append(({}, []))
                g = groups[-1]
            g[0][sid] = e
            g[1].append(p)
        for before, points in groups:
            got = owner_views.checks(self.folder / 'seen', 0, points, before, self.current, self.ns['jprompt'], self.o.ask, prefix=SEEN, same=True)
            late = time.time() >= self.until
            for p in points:
                r, s = got[p['id']], held[p['id']]
                if r.get('same'):                   # every picture of its own views is the same bytes in both versions: the sighting is of this version too
                    place, it = p.get('place') or {}, next(x for x in rows if x['id'] == p['id'])
                    s.update(how=SAME, seen=True, frames=place.get('frames'), view=place.get('view'), sighting=self.sighted(it, p, s['of']),
                             views=r.get('views'),      # what was read: each picture, with the sha256 of its bytes in the lock of `of` (original) and of `on` (trial)
                             compared='the bytes of every picture of this view in the locks of %s and %s, read by this stage when the question was to be asked '
                                      '(owner_views.checks); no record of another stage was taken for it' % (s['of'], s['on']),
                             **({'pin': pin_of(self.current[p['shot']])} if pin_of(self.current[p['shot']]) else {}),
                             why='it was said of %s, and %s goes on: every picture of its own views (%s, frames %s) is the same bytes in both, so what was '
                                 'seen in %s is in the version that goes on; nobody was asked' % (s['of'], s['on'], place.get('view'), place.get('frames'), s['of']))
                    continue
                if late and r['outcome'] == 'unverified' and not any(v.get('answer') for v in r['votes']):      # the stage's clock: no seat was started, or none answered in time
                    r, s['clock'] = dict(r, reason='the clock of the reopen stage ended before a seat answered'), True
                asked = [dict(seat=v['seat'], model=v['model'], session=v['name'], answer=(v.get('answer') or {}).get('outcome')) for v in r['votes']]
                votes, need = asked, first_number(self.cfg)      # (the answers of the sessions this stage asked, and no others)
                saw, cured = [v['session'] for v in asked if v['answer'] in THERE], [v['session'] for v in votes if v['answer'] == 'cured']
                blind = [v['session'] for v in asked if v['answer'] not in THERE + ('cured',)]
                # THE CLOSING, the one place: every answer says cured, and the seats that say so are at least first_number
                closes = not saw and len(cured) == len(votes) and len(set(cured)) >= need
                # THE ORDERING reads the votes: any seat that saw it there (owner_views.checks keeps the worst answer for the owner
                # round and for a round's own check, where `unverified` ranks above `still there`: that list is not this decision)
                outcome = ('worse' if 'worse' in [v['answer'] for v in asked] else 'still there') if saw else 'cured' if closes else 'unverified'
                reason = (next((v['answer'].get('reason') for v in r['votes'] if (v.get('answer') or {}).get('outcome') == outcome), None) if saw else
                          r.get('reason') if closes or not cured else
                          '%d of the %d answers say cured (%s), and the first question closes a finding only where every seat says so and they are at least %d%s' % (
                              len(cured), len(votes), ', '.join(cured), need, '' if r['outcome'] == 'cured' else '; ' + str(r.get('reason') or 'no answer')))
                who = '; '.join(x for x in ('%s saw it there' % ', '.join(saw) if saw else '', '%s could not tell or gave no answer' % ', '.join(blind) if blind else '') if x)
                s.update(how='asked', outcome=outcome, seen=bool(saw), reason=str(reason or '')[:600], question=p['question'],
                         frames=(p.get('place') or {}).get('frames'), view=(p.get('place') or {}).get('view'), by=[v['session'] for v in votes],
                         **({'pin': pin_of(self.current[p['shot']])} if pin_of(self.current[p['shot']]) else {}),
                         votes=votes, need=need, added=p['added'], saw=saw, cannot_tell=blind, seats_said=seats_said(votes, self.cfg),
                         why='asked of %s, the version that goes on, before a round was ordered (it was said of %s): %s%s' % (
                             s['on'], s['of'], outcome, ' (%s)' % who if who and outcome != 'cured' else ''))
                two = beside(next(x for x in rows if x['id'] == p['id']), s['on'], pin_of(self.current[p['shot']])) if closes else None
                if two:                             # (two answers under one version name: the seats' `cured` closes nothing, and no round is ordered)
                    s['beside'] = two
        out = []
        for it in rows:
            lab, s = it['reopen_label'], held.get(it['id'])
            if s is None:
                out.append(it)
            elif s['seen']:
                out.append(dict(it, reopen_label=dict(lab, seen=s)))
            elif s.get('outcome') == 'cured' and not s.get('beside'):
                out.append(dict(it, reopen_label=dict(lab, order=False, seen=s)))
            else:
                why = (BESIDE % (s['on'], ', '.join(s.get('by') or ()) or 'no seat named', ', '.join(s['beside']['says']), s['beside']['why']) if s.get('beside') else
                       'unverified on %s%s' % (s['on'], ': ' + s['reason'] if s.get('reason') else '') if s.get('outcome') else s['why'])
                out.append(dict(it, reopen_label=dict(lab, order=False, seen=s, not_seen=why)))
        return out

    def sighted(self, it, p, of):
        """Who saw a finding in the version `of`, as the item itself says it: the seat that was shown that version
        when the reach was said (`reach_of`: the seat of the label's check, else who gave the reach), or the seats
        that raised the finding on it (`version`: the item's own seats, else its source)."""
        lab = it['reopen_label']
        if it.get('reach_of') == of:
            by = [str(x) for x in (lab.get('seat'), it.get('reach_by')) if x][:1]
            return dict(version=of, field='reach_of', by=by, source=it.get('source'))
        seats = [str(x['name']) for x in it.get('seats') or [] if isinstance(x, dict) and x.get('name')] or \
                [x['name'] for x in p['seats'] if (self.run / 'tasks' / (x['name'] + '.json')).exists()]
        return dict(version=of, field='version', by=seats or [str(it.get('source'))], source=it.get('source'))

    def watch(self, rnd, after):
        """A finding the seats did not find in the version that goes on (seen: cured) was closed on that answer, and
        no round was ordered for it. A round that another finding ordered locks its shot again: the new lock is
        another picture, and that answer does not speak of it. Before such a round is kept the same seats are
        shown the view of the version the finding was found in (where its lock is not there: of the version in
        which they did not find it) beside the same view of the new lock, and are asked whether the trial view
        shows it cured (owner_views.checks; tasks reopenwatch<round>_<n>_<i>; the pictures with the round's).
        after: the new locks of the trial. {id: the seats' record, with `question`, `before`, `found_in`, `frames`,
        `view`} for every such finding of a shot in `after`; anything but cured, and the round is not kept (trial).
        One case is no answer and no ground against the round: the view is the same bytes in the new lock as in
        the version in which the seats did not find it (`same`, with `found_in` False): the round did not change
        what the finding shows. The same bytes as the version it WAS found in (`found_in` True) is the finding
        back.
        Where the seats were asked and were shown the version the finding was found in (`found_in` True), the
        record says beside their answer what the finding's views show in the new lock beside the lock THAT GOES
        ON, by the bytes (`goes_on`: same_as): the same bytes there, and their answer is an answer about the
        pictures the first question was answered about (settle, against)."""
        groups, asked = [], {}
        for n, it in enumerate(self.items, 1):
            lab, sid = it['reopen_label'], it.get('shot')
            s = lab.get('seen') or {}
            if lab['order'] or s.get('outcome') != 'cured' or s.get('beside') or sid not in after:
                continue
            try:
                e = self.ns['locked'](s['of'], sid) if s.get('of') else None
            except Exception:                       # (a name that is no version of this shot)
                e = None
            e, what = (e, 'the version it was found in') if e and e.get('valid') else (self.first[sid], 'a later version, in which its seats did not find it any more')
            p = asked[it['id']] = dict(self.point(n, it), question=BACK % (it['text'], e['name'], what, after[sid]['name']), before=e['name'],
                                       found_in=e is not self.first[sid])
            same = [dict(name=v['seat'], model=v['model']) for v in s.get('votes') or [] if isinstance(v, dict) and v.get('seat') and v.get('model')]
            p['seats'] = same or p['seats']         # (the SAME seats: those the first question was put to, the added ones with the finding's own)
            g = next((g for g in groups if g[0].get(sid, e)['name'] == e['name']), None)
            if g is None:
                groups.append(({}, []))
                g = groups[-1]
            g[0][sid] = e
            g[1].append(p)
        out = {}
        for before, points in groups:
            got = owner_views.checks(self.folder / ('r%d' % rnd), rnd, points, before, after, self.ns['jprompt'], self.o.ask, prefix=WATCH, same=True)
            for p in points:
                out[p['id']] = dict(got[p['id']], shot=p['shot'], question=p['question'], before=p['before'], found_in=p['found_in'],
                                    frames=(p.get('place') or {}).get('frames'), view=(p.get('place') or {}).get('view'))
                if p['found_in'] and got[p['id']].get('votes'):     # they were asked, and shown another version than the one that goes on
                    out[p['id']]['goes_on'] = self.same_as(rnd, p, after[p['shot']])
        return out

    def same_as(self, rnd, p, new):
        """What a watched finding shows in the round's new lock beside the lock THAT GOES ON (the one the first
        question was asked of), by the bytes: every picture of the finding's views (the place and, where it has
        one, its strip) is read of both locks, as the base's check of a pair reads them (owner_views.picture; a
        view that is a cut is cut under r<round>/goes<round>/point<n>/). dict(version: the lock that goes on,
        trial: the new lock, same: True where every picture is the same bytes in both, False where one differs,
        None where they could not be read of both (`why`), views: [dict(view, source, frames, box where the view
        is a cut, goes_on, trial: the sha256 of the bytes that were read of each lock)])."""
        first, place = self.first[p['shot']], p.get('place')
        out = dict(version=first['name'], trial=new['name'], same=None, views=[])
        dest = self.folder / ('r%d' % rnd) / ('goes%d' % rnd) / ('point%d' % p['n'])
        try:
            for tag, view in [('', place)] + ([('_strip', place['strip'])] if 'strip' in place else []):
                a, b = (owner_views.picture(view, lock, dest / (name + tag + '.png')).read_bytes() for lock, name in ((first, 'goes_on'), (new, 'trial')))
                out['views'].append(dict({k: view[k] for k in ('view', 'source', 'frames', 'box') if k in view},
                                         goes_on=hashlib.sha256(a).hexdigest(), trial=hashlib.sha256(b).hexdigest()))
        except (OSError, ValueError, KeyError, TypeError) as e:
            return dict(out, views=[], why=str(e) or 'the views could not be read of both locks')
        return dict(out, same=all(v['goes_on'] == v['trial'] for v in out['views']))

    def against(self, fid, seen, trials):
        """A finding the first question would close (its seats, shown the version that goes on, said cured) of
        which a ROUND holds another answer about THE SAME PICTURES: a round that another finding ordered locked
        its shot again, every picture of the finding's views is the same bytes in that new lock as in the lock
        that goes on (the round's record, `watch.<item>.goes_on`: same, and of the version the first question was
        asked of), and of the seats the watch asked there one at least, by a valid answer, said `still there` or
        `worse`. Read by the VOTES, not by the worst answer of the row: any seat that saw it there (it errs to
        open). None where no round holds that. Else what settle writes beside the first answer
        (`reopen_label.seen.against`): the round and its record, the new lock the seats were shown (`asked_of`),
        the lock that holds the same bytes and goes on (`same_bytes_as`), the version shown beside (`before`),
        the views with both digests, every vote of the watch, and who saw it there (`by`, `saw`)."""
        for t in trials:
            w = (t.get('watch') or {}).get(fid)
            w = w if isinstance(w, dict) else {}
            g = w.get('goes_on') if isinstance(w.get('goes_on'), dict) else {}
            votes = [v for v in w.get('votes') or [] if isinstance(v, dict)]
            saw = [v for v in votes if isinstance(v.get('answer'), dict) and v['answer'].get('outcome') in ('still there', 'worse')]
            if g.get('same') is True and g.get('views') and g.get('version') == seen.get('on') and saw:
                return dict(round=t['round'], record='reopen/r%d/round.json' % t['round'], asked_of=g.get('trial'), same_bytes_as=g['version'], before=w.get('before'),
                            question=w.get('question'), frames=w.get('frames'), view=w.get('view'), views=g['views'],
                            votes=[dict(seat=v.get('seat'), model=v.get('model'), session=v.get('name'), answer=(v.get('answer') or {}).get('outcome')) for v in votes],
                            by=[v.get('name') for v in saw], saw=sorted({v['answer']['outcome'] for v in saw}))
        return None

    def checkable(self, it):
        """Can the cure of this item be checked on a trial version, before a round is kept? None: yes. Else the
        reason in words. An item goes into the order of a round only with such a check (door): a round that is
        ordered for an item nothing can check ends unverified, is not kept, and takes with it the cure of every
        other item of its order.
          a rule shows its cure         the program that makes that check again on a trial version (rechecks)
          seats are asked (a finding    the same view of the lock that goes on and of the new lock, side by side
          of a review, a look, a seat)  (owner_views.checks: a matching pair of locks): the finding must have a
                                        place in a view the lock that goes on holds (point). A finding of a stage
                                        whose pictures are not a lock's (the check of a preview, a frame outside
                                        the samples of every view) has none."""
        lab = it['reopen_label']
        if lab.get('verify') == 'check':
            return None if rechecks(it) is not None else 'this tree has no program that makes the check that raised it again on a trial version'
        sid = it.get('shot')
        if sid not in self.current:
            return 'it names no shot that goes on: there is no lock whose view a seat could be shown'
        p = self.point(0, it)
        if p.get('blocked'):
            return 'the seats are shown the same view of the lock before and of the new lock, and %s, the lock that goes on, holds no view of this finding (%s)' % (
                self.current[sid]['name'], p['blocked'])
        return None

    def door(self, it):
        """An item whose label would order a round is ordered only where its check can be made on a trial version
        (checkable). Otherwise it is not ordered: `reopen_label.no_check` says why, the item is left with that
        reason (settle), and the round goes on for the other items."""
        lab = it['reopen_label']
        why = self.checkable(it) if lab['order'] else None
        return it if why is None else dict(it, reopen_label=dict(lab, order=False, no_check=why))

    def point(self, n, it, lock=None, ver=None):
        """What the seats are asked about one finding, and where: a view of the lock that shows the motion over time
        (lock: the lock that goes on, unless one is given; ver: the version whose reviewers are the seats)."""
        sid = it.get('shot')
        if (it.get('reopen_label') or {}).get('verify') == 'check':     # a rule shows its cure: the check that raised it is made again on the trial version (recheck)
            return dict(n=n, id=it['id'], shot=sid, version=it.get('version'), text=it['text'], seats=[], again=True,
                        item={k: v for k, v in it.items() if k not in ('reopen_label', 'history')}, question='the check that raised it, made again')
        lock, ver = lock or self.current[sid], it.get('version') or ver or self.first[sid]['name']
        seats = it.get('seats') or [dict(name=pre + ver, model=model) for pre, model in (('ck_', 'codex'), ('ckf_', 'claude'))
                                    if (self.run / 'tasks' / (pre + ver + '.json')).exists()]
        p = dict(n=n, id=it['id'], shot=sid, version=it.get('version'), text=it['text'],
                 seats=seats or [dict(name='review', model=closure.seat_model(self.cfg))],
                 question=it.get('question') or 'A reviewer of this shot found: "%s" The motion was changed to cure it. '
                                                'Does the trial view show it cured?' % it['text'])
        try:
            p['place'] = owner_views.locate(self.run, it, lock, it.get('view') or ('reel/sheet.jpg' if lock.get('reel') else 'strip.png'))
        except (OSError, ValueError, KeyError, TypeError) as e:
            p['blocked'] = str(e) or 'no view of this finding in the lock'
        return p

    def request(self, name, rnd, todo, trials):
        """The one session that changes the locked result: the simulation, started from the version in use."""
        ns, sim = self.ns, self.ns['SIM']
        files = list(sim.start_files())
        lines = ['# Round %d of %d: what the reviewers found in the motion' % (rnd, self.cfg['reopen_rounds']), '']
        for sid in sorted(set(self.current) if [p for p in todo if not p['shot']] else {p['shot'] for p in todo}):
            ck = Path(self.current[sid]['dir']) / 'check'
            files += [(ck / f, 'proof/%s/%s' % (sid, f)) for f in ('strip.png', 'mid_small.jpg') if (ck / f).is_file()]
            files += [(p, 'proof/%s/%s' % (sid, rel.split('/', 1)[1])) for p, rel in take.proof_files(self.current[sid]['dir'])]
        for p in todo:
            lines += ['## %s (%s)' % (p['id'], 'shot %s' % p['shot'] if p['shot'] else 'the data itself: every shot'), p['text']]
            if p.get('place'):
                lines.append('Seen in %s, frames %s.' % (p['place']['view'], p['place']['frames']))
            for t in trials:
                check = t.get('checks', {}).get(p['id'])
                if check:
                    lines.append('Round %d, %s. %s' % (t['round'], check['outcome'], check['reason']))
                    if t.get('back'):               # cured, and the round was not kept all the same
                        lines.append('Round %d was not kept: %s.' % (t['round'], t['why']))
                elif t.get('why'):
                    lines.append('Round %d was not kept: %s.' % (t['round'], t['why']))
            lines.append('')
        orders = self.folder / ('r%d' % rnd) / 'ORDERS.md'
        orders.parent.mkdir(parents=True, exist_ok=True)
        orders.write_text('\n'.join(lines) + '\n')
        files.append((orders, 'ORDERS.md'))
        text = ns['scene']() + ns['role']('SIM_REOPEN.md', SIM_MIN=self.cfg['sim_min'], TAG=name[4:], SIM_RUN_S=sim.each(),
                                          ROUND=rnd, ROUNDS=self.cfg['reopen_rounds'])
        d = ns['session'](name, text, 'sim ' + name[4:], files=files)
        ns['prod'](name, d, self.cfg['sim_min'], plain=True, bounded=True, submit_before=self.until)

    def admit(self, name, rnd):
        """The lane's own admission of what the session handed in: dict(ok, why, pin, run)."""
        sim = self.ns['SIM']
        d = self.ns['S'] / name
        out = d / 'work' / 'out'
        if not evidence.admit(d):
            return dict(ok=False, why='the session did not end well')
        if not lib.compiles(out / simlane.PROGRAM):
            return dict(ok=False, why='it left no out/%s that compiles' % simlane.PROGRAM)
        # the notes of the version in use came with the start files (out/data/NOTES.md): they are the lane's own word on a
        # version, not something a program gives; the new version gets the notes of this session (Sim.stage_version)
        handed = {k: v for k, v in simlane.pinmap(out).items() if k != 'data/' + simlane.NOTES}
        tag = 're%d' % rnd
        try:
            run = sim.rerun(tag, out, submit_before=self.until)
        except lib.StartBusy:
            return dict(ok=False, why='out of time for the scheduler\'s run of the program')
        if not self.o.done('simrun_' + tag):
            return dict(ok=False, why='the scheduler\'s run of the program did not end by the deadline')
        v = sim.verdict(run, handed)
        return dict(v, run=str(run / 'work' / 'out'), notes=str(out / 'SIM_NOTES.md'))

    def viewers(self, version):
        """With the dependency record (common/deps.py, config deps): the authors below the shots that go on who
        wrote with the version in use in view, for the change this trial makes (deps.invalid for the parts that
        differ, deps.to_verify: what a program can say of each author's programs). An author the data itself is
        made of (the simulation's own sessions) is not among them: the new version replaces that work. Before a
        round is kept the record has no later version of the data; this is the question put to the change that
        is about to be made, and the gate before the farm puts the record's answer after it beside it (gate.json
        `to_ask`).
        Only an author whose result GOES ON is asked: a result the film is made of or one that checked those,
        the author of the module of a shot that goes on, and an author from whose work such a module descends.
        An author whose result was only shown to a session (a candidate that was not elected, a fix that was not
        kept, and what judged them) is not asked, is no finding and no reason not to keep a round: `shown_only`.
        WHO goes on, and as what, is the record's to say (`reading`):
          record   the dependency module says it itself: deps.to_ask(roots, change=) names the authors with `use`
                   film, gate, film? (its work goes on in its own right) or origin (`origin_of`: the author that
                   goes on and whose work descends from it; deps.origins). An author it does not name is not
                   asked; one it does not name although it is sure of it and does not call it `shown` is
                   unexplained (ask(): the round is refused). Where it cannot name anybody (it knows nothing of
                   the shots that go on: ValueError) the round is refused with its sentence (`refused`)
          walk     a dependency module without that field: this stage's own walk over the record's links
                   (origins()) and the `use` of deps.invalid
        The KIND of an asked author (ask(): module, work): an origin is asked about the module of the shot of
        the author it is the origin of; an author with use film, gate or film? is asked about its own work,
        unless its work is a file of a shot's lock and of nothing else that lock took: the record says through
        what the film is made of the work (`ways` of the row, deps.ways: module, set, other, each with the lock
        and the shot; only `module`: the module of those shots; the row of the asked author keeps the list).
        A row without that field (use gate; a module of an earlier form) is read by this stage's walk over the
        record's links (origins()), and the asked author's row says so (`kind_by`: walk).
        (deps, the parts that change, [rows of deps.to_verify], the graph, shown_only: [result ids],
         {result: use}, {result: dict(kind, shots | origin_of, ways | kind_by)}, reading, refused); None
        without the record."""
        deps = record()
        if deps is None or not deps.on(self.cfg):
            return None
        if getattr(self, 'viewed', (None, None))[0] == str(version):      # (asked once per trial: before the locks, and again after them)
            return self.viewed[1]
        g = deps.graph(self.run)
        parts = deps.changed((g.current('data') or {}).get('parts') or {}, deps.data_parts(version)[0])
        going = roots(self.current)
        below, todo = set(), list(going)
        while todo:
            rec = g.current(todo.pop())
            if rec and rec['id'] not in below:
                below.add(rec['id'])
                todo += [e['id'] for e in rec['from']]
        made = {i for i, tier in deps.material(g, ['data']).items() if tier == 0}
        mods = {'task:' + self.module_author(sid, e['name']): sid for sid, e in self.current.items()}
        chain, kinds, refused = self.origins(g), {}, None
        if says_who(deps):
            reading, named = 'record', {}
            try:
                for r in deps.to_ask(g, going, change={'data': parts}):
                    named.setdefault(r['result'], r)
                rows = [r for r in deps.invalid(g, {'data': parts}, roots=going) if r['state'] == 'in view' and r['result'] in below and r['result'] not in made]
            except ValueError as e:                 # the record knows nothing of the shots that go on: no list is an answer
                rows, refused = [], str(e)
            aside = sorted(r['result'] for r in rows if r['result'] not in named and r['result'] not in mods and r.get('use') == 'shown')
            for r in rows:
                n = named.get(r['result'])
                if n is None:
                    continue
                top, ws = mods.get(n.get('origin_of')), n.get('ways')
                if n['use'] == 'origin':
                    kinds[r['result']] = dict(kind='module', shots=[top]) if top else dict(kind='work', origin_of=n.get('origin_of'))
                elif isinstance(ws, list):          # the record says through what the film is made of this work (deps.ways): nothing is walked here
                    only = bool(ws) and all(w.get('kind') == 'module' and w.get('shot') in self.current for w in ws)
                    kinds[r['result']] = dict(kind='module', shots=sorted({w['shot'] for w in ws}), ways=ws) if only else dict(kind='work', ways=ws)
                else:                               # a row without that field (use gate; a module of an earlier form): this stage's walk over the links
                    kinds[r['result']] = dict(dict(kind='module', shots=chain[r['result']]) if chain.get(r['result']) else dict(kind='work'), kind_by='walk')
            uses = {r['result']: (named[r['result']]['use'] if r['result'] in named else r.get('use')) for r in rows}
        else:
            reading = 'walk'
            rows = [r for r in deps.invalid(g, {'data': parts}) if r['state'] == 'in view' and r['result'] in below and r['result'] not in made]
            aside = sorted(r['result'] for r in rows if r.get('use') == 'shown' and r['result'] not in chain and r['result'] not in mods)
            for r in rows:
                if chain.get(r['result']):
                    kinds[r['result']] = dict(kind='module', shots=chain[r['result']], kind_by='walk')
                elif r.get('use') in GOES:
                    kinds[r['result']] = dict(kind='work', kind_by='walk')
            uses = {r['result']: ('origin' if chain.get(r['result']) and r.get('use') not in GOES else r.get('use')) for r in rows}
        rows = [r for r in rows if r['result'] not in aside]
        self.viewed = (str(version), (deps, parts, deps.to_verify(self.run, g, rows), g, aside, uses, kinds, reading, refused))
        return self.viewed[1]

    def origins(self, g):
        """Whose work the module of a shot that goes on descends from, as the dependency record says it:
        {result id: [shots]}. The lock of the version that goes on took files of an author's work; that author was
        given files of another author's work; and so on: the results of class `authored` that the lock reaches
        through authors' results alone, by links the record is sure of (SURE: not one assumed from a name or from
        the order of events). The kind of an author is read here and nowhere else: never from a session's name.
        An author whose work also lies behind anything else the lock took (a folder the scheduler holds: the set,
        the plan; the data; a link the record only assumes) is not among them: that work goes on in its own right
        (ask(): it is asked about its own files)."""
        chain, rest = {}, set()
        for sid, e in sorted(self.current.items()):
            lock = g.current('lock:' + e['name']) or {}
            todo, aside = list(lock.get('from') or []), []
            while todo:
                x = todo.pop()
                rec = g.current(x['id'])
                if rec is not None and rec.get('class') == 'authored' and x.get('basis') in SURE:
                    if sid not in chain.setdefault(rec['id'], []):
                        chain[rec['id']].append(sid)
                        todo += [y for y in rec.get('from') or [] if (g.current(y['id']) or {}).get('class') == 'authored']
                elif rec is not None and x in (lock.get('from') or []):
                    aside.append(rec['id'])     # what the lock took besides its authors' files, and everything behind it
            while aside:
                rid = aside.pop()
                if rid not in rest:
                    rest.add(rid)
                    aside += [y['id'] for y in (g.current(rid) or {}).get('from') or []]
        return {rid: shots for rid, shots in chain.items() if rid not in rest}

    def ask(self, rnd, t, folder, version):
        """Before the locks are made again: every author whose work goes on and who wrote it with the earlier
        version in view is asked again, on the trial version, side by side (one session each, the clock of a fix
        session). What an author read off the data and typed in follows no data, and no rule of a lock measures
        every such value.
          - the author of the module of every shot whose lock took what changed (always, with reopen_ask): it is
            given the module as it goes on, the set with the new version in it, what changed file by file
            (CHANGED.md; the earlier files themselves are not handed on), the order and the notes of the session
            that changed the data. It answers in out/REASK.md: it changed the module (CHANGED:), or nothing in
            the module depends on what changed (NOTHING DEPENDS:)
          - with the dependency record: every other author the record names (viewers()), each in the form its
            KIND asks for, and the kind is read from the record (viewers()), never from a name:
              module   the module of a shot that goes on descends from its work (the candidate a fix was made
                       from). It is asked about the module AS IT GOES ON, with the new version beside it and its
                       own files for reference, and answers NOTHING DEPENDS: or DEPENDS:. It changes nothing: the
                       author of that shot in this round (above) is the one who can write the module again
              work     its work goes on in its own right: the record says that the film is made of it or that
                       it checked a piece of the film (use film, gate, film?: the set, the look, the plan). It is
                       given its own work, the new version and the same texts, and answers NOTHING DEPENDS: or
                       DEPENDS:. This version cannot make such work again inside a round
            An author the record names and neither of the two explains (no way from a lock through authors'
            results, and no use that says its work goes on) is not asked on a guess: nobody is asked, and the
            round is refused with a sentence that names it (the third value: {result: use}).
        A line NOTHING DEPENDS is the author's statement and is recorded as one; it verifies nothing.
        ({shot: dict(task, of, answer: 'changed' | 'nothing depends' | 'depends' | None, statement, modules, why)},
         {result: dict(task, of, result, how, use, kind: 'module' | 'work', shots (kind module), ways (the record's:
                       through what the film is made of the work) | kind_by: 'walk', answer: 'nothing depends'
                       | 'depends' | None, statement, why)}, {result the record does not explain: its use}).
        answer None (reopen_ask off, no time, no session, no line): the work goes on as it is and, in a kept round,
        a finding says so at delivery. answer depends: trial() decides (a shot's module: written again in this
        round or the round is not kept; other work: not kept)."""
        asked, others = {}, {}
        for sid, before in sorted(self.current.items()):
            if self.want(sid, folder) != dependency(before):         # (else: this lock took nothing that changed)
                asked[sid] = dict(task='reask%d_%s' % (rnd, sid), of=before['name'], answer=None)
        view = self.viewers(version)
        mine = {self.module_author(sid, a['of']) for sid, a in asked.items()}
        unknown = {}
        if view and view[8]:                        # the record cannot say whose work goes on: nobody is asked, the round is refused (trial())
            return asked, others, {'-': view[8]}
        for v in view[2] if view else ():
            if v['by'] and v['by'] not in mine and v.get('ask') and v['result'] not in others:
                kind = view[6].get(v['result'])
                if kind is None:                    # neither a module's origin nor work the record says goes on: no kind is guessed
                    unknown[v['result']] = view[5].get(v['result'])
                    continue
                others[v['result']] = dict(task='reask%d_%s' % (rnd, v['by']), of=v['by'], result=v['result'], how=v['how'], answer=None,
                                           use=view[5].get(v['result']), **kind)
        if unknown:                                 # nobody is asked: the round is refused (trial())
            return asked, others, unknown
        todo = [(row, lambda row=row, sid=sid: self.asking(row['task'], sid, rnd, t, folder), lambda row=row, sid=sid: self.answer(sid, dict(row)))
                for sid, row in asked.items()] + \
               [(row, (lambda row=row: self.asking_origin(row, rnd, t, folder, view[0])) if row['kind'] == 'module' else
                 (lambda row=row: self.asking_other(row, rnd, t, version, view[0])), lambda row=row: self.answer_other(dict(row))) for row in others.values()]
        for row, start, _ in todo:
            if not asks(self.cfg):
                row['why'] = 'reopen_ask is off'
            elif time.time() >= self.until and not (self.run / 'tasks' / (row['task'] + '.json')).exists():
                row['why'] = 'out of time'
            else:
                try:
                    start()
                except (lib.NoHome, lib.StartBusy, ValueError) as e:
                    row['why'] = str(e) or 'out of time'
        for row, _, read in todo:
            if row.get('why'):
                continue
            if not self.o.done(row['task']):
                row['why'] = 'its session gave no answer by the deadline'
                continue
            path = self.folder / 'asked' / (row['task'] + '.json')
            path.parent.mkdir(exist_ok=True)
            row.update(once(path, dict(task=row['task'], of=row['of']), read))
        return asked, others, unknown

    def told(self, rnd, t):
        """What an author who is asked again is given to read: what changed (written once per round), the order, the
        notes of the session that changed the data."""
        here = self.folder / ('r%d' % rnd)
        lines = ['# What changed in the data (round %d): version %d -> version %d' % (rnd, t['from']['version'], t['to']['version']), '',
                 'Your work was written for the version before it. File by file:', '']
        lines += difference(self.run / 'data' / 'chosen', self.run / t['to']['folder'], t['changed'])
        (here / 'CHANGED.md').write_text('\n'.join(lines) + '\n')
        return [(q, q.name) for q in (here / 'CHANGED.md', here / 'ORDERS.md', Path(t['admission']['notes'])) if q.is_file()]

    def asking(self, name, sid, rnd, t, folder):
        ns, before = self.ns, self.current[sid]
        files = list(ns['lock_files'](sid, self.modules(sid), folder=folder))
        ck = Path(before['dir']) / 'check'
        files += [(ck / f, 'proof/' + f) for f in ('strip.png', 'mid_small.jpg') if (ck / f).is_file()] + list(take.proof_files(before['dir']))
        files += self.told(rnd, t)
        mins = ask_min(self.cfg)
        text = ns['scene']() + ns['role']('REOPEN_ASK.md', SID=sid, LSID=sid.lower(), ASK_MIN=mins, ROUND=rnd, ROUNDS=self.cfg['reopen_rounds'], OF=before['name'])
        d = ns['session'](name, text, 'reask ' + sid, files=files)
        ns['prod'](name, d, mins, plain=True, bounded=True, submit_before=self.until)

    def own(self, by, deps):
        """What a session made itself, as it handed it in: [(file, 'own/<path>')] of its text files that it was not
        given (by their bytes)."""
        done = lib.read_json(self.run / 'q' / 'done' / (by + '.json')) or {}
        folder = self.run / 's' / by / str(done.get('generation') or 'work') / 'out'
        had = set((lib.read_json(self.run / 's' / by / 'attachments.json') or {}).values())
        own = [q for q in sorted(folder.rglob('*')) if q.is_file() and '__pycache__' not in q.parts and q.suffix in OWN and q.stat().st_size <= 400000] if folder.is_dir() else []
        return [(q, 'own/' + str(q.relative_to(folder))) for q in own if deps.sha(q) not in had][:60]

    def asking_origin(self, row, rnd, t, folder, deps):
        """An author from whose work the module of a shot that goes on descends (kind module): the module as it
        goes on and the set with the new version in it (what the author of the shot in this round is given), the
        pictures of the lock before, its own files for reference (own/), what changed."""
        ns, by, files = self.ns, row['of'], {}
        for sid in row['shots']:
            before = self.current[sid]
            for q, dest in ns['lock_files'](sid, self.modules(sid), folder=folder):
                files.setdefault(dest, q)
            ck = Path(before['dir']) / 'check'
            for q, dest in [(ck / f, 'proof/%s/%s' % (sid, f)) for f in ('strip.png', 'mid_small.jpg') if (ck / f).is_file()]:
                files.setdefault(dest, q)
        for q, dest in self.own(by, deps) + self.told(rnd, t):
            files.setdefault(dest, q)
        mins = ask_min(self.cfg)
        text = ns['scene']() + ns['role']('REOPEN_ASK_ORIGIN.md', OF=by, ASK_MIN=mins, ROUND=rnd, ROUNDS=self.cfg['reopen_rounds'],
                                          SHOTS=', '.join('`%s` (version `%s`, `out/shot_%s.py`)' % (sid, self.current[sid]['name'], sid.lower()) for sid in row['shots']),
                                          BUILD=row['shots'][0])
        d = ns['session'](row['task'], text, 'reask ' + by, files=[(q, dest) for dest, q in files.items()])
        ns['prod'](row['task'], d, mins, plain=True, bounded=True, submit_before=self.until)

    def asking_other(self, row, rnd, t, version, deps):
        """An author of something else than a shot's module (kind work): its own work as it left it (own/: the
        text files it made, not the ones it was given), the new version of the data (now/), what changed."""
        ns, by = self.ns, row['of']
        files = self.own(by, deps)
        files += [(version / k, 'now/' + k) for k in sorted(t['to']['pin']) if (version / k).is_file()] + self.told(rnd, t)
        mins = ask_min(self.cfg)
        text = ns['scene']() + ns['role']('REOPEN_ASK_WORK.md', OF=by, ASK_MIN=mins, ROUND=rnd, ROUNDS=self.cfg['reopen_rounds'])
        d = ns['session'](row['task'], text, 'reask ' + by, files=files)
        ns['prod'](row['task'], d, mins, plain=True, bounded=True, submit_before=self.until)

    def said(self, task):
        """The lines of an answer (out/REASK.md) by their head: {'NOTHING DEPENDS' | 'CHANGED' | 'DEPENDS': one text}."""
        said = {}
        try:
            for ln in (self.ns['S'] / task / 'work' / 'out' / ASK).read_text(errors='replace').splitlines()[:400]:
                head, _, rest = ln.strip().lstrip('-*> ').partition(':')
                if head.strip().upper() in ('NOTHING DEPENDS', 'CHANGED', 'DEPENDS') and rest.strip():
                    said.setdefault(head.strip().upper(), []).append(' '.join(rest.split())[:400])
        except OSError:
            pass
        return {k: '; '.join(v) for k, v in said.items()}

    def answer(self, sid, row):
        """What the author of a shot's module handed in, read once. A changed module is one that compiles and
        differs from the one it was given; nothing of the shot's modules may be missing. An author who says that
        the module depends on what changed (CHANGED, DEPENDS) and hands in no module that can be locked, or the
        one it was given, has answered `depends`: the round cannot keep that module."""
        if not evidence.admit(self.ns['S'] / row['task']):
            return dict(row, why='its session did not end well')
        said = self.said(row['task'])
        claim = said.get('CHANGED') or said.get('DEPENDS')
        before = {p.name: p.read_bytes() for p in self.modules(sid)}
        now = {p.name: p.read_bytes() for p in self.ns['shot_modules'](row['task'], sid)}
        changed = sorted(k for k in set(before) | set(now) if before.get(k) != now.get(k))
        if set(before) - set(now):
            why = 'a module of the shot is missing from what it handed in, or does not compile (%s)' % ', '.join(sorted(set(before) - set(now)))
            return dict(row, answer='depends', statement=claim, why='it says the module depends on what changed, and ' + why) if claim else dict(row, why=why)
        if changed:
            return dict(row, answer='changed', modules=changed, statement=said.get('CHANGED') or 'no line CHANGED in %s' % ASK)
        if claim:
            return dict(row, answer='depends', statement=claim, why='it says the module depends on what changed, and handed in the module as it was given')
        if said.get('NOTHING DEPENDS'):
            return dict(row, answer='nothing depends', statement=said['NOTHING DEPENDS'])
        return dict(row, why='it changed nothing and wrote no line NOTHING DEPENDS in %s' % ASK)

    def answer_other(self, row):
        """What an author of other work than a shot's module answered, read once."""
        if not evidence.admit(self.ns['S'] / row['task']):
            return dict(row, why='its session did not end well')
        said = self.said(row['task'])
        if said.get('DEPENDS') or said.get('CHANGED'):
            return dict(row, answer='depends', statement=said.get('DEPENDS') or said.get('CHANGED'))
        if said.get('NOTHING DEPENDS'):
            return dict(row, answer='nothing depends', statement=said['NOTHING DEPENDS'])
        return dict(row, why='it wrote no line NOTHING DEPENDS or DEPENDS in %s' % ASK)

    def unseen(self, t, after):
        """A module its author changed is a new version of the shot: it is kept only where something looks at the
        new lock as a whole (the close look of closure "act", which is held to "nothing came out worse" in look()).
        {shot: why} for a changed module that nothing looks at."""
        import pilots
        act = self.ns['CLOSURE'].mode() == 'act'
        return {sid: 'its author, asked again (%s), changed the module (%s) and nothing in this scene looks at the new lock as a whole (the close look of '
                     'closure "act"): the change is not verified' % (a['task'], ', '.join(a.get('modules') or []))
                for sid, a in sorted((t.get('asked') or {}).items())
                if a.get('answer') == 'changed' and sid in after and not (act and pilots.chosen(self.run, sid))}

    def relock(self, rnd, t, folder):
        """One lock per shot whose recorded inputs changed. The lock it replaces stays as it is."""
        ns, made = self.ns, {}
        for sid, before in sorted(self.current.items()):
            dep = self.want(sid, folder)
            if dep == dependency(before):
                continue                            # this lock took nothing that changed
            name = before['name'] + 're%d' % rnd
            mods = ns['shot_modules'](name, sid)    # those of the version it replaces, or the ones its author, asked again, handed in (writer())
            dep = owner.dependencies(ns['lock_files'](sid, mods, folder=folder))
            row = t['locks'][sid] = dict(name=name, of=self.first[sid]['name'], replaces=before['name'], dependency=dep)
            if time.time() >= self.until:
                if not (self.run / 'tasks' / ('lock_' + name + '.json')).exists():
                    row['why'] = 'out of time'
                continue
            try:
                ns['lock'](name, sid, mods, self.shots[sid]['size'], folder=folder, submit_before=self.until)
            except lib.StartBusy:
                row['why'] = 'out of time'
        for sid, row in t['locks'].items():
            if row.get('why') or not self.o.done('lock_' + row['name']):
                row['why'] = row.get('why') or 'no lock by the deadline'
                continue
            e = ns['locked'](row['name'], sid)
            why = (None if e['valid'] else 'the new lock is no candidate: %s' % e.get('why', '?')) or ns['fix_refusal'](self.current[sid], e)
            changed = [] if why else held(self.current[sid], e)
            if changed and ((t.get('asked') or {}).get(sid) or {}).get('answer') == 'changed':
                row['moved'] = changed              # its author changed the module: what moved is that change, and a look at the whole lock decides (trial)
            elif changed:                           # the modules are the same: a held value that moved was derived from the data
                row['held'] = changed
                why = 'a value the shot holds changed with the data: %s' % '; '.join(changed[:3])
            if why:
                row['why'] = why
                continue
            row['followed'] = sorted(follows(e['check']))        # what the data places in this lock: verified by its data rules, not against the lock before
            self.require(dependency(e) == row['dependency'], 'different inputs to the trial lock of ' + sid)
            row['proof'] = e['proof']
            made[sid] = e
        return made

    def trial(self, rnd, trials, todo):
        """One round. Nothing of the run's state is changed here: the result says whether it is kept."""
        sim = self.ns['SIM']
        name = 'sim_re%d' % rnd
        old = sim.pin()
        t = dict(round=rnd, of=self.cfg['reopen_rounds'], level='data', lane='simulation', station=STAGE, writer=name,
                 order=[p['id'] for p in todo], locks={}, checks={}, kept=False,
                 **{'from': dict(version=sim.version(), pin=old)})
        seen = {it['id']: dict({k: s.get(k) for k in ('of', 'on', 'how', 'outcome')}, **{k: s[k] for k in ('sighting', 'frames', 'view') if s['how'] == SAME and s.get(k) is not None})
                for it in self.items for s in [it['reopen_label'].get('seen')] if s and it['id'] in t['order']}
        if seen:                                    # of which version each finding of the order was said, of which it was asked before the round, and the answer (seen)
            t['seen'] = seen
        if time.time() >= self.until and not (self.run / 'tasks' / (name + '.json')).exists():
            return dict(t, why='out of time')
        try:
            self.request(name, rnd, todo, trials)
        except (lib.NoHome, lib.StartBusy, ValueError) as e:
            return dict(t, why=str(e) or 'out of time')
        if not self.o.done(name):
            return dict(t, why='the simulation session did not hand in by the deadline')
        adm = t['admission'] = self.admit(name, rnd)
        if not adm['ok']:
            return dict(t, why='the changed simulation was not admitted: %s' % adm['why'])
        version = self.folder / ('r%d' % rnd) / 'version'
        pin = sim.stage_version(adm['run'], adm['pin'], Path(adm['notes']), version)
        t['changed'] = sorted(k for k in set(old) | set(pin) if old.get(k) != pin.get(k))
        if not [k for k in t['changed'] if k.startswith('data/') and k != 'data/' + simlane.NOTES]:
            return dict(t, why='the session changed nothing in the data')
        t['to'] = dict(version=t['from']['version'] + 1, pin=pin, folder=str(version.relative_to(self.run)))
        gone = stale(self.run, old, pin)
        t['invalid'] = dict(kinds(self.run, gone), files=t['changed'])
        sim.trial = pin
        try:
            with tempfile.TemporaryDirectory(dir=self.folder, prefix=TRIAL_SET) as tmp:
                folder = Path(tmp) / 'set'
                shutil.copytree(self.set, folder)
                sim.lay(folder, version, pin)
                t['asked'], others, unknown = self.ask(rnd, t, folder, version)
                if others:
                    t['others'] = others
                view = self.viewers(version)
                if view:
                    t['reading'] = view[7]          # who goes on: the dependency module's own field (record) or this stage's walk over its links (walk)
                    t['use'] = dict(view[5])        # what the record calls the work of each author it has in view below the shots: why one was asked or not
                if view and view[4]:                # authors the record names below the shots whose result does not go on: not asked, no finding
                    t['shown_only'] = view[4]
                if unknown and view[8]:
                    t['unexplained'] = unknown
                    return dict(t, why='the dependency record cannot say whose work goes on with the shots (%s): nobody is asked again on a guess, '
                                       'and the round is not kept' % view[8])
                if unknown:
                    t['unexplained'] = unknown
                    return dict(t, why='the dependency record names %s below the shots that go on and says neither that the film is made of that work '
                                       'nor that a module that goes on descends from it (%s): nobody is asked again on a guess, and the round is not kept'
                                       % (', '.join(sorted(unknown)[:8]), '; '.join('%s: use %s' % kv for kv in sorted(unknown.items())[:8])))
                deep = self.depends(t, others)
                if deep['shots'] or deep['others']:    # we do not deliver data known to be mixed: the work would have to be written again, and was not
                    t['depends'] = deep
                    return dict(t, why='; '.join(
                        ['the module of %s depends on what changed and was not written again in this round (%s)' % (sid, self.says(sid, t, others))
                         for sid in deep['shots']] +
                        ['%s needs a round of the set: its author, asked again (%s), says that its work depends on what changed (%s), and this version '
                         'cannot make that work again inside a round' % (rid, others[rid]['task'], others[rid].get('statement')) for rid in deep['others']])[:900])
                after = self.relock(rnd, t, folder)
            if not after or len(after) != len(t['locks']):
                bad = ['%s: %s' % (sid, row['why']) for sid, row in sorted(t['locks'].items()) if row.get('why')]
                return dict(t, why='a dependent shot did not lock cleanly' + (' (%s)' % '; '.join(bad)[:600] if bad else ''))
            t['deps'] = self.authors(version, after, t)
            if t['deps'].get('left'):               # work that was written with the earlier version in view and that no program can answer for
                return dict(t, why='not verified on the new version: %s' % '; '.join('%s (%s)' % (x['result'], x['why']) for x in t['deps']['left'])[:600])
            check = [p for p in todo if p['shot'] in after and not p.get('again')]
            t['checks'] = owner_views.checks(self.folder / ('r%d' % rnd), rnd, check, self.current, after, self.ns['jprompt'], self.o.ask,
                                             prefix='reopencheck', same=True)
            for p in todo:
                if p.get('again') and (not p['shot'] or p['shot'] in after):
                    t['checks'][p['id']] = self.recheck(p, version, after)
            missed = [p['id'] for p in todo if p['id'] not in t['checks']]
            if missed:
                return dict(t, why='no new lock shows %s' % ', '.join(missed))
            # The same bytes in every picture of an item's views is not "could not be checked": it was checked, and the round did not
            # change what that item shows. Neither a cure nor a ground against the round; every other item is judged as before
            same = sorted(fid for fid, x in t['checks'].items() if x.get('same'))
            if same:
                t['unchanged'] = same
            bad = {fid: x for fid, x in t['checks'].items() if x['outcome'] != 'cured' and not x.get('same')}
            if any(x['outcome'] in ('worse', 'unverified') for x in bad.values()):
                return dict(t, why='a fault worsened or could not be checked (%s)' % '; '.join('%s: %s, %s' % (f, x['outcome'], x['reason']) for f, x in sorted(bad.items()))[:600])
            if bad:
                return dict(t, why='still there (%s)' % '; '.join('%s: %s' % (f, x['reason']) for f, x in sorted(bad.items()))[:600])
            if same and len(same) == len(t['checks']):
                return dict(t, why='nothing was cured: every picture of the views of %s is the same bytes in the new lock as in the lock before, so the round '
                                   'changed nothing that its findings show' % ', '.join(same)[:600])
            watch = self.watch(rnd, after)          # the findings the seats did not find in the version that goes on, of the shots locked again
            if watch:
                t['watch'] = watch
                quiet = sorted(fid for fid, x in watch.items() if x.get('same') and not x.get('found_in'))      # the same bytes as the version in which they did not find it
                if quiet:
                    t['unchanged'] = sorted(same + quiet)
                back = {fid: x for fid, x in watch.items() if x['outcome'] != 'cured' and fid not in quiet}
                if back:                            # (the same bytes as the version it was found in: it is there, by the pictures themselves)
                    t['back'] = {fid: 'still there' if x.get('same') else x['outcome'] for fid, x in sorted(back.items())}
                    return dict(t, why='a finding its seats did not find in the version that goes on is not seen cured in the new lock (%s)' % '; '.join(
                        '%s: %s, %s' % (f, t['back'][f], 'every picture of its views is the same bytes as in %s, the version it was found in' % x['before']
                                        if x.get('same') else x['reason']) for f, x in sorted(back.items()))[:600])
            # closure "act": the close look every new version of a shot gets, beside the look at the one before ({} otherwise)
            blind = self.unseen(t, after)
            worse = dict(blind, **self.look(after))
            if worse:
                t['worse'] = worse
                if blind:                           # a module written again that nothing looked at as a whole: what its verification needs (settle())
                    t['unseen'] = sorted(blind)
                self.unlook(after)
                return dict(t, why='the close look at the new lock: %s' % '; '.join('%s: %s' % kv for kv in sorted(worse.items()))[:600])
        finally:
            sim.trial = None
        t['checked'] = self.checked(t)             # what a statement of this round points to (pointer()): said here, once
        # every lock this round made again: the lock it replaced and the one that replaces it, by their ids in the dependency record
        t['relocked'] = [dict(shot=sid, replaced='lock:' + row['replaces'], by='lock:' + row['name']) for sid, row in sorted(t['locks'].items())]
        return dict(t, kept=True, why='the new version was admitted, the locks held and every seat saw each finding cured' + (
            '; %d finding(s) show the same bytes as before the round and stay as they were (%s)' % (len(t['unchanged']), ', '.join(t['unchanged'])) if t.get('unchanged') else ''))

    def depends(self, t, others):
        """Who said that work depends on what changed, and what the round can do about it: dict(shots, others).
          shots    the module of a shot: its author in this round says so and handed in nothing that can be
                   locked; or an author from whose work that module descends says so (kind module) and the author
                   of the shot in this round did not hand in a changed module. A module that WAS written again in
                   this round answers for what was said of the one before
          others   any other work (kind work): this version cannot make it again inside a round."""
        again = {sid for sid, a in t['asked'].items() if a.get('answer') == 'changed'}
        shots = {sid for sid, a in t['asked'].items() if a.get('answer') == 'depends'}
        for a in others.values():
            if a.get('kind') == 'module' and a.get('answer') == 'depends':
                shots |= set(a['shots']) - again
        return dict(shots=sorted(shots), others=sorted(rid for rid, a in others.items() if a.get('kind') != 'module' and a.get('answer') == 'depends'))

    def says(self, sid, t, others):
        """Who said that the module of a shot depends on what changed, in words (the reason of a round not kept)."""
        a, out = t['asked'].get(sid), []
        if a and a.get('answer') == 'depends':
            out.append('%s: %s; %s' % (a['task'], a.get('why'), a.get('statement')))
        for o in others.values():
            if o.get('kind') == 'module' and o.get('answer') == 'depends' and sid in o['shots']:
                out.append('%s, asked for %s, from whose work the module descends, says: %s' % (o['task'], o['of'], o.get('statement')))
        if a and a.get('answer') != 'depends':
            out.append('the author of the shot in this round (%s) did not write the module again: %s' % (
                a['task'], a.get('answer') or a.get('why') or 'no answer'))
        elif not a:
            out.append('the lock of the shot took nothing that changed, so no author of this round could write its module again')
        return '; '.join(out)

    def recheck(self, p, version, after):
        """An item no author labelled and no seat raised: the check that raised it is run again by its own program
        (rechecks(): `again(run, cfg, item, folder of the trial version, {shot: folder of its new lock}, until=the
        stage's clock)` -> {outcome: cured | still there | worse | unverified, reason, by: [tasks], record,
        newly_failed: [the other tests of the same check that held on the version in use and do not on the trial,
        each a name or dict(test, why)], rule, limits, raised, about}).
        An answer in any other form, or none, is `unverified`; a trial with a test newly failed is `worse`.
        A `cured` closes the finding (settle, `reopen.credit: rule`) only as the program's own report with the same
        list and contract as the report that raised it, about the version that goes on; the answer says what that
        takes, and the stage holds it before the round is kept (ruled): `rule`, `limits`, `raised`, `about`. A
        `cured` that cannot be credited is
        `unverified` here (`own`: cured; `refused`: what is missing or differs): the round is not kept, and no
        locked data changes on it."""
        try:
            r = rechecks(p['item'])(self.run, self.cfg, p['item'], version, {sid: Path(e['dir']) for sid, e in after.items()}, until=self.until) or {}
        except Exception as e:
            r = dict(outcome='unverified', reason='the check that raised it could not be run again: %r' % (e,))
        known = isinstance(r, dict) and r.get('outcome') in ('cured', 'still there', 'worse', 'unverified')
        out = dict(outcome=r['outcome'] if known else 'unverified', reason=str((r.get('reason') if isinstance(r, dict) else None) or 'no answer in the agreed form'),
                   votes=[], by=[str(x) for x in (r.get('by') or [])] if known else [], record=r.get('record') if known else None)
        if out['outcome'] == 'cured':
            ok, said = self.ruled(p['item'], r, version, after)
            if ok:
                out.update(said)
            else:
                out.update(outcome='unverified', own='cured', refused=said, reason='%s (the program\'s answer: %s)' % (ONLY % said, out['reason']))
        new = [str(x.get('test')) if isinstance(x, dict) else str(x) for x in (r.get('newly_failed') or [])] if known else []      # ([{test, why}], or names)
        if new:                                     # the other tests of that check: what held on the version in use and does not on the trial is worse than the lock before
            out.update(outcome='worse', newly_failed=new, own=out.get('own') or out['outcome'],
                       reason='%d other test(s) of the same check held on the version in use and do not on the trial version: %s (the item\'s own test: %s, %s)'
                              % (len(new), ', '.join(new[:8]), out.get('own') or out['outcome'], out['reason']))
        return out

    def ruled(self, it, r, version, after):
        """May a `cured` of the program that makes a rule again close the finding? Only as the program's own report
        with the same list and contract as the report that raised the finding, about what goes on. Equal limits
        say that much and no more: not that the same program ran (a task's record names the kit by its folder;
        nothing holds its bytes or the numbers it has by itself), nor that as much was tested. The program's
        answer `r` says it itself, and it is held here:
          rule     the name of the rule that was made again: the rule that raised the item (rule_of). A finding a
                   seat raised has none, and no program's report closes it
          about    dict(version: the folder of the data it read, locks: {shot: the out folder of the lock it
                   read}): the trial version, and the new lock of every shot the item is about (its shot; every
                   lock of the round for an item of the data itself). A report of any other version says nothing
                   of this one. An item of the data itself is about the data as EVERY lock in use holds it: where
                   a lock in use is not one the round made again, the report is not about it and nothing is
                   credited (today a round of the data makes every lock again, relock: the refusal holds that
                   fact, it does not rest on it)
          limits   the limits the rule was made again with, and `raised`: dict(record: the record of the check
                   that raised the item, limits: the limits read from that record, and whatever else the program
                   says of that record: `phase`, `generation`, `list`, kept whole): the same. No limit moves
                   between a finding and its cure. Where the item states limits itself (`verify_by.limits`,
                   written): those too. `raised` is read when the rule is made again, not at the raising: it
                   is the report that stands NOW under that name. Where the item says which task raised it
                   (`raised_by`) and the run's journal holds a task of that name handed out (`born`) after the
                   ledger last changed the item (`at`), the phase was made once more since: the report that
                   stands did not raise the finding, and nothing is credited on its limits
        (True, dict(rule, limits, raised, about: dict(version, pin: what the closing will name (rule_file: the
        name of the new lock and its saved file as its own check states it; for a finding of the data itself the
        list of the names of every new lock and the fingerprint of `pins`), pins: {name: pin} of every lock the
        report is about, read: the answer's own `about`))), or (False, what is missing or differs, in words that
        begin with the version the report is of)."""
        want, same = rule_of(it), lambda x, y: bool(x) and bool(y) and Path(str(x)).resolve() == Path(str(y)).resolve()
        about = r.get('about') if isinstance(r.get('about'), dict) else {}
        read = about.get('locks') if isinstance(about.get('locks'), dict) else {}
        raised = r.get('raised') if isinstance(r.get('raised'), dict) else {}
        shots = [it['shot']] if it.get('shot') else sorted(after)
        names = ' '.join(after[s]['name'] for s in shots if s in after) or 'no lock of the round'
        if not want:
            return False, 'of %s: no rule raised this finding, and a seat\'s finding is never closed on a program\'s report' % names
        if not about.get('version') or not read:
            return False, 'of a version its answer does not name (`about`): nothing says that it read %s' % names
        if not same(about['version'], version) or any(s not in after or not same(read.get(s), after[s]['dir']) for s in shots):
            return False, 'of %s (data %s), not of %s, the trial version' % (
                ', '.join('%s: %s' % (s, Path(str(read[s])).parent.parent.name if read.get(s) else 'no lock') for s in shots), Path(str(about['version'])).name, names)
        pins = {after[s]['name']: pin_of(after[s]) for s in shots}
        if not all(pins.values()):
            return False, 'of %s: the check of %s states no saved file, so nothing identifies what was measured' % (names, ', '.join(k for k, v in sorted(pins.items()) if not v))
        # A finding of the data itself (no shot) is about the data as EVERY lock in use holds it, and the report read the locks the
        # round made again. Today those are every lock in use: each lock is given the whole data, so a round of the data makes
        # every lock again (relock), and a round with one of them missing is not kept (trial). Held here, not assumed: a lock
        # that goes on as it is was not read by the program, and nothing says what the finding is in it. No credit, in the
        # words of the ledger's standard (checks/closing.py rule_credit, where the tree has it)
        stand = [] if it.get('shot') else sorted(e['name'] for s, e in self.current.items() if s not in after)
        if stand:
            return False, 'of %s: %s go%s on too, and the report is not about it' % (names, ', '.join(stand), 'es' if len(stand) == 1 else '')
        if r.get('rule') != want:
            return False, 'of %s: the rule made again is %r, and the finding was raised by %r' % (names, r.get('rule'), want)
        if not [x for x in r.get('by') or [] if x]:
            return False, 'of %s: its answer names no task of the program that made the rule again (`by`)' % names
        if not written(r.get('limits')) or not written(raised.get('limits')) or not raised.get('record'):
            return False, 'of %s: its answer does not name the limits of the rule on both sides (made again with: %s; raised with: %s; the record that raised it: %s)' % (
                names, 'named' if written(r.get('limits')) else 'not named', 'named' if written(raised.get('limits')) else 'not named', raised.get('record') or 'not named')
        # `raised` is what the program finds NOW under the name of the report that raised the finding. A phase that was made once more
        # since (a redo) stands under the same name, with its own list and limits, and a credit on those would be on limits that never
        # raised the finding. The item says which task raised it (`raised_by`) and when the ledger last changed it (`at`: checks/closure.py
        # add and settle, never earlier than its raising), the run's journal when a task of that name was handed out (`born`, written
        # once: a second start of the run does not rewrite it, lib.submit): one handed out AFTER `at` was handed out after the finding
        # was raised, and is another making. One-sided: without a journal record, or where the ledger changed the item again after the
        # task was handed out again, nothing is held here (the item does not state the limits it was raised with; where it does,
        # `verify_by.limits` holds them below). No redo of this tree leaves such an item standing (redo.py sets the ledger aside with
        # the phase); held here, not assumed
        later = sorted(n for n, born in ((str(n), (lib.read_json(self.run / 'tasks' / ('%s.json' % n)) or {}).get('born'))
                                         for n in (it['raised_by'] if isinstance(it.get('raised_by'), list) else ()))
                       if isinstance(born, (int, float)) and isinstance(it.get('at'), (int, float)) and born > it['at'])
        if later:
            return False, ('of %s: %s, the task that raised the finding, was handed out again after the finding was raised; the report that stands under '
                           'its name (%s) is another making, and nothing says with which limits the finding was raised' % (names, ', '.join(later), raised['record']))
        if r['limits'] != raised['limits']:        # (two values read from records: equal, or not the same list and contract)
            return False, 'of %s: the limits differ in %s (raised with %s, in %s; made again with %s)' % (
                names, where(raised['limits'], r['limits']), json.dumps(raised['limits'], sort_keys=True)[:160], raised['record'], json.dumps(r['limits'], sort_keys=True)[:160])
        own = it['verify_by'].get('limits') if isinstance(it.get('verify_by'), dict) else None
        if written(own) and own != r['limits']:    # the item states the limits it was raised with itself: those too, as the ledger's standard holds them
            return False, 'of %s: the limits differ from the limits the item states (the item: %s; made again with %s)' % (
                names, json.dumps(own, sort_keys=True)[:160], json.dumps(r['limits'], sort_keys=True)[:160])
        return True, dict(rule=want, limits=r['limits'],      # (`raised` whole, as the program gives it: where it says them, `phase`, `generation` (which making of that
                          raised=dict(raised, record=str(raised['record'])),      # record) and `list` (the digest of its list): the folder is renamed when the phase is made again)
                          about=dict({k: v for k, v in rule_file(pins, it.get('shot')).items() if k != 'pins'}, pins=pins,
                                     read=dict(version=str(about['version']), locks={s: str(read[s]) for s in shots})))

    def authors(self, version, after, t):
        """With the dependency record (common/deps.py, config deps): who wrote, below the shots that go on, with
        the version in use in view (viewers()), and on what ground may its work be kept on the trial version? No
        ground is a verification of what a session took from what it saw (deps.carry knows two grounds):
          stated      its author, asked again in this round, says that nothing in it depends on what changed: kept
                      on that statement (recorded at the gate before the farm, deps.settle(statements=))
          rewritten   the author of the shot in this round changed the module: the new lock is made from that
                      session's work, written with the new version before it. Said of the session whose module it
                      changed, and of an author from whose work the module descends who said that it depends
          by_program  no answer, and none of its programs reads the data itself: kept unverified, a finding
          carry       no answer; its programs read the data themselves, each of them was given to a new lock byte
                      for byte (so it ran again, on the new version), and it left no other file a new lock was
                      given: kept unverified by this round's own decision, a finding
          left        no answer, and anything else (a file it made once with the data in view and that a new lock
                      was given; a program that reads the data and did not run again; no program at all): nothing
                      can answer for it: the round is not kept.
        dict(checked=False, why) without the record: the round goes on, and the gate before the farm says NOT CHECKED."""
        view = self.viewers(version)
        if view is None:
            return dict(checked=False, why=standing(self.run, self.cfg, after)['why'])
        deps, parts, rows = view[:3]
        asked = {'task:' + self.module_author(sid, a['of']): a for sid, a in (t.get('asked') or {}).items()}
        asked.update(t.get('others') or {})
        given = {}
        for sid, e in after.items():
            for v in (lib.read_json(Path(e['dir']).parents[1] / 'attachments.json') or {}).values():
                given.setdefault(v, []).append('lock_' + e['name'])
        out = dict(checked=True, parts=parts, stated=[], rewritten=[], by_program=[], carry=[], left=[])
        for v in rows:
            answer = (asked.get(v['result']) or {}).get('answer')
            if answer in ('nothing depends', 'changed', 'depends'):      # (depends: only where the module was written again in this round, depends())
                out['stated' if answer == 'nothing depends' else 'rewritten'].append(v['result'])
                continue
            done = lib.read_json(self.run / 'q' / 'done' / (v['by'] + '.json')) or {}
            folder = self.run / 's' / v['by'] / str(done.get('generation') or 'work') / 'out'
            had = set((lib.read_json(self.run / 's' / v['by'] / 'attachments.json') or {}).values())
            mine = {str(q.relative_to(folder)): deps.sha(q) for q in sorted(folder.rglob('*')) if q.is_file() and '__pycache__' not in q.parts} if folder.is_dir() else {}
            mine = {k: h for k, h in mine.items() if h not in had}                  # what it made, not what it was given
            reads = sorted({x[0] for x in v['reads']})
            once_made = sorted(k for k, h in mine.items() if not k.endswith('.py') and h in given)
            idle = [k for k in reads if mine.get(k) not in given]
            if v['how'] == 'by program':
                out['by_program'].append(v['result'])
            elif v['how'] == 'compare' and not once_made and not idle:
                locks = sorted({n for k in reads for n in given[mine[k]]})
                out['carry'].append(dict(result=v['result'], checked_by=locks, programs=reads,
                                         why='its programs that read the data (%s) ran again on the new version in %s, which held its rules and '
                                             'the values a shot holds; it left no other file that a new lock was given' % (', '.join(reads), ', '.join(locks))))
            else:
                out['left'].append(dict(result=v['result'], how=v['how'], files=(once_made + idle)[:8],
                                        why=('its author gave no answer when asked again (%s), and ' % ((asked.get(v['result']) or {}).get('why') or 'it was not asked')) + (
                                            'it wrote with the earlier version in view and left no program' if v['how'] == 'by eye' else
                                            'it made %s once, with the earlier version in view' % ', '.join(once_made[:4]) if once_made else
                                            'its program %s reads the data and did not run again' % ', '.join(idle[:4]))))
        return out

    def look(self, after):
        """closure "act": the close look every new version of a shot gets, set beside the look at the lock before
        (Closure.second: an element that came out worse). Held more strictly here than for a fix: a look that was not
        made, and an element the look before had judged and this one could not, are reasons too. {shot: why}; {} with
        closure "report" and for a shot that has no look."""
        cl = self.ns['CLOSURE']
        if cl.mode() != 'act':
            return {}
        import pilots
        todo = [(sid, self.current[sid], e) for sid, e in sorted(after.items()) if pilots.chosen(self.run, sid)]
        out = dict(cl.second(todo))
        for sid, pre, post in todo:
            if sid in out:
                continue
            t0, t1 = closure.tag_of(pre['dir']), closure.tag_of(post['dir'])
            if not lib.read_json(cl.second_file(sid, post['dir'])):
                out[sid] = 'the close look at the new lock was not made'
                continue
            lost = sorted(set(closure.gaps(self.run, sid, t1, t0)) - set(closure.gaps(self.run, sid, t0)))
            if lost:
                out[sid] = 'not verified on the new lock, though the look before had judged it: %s' % ', '.join(lost)
        return out

    def unlook(self, after):
        """A round that is not kept after its close look: the look at the lock before is the shot's again, and the
        ledger says what that look says (as the scene's end does for the version that is delivered)."""
        import pilots
        for sid in sorted(after):
            if pilots.chosen(self.run, sid):
                tag = closure.tag_of(self.current[sid]['dir'])
                pilots.choose(self.run, sid, tag)
                closure.follow(self.run, sid, tag)
                closure.note_gaps(self.run, sid, tag, closure.replaced(self.run, sid, tag))

    def commit(self, t, rel):
        """A kept round: the new version becomes the one in use, hand/ and set/ hold it. Can be made again.
        The version the round staged (RUN/reopen/r<k>/version) is held to the round's record BEFORE the lane takes
        the folder over (Sim.adopt), and once more after: the lane makes whatever the folder holds the version in
        use (a commit made again after a stop finds the choice naming the round's record, and files that are not
        the choice's would become a FURTHER version of it). A folder that is not, file for file, what the round
        recorded stops the scene here, and nothing of the data has moved: the choice names the version it named, and
        the changed files are in no version."""
        sim = self.ns['SIM']
        adm = t['admission']
        row = dict(name=t['writer'], ok=True, why=None, pin=adm['pin'], seconds=adm.get('seconds'))
        was = lib.read_json(self.run / 'data' / 'choice.json') or {}
        entry = dict(chosen=t['writer'], provisional=False, candidates=[row], lead=was.get('lead'),
                     reopen=dict(round=t['round'], record=rel, order=t['order']))
        folder = self.run / t['to']['folder']
        self.require(simlane.pinmap(folder) == t['to']['pin'], 'the version a reopen round made changed')
        choice = sim.adopt(folder, entry, rel)
        self.require(choice['pin'] == t['to']['pin'] and choice['version'] == t['to']['version'], 'the version a reopen round made changed')
        sim.install(choice)

    def recover(self):
        """A stop between the record of a kept round and the end of its commit: the commit is finished first."""
        for p in sorted(self.folder.glob('r*/round.json'), key=lambda p: int(p.parent.name[1:])):
            rec = lib.read_json(p) or {}
            t = rec.get('result') or {}
            if rec.get('receipt') != receipt(rec):
                raise lib.QuestionChanged('changed reopen round: ' + str(p.relative_to(self.run)))
            if t.get('kept'):
                self.commit(t, str(p.relative_to(self.run)))

    def verify(self, sid, row):
        e = self.ns['locked'](row['name'], sid)
        self.current[sid] = e
        self.require(e['valid'] and e['proof'] == row['proof'] and dependency(e) == row['dependency'] == self.want(sid),
                     'changed lock or data inputs for ' + sid)
        return e

    def settle(self, items, trials, kept):
        """What became of every item of the order, with the record of the round that says so. `self.contra`: the
        items the first question's answer does not close because a round holds another answer about the same
        pictures (against), {id: dict(why: the item's sentence, record: the round's)}."""
        self.contra = {}
        data = self.ns['SIM'].version()
        filed = lambda name: {'pin': pin} if (pin := next((pin_of(e) for e in self.current.values() if e['name'] == name), None)) else {}      # the file of a lock that goes on
        for it in items:
            fid, lab = it['id'], it['reopen_label']
            if not lab['order']:
                seen = lab.get('seen') or {}
                if seen.get('outcome') == 'cured' and not seen.get('beside'):      # asked of the version that goes on before a round was ordered: not there any more. Closed on that answer
                    lock, n = self.first[it['shot']], len(seen.get('by') or ())      # (never 0: a `cured` is read only where its seats are named, sighting)
                    rows = [v for v in seen.get('votes') or [] if isinstance(v, dict)]
                    said = seats_said(rows, self.cfg) if rows else '%d seat%s' % (n, '' if n == 1 else 's')      # (seats of one model are said as that: no agreement of two models)
                    why = 'its question was asked of %s, the version that goes on, before a round of the data was ordered (it was said of %s): cured, by %s' % (
                        seen['on'], seen.get('of') or 'no version', said)
                    more = dict(reopen_label=lab, open_reason=None, after='cured', after_version=seen['on'], after_why=None,
                                was=dict(state=it['state'], by=it.get('by'), why=it.get('why'),
                                         **{k: it[k] for k in ('open_reason', 'reach', 'needs', 'reach_by', 'reach_of') if it.get(k) is not None}),
                                evidence=dict(record='verify' if seen['how'] == 'record' else 'reopen/input.json', lock=lock['name'], said_of=seen.get('of'),
                                              frames=seen.get('frames'), view=seen.get('view'), votes=seen.get('votes') or seen.get('by'), seats_said=said,
                                              **({k: seen[k] for k in ('added', 'short') if seen.get(k)})),
                                closing=dict(question=seen.get('question') or it.get('text'), seats_said=said,
                                             asked_of=dict(version=lock['name'], proof=lock['proof'], frames=seen.get('frames'), **({'pin': seen['pin']} if seen.get('pin') else {})),
                                             by=list(seen.get('by') or ()), author=None, answer='cured', margin=dict(asked=n, against=0, flip=1, **{'for': n})))
                    t = next((t for t in trials if t['kept'] and it['shot'] in t['locks']), None)
                    if t and fid in (t.get('unchanged') or ()):      # ... and its views are the same bytes in the new lock as in the version its seats did not find it in
                        new = t['locks'][it['shot']]
                        self.stays(fid, lab, t, new, t['watch'][fid], watch=True)
                        continue
                    if t:                           # a round that another finding ordered was kept and locked its shot again: its seats saw this cured in the new lock
                        new, w, rec = t['locks'][it['shot']], t['watch'][fid], 'reopen/r%d/round.json' % t['round']     # (watch); that is the round's own answer
                        why = '%s; round %d was kept for another finding and locked the shot again: %s' % (why, t['round'], WAITS % (new['name'], new['name']))
                        votes = [dict(seat=v['seat'], model=v['model'], session=v['name'], answer=(v.get('answer') or {}).get('outcome')) for v in w['votes']]
                        pend(self.run, fid, why, reopen_label=lab, was=more['was'], open_reason={'class': 'unverified', 'detail': why, 'needs': []},
                             reopen=dict(round=t['round'], record=rec, decision='kept', outcome='cured', credit=PENDING, watch=True),
                             round_cure=dict(question=w['question'], asked_of=dict(version=new['name'], proof=new['proof'], frames=w.get('frames'), **filed(new['name'])),
                                             by=[v['name'] for v in w['votes']], author=None, answer='cured',
                                             margin=dict(asked=len(votes), against=0, flip=1, **{'for': len(votes)}),
                                             evidence=dict(record=rec, lock=new['name'], replaced=new['replaces'], data_version=t['to']['version'],
                                                           data_pin=lib.fingerprint(t['to']['pin']), said_of=seen.get('of'), before=w['before'],
                                                           frames=w.get('frames'), view=w.get('view'), votes=votes, first=more['evidence'], first_why=why.split('; round ')[0])))
                        continue
                    a = self.against(fid, seen, trials)
                    if a:                           # a round holds another answer about the same pictures, and it says the finding is there: nothing is closed
                        why = AGAINST % (seen['on'], seen.get('of') or 'no version', said, a['round'], a['asked_of'], a['same_bytes_as'], ', '.join(str(x) for x in a['by']),
                                         ', '.join(a['saw']), seen['on'])
                        self.contra[fid] = dict(why=why, record=a['record'])
                        closure.settle(self.run, fid, 'left', 'reopen', why, reopen_label=dict(lab, seen=dict(seen, against=a)),
                                       open_reason=dict(it.get('open_reason') or {}, **{'class': 'still', 'detail': why, 'needs': []}))
                        continue
                    closure.settle(self.run, fid, 'note', 'reopen', why, **more)
                    continue
                if lab.get('not_seen'):             # nobody has seen it in the version that goes on: no round changes locked data for it
                    why = 'a round of the data is ordered only for a finding seen in the version that goes on, and this one was not: %s' % lab['not_seen']
                    closure.settle(self.run, fid, 'left', 'reopen', why, reopen_label=lab,      # (what its writer said of the earlier version stays in its history)
                                   open_reason=dict(it.get('open_reason') or {}, **{'class': 'still' if seen.get('beside') else 'bounds' if seen.get('clock') else 'unverified',
                                                                                    'detail': why, 'needs': []}))      # (still: an answer under that version name says it is there, beside)
                    continue
                if lab.get('no_check'):             # a round could reach it, and nothing could check its cure on a trial version (door)
                    why = 'no check of it can be made on a trial version (%s): no round is ordered for it' % lab['no_check']
                    closure.settle(self.run, fid, 'left', 'reopen', why, reopen_label=lab,      # (what a check wrote into its reason stays beside it)
                                   open_reason=dict(it.get('open_reason') or {}, **{'class': 'upstream_not_offered', 'detail': why, 'needs': lab.get('needs') or ['data']}))
                    continue
                if lab['verdict'] == 'upheld':      # the cure needs a level no round reopens in this version: it stands, and says which
                    why = 'its cure needs the %s (%s): %s' % (
                        ' and the '.join(lab['levels']) or 'locked results the check did not name', ', '.join(lab['needs']) or 'no name given',
                        'no round changes two lanes together in this version' if len(lab['levels']) > 1
                        else 'that level is not reopened in a run in this version' if lab['levels'] else 'no round is ordered without the level')
                    closure.settle(self.run, fid, 'left', 'reopen', why, reach=lab['level'], reach_by='label check', reopen_label=lab,
                                   open_reason={'class': 'upstream_not_offered', 'detail': why, 'needs': lab['needs']})
                    continue
                if lab['verdict'] == 'unlabelled':  # a check raised it with its reach, and nothing here can run that check on a trial version
                    closure.settle(self.run, fid, 'left', 'reopen', lab['why'], reopen_label=lab,      # (what the check wrote into its reason stays beside it)
                                   open_reason=dict(it.get('open_reason') or {}, **{'class': 'upstream_not_offered', 'detail': lab['why'], 'needs': lab['needs']}))
                    continue
                # refused: a cure is in the shot author's reach, the finding is the shot's again. unchecked: nobody
                # verified the label. Either way no round is ordered and the item stays open, with the reason.
                with closure.ledger(self.run) as d:
                    for x in d['items']:
                        if x['id'] == fid and x['state'] == 'open':
                            x.update(reach=lab['level'], reach_by='label check' if lab['verdict'] == 'refused' else x.get('reach_by'), reopen_label=lab,
                                     open_reason={'class': 'unexamined' if lab['verdict'] == 'refused' else 'unverified', 'needs': lab['needs'],
                                                  'detail': 'the label of the fix author was refused, a cure is in the reach of the shot: %s' % lab['why']
                                                  if lab['verdict'] == 'refused' else 'unverified label: %s' % lab['why']})
                continue
            tried = [t for t in trials if fid in t['order']]
            checks = [dict(t['checks'][fid], round=t['round'], kept=t['kept']) for t in tried if fid in t.get('checks', {})]
            more = dict(reach='data', reopen_label=lab, reopen_checks=checks)
            if tried:
                last = tried[-1]
                more['reopen'] = dict(round=last['round'], record='reopen/r%d/round.json' % last['round'], decision='kept' if last['kept'] else 'reverted',
                                      outcome=outcome_of(checks[-1]) if checks else 'unverified')
            t = next((t for t in tried if t['kept'] and fid in (t.get('unchanged') or ())), None)
            if t:                                   # the kept round did not change what this finding shows: not settled, it stays as it was
                self.stays(fid, lab, t, t['locks'][it['shot']], t['checks'][fid], checks=checks)
                continue
            if fid in kept:
                t = next(t for t in tried if t['kept'] and t['checks'][fid]['outcome'] == 'cured')
                votes, place = t['checks'][fid]['votes'], self.places.get(fid) or {}
                lock = t['locks'].get(it.get('shot')) or dict(name=' '.join(sorted(x['name'] for x in t['locks'].values())), replaces=None, proof=None)      # (no shot: every new lock)
                ev = dict(record='reopen/r%d/round.json' % t['round'], lock=lock['name'], replaced=lock['replaces'], data_version=t['to']['version'],
                          data_pin=lib.fingerprint(t['to']['pin']), frames=place.get('frames'), view=place.get('view'),
                          votes=[dict(seat=v['seat'], model=v['model'], session=v['name'], answer=(v.get('answer') or {}).get('outcome')) for v in votes])
                # the closing record in the form of checks/closing.py: who looked, at which version and frames, the answer and its margin
                cl = dict(question=next(p['question'] for p in self.points if p['id'] == fid),      # (no shot: the names of every new lock, as rule_file writes them)
                          asked_of=dict(version=lock['name'] if it.get('shot') else sorted(x['name'] for x in t['locks'].values()), proof=lock['proof'],
                                        frames=place.get('frames'), **filed(lock['name'])),
                          by=[v['name'] for v in votes] or list(t['checks'][fid].get('by') or []), author=t['writer'], answer='cured',
                          # (a rule's report, no seat: no margin is written. Its closing rests on the rule, the limits and the file, not on a count)
                          margin=dict(asked=len(votes), against=0, flip=1, **{'for': len(votes)}) if votes else None)
                if votes:                           # the round's own seats: their answer keeps the round and closes nothing (credit)
                    why = 'round %d was kept: %s' % (t['round'], WAITS % (lock['name'], lock['name']))
                    pend(self.run, fid, why, open_reason={'class': 'unverified', 'detail': why, 'needs': []}, round_cure=dict(cl, evidence=ev),
                         **dict(more, reopen=dict(more['reopen'], credit=PENDING)))
                    continue
                # a rule shows the cure: the program that raised the finding, made again on the new version. No seat of the round answered.
                # Closed on that report (`reopen.credit: rule`) where it is about the lock that goes on, by the rule and the
                # limits that raised it (ruled(), held before the round was kept); the lock is held to the file the program read once more
                c = t['checks'][fid]
                about = c.get('about') or {}
                now = {e['name']: pin_of(e) for e in self.current.values()}
                gone = sorted(n for n, pin in (about.get('pins') or {}).items() if now.get(n) != pin)
                stand = [] if it.get('shot') else sorted(n for n in now if n not in (about.get('pins') or {}))      # (an item of the data itself: every lock in use, ruled)
                if not c.get('rule') or not about.get('pins') or gone or stand:
                    said = ONLY % ('of %s as it was when the program read it: %s' % (lock['name'], '; '.join(
                        ['%s is another file now (%s then, %s now)' % (n, str(about['pins'][n])[:12], str(now.get(n))[:12]) for n in gone] +
                        (['%s go%s on too, and the report is not about it' % (', '.join(stand), 'es' if len(stand) == 1 else '')] if stand and about.get('pins') else []))
                        or 'the round\'s record does not say which rule, limits and file its report is of'))
                    why = 'round %d was kept: %s: the cure is not credited' % (t['round'], said)
                    closure.settle(self.run, fid, 'left', 'reopen', why, open_reason={'class': 'unverified', 'detail': why, 'needs': []}, after='unverified',
                                   after_version=lock['name'], after_why=said, reopen_credit=dict(how=RULE, round=t['round'], outcome='unverified', refused=said, by=cl['by']),
                                   round_cure=dict(cl, evidence=ev), **dict(more, reopen=dict(more['reopen'], credit='none')))
                    continue
                cl = dict(cl, asked_of=dict(cl['asked_of'], **rule_file(about['pins'], it.get('shot'))))      # what the report is about: the lock(s) and the file(s) it read
                more['round_cure'] = dict(cl, evidence=ev)      # the round's own answer, in the form of every item of a kept round: here the program's report (`by`: its tasks)
                cl = dict(cl, rule=c['rule'], limits=c['limits'], raised=c['raised'])
                says = 'closed on %s: the rule that raised it (%s), made again by its program (%s) on %s, the version that goes on; the report that ' \
                       'raised it: %s. No seat was asked' % (REPORT, c['rule'], ', '.join(cl['by']) or 'no task named', lock['name'], c['raised']['record'])
                more.update(after='cured', after_version=lock['name'], after_why=None, open_reason=None, closing=cl,
                            evidence=dict(ev, report=c.get('record'), rule=c['rule'], about=about), reopen=dict(more['reopen'], credit=RULE),
                            reopen_credit=dict(how=RULE, round=t['round'], record=ev['record'], report=c.get('record'), outcome='cured', version=cl['asked_of']['version'],
                                               by=cl['by'], rule=c['rule'], limits=c['limits'], raised=c['raised'], says=says))
                closure.settle(self.run, fid, 'repair', 'reopen', 'cured on %s with version %d of the data (round %d): %s'
                               % (lock['name'], t['to']['version'], t['round'], says), **more)
                continue
            if not tried:
                why = 'no reopen round was left for it (reopen_rounds %d)' % self.cfg['reopen_rounds'] if trials else 'the clock of the reopen stage ended before a round'
            elif time.time() >= self.until and not tried[-1].get('checks'):
                why = 'the clock of the reopen stage ended (%s)' % tried[-1]['why']
            else:
                why = tried[-1]['why']
            clock = not tried or (time.time() >= self.until and not tried[-1].get('checks'))
            last = tried[-1] if tried else {}
            said = {'class': reason(tried[-1] if tried else None, clock), 'detail': why,
                    'needs': ['data'] + (['set'] if (last.get('depends') or {}).get('others') else []) + ([LOOK] if last.get('unseen') else [])}
            if last.get('unseen') and self.ns['CLOSURE'].mode() != 'act':      # the key with which the round could have been kept, for whoever reads the delivery
                said['config'] = dict(closure='act')
            closure.settle(self.run, fid, 'left', 'reopen', 'the data was reopened and the earlier version kept (version %d, round %d of %d): %s'
                           % (data, tried[-1]['round'], self.cfg['reopen_rounds'], why) if tried else why, open_reason=said, **more)
        self.unasked(trials)

    def stays(self, fid, lab, t, lock, c, checks=None, watch=False):
        """An item whose views a KEPT round did not change (every picture the same bytes in the new lock as in the
        lock before: trial, `unchanged`): that is no evidence of a cure and closes nothing, and it is no ground
        against a round that cured another finding. The item is not settled: its state, who gave it, the words
        and the reason stay as they were. Beside them the stage says what it did and found (`reopen`: round,
        record, decision kept, outcome unchanged, credit none; lock: the new lock; replaced: the version before
        the round; views: every picture that was read, with the sha256 of its bytes in `replaced` (original) and
        in `lock` (trial); says; `reopen_label`; `reopen_checks` for an item of the order). c: the record of
        the round's check of it."""
        said = dict(round=t['round'], record='reopen/r%d/round.json' % t['round'], decision='kept', outcome=UNCHANGED, credit='none', lock=lock['name'],
                    replaced=lock['replaces'], views=c.get('views'), says=STAYS % (t['round'], lock['name'], lock['replaces']), **({'watch': True} if watch else {}))
        new = dict(reopen=said, reopen_label=lab, **({'reopen_checks': checks} if checks is not None else {}))
        with closure.ledger(self.run) as d:
            for x in d['items']:
                if x['id'] == fid and any(x.get(k) != v for k, v in new.items()):
                    x.update(new)

    def module_author(self, sid, of):
        """The session whose out folder holds the modules of a version of a shot."""
        return owner.source(writer(of, self.cfg, self.run, sid), sid)

    def unasked(self, trials):
        """A kept round whose new lock was made from a module that its author was not asked about again: the film
        goes on with it, and a finding says so (carried()). The ids of those findings."""
        return [self.carried(self.module_author(sid, a['of']), sid, t, a.get('why') or 'no answer')
                for t in trials if t.get('kept') for sid, a in sorted((t.get('asked') or {}).items()) if not a.get('answer') and sid in t['locks']]

    def carried(self, task, sid, t, unasked, shown=(), check=(), says=None):
        """The finding that a kept round leaves for work that goes on as it was written, with the earlier version
        of the data in view, without its author having been asked again: the session stands on that version by
        what it was shown, and no rule measures everything a session can take from what it sees. Left, class
        unverified, in the ledger once (the same id whoever finds it: the stage for the modules of the shots it
        locked again, the gate before the farm for every session the dependency record names). Returns its id."""
        lock = (t['locks'].get(sid) or {}).get('name') if sid else None
        text = '%s wrote its work with version %d of the data in view%s. The data is version %d since round %d of the reopen stage; the work goes on as it was written%s.' % (
            task, t['from']['version'], ' (it was shown %s)' % ', '.join(list(shown)[:6]) if shown else '', t['to']['version'], t['round'],
            ', in %s' % lock if lock else '')
        it = closure.add(self.run, 'reopen', sid, 'carried_' + task, text, version=lock,
                         reopen_carried=dict(task=task, round=t['round'], data_from=t['from']['version'], data_to=t['to']['version'], shown=list(shown),
                                      rules_held_by=list(check), asked=None, unasked=unasked, **({'record_says': says} if says else {})))
        if it['state'] == 'open':
            why = 'its author did not answer for it on the new version (%s); %s; nothing shows that the work holds no value taken from the earlier version' % (
                unasked, 'the rules of %s held, and they do not measure every such value' % ', '.join(list(check)[:4]) if check else 'no check by name answers for it')
            closure.settle(self.run, it['id'], 'left', 'reopen', why, open_reason={'class': 'unverified', 'detail': why, 'needs': []})
        elif says and not (it.get('reopen_carried') or {}).get('record_says'):      # the stage wrote it first: what the record says of the session comes beside it
            with closure.ledger(self.run) as d:
                for x in d['items']:
                    if x['id'] == it['id']:
                        x['reopen_carried'] = dict(x.get('reopen_carried') or {}, record_says=says, shown=list(shown), rules_held_by=list(check))
        return it['id']

    def statements(self, t):
        """The authors of a kept round whose work goes on on the word of an author who was asked again:
        {result id of the dependency record: dict(by: the session that answered, says, record, answer)}, and
        {result id: shot} for the authors a shot's module stands on.
          nothing depends   the author says that nothing in the work depends on what changed
          changed           the author of the shot in this round changed the module and handed it in for the new
                            version: what is left in it of the session before goes on on that word (the changed
                            module itself is a new version of the shot: kept only with the close look, unseen())
          rewritten         an author from whose work the module descends said that it DEPENDS on what changed, and
                            the author of the shot in this round handed in a changed module: both are said
        None of them is a verification."""
        out, shot = {}, {}
        asked = (t or {}).get('asked') or {}
        for sid, a in sorted(asked.items()):
            if a.get('answer') in ('nothing depends', 'changed'):
                rid = 'task:' + self.module_author(sid, a['of'])
                says = a.get('statement') if a['answer'] == 'nothing depends' else \
                    'it changed the module and handed it in for the new version (%s): %s' % (', '.join(a.get('modules') or []), a.get('statement'))
                out[rid], shot[rid] = dict(by=a['task'], says=says, record='reopen/asked/%s.json' % a['task'], answer=a['answer']), sid
        for rid, a in sorted(((t or {}).get('others') or {}).items()):
            if a.get('kind') == 'module':
                shot[rid] = a['shots'][0]
            if a.get('answer') == 'nothing depends':
                out[rid] = dict(by=a['task'], says=a.get('statement'), record='reopen/asked/%s.json' % a['task'], answer='nothing depends')
            elif a.get('answer') == 'depends' and a.get('kind') == 'module' and all((asked.get(sid) or {}).get('answer') == 'changed' for sid in a['shots']):
                new = [asked[sid] for sid in a['shots']]
                out[rid] = dict(by=new[0]['task'], record='reopen/asked/%s.json' % new[0]['task'], answer='rewritten', said_by=a['task'],
                                says='%s, asked for %s, said that the module depends on what changed (%s); the module was written again in the round by %s (%s)' % (
                                    a['task'], a['of'], a.get('statement'), ', '.join(x['task'] for x in new), '; '.join(str(x.get('statement')) for x in new)))
        return out, shot

    def made(self, trials):
        """The sessions the rounds themselves started, as results of the dependency record: the writer of each
        round, the authors' sessions it asked, the seats and programs that checked its findings. What they made is
        the round's own work on the new version: the round's checks answer for it, nobody is asked again about it."""
        out = set()
        for t in trials or ():
            names = [t.get('writer')] + [a.get('task') for a in list((t.get('asked') or {}).values()) + list((t.get('others') or {}).values())]
            for c in list((t.get('checks') or {}).values()) + list((t.get('watch') or {}).values()):
                names += [v.get('name') for v in c.get('votes') or []] + list(c.get('by') or [])
            out |= {'task:' + str(n) for n in names if n}
        return out

    def checked(self, t):
        """What the round itself checked on the version it kept: the list an author's statement points to
        (pointer()), beside the statement and never in its place. It is written once, into the round's record
        (RUN/reopen/r<k>/round.json, `checked`), and nowhere under what the film lacks: a finding that was cured
        is nothing the film lacks.
        dict(locks: {shot: dict(lock, proof, placed_by_data: what the data places in the lock, verified by its
        data rules)}, items: {finding: dict(shot, outcome, by: the seats or the program that saw it on the new
        lock)}, look: {shot: the record of the close look at the whole new lock (closure "act"), None where
        nothing looked at it})."""
        import pilots
        points = (lib.read_json(self.folder / 'points.json') or {}).get('result') or []
        locks = {s: row for s, row in sorted((t.get('locks') or {}).items()) if row.get('proof')}
        look = {}
        for s, row in locks.items():
            e = self.ns['locked'](row['name'], s)
            f = self.ns['CLOSURE'].second_file(s, e['dir']) if e.get('dir') and pilots.chosen(self.run, s) else None
            look[s] = str(f.relative_to(self.run)) if f is not None and f.is_file() else None
        items = {p['id']: dict(shot=p.get('shot'), outcome=outcome_of(c), by=[v['name'] for v in c.get('votes') or []] or list(c.get('by') or []))
                 for p in points for c in [(t.get('checks') or {}).get(p['id'])] if c}
        for fid, c in sorted((t.get('watch') or {}).items()):      # a finding the seats did not find before the round, seen cured on the new lock too (watch)
            items[fid] = dict(shot=c.get('shot'), outcome=outcome_of(c), by=[v['name'] for v in c.get('votes') or []], watch=True)
        return dict(locks={s: dict(lock=row['name'], proof=row['proof'], placed_by_data=row.get('followed') or []) for s, row in locks.items()},
                    items=items, look=look)

    def pointer(self, t, sid=None):
        """From an author's statement to what the round itself checked on the version it kept (checked()): the
        round's record by path and key, and the shots it is about (the shot of the module the statement is
        about; every shot the round locked again for a statement about other work). A pointer and no list: the
        row of a statement names no finding."""
        return dict(record='reopen/r%d/round.json' % t['round'], key='result.checked',
                    shots=[sid] if sid else sorted(s for s, row in (t.get('locks') or {}).items() if row.get('proof')))

    def again(self, result, fx):
        """Right after the stage, once its record is written (stage/5-reopen.json `final` is "what goes on" for
        every reader from here on), for the shots a kept round locked again:
          1. the checks of the ledger's other package are made on the new lock (checks/closure.py `checks_of`,
             where the tree has it: the verify seats put the stated problems of the shot to the version that goes
             on; [(shot, out folder of the version before the round, out folder of the new lock)]);
          2. every other item of these shots is restated for the new version (restate); an item of the look that
             the round's own look no longer raises waits from here on, as a finding of the round does;
          3. every finding that waits (the kept round's own seats saw it cured, or its own look no longer raises
             it) gets its answer from seats that are not the round's, and is closed or left on that answer
             (credit).
        Made once (RUN/reopen/restated.json: dict(shots, checks, items), and `credit` where a finding waited);
        None when no round was kept."""
        if not result['shots']:
            return None

        def make():
            shots = [(sid, fx['shots'][sid]['dir'], result['final'][sid]['dir']) for sid in sorted(result['shots'])]
            hook = getattr(self.ns.get('CLOSURE'), 'checks_of', None)
            if hook:
                hook(shots)
            items = self.restate(result)
            credit = self.credit(result)
            out = dict(shots={sid: [result['shots'][sid]['of'], result['shots'][sid]['name']] for sid in sorted(result['shots'])},
                       checks='checks_of' if hook else None, items=items)
            return dict(out, credit=credit) if credit else out
        return once(self.folder / 'restated.json', result['receipt'], make)

    def credit(self, result):
        """A kept round closes nothing on the answer of its own seats: every finding they saw cured is open, with
        `reopen.credit: pending` and their record under `round_cure` (settle), and so is an item of the look
        that the round's own look no longer raises (restate; `reopen.look`). Here, when the checks of the
        ledger's other package have been made on the new locks (again), this stage alone settles each of them:
          - the item carries `verify` about the new lock (checks/closing.py, where `closure_verify` asks): it is
            read by its outcome and nothing more is asked, WHERE ITS VOTES NAME JUDGING SEATS OF THE RUN that
            were started and ended, one for each vote (record_lack, as at the first question); a record that
            names nobody of the run is no answer, the stage asks its own outside seats, and the record stays
            beside (`reopen_credit.unseated`). `cured`, by seats that are not the round's, every
            vote with a name of its own and saying cured itself (`closing.by` is exactly those names, and
            `evidence.votes` the record's votes restated as answer rows, vote_rows): closed, WHERE THOSE NAMES
            ARE AT LEAST first_number (below). A whole `cured` of fewer names is NOT ENOUGH and its names are
            NOT COUNTED: the stage asks its own outside seats, the full number, and credits the cure only on
            those; the record stays beside for the reader (`reopen_credit.short`, `evidence.short`). A
            closing names either the record's seats, all of them, or the sessions the stage asked: never a
            mix. `still there`, `worse`, `unverified`: left, with that outcome and the record's reason
          - no such record (the key off, a tree without that check, a record about another version, an item its
            bounds left out): the stage's own question, in the form of the first one (owner_views.checks,
            judge/OWNER_CHECK.md; tasks reopenclose<round>_<n>_<i>; pictures in RUN/reopen/credit): NEW sessions
            of the finding's seats, the view of the version the finding was said of (where that lock is not
            there: of the lock the round replaced) beside the same view of the new lock, and a question that does
            not say a cure was tried. Every seat cured: closed. Anything else, or no answer before the stage's
            clock ends: left, with the reason
          THE NUMBER is the first question's (first_number: max(2, `closure_drop`), never one seat): a cure is
          credited only on at least that many OUTSIDE seats that all say cured. A finding whose own seats are
          fewer is put to further outside seats up to the number (further: new sessions under names of their
          own, `added<k>`, never a seat of the round, never the writer; the same pairs, the same question;
          `reopen_credit.added`). Every answer row says its model, and `reopen_credit.seats_said`,
          `closing.seats_said` say in words how many seats of which models answered (seats of one model are
          said as that). Fewer valid `cured` answers than the number: left and told, as at the first question
          - an item that something else has settled meanwhile is not written over (`reopen.credit: none`)
        Closed: `repair` by `reopen` (`note` for an item the first question had closed, whose lock a round for
        another finding replaced), `closing` built from the outside answer, `round_cure` beside it.
        `reopen.credit` then says `verify` or `seats`, and `none` where no cure was credited; `reopen_credit` says
        who answered, of which two versions, and what they were asked. Returns {id: `reopen_credit`}, read back
        from the ledger (a start after a stop inside this step gives the same)."""
        rnd = max(row.get('round') or 0 for row in result['shots'].values())      # (a stage keeps at most one round)
        need = first_number(self.cfg)               # the number of outside seats a cure is credited on: the first question's
        waiting = [it for it in closure.items(self.run) if (it.get('reopen') or {}).get('credit') == PENDING]
        groups, asked, new, old, order = [], {}, {}, {}, {}
        if waiting:
            new = {sid: self.ns['locked'](row['name'], sid) for sid, row in sorted(result['shots'].items())}
            old = {sid: self.ns['locked'](row['of'], sid) for sid, row in sorted(result['shots'].items())}
            order = {x['id']: n for n, x in enumerate((lib.read_json(self.folder / 'input.json') or {}).get('result') or [], 1)}
            place = {x['id']: len(order) + k for k, x in enumerate(closure.items(self.run), 1)}      # (an item of the look is not of the order: its number is its place in the ledger, after the order's)
            self.until = self.o.until = result['until']
        for it in waiting:
            r, fid, sid = it['reopen'], it['id'], it.get('shot')
            cure = it.get('round_cure') or {}
            if (it['state'], it.get('by')) != ('open', 'reopen') or sid not in new:      # settled by something else meanwhile: that stands
                with closure.ledger(self.run) as d:
                    for x in d['items']:
                        if x['id'] == fid:
                            x.update(reopen=dict(r, credit='none'), reopen_credit=dict(how='stands', round=rnd, state=x['state'], by=x.get('by'),
                                                                                      why='settled by %s before this stage read it: not written over' % x.get('by')))
                continue
            lock = new[sid]
            got = answered(it, lock['name'])
            if got and got.get('pin') and pin_of(lock) and got['pin'] != pin_of(lock):      # (the record of the question names another saved file than the lock's own check)
                got = None
            names, rows, whole = vote_rows(got)       # (whole: every vote has a name of its own and says cured itself; the rows restate the record's votes)
            outside = bool(got) and whole and not set(names) & set(cure.get('by') or ())      # a whole record of seats that are not the round's
            # The record is read in place of the stage's own question only where it names judging seats of the run that started and ended (record_lack,
            # as at the first question: sighting). One that names nobody of the run is no answer, whatever it says: the stage's own seats are asked below
            lack = record_lack(self.run, got) if got and (got['outcome'] != 'cured' or outside) else None
            unseated = dict(record='verify', outcome=got['outcome'], by=names, votes=rows, why=lack, question=got.get('question'),
                            **({'pin': got['pin']} if got.get('pin') else {})) if lack else None
            # A whole `cured` of FEWER outside seats than the number is not enough, and its names are not counted: the stage's own seats are asked below
            short = not lack and bool(got) and got['outcome'] == 'cured' and outside and len(names) < need
            if got and not lack and not short and (got['outcome'] != 'cured' or outside):
                self.credited(it, lock, rnd, dict(how='verify', record='verify', outcome=got['outcome'], version=lock['name'], by=names, seats=rows, question=got.get('question'), pin=got.get('pin'),
                                                   need=need, seats_said=seats_said(rows, self.cfg), shown=dict(original=got.get('before'), trial=lock['name']),
                                                   reason=str(got.get('why') or '; '.join('%s: %s' % (v.get('name'), v.get('reason')) for v in got.get('votes') or []
                                                                                              if isinstance(v, dict) and v.get('reason')) or '')[:600]))
                continue
            of = ((it.get('reopen_label') or {}).get('seen') or {}).get('of') or said_of(it)
            try:
                e = self.ns['locked'](of, sid) if of and of != lock['name'] else None
            except Exception:                       # (a name that is no version of this shot)
                e = None
            e, what = (e, 'the version it was found in') if e and e.get('valid') else (old[sid], 'an earlier version of the shot')
            at = e if it.get('source') == 'close' else lock      # (a close look keeps its own cut: it is found in the lock the look was made on)
            p = asked[fid] = dict(self.point(order.get(fid) or place[fid], it, lock=at, ver=old[sid]['name']), question=ASKED % (it['text'], e['name'], what, lock['name']),
                                  before=e['name'], item=it)
            # THE NUMBER: the finding's seats filled up to it with further outside seats (new sessions, none of them a seat of the round or a writer).
            # A record of fewer seats is counted in nothing: the stage asks the full number itself, and the record stays beside for the reader
            own = p['seats']
            p['seats'] = further(own, self.cfg)
            p['added'] = [x['name'] for x in p['seats'][len(own):]]
            if short:
                p['short'] = dict(record='verify', by=names, votes=rows, need=need, question=got.get('question'), **({'pin': got['pin']} if got.get('pin') else {}))
            if unseated:
                p['unseated'] = unseated
            g = next((g for g in groups if g[0].get(sid, e)['name'] == e['name']), None)
            if g is None:
                groups.append(({}, []))
                g = groups[-1]
            g[0][sid] = e
            g[1].append(p)
        for before, points in groups:
            got = owner_views.checks(self.folder / 'credit', rnd, points, before, new, self.ns['jprompt'], self.o.ask, prefix=CREDIT)
            late = time.time() >= self.until
            for p in points:
                c, it = got[p['id']], p['item']
                clock = late and c['outcome'] == 'unverified' and not any(v.get('answer') for v in c['votes'])      # no seat was started, or none answered in time
                seats = [dict(seat=v['seat'], model=v['model'], session=v['name'], answer=(v.get('answer') or {}).get('outcome')) for v in c['votes']]
                votes = seats                       # (the answers of the sessions this stage asked, and no others)
                cured = [v['session'] for v in votes if v['answer'] == 'cured']
                # THE CREDIT, the one place: every outside answer says cured, and the seats that say so are at least the number
                closes = c['outcome'] == 'cured' and len(cured) == len(votes) and len(set(cured)) >= need
                few = '%d of the %d answers say cured (%s), and a cure is credited only where every seat that is not the round\'s says so and they are at least %d' % (
                    len(cured), len(votes), ', '.join(cured), need) if c['outcome'] == 'cured' and not closes else None
                # (whose answer held it, by name: who saw it there, who could not tell or gave no answer; said in the words where nothing is credited)
                saw, blind = [v['session'] for v in votes if v['answer'] in THERE], [v['session'] for v in votes if v['answer'] not in THERE + ('cured',)]
                whose = '; '.join(x for x in ('%s saw it there' % ', '.join(saw) if saw else '', '%s could not tell or gave no answer' % ', '.join(blind) if blind else '') if x)
                two = beside(it, new[it['shot']]['name'], pin_of(new[it['shot']])) if closes else None
                self.credited(it, new[it['shot']], rnd, dict(
                    how='seats', record='reopen/restated.json', outcome=c['outcome'] if closes or c['outcome'] != 'cured' else 'unverified', version=new[it['shot']]['name'],
                    by=[v['session'] for v in votes], seats=votes, need=need, added=p['added'], seats_said=seats_said(votes, self.cfg),
                    saw=saw, cannot_tell=blind, **({'whose': whose} if whose and not closes else {}), **({'short': p['short']} if p.get('short') else {}),
                    **({'unseated': p['unseated']} if p.get('unseated') else {}),
                    pin=pin_of(new[it['shot']]), **({'beside': two} if two else {}),
                    sessions='new sessions, started after the round was kept; none of them is a seat of the round (the round\'s: %s)'
                             % (', '.join((it.get('round_cure') or {}).get('by') or ()) or (
                                 'the judges of its look, whom no task names (%s)' % ((it.get('round_cure') or {}).get('evidence') or {}).get('look')
                                 if (it.get('reopen') or {}).get('look') else 'none')),
                    question=p['question'], question_says_a_cure_was_tried=False, shown=dict(original=p['before'], trial=new[it['shot']]['name']),
                    frames=(p.get('place') or {}).get('frames'), view=(p.get('place') or {}).get('view'), clock=clock,
                    reason='the clock of the reopen stage ended before a seat answered' if clock else str(few or p.get('blocked') or c.get('reason') or '')[:600]))
        return {x['id']: x['reopen_credit'] for x in sorted(closure.items(self.run), key=lambda x: x['id'])
                if (x.get('reopen') or {}).get('round') == rnd and x.get('reopen_credit')}

    def credited(self, it, lock, rnd, ans):
        """One finding that waited (credit): closed on the outside answer `cured`, left on any other, by this stage.
        A `cured` of the stage's own seats beside an answer under that version name that says the finding is there
        (`beside`: the record of `verify` the stage did not read as the answer) closes nothing: left, class still,
        both answers under `reopen_credit` (`seats`, `beside`)."""
        fid, r, cure = it['id'], it['reopen'], it.get('round_cure') or {}
        ev, name, watch, look = cure.get('evidence') or {}, lock['name'], bool(it['reopen'].get('watch')), bool(it['reopen'].get('look'))
        first = '%s; round %d was kept for another finding and locked the shot again' % (ev.get('first_why'), rnd) if watch else 'round %d was kept' % rnd
        own = 'the look of the round itself did not raise this on %s' % name if look else 'its own seats saw this cured on %s' % name
        who = ', '.join(ans.get('by') or ()) or 'no seat'
        waited(self.run, fid)
        two = ans.get('beside')
        if ans['outcome'] == 'cured' and not two:
            n = len(ans['by'])
            words = ans.get('seats_said') or seats_said([v for v in ans.get('seats') or [] if isinstance(v, dict)], self.cfg)
            why = ('%s: its own seats and seats that are not the round\'s (%s; %s) see it cured on %s' % (first, who, words, name) if watch else
                   'cured on %s with version %s of the data (round %d): %sseen there by seats that are not the round\'s (%s; %s)' % (
                       name, ev.get('data_version'), rnd, 'the look that raised it does not raise it, and it is ' if look else '', who, words))
            closure.settle(self.run, fid, 'note' if watch else 'repair', 'reopen', why, open_reason=None, after='cured', after_version=name, after_why=None,
                           reopen=dict(r, credit=ans['how']), reopen_credit=dict(ans, round=rnd),
                           evidence=dict({k: v for k, v in ev.items() if k not in ('votes', 'first_why')}, record=ans['record'], frames=ans.get('frames', ev.get('frames')),
                                         view=ans.get('view', ev.get('view')), votes=ans.get('seats') or ans['by'], round=dict(record=ev.get('record'), votes=ev.get('votes')),
                                         seats_said=words, **({'short': ans['short']} if ans.get('short') else {})),
                           # (`pin`, THE ONE PLACE: the file the answer is about, as the answer's own record says it. Credit `seats`: the lock's own check, read when the
                           # seats were asked. Credit `verify`: the `pin` of that record; where it has none the key is left out, never written as None)
                           closing=dict(question=ans.get('question') or cure.get('question'),
                                        asked_of=dict(version=name, proof=lock['proof'], frames=ans.get('frames', ev.get('frames')), **({'pin': ans['pin']} if ans.get('pin') else {})),
                                        by=list(ans['by']), author=cure.get('author'), answer='cured', margin=dict(asked=n, against=0, flip=1, **{'for': n}),
                                        seats_said=words))
            return
        said = ('no answer about %s came from seats that are not the round\'s (%s)' % (name, ans['reason']) if ans.get('clock') or not ans.get('by') else
                BESIDE % (name, who, ', '.join(two['says']), two['why']) if two else
                'seats that are not the round\'s (%s) answered of %s: %s%s%s' % (who, name, ans['outcome'], ' (%s)' % ans['reason'] if ans.get('reason') else '',
                                                                                 '; %s' % ans['whose'] if ans.get('whose') else ''))
        why = '%s: %s; %s: the cure is not credited' % (first, own, said)
        cls = 'bounds' if ans.get('clock') else 'still' if two else {'still there': 'still', 'worse': 'worse'}.get(ans['outcome'], 'unverified')
        closure.settle(self.run, fid, 'left', 'reopen', why, open_reason={'class': cls, 'detail': why, 'needs': []},
                       after='still' if two or ans['outcome'] in THERE else 'unverified', after_version=name, after_why=said if two else ans.get('reason') or said,
                       reopen=dict(r, credit='none'), reopen_credit=dict(ans, round=rnd))

    def restate(self, result):
        """After a kept round: every other item of a shot that was locked again, which was settled on a version
        before without being closed (left, or a note for an author), is put to the version that goes on. The
        round itself closes nothing: an item is closed only on the answer of the check that raised it, asked of
        the new version, and its reason is stated for that version otherwise.
          - an item of the close look or the target probe (closure "act"): the same look was made on the new lock
            (Closure.second, in the trial) and the ledger holds its answer beside the item (`after`). That look
            was made inside the round and its judges are the round's own, so `cured` closes nothing: the item
            WAITS as a finding of the round does (open by `reopen`, `reopen.credit: pending`, `reopen.look`,
            the look's answer under `round_cure`) and is closed or left by the credit step, on the answer of
            seats that are not the round's (credit). Still raised or not judged -> left, with that for a reason
          - an item another check put to the new lock meanwhile (`after_version` is the new lock: the verify seats
            of checks/closing.py, called in again()): what that check wrote stands
          - any other item (and a shot without a look at its new lock): nothing asked it again here. It keeps its
            state, its reason says on which version it was raised and that the version that goes on was not
            checked for it (`restated`), and the ledger's own fields say the same (after: unverified, after_version:
            the new lock). Beside an item of the check of the preview is set, at the scene's end, what the check
            of the farm's frames found (late). Its state is kept HERE, at the round, so that what still comes
            after the round can take it first (the seats of the other package, the look, the farm's check). At
            the scene's end a NOTE among them that nobody has asked of the version that goes on does not stay a
            note: it is left by this stage, and told (late).
        `result`: the stage's record. Returns the ids restated, read back from the ledger."""
        kept = [t for t in result['trials'] if t['kept']]
        if not kept or not result['shots']:
            return []
        order = set(result.get('ordered') or ())
        for sid, row in sorted(result['shots'].items()):
            new, e = row['name'], result['final'][sid]
            t = next(x for x in reversed(kept) if sid in x['locks'])
            rec = 'reopen/r%d/round.json' % t['round']
            for it in closure.items(self.run, shot=sid):
                if it['id'] not in order and self.lapsed(it, new, t, rec):
                    continue
                if it['id'] in order or it['state'] not in ('left', 'note') or it.get('version') == new or (it.get('restated') or {}).get('version') == new:
                    continue
                ro = it.get('reopen') if isinstance(it.get('reopen'), dict) else {}
                if ro.get('outcome') == UNCHANGED and ro.get('lock') == new:      # its views are the same bytes in the new lock: it stays as it was, words included (stays)
                    continue                        # (a mark of an earlier round, about another lock, says nothing of this one)
                said = dict(version=new, raised_on=it.get('version'), data_version=t['to']['version'], round=t['round'], record=rec)
                if it.get('source') in ('close', 'targets') and it.get('after_version') == new:
                    k = it['id'].split(':', 2)[2]
                    by = sorted(q.stem for q in (self.run / 'tasks').glob(('close_%s_%s_*.json' if it['source'] == 'close' else 'pilot_probe_%s*.json')
                                                                         % ((new, k) if it['source'] == 'close' else (new,))))
                    frames, passes = it.get('window') or it.get('frames'), it.get('after_passes')
                    look = str(self.ns['CLOSURE'].second_file(sid, e['dir']).relative_to(self.run))
                    if it.get('after') == 'cured':  # the round's own look: it waits for seats that are not the round's (credit), as the round's findings do
                        # (`by`: the tasks of that look, read from the run's task files. Where none can be named it is empty: a file path is no
                        # seat, and the look's record is under `evidence.look`. No margin is written: a margin counts seats, and what the look
                        # counted are its passes, kept as they are under `evidence.passes`)
                        pin = pin_of(self.ns['locked'](new, sid))
                        why = 'round %d was kept and locked the shot again (version %d of the data): %s' % (t['round'], t['to']['version'], LOOKED % (new, new))
                        pend(self.run, it['id'], why, open_reason={'class': 'unverified', 'detail': why, 'needs': []}, restated=dict(said, verified=True),
                             was=dict(state=it['state'], by=it.get('by'), why=it.get('why'), **({'open_reason': it['open_reason']} if it.get('open_reason') is not None else {})),
                             reopen=dict(round=t['round'], record=rec, decision='kept', outcome='cured', credit=PENDING, look=True),
                             round_cure=dict(question=it.get('what') or it.get('text'), asked_of=dict(version=new, proof=row['proof'], frames=frames, **({'pin': pin} if pin else {})),
                                             by=by, author=t['writer'], answer='cured', margin=None,
                                             evidence=dict(record=rec, look=look, lock=new, replaced=t['locks'][sid]['replaces'], data_version=t['to']['version'],
                                                           data_pin=lib.fingerprint(t['to']['pin']), frames=frames, passes=passes, votes=by)))
                    else:
                        still = it.get('after') == 'still'
                        why = ('the look that raised it still raises it on %s, the version that goes on after the data was reopened (version %d, round %d)%s'
                               if still else 'the look at %s, the version that goes on after the data was reopened (version %d, round %d), did not judge it%s') \
                            % (new, t['to']['version'], t['round'], ': %s' % it['after_why'] if it.get('after_why') else '')
                        closure.settle(self.run, it['id'], 'left', 'reopen', why, restated=dict(said, verified=still),
                                       open_reason={'class': 'still' if still else 'unverified', 'detail': why, 'needs': []})
                elif it.get('after_version') == new:
                    continue                        # another check put it to the new lock (the verify seats): what it wrote stands
                else:
                    was = str(it.get('why') or '').split(' [raised on ')[0]
                    why = '%s [raised on %s; the version that goes on is %s, locked again on version %d of the data (round %d): %s]' % (
                        was, it.get('version'), new, t['to']['version'], t['round'],
                        'the check of the farm\'s frames is asked at the scene\'s end' if it.get('source') == 'qc' else 'the check that raised it was not made on it again')
                    closure.settle(self.run, it['id'], it['state'], it['by'], why, restated=dict(said, verified=False), after='unverified', after_version=new,
                                   after_why='nothing asked it of %s, the version that goes on after the data was reopened' % new)
        last = kept[-1]                             # a rule's credit on the data itself (no shot) was about the data version of its round, and every lock of it
        every = sorted(x['name'] for x in last['locks'].values())      # (the form of rule_file for a finding of the data itself)
        for it in closure.items(self.run):
            if it.get('shot') is None and it['id'] not in order:
                self.lapsed(it, every, last, 'reopen/r%d/round.json' % last['round'])
        # (read back, so that a start after a stop inside this step gives the same list)
        return sorted(x['id'] for sid, row in result['shots'].items()
                      for x in closure.items(self.run, shot=sid) if (x.get('restated') or {}).get('version') == row['name'])

    def lapsed(self, it, new, t, rec):
        """A credit is about ONE version: the closing names it (`closing.asked_of.version`, and the file,
        `asked_of.pin`). An item this stage closed on a credit (`reopen.credit`: seats, verify or rule) when the
        shot was another version, in a shot that a kept round has locked again since (a stage that is made a
        second time: one stage keeps one round), is not closed for the version that goes on: nobody was asked of
        it, and no program read it. It is left again, by this stage: reason class unverified, `reopen.credit`
        none, the credit it had under `reopen.credited` (how, on, pin, round, record, closing), and no `closing`
        beside it. True where the item was such a one."""
        ro, c = it.get('reopen') if isinstance(it.get('reopen'), dict) else {}, it.get('closing') if isinstance(it.get('closing'), dict) else {}
        on = (c.get('asked_of') or {}).get('version')
        if it['state'] not in ('repair', 'note') or it.get('by') != 'reopen' or ro.get('credit') not in CREDITS or not on or on == new:
            return False
        was, now = (' '.join(x) if isinstance(x, list) else str(x) for x in (on, new))
        why = ('its cure was credited on %s (credit: %s); round %d was kept since and locked %s again: %s goes on (version %d of the data), and nothing '
               'has asked it of %s. A credit is about the version it was given on: the cure is not credited' % (
                   was, ro['credit'], t['round'], 'the shot' if it.get('shot') else 'the shots', now, t['to']['version'], now))
        closure.settle(self.run, it['id'], 'left', 'reopen', why, open_reason={'class': 'unverified', 'detail': why, 'needs': []}, after='unverified', after_version=now,
                       after_why='nothing asked it of %s, the version that goes on after the data was reopened' % now,
                       restated=dict(version=new, raised_on=it.get('version'), data_version=t['to']['version'], round=t['round'], record=rec, verified=False),
                       reopen=dict(ro, credit='none', credited=dict(how=ro['credit'], on=on, round=ro.get('round'), record=ro.get('record'), closing=c,
                                                                    **({'pin': c['asked_of']['pin']} if (c.get('asked_of') or {}).get('pin') else {}))))
        with closure.ledger(self.run) as d:         # (a closing beside an item that is left would say what is no longer so)
            for x in d['items']:
                if x['id'] == it['id']:
                    x.pop('closing', None)
        return True

    def late(self):
        """The scene's end, in a scene whose data a kept round reopened: beside a finding of the check of the
        preview (qcact.py, key reel_*) on a lock before, which the round only restated, is set what the check of
        the farm's frames of the version that went on found (stage 6b-qc). That check is ANOTHER check than the
        one that raised the finding: it looks at other pictures, and no limits are on record on either side. So
        it credits nothing. Read whole and no fault of that kind in the shot: the item's words and
        `restated.farm` say what that check found. A fault of that kind in the shot's frames, or a check that
        was not read whole: it stands, with that for a reason.
        And NO NOTE STAYS UNTOLD. A note is not open: the ledger's end does not name it. So every NOTE of a shot
        that a kept round locked again, of whatever source, which nobody has asked of the version that goes on
        (restate: `restated.verified` false for that version; for an item of the preview's check: the farm's
        check found nothing and credits nothing) is settled here `left` by `reopen`, reason class `unverified`,
        with the words that say what looked and why that closes nothing, and what it was before under `was`
        (state, by, why): the ledger's end then names it, and the scene's last line counts it. An item that is
        `left` already keeps its state, its writer and its reason: it is open, and told. ONE KIND OF NOTE IS NOT
        MOVED: one that carries a record of who saw it cured on the version before the round (cure_on_record: a
        closing of a rule or of seats, the answer `cured` of the other package's seats). That closing is another
        check's, and this stage does not write over it; the delivery names such a note in the entry
        `reopen_restated` with both versions (sentences). Returns the ids it looked at."""
        if not self.on():
            return []
        st, qc = lib.read_json(self.path) or {}, lib.read_json(self.run / 'stage' / '6b-qc.json') or {}
        whole = qc.get('state') == 'done' and bool(qc.get('reports')) and not qc.get('left')
        done = []
        for sid, row in sorted((st.get('shots') or {}).items()):
            mine = closure.items(self.run, shot=sid, source='qc')
            for it in mine:
                key, said = it['id'].split(':', 2)[2], it.get('restated') or {}
                if not key.startswith('reel_') or it['state'] not in ('left', 'note') or said.get('version') != row['name'] or said.get('verified') is not False:
                    continue
                kind = key[len('reel_'):].rsplit('_', 1)[0]
                again = sorted(x['id'] for x in mine if x['id'].split(':', 2)[2].startswith('farm_%s_' % kind) and x['state'] not in ('repair', 'dismissed', 'explained'))
                tasks = [r.get('task') for r in qc.get('reports') or []]
                if whole and not again:
                    found = 'the check of the farm\'s frames of %s, the version that went on (version %s of the data), finds no fault of this kind in the shot (%s). ' \
                            'It is another check than the one that raised this on the preview of %s, with no limits on record on either side: it closes nothing' % (
                                row['name'], said.get('data_version'), ', '.join(str(x) for x in tasks) or 'stage/6b-qc.json', it.get('version'))
                    words = '%s [raised on %s; %s]' % (str(it.get('why') or '').split(' [raised on ')[0], it.get('version'), found)
                    more = dict(restated=dict(said, farm=dict(check='stage/6b-qc.json', reports=tasks, faults=[], credits=False)), after='unverified',
                                after_version=row['name'], after_why=found)
                    if it['state'] == 'note' and not cure_on_record(it, run=self.run):
                        # nobody has asked it of the version that goes on, and what looked credits nothing: no note stays untold
                        closure.settle(self.run, it['id'], 'left', 'reopen', words, open_reason={'class': 'unverified', 'detail': words, 'needs': []},
                                       was=dict(state=it['state'], by=it.get('by'), why=it.get('why')), **more)
                    else:                           # (an item that is left already, or a note with another check's closing: its state and writer are kept)
                        closure.settle(self.run, it['id'], it['state'], it['by'], words, **more)
                else:
                    why = 'the check of the farm\'s frames of %s finds a fault of this kind in the shot (%s)' % (row['name'], ', '.join(again)) if again else \
                        'raised on the preview of %s; the check of the farm\'s frames of %s, the version that went on, was not read whole' % (it.get('version'), row['name'])
                    closure.settle(self.run, it['id'], 'left', 'reopen', why, restated=dict(said, verified=bool(again)), after='still' if again else 'unverified',
                                   after_version=row['name'], after_why=why, open_reason={'class': 'still' if again else 'unverified', 'detail': why, 'needs': []})
                done.append(it['id'])
            # every OTHER note of the shot that nobody has asked of the version that goes on, of whatever source (restate left it its state at the round)
            for it in closure.items(self.run, shot=sid):
                said = it.get('restated') or {}
                if it['id'] in done or it['state'] != 'note' or said.get('version') != row['name'] or said.get('verified') is not False or cure_on_record(it, run=self.run):
                    continue
                words = '%s Nothing has asked it of %s since: it is no note any more, it stands' % (str(it.get('why') or '').rstrip(), row['name'])
                closure.settle(self.run, it['id'], 'left', 'reopen', words, open_reason={'class': 'unverified', 'detail': words, 'needs': []},
                               was=dict(state=it['state'], by=it.get('by'), why=it.get('why')))
                done.append(it['id'])
        return done

    def end(self, fx):
        """The scene's end, before the ledger is closed (sched.py): what a kept round left to the checks of the
        farm (late). The stage's sentences are said here as the ledger stands BEFORE its end, and read once more
        after it (counted): the ledger's end may still change an item they name. The record of what stays open
        upstream (config reopen_report) is made after that end (upstream); here only what is open is noted."""
        self.at_end = dict(fx=fx, said={})
        self.late()
        self.named()
        self.at_end['said'] = {k: v and v['what'] for k, v in (self.sentences(fx) or {}).items()}
        self.at_end['open'] = {it['id'] for it in closure.items(self.run, state='open')} if reports(self.cfg) else set()     # (reopen_report) what is open before the ledger's end

    def sentences(self, fx, after=False):
        """The scene's end: three things the stage says in ONE SENTENCE OF ITS OWN each, in an entry of the film's
        delivery record BESIDE `lacks` (told_by reopen; what: the sentence; items) and in the scene's log at its
        end, where a person reads first. None is a lack of its own; none is counted in the scene's last line.
        THEY ARE READ TWICE: before the ledger's end (end) and once more after it (counted; after: True), on the
        ledger as its end left it. The ledger's end can leave open an item that was closed when the stage spoke
        (the closing standard of the ledger's other package, where it acts), and the delivery says what STANDS
        when it is written: the second reading writes an entry again only where it differs, and says in the log
        only what changed. What the stage did stays in its own record (stage/5-reopen.json: `seen_cured`,
        `first`), which is not rewritten. Both readings read the ledger alone, so a scene that is started again
        after its end says the same.
          reopen_first   the findings the FIRST QUESTION closed (settle; no round of the data was ordered for
                         them): for each the version it was said of, the version it was asked of, how many seats
                         of which models said cured, and who; with the number the question takes (first_number)
                         and, where `closure_drop` is below it, the words that the stage is stricter there than
                         the tree's closing. `items` are those that STAND as closed (a note by reopen with that
                         closing). One that did not stay so (its history holds the stage's note, and it is
                         another writer's now) is listed by value under `not_followed` (id, shot, said_of,
                         asked_of, state, by, reason, why, and `no_closing` where the item carries the closing
                         that did not stand), and the sentence says how many were closed, how many did not
                         stay closed and how many stand. `not_followed` holds only what the ledger counts as
                         open (state `left` or `open`). One that another writer SETTLED since (its history
                         holds the stage's note, and its state now is note, repair, dismissed or explained
                         by that writer) is neither: it is listed by value under `closed_since` (id, shot,
                         said_of, asked_of, state, by, why, and `closing`: the closing the item carries of
                         that settlement, None where it carries none: the stage's own closing of the first
                         question, which stays on the item where the later writer wrote none, is not that),
                         and the sentence says that it stands closed by a later settlement, not on the
                         first question's answer. The stage does not judge that settlement (where the
                         ledger's other package has a standard, that standard does, and what it leaves is
                         `left`). One that stands while the ledger's standard only
                         REPORTS that it would not follow (the item is the stage's note and carries
                         `no_closing`) is among `items` with `reported` (reason, detail), and the sentence
                         says that it stands as closed here and that the standard only reports. With neither,
                         the entry and the sentence are what they were before the second reading existed
          reopen_worse   a KEPT ROUND whose finding seats that are not the round's call WORSE in the new lock
                         (credited). The film is made of the new lock all the same: a kept round stays kept
                         whatever becomes of its finding afterwards (docs/REOPEN.md, step 9). The entry names
                         both locks, the new one and the one the round replaced, and who said worse, shown
                         what. The finding itself stays open in the ledger, left with "the cure is not
                         credited", and the ledger's end counts it (`lacks.closure`)
          reopen_restated  a NOTE of a shot that a kept round locked again that KEEPS ITS STATE at the scene's end
                         because it carries another check's closing (late, cure_on_record): the cure was seen on
                         the version BEFORE the round, and nobody asked it of the version that goes on. The
                         sentence names both versions and who saw the cure. A note is not open: the ledger's end
                         does not name it, and without this entry nothing would. (Every other note of a shot
                         locked again that nobody asked of the version that goes on is `left` by then, by this
                         stage, and the ledger's end names it: late.) For each: who settled it, the version the
                         cure was seen on (`seen_on`, `cure`), the version that goes on, why it is not verified.
                         A note that the ledger's end then left open is no note any more: after that end the
                         entry does not name it (the ledger counts it)
        With the stage's key absent nothing is written, and an entry whose ground is gone is taken out."""
        import deliver
        if not self.on():
            return None
        led = closure.items(self.run)
        goes = {sid: Path(f['dir']).parents[1].name[len('lock_'):] for sid, f in ((fx or {}).get('shots') or {}).items() if isinstance(f, dict) and f.get('dir')}
        first, worse, notes_, gone, since = [], [], [], [], []
        for x in led:
            rs = x.get('restated') if isinstance(x.get('restated'), dict) else {}
            if x.get('state') == 'note' and rs.get('verified') is False and rs.get('version') and goes.get(x.get('shot')) == rs['version']:
                cure = cure_on_record(x, rs['version'], self.run)      # (at the scene's end every such note carries one: late has left the others)
                if cure and rs['version'] in cure['on']:
                    continue                        # it WAS asked of the version that goes on, and seen cured there: nothing to tell of it
                notes_.append(dict(id=x['id'], shot=x.get('shot'), by=x.get('by'), raised_on=rs.get('raised_on'), version=rs['version'], round=rs.get('round'),
                                   why=x.get('after_why'), **({'farm': rs['farm']} if rs.get('farm') else {}),
                                   **({'cure': cure, 'seen_on': cure['version']} if cure else {})))
            s, cl, ev = (x.get('reopen_label') or {}).get('seen') or {}, x.get('closing') or {}, x.get('evidence') or {}
            if (x.get('state'), x.get('by')) == ('note', 'reopen') and not x.get('reopen') and s.get('outcome') == 'cured' and cl.get('answer') == 'cured':
                rows = [v for v in ev.get('votes') or [] if isinstance(v, dict)]
                nc, why = x.get('no_closing'), x.get('open_reason') if isinstance(x.get('open_reason'), dict) else {}
                first.append(dict(id=x['id'], shot=x.get('shot'), said_of=s.get('of'), asked_of=s.get('on'), seats=len(cl.get('by') or ()), by=list(cl.get('by') or ()),
                                  models=sorted({sits(v['model'], self.cfg) for v in rows if v.get('model')}), seats_said=cl.get('seats_said') or seats_said(rows, self.cfg), record=ev.get('record'),
                                  # the ledger's standard reports that it would not follow, and does not act: the item is the stage's note still
                                  **({'reported': dict(reason=why.get('class'), detail=why.get('detail'))} if isinstance(nc, dict) else {})))
            elif s.get('outcome') == 'cured' and not x.get('reopen') and any(
                    isinstance(h, dict) and (h.get('state'), h.get('by')) == ('note', 'reopen') for h in x.get('history') or []):
                # the first question closed it (the stage's note is in its history) and it is another writer's now
                if x.get('state') in ('left', 'open'):      # it did not stay closed: the ledger counts it as open
                    why = x.get('open_reason') if isinstance(x.get('open_reason'), dict) else {}
                    gone.append(dict(id=x['id'], shot=x.get('shot'), said_of=s.get('of'), asked_of=s.get('on'), state=x.get('state'), by=x.get('by'), reason=why.get('class'),
                                     why=x.get('why'), **({'no_closing': x['no_closing']} if isinstance(x.get('no_closing'), dict) else {})))
                else:                               # another writer settled it since: it stands closed by THAT settlement, which the stage does not judge
                    own = isinstance(cl.get('by'), list) and cl['by'] == list(s.get('by') or ()) and 'seats_said' in cl      # (the stage's closing of the first question, still on the item)
                    since.append(dict(id=x['id'], shot=x.get('shot'), said_of=s.get('of'), asked_of=s.get('on'), state=x.get('state'), by=x.get('by'), why=x.get('why'),
                                      closing=cl if cl and not own else None))
            c, r, was = x.get('reopen_credit') or {}, x.get('reopen') or {}, (x.get('round_cure') or {}).get('evidence') or {}
            if (x.get('state'), x.get('by')) == ('left', 'reopen') and r.get('decision') == 'kept' and c.get('outcome') == 'worse' and goes.get(x.get('shot')) == c.get('version'):
                worse.append(dict(id=x['id'], shot=x.get('shot'), lock=c['version'], before=was.get('replaced'), round=c.get('round'), how=c.get('how'), by=list(c.get('by') or ()),
                                  shown=(c.get('shown') or {}).get('original'), data_version=was.get('data_version')))
        need, drop = first_number(self.cfg), int(self.cfg.get('closure_drop', 2) or 2)
        some = lambda parts, most=6: '; '.join(parts[:most]) + (' and %d more (`items` has all)' % (len(parts) - most) if len(parts) > most else '')
        stand = some(['%s (said of %s, asked of %s: %s said cured)' % (r['id'], r['said_of'], r['asked_of'], r['seats_said']) for r in first])
        told = [r for r in first if r.get('reported')]
        rule = 'That question closes a finding only where at least %d seats all say cured%s. This entry is no lack' % (
            need, ' (never fewer than two: stricter than the tree\'s closing in this run, whose `closure_drop` is %d)' % drop if drop < need else '')
        if gone or told or since:                   # the ledger's end did not follow, or its standard reports that it would not, or another writer settled one since
            said = '%d finding(s) were closed on the first question of the reopen stage, and no round of the data was ordered for them. ' % (len(first) + len(gone) + len(since))
            on = ' on that answer' if since else ''
            if gone:
                said += '%d of them did not stay closed on that answer and the ledger counts each as open: %s. ' % (
                    len(gone), some(['%s (now %s by %s%s)' % (r['id'], r['state'], r['by'], ': ' + r['reason'] if r.get('reason') else '') for r in gone]))
            if since:
                said += '%d of them stand%s closed by a later settlement, not on that answer: %s. ' % (
                    len(since), 's' if len(since) == 1 else '', some(['%s (now %s by %s; %s)' % (
                        r['id'], r['state'], r['by'], 'closing by %s: %s' % (
                            ', '.join(str(n) for n in r['closing']['by']) if isinstance(r['closing'].get('by'), (list, tuple)) else r['closing'].get('by'), r['closing'].get('answer'))
                        if r['closing'] else 'the item carries no closing of that settlement') for r in since]))
            if gone or since:
                said += '%s. ' % ('%d stand%s as closed%s: %s' % (len(first), 's' if len(first) == 1 else '', on, stand) if first else 'None stands as closed' + on)
            else:
                said += 'They stand as closed: %s. ' % stand
            if told:
                said += 'The ledger\'s closing standard only reports in this run (`closure_standard`), and it would not let %d of those that stand do so: %s; here they ' \
                        'stand as closed. ' % (len(told), some(['%s (%s)' % (r['id'], r['reported'].get('reason')) for r in told]))
            said += rule
        else:
            said = '%d finding(s) were closed on the first question of the reopen stage, and no round of the data was ordered for them: %s. %s' % (len(first), stand, rule)
        notes = dict(
            reopen_first=dict(told_by='reopen', items=first, seats=need, closure_drop=drop, what=said, **({'not_followed': gone} if gone else {}),
                              **({'closed_since': since} if since else {}))
            if first or gone or since else None,
            reopen_worse=dict(told_by='reopen', items=worse, ledger=[r['id'] for r in worse],
                              what='The film is made of a new lock although seats that are not the round\'s call it worse than the lock before: %s. The round stays '
                                   'kept and the cure is not credited; each finding stays open in the ledger, which counts it, and this entry is no lack of its own' % (
                                       some(['shot %s goes on as %s, which round %s kept in place of %s, and %s (shown %s beside it) call%s the finding %s worse there' % (
                                           r['shot'], r['lock'], r['round'], r['before'], ', '.join(r['by']) or 'the seats of the record', r['shown'],
                                           's' if len(r['by']) == 1 else '', r['id']) for r in worse])))
            if worse else None,
            reopen_restated=dict(told_by='reopen', items=notes_,
                                 what='%d note(s) of a shot that a kept round locked again stay closed by an answer about the version BEFORE the round, and NOBODY HAS '
                                      'ASKED them of the version that goes on: %s. The stage does not write over another check\'s closing, so each keeps its state. A note '
                                      'is not open: the ledger\'s end does not count it, and this entry is no lack of its own' % (
                                          len(notes_), some(['%s (a note by %s: %s; nobody asked it of %s, the version that goes on)' % (
                                              r['id'], r['by'], 'the cure was seen on %s by %s' % (
                                                  r['cure']['version'] or 'a version its record does not name', 'a rule (%s)' % ', '.join(r['cure']['by']) if r['cure']['kind'] == 'rule'
                                                  else ', '.join(r['cure']['by']) or 'seats its record does not name') if r.get('cure') else 'no cure of it is on record',
                                              r['version']) for r in notes_])))
            if notes_ else None)
        if any(notes.values()) or (deliver.folder() / 'delivery.json').is_file():
            rec = deliver.read()
            if any(rec.get(k) != v and (v or k in rec) for k, v in notes.items()):
                for k, v in notes.items():
                    if v is None:
                        rec.pop(k, None)
                    else:
                        rec[k] = v
                deliver._save(rec)                  # (entries that are no lacks: the door has no call for them; as `reopen_carried`)
        before = (getattr(self, 'at_end', None) or {}).get('said') or {}
        for k, v in sorted(notes.items()):          # what the run says at its end
            if after:                               # the second reading: only what the ledger's end changed
                if v and v['what'] != before.get(k):
                    lib.log(STAGE, 'after the ledger\'s end:', v['what'])
                elif not v and before.get(k):
                    lib.log(STAGE, 'after the ledger\'s end the entry `%s` of the delivery is taken out: what it named did not stay as it was, and the ledger counts it' % k)
            elif v:
                lib.log(STAGE, v['what'])
        return notes

    def named(self):
        """The scene's end: where a reader of the film's delivery record finds the findings a kept round left for
        work that goes on without its author's answer (carried()). One fact, one place, and no lack of its own:
        the ledger's end says what stays open (`lacks.closure`, one sentence, cut at 900 characters), and the
        scene's last line counts that once. The ids, complete, stand in ONE entry BESIDE `lacks`:
          - the dependency record's own entry `stale` (`stale.ledger`; common/deps.py writes it at a stage's end
            where the gate before the farm checked the record and left findings), where it holds them;
          - else the entry `reopen_carried` (told_by reopen; `ledger`: the ids; `items`: the ledger's id, the
            session, the shot, why there is no answer, the two versions of the data): no record, config deps
            off, a dependency module that writes no such entry, a scene that ended before the record's film
            check, a finding of an earlier kept round that the gate did not leave.
        Read off the delivery record as it stands, so that every id is in exactly one of the two.
        A third entry beside `lacks`, `reopen_rule` (told_by reopen; items: id, shot, rule, by: the program's
        task, version, record, report): the findings a rule raised that a kept round closed on the program's own
        report with the same list and contract, not on the answer of a seat (settle, `reopen.credit: rule`). It is
        no lack: it says on what such a finding was closed."""
        import deliver
        if not self.on():
            return None
        deliver.told('reopen_carried', None)        # (never a lack: what stays open is said once, by the ledger's end)
        ruled = [dict(id=x['id'], shot=x.get('shot'), rule=c.get('rule'), by=c.get('by'), version=c.get('version'), record=c.get('record'), report=c.get('report'))
                 for x in closure.items(self.run) for c in [x.get('reopen_credit') or {}]
                 if (x.get('reopen') or {}).get('credit') == RULE and (x.get('state'), x.get('by')) == ('repair', 'reopen')]
        said = dict(told_by='reopen', items=ruled,
                    what='%d finding(s) that a rule raised were closed on %s, made again on the version that goes on (%s); no seat was asked about '
                         'them. This entry is no lack' % (len(ruled), REPORT, ', '.join(x['id'] for x in ruled))) if ruled else None
        if said or (deliver.folder() / 'delivery.json').is_file():
            r = deliver.read()
            if r.get('reopen_rule') != said and (said or 'reopen_rule' in r):
                if said is None:
                    del r['reopen_rule']
                else:
                    r['reopen_rule'] = said
                deliver._save(r)
        r = deliver.read()
        entry = r.get('stale')
        there = set(entry.get('ledger') or []) if isinstance(entry, dict) else set()
        rows = [dict(id=x['id'], session=c.get('task'), shot=x.get('shot'), unasked=c.get('unasked'), data_from=c.get('data_from'), data_to=c.get('data_to'))
                for x in closure.items(self.run, source='reopen') for c in [x.get('reopen_carried') or {}]
                if str(x['id']).split(':', 2)[2].startswith('carried_') and x.get('state') in ('left', 'open') and x['id'] not in there]
        note = dict(told_by='reopen', ledger=[x['id'] for x in rows], items=rows,
                    what='%d author(s) wrote work that goes on with the earlier version of the data in view and gave no answer when asked again, or were '
                         'not asked: NOT VERIFIED. Each is a finding of the ledger (%s): those are the findings of record, and this entry is no lack of '
                         'its own' % (len(rows), ', '.join(x['id'] for x in rows))) if rows else None
        if r.get('reopen_carried') != note and (note or 'reopen_carried' in r):
            if note is None:
                del r['reopen_carried']
            else:
                r['reopen_carried'] = note
            deliver._save(r)                        # (an entry that is no lack: the door has no call for it; as the dependency record writes `stale`)
        return note

    def stage(self, fx):
        ns, sim = self.ns, self.ns['SIM']
        self.folder.mkdir(exist_ok=True)
        for p in self.folder.glob(TRIAL_SET + '*'):      # a stop inside a trial left its copy of the set: the trial is made again
            shutil.rmtree(p, ignore_errors=True)
        self.recover()
        sim.hold(STAGE)
        con = evidence.read(ns['HAND'] / 'contracts.json')
        self.shots = {s['id']: s for s in con['shots']}
        self.current = {}
        for sid, f in sorted(fx['shots'].items()):
            if f.get('dir'):
                e = self.current[sid] = ns['locked'](f['version'], sid)
                self.require(e['valid'] and e['dir'] == f['dir'], 'lost the lock of the version that goes on: ' + sid)
        self.first = dict(self.current)
        # what the out folder of every lock that goes on holds when the stage begins: a lock a kept round replaces stays as it was (unchanged)
        held = once(self.folder / 'held.json', {sid: [e['name'], e['proof']] for sid, e in sorted(self.first.items())},
                    lambda: {sid: files_of(e['dir']) for sid, e in sorted(self.first.items())})
        clocks = [evidence.read(self.run / 'tasks' / ('lock_' + e['name'] + '.json'))['minutes'] for e in self.first.values()]
        start = lib.read_stamp(self.path.with_name('.%s.start' % STAGE))
        self.until = self.o.until = start + 60 * minutes(self.cfg, clocks)
        seed = dict(until=self.until, rounds=self.cfg['reopen_rounds'], versions={sid: [e['name'], e['proof']] for sid, e in self.first.items()})
        items = self.items = once(self.folder / 'input.json', seed, self.collect)
        todo = [self.point(n, it) for n, it in enumerate(items, 1) if it['reopen_label']['order']]
        points = once(self.folder / 'points.json', items, lambda: todo)
        self.points, self.places = points, {p['id']: p.get('place') for p in points}
        trials, kept = [], set()
        for rnd in range(1, self.cfg['reopen_rounds'] + 1):
            left = [p for p in points if p['id'] not in kept]
            if not left:
                break
            path = self.folder / ('r%d' % rnd) / 'round.json'
            path.parent.mkdir(parents=True, exist_ok=True)
            t = once(path, [points, trials], lambda: self.trial(rnd, trials, left))
            trials.append(t)
            lib.log(STAGE, 'round', rnd, t['writer'], 'locks', sorted(t['locks']), 'kept' if t['kept'] else 'not kept', ':', t['why'])
            if t['kept']:
                self.commit(t, str(path.relative_to(self.run)))
                kept.update(fid for fid, x in t['checks'].items() if x['outcome'] == 'cured')
                for sid, row in t['locks'].items():
                    self.verify(sid, row)
                recorded(self.run, self.cfg, t, lib.log)       # what is locked changed here, after the last stage end the dependency record has seen
                break                               # a stage keeps one round. An item it did not change (`unchanged`) is not tried again here: it stays as it was
            if not t.get('checks') or any(outcome_of(c) == 'unverified' for c in t['checks'].values()):
                break
        self.settle(items, trials, kept)
        shots = {sid: dict(name=e['name'], of=self.first[sid]['name'], proof=e['proof'], dependency=dependency(e),
                           round=max(t['round'] for t in trials if t['kept'] and sid in t['locks']),
                           replaced=dict(name=self.first[sid]['name'], proof=self.first[sid]['proof'], files=held[sid]))
                 for sid, e in self.current.items() if e['name'] != self.first[sid]['name']}
        final = dict(fx['shots'])                   # the rows of the fix stage, with the shots a kept round locked again
        for sid, row in shots.items():
            final[sid] = self.row(fx['shots'][sid], self.current[sid], row)
        # what a kept round's own seats saw cured is not closed here: it waits for seats that are not the round's (credit, after this record is written)
        pending = sorted({fid for t in trials if t['kept'] for fid, c in list(t['checks'].items()) + list((t.get('watch') or {}).items()) if c.get('votes')})
        ruled = {x['id'] for x in closure.items(self.run) if (x.get('reopen') or {}).get('credit') == RULE}      # closed here: on the rule that raised it, made again
        out = dict(shots=shots, final=final, trials=trials, items=[it['id'] for it in items], cured=sorted((set(kept) - set(pending)) & ruled), pending=pending,
                   unchanged=sorted({fid for t in trials if t['kept'] for fid in t.get('unchanged') or ()}),      # their views are the same bytes in the new lock: not settled (stays)
                   returned=[it['id'] for it in items if it['reopen_label']['verdict'] == 'refused'],
                   not_ordered=[it['id'] for it in items if not it['reopen_label']['order'] and it['reopen_label']['verdict'] != 'refused'],
                   no_check={it['id']: it['reopen_label']['no_check'] for it in items if it['reopen_label'].get('no_check')},
                   first=firsts(items, {fid: c['record'] for fid, c in self.contra.items()}),
                   not_seen=dict({it['id']: it['reopen_label']['not_seen'] for it in items if it['reopen_label'].get('not_seen')},
                                 **{fid: c['why'] for fid, c in self.contra.items()}),
                   seen_cured=[it['id'] for it in items if not it['reopen_label']['order'] and (it['reopen_label'].get('seen') or {}).get('outcome') == 'cured'
                               and not it['reopen_label']['seen'].get('beside') and it['id'] not in self.contra],
                   standin_labels=[it['id'] for it in items if it['reopen_label']['standin']], ordered=[p['id'] for p in points],
                   unasked=sorted(x['id'] for x in closure.items(self.run, source='reopen') if str(x['id']).split(':', 2)[2].startswith('carried_')),
                   until=self.until, rounds=self.cfg['reopen_rounds'], data=dict(version=sim.version(), pin=sim.pin()))
        return dict(out, receipt=receipt(out))

    def unchanged(self, result):
        """The lock a kept round replaced stays as it was: the evidence of the fix stage belongs to it, and it is
        what the round's seats were shown as the view before. Held on every start after the stage and again before
        the farm (after, gate), against what the stage recorded when it began (stage/5-reopen.json
        `shots.<shot>.replaced`: its name, its proof, the files its out folder held, RUN/reopen/held.json): its
        folder holds the same files, none more and none fewer, and the lock is still that evidence. Anything else
        stops the scene, and the sentence names the lock and what was done to it."""
        for sid, row in sorted(((result or {}).get('shots') or {}).items()):
            was = row.get('replaced')
            if not was:
                continue                            # (the record of a stage that was made before this check)
            e = self.ns['locked'](was['name'], sid)
            now = files_of(e['dir'])
            new, lost = sorted(set(now) - set(was['files'])), sorted(set(was['files']) - set(now))
            what = ('its folder holds %d file(s) that it did not hold when the round began (%s)' % (len(new), ', '.join(new[:6])) if new else
                    '%d file(s) of its folder are gone (%s)' % (len(lost), ', '.join(lost[:6])) if lost else
                    'a file of it was written over, or its author\'s modules changed: it is no valid lock any more' if not e['valid'] else
                    'its proof is not the one the round recorded' if e.get('proof') != was['proof'] else None)
            self.require(what is None, 'the lock that a kept reopen round replaced was changed since (%s of %s): %s' % (was['name'], sid, what))

    def row(self, f, e, row):
        """The record of a shot whose lock a kept round made again: the version that goes on is the new lock."""
        chk = e['check'] or {}
        new = dict(f, version=e['name'], blend=e['blend'], dir=e['dir'], timing=chk.get('timing'), rules_failed=chk.get('rules_failed'),
                   visible=chk.get('visible'), moving=chk.get('moving'), reopen=dict(round=row['round'], of=row['of'], proof=e['proof']))
        if chk.get('take'):
            new['reel'] = take.summary(e['dir'])
        return new

    def after(self, fx):
        """Between the fix stage and whatever follows it. The record of the fix stage is not touched: the versions
        that go on are in the record this returns, and in stage/5-reopen.json."""
        start = self.path.with_name('.%s.start' % STAGE)
        if not self.on():
            self.require(not self.path.exists() and not start.exists(), 'the scene has a reopen stage but reopen_rounds is off')
            return fx
        if not self.ns['SIM'].active():
            return fx
        result = self.ns['stage'](STAGE, lambda: self.stage(fx))
        self.require(result and result.get('receipt') == receipt(result), 'changed reopen record')
        self.result = result
        self.unchanged(result)                      # a lock a kept round replaced is as it was when the stage began
        self.current = {}
        shots = dict(fx['shots'])
        for sid, row in result['shots'].items():
            self.require(source(row['name'], self.cfg) == fx['shots'][sid]['version'] == row['of'], 'changed version before the reopen stage: ' + sid)
            shots[sid] = self.row(fx['shots'][sid], self.verify(sid, row), row)
        self.require(shots == result['final'], 'changed versions after the reopen stage')
        self.again(result, fx)                      # the record is written: the checks of the other package on the new locks, the other items restated
        return dict(fx, shots=shots, reopen=result['receipt'])

    # ------------------------------------------------------------ the farm: only what was built on the version in use
    def name(self, f, named):
        """farm_inputs: the name of the version that goes to the farm. `named` unless a kept round made its lock again."""
        r = f.get('reopen') if isinstance(f, dict) else None
        if not r:
            return named
        self.require(self.on() and self.result is not None and f.get('reopen') and r.get('of') == named
                     and re.fullmatch(re.escape(named) + r'(?:re[1-9][0-9]*)+', str(f.get('version'))), 'lost reopen decision')
        return f['version']

    def before(self, sid, f, named, base, final):
        """farm_inputs: the lock the evidence of the fix stage belongs to. `final` unless a kept round made the lock
        again: then the lock it replaced, after the new one was held to the round's record."""
        r = f.get('reopen') if isinstance(f, dict) else None
        if not r:
            return final
        row = (self.result or {}).get('shots', {}).get(sid) or {}
        prior = base if named == base['name'] else self.ns['locked'](named, sid)
        self.require(prior['valid'] and row.get('name') == final['name'] and final['proof'] == r.get('proof') == row.get('proof')
                     and dependency(final) == row.get('dependency') and not self.ns['new_failures'](prior['check'], final['check']),
                     'changed reopen evidence for ' + sid)
        return prior

    def gate(self, shots, fx):
        """farm_inputs: nothing that was built on a superseded version goes to the farm.
        1. The scheduler's own check, always: the recorded inputs of the lock of every version that goes on hold
           the version in use, file by file (Sim.gate holds the saved files and the finishes to it).
        2. The dependency record (common/deps.py with config deps): the shots that go on are followed back; a
           result on a replaced version stops the scene here, and so does a shot the record does not know. The
           decisions to keep an author's work are recorded now (standing): on the statement of an author the
           round asked again, else unverified. Every author kept unverified gets its finding here (carried():
           this is the one writer of that item; the sentence is the record's, deps.findings); gate.json has the
           record's verdict (a pass: holds, or holds? with `assumed`: what the record cannot tell; findings;
           stale), its findings, and whom the record itself would ask now (deps.to_ask, with the authors from
           whose work a module that goes on descends: `to_ask.names`; `no_answer`: those of them the round has
           no answer from; `asked_more`: whom the round asked beyond them). An author from whose work a module
           descends is recorded here through the record's one door (its statement, or "asked, no answer"): the
           record then names it itself; where it does not, the finding is written all the same
           (`left_by_round`). Two kinds of session are no finding of a round even where the
           record names them, and are never read as "no answer": a session a round itself started (its writer
           first of all: it was given the version it replaced; what it made is checked by the round's own checks:
           `to_ask.made_in_round`), and an author whose result does not go on (viewers(): `to_ask.not_going_on`).
           gate.json lists them under `set_aside` with the record's sentence, and `record` keeps the record's
           own verdict beside the gate's. Without the record the scene goes on and says NOT CHECKED, in the log,
           in RUN/reopen/gate.json and in the film's delivery record.
        3. The film's delivery record lists every piece of work that goes on unchanged on its author's statement
           (`lacks.reopen_statements`: the session, who answered, its words, the two versions of the data), as
           what it is: the author's statement, not a verification. Beside each statement, never in its place,
           `checks` points (pointer(): the round's record by path and key, the shots) to what the round itself
           checked on the version that was kept (checked(), in the round's record: the new locks and what their
           data rules placed, the findings whose cure was seen and by whom, the close look at the whole new
           lock where there was one). The list itself is not under `lacks`: no finding that was cured is named
           among what the film lacks. For a module that was written again in the round (answers changed,
           rewritten) that look is what the round was kept on, not the statement. The row of the same author in
           gate.json has the same pointer.
        Every row of gate.json `listed` about an author says what the record calls its work (`use`: film, gate,
        film?, origin; shown for one whose result does not go on), as the round's record has it."""
        import deliver
        if not self.on() or not self.ns['SIM'].active():
            return
        sim = self.ns['SIM']
        if sim.version() == 1:
            return
        self.unchanged(self.result)                 # the locks a kept round replaced, once more before the farm
        pin = sim.pin()
        going = []
        for s in shots:
            f = fx['shots'].get(s['id']) or {}
            if not f.get('dir'):
                continue
            going.append(s['id'])
            task = Path(f['dir']).parents[1]
            files = lib.read_json(task / 'attachments.json') or {}
            old = sorted(k for k, v in pin.items() if files.get('out/' + k) != v)
            self.require(not old, 'shot %s would go to the farm from %s, which was built on a superseded version of the data (%s)'
                         % (s['id'], task.name, ', '.join(old[:4])))
        trials = (lib.read_json(self.path) or {}).get('trials') or []
        rounds = [t for t in trials if t.get('kept')]
        last = rounds[-1] if rounds else None       # (the round that made the version in use: a statement is for one version)
        stated, shot = self.statements(last)
        asked = {'task:' + self.module_author(sid, a['of']): (sid, a) for sid, a in ((last or {}).get('asked') or {}).items()}
        asked.update({rid: (None, a) for rid, a in ((last or {}).get('others') or {}).items()})
        for rid, a in ((last or {}).get('others') or {}).items():      # (an author a shot's module stands on: its finding is the shot's)
            if a.get('kind') == 'module':
                asked[rid] = (a['shots'][0], a)
        # no finding of a round, whoever names them: the sessions the rounds themselves started, and authors whose result does not go on
        own = self.made(trials)
        aside = dict({rid: 'its result does not go on: it was only shown to a session (a version that was not elected or not kept); it is not asked '
                           'and its work is no part of what a round keeps' for rid in (last or {}).get('shown_only') or []},
                     **{rid: 'made in the round; checked by the round\'s checks' for rid in own})
        deps, was = record(), lib.read_json(self.folder / 'gate.json') or {}
        if was.get('version') == sim.version() and was.get('to_ask'):
            to_ask = was['to_ask']                  # (taken once per version: after the decisions are recorded the record asks for fewer)
        elif last and deps is not None and deps.on(self.cfg) and callable(getattr(deps, 'to_ask', None)):
            # what the record itself says now that the version is in use, before any decision: whom it would ask, beside whom the round asked
            # (with the authors from whose work a module that goes on descends, where the module names them by themselves: descent)
            said = sorted({r['result'] for r in deps.to_ask(deps.graph(self.run), roots(going), **(dict(descent=True) if takes(deps.to_ask, 'descent') else {}))})
            names = [n for n in said if n not in aside]
            to_ask = dict(names=names, no_answer=[n for n in names if not (asked.get(n) or (None, {}))[1].get('answer')],
                          asked_more=sorted(n for n, (_, a) in asked.items() if a.get('answer') and n not in names),
                          made_in_round=[n for n in said if n in own], not_going_on=[n for n in said if n in aside and n not in own])
        else:
            to_ask = None
        carry = list(((last or {}).get('deps') or {}).get('carry') or [])
        # An author from whose work a module that goes on descends (kind module: the candidate a fix was made from) has no row of its own in
        # the record until a decision about it is recorded. The gate records what the round has, through the record's one door (deps.carry
        # about the data): its statement, or "asked, no answer". From then on the record itself names it: listed as kept on its statement, or
        # unverified, a finding like any author kept without an answer. Where that door writes nothing (a module of an earlier form; no lock
        # that a program made from the work that descends from it holds its check), the record has no row and `left_by_round` below is the
        # finding: nobody the round asked and got no answer from is passed in silence.
        for rid, a in sorted(((last or {}).get('others') or {}).items()):
            if (a.get('kind') == 'module' and a.get('use') in (None, 'origin') and rid not in aside and not any(c['result'] == rid for c in carry)
                    and (a.get('answer') is None or rid in stated)):
                carry.append(dict(result=rid, about=['data'], checked_by=['lock:' + last['locks'][sid]['name'] for sid in a['shots'] if sid in last['locks']],
                                  asked=None if rid in stated else '%s: %s' % (a['task'], a.get('why') or 'no answer'),
                                  why='the module of %s that goes on descends from its work, and it wrote that work with the earlier version in view'
                                      % ', '.join(a['shots'])))
        res = standing(self.run, self.cfg, going, by='reopen/r%d' % last['round'] if last else None, carry=carry, statements=stated, aside=aside)
        if last and res.get('written'):
            # The decisions the gate has just recorded are new lines of the dependency record, and no stage end may follow them (the gate
            # also runs where a scene is held before its farm, and at a start after the farm): the record is told here, once for what was
            # written (`written`: what this call recorded; `carried` is every decision the record holds, read back). A gate that is made
            # again and records nothing new tells nothing.
            told = recorded(self.run, self.cfg, 'the gate before the farm recorded on what ground %d author(s) of work that goes on are kept '
                            '(round %d of the reopen stage, version %d of the data): %s'
                            % (len(res['written']), last['round'], sim.version(), ', '.join(res['written'])[:400]), lib.log)
            if told:
                res['recorded'] = told
        elif was.get('version') == sim.version() and was.get('recorded'):
            res['recorded'] = was['recorded']       # (when the record was told last of this gate's decisions, for this version)
        res['left'], res['to_ask'] = [], to_ask
        for f in (res.get('findings') or []) if last else []:      # an author kept without an answer: the finding the delivery leaves, written here and nowhere else
            who = str(f['result'])
            sid, a = asked.get(who, (None, None))
            chk = f.get('check') if isinstance(f.get('check'), dict) else {}
            fid = self.carried(who[5:] if who.startswith('task:') else who, sid, last, (a or {}).get('why') or 'it was not asked in the round',
                               shown=f.get('shown') or (), check=[chk['result']] if chk.get('result') else (), says=f.get('says'))
            res['left'].append(fid)
            for r in res.get('listed') or []:
                if r.get('result') == who:
                    r['left'] = fid
        # whoever the round asked and got no answer from is a finding, whether or not the record names that author (an author from
        # whose work a module descends is named by the record only while its own bytes go on): the verdict is then `findings` too
        more, named = [], {str(f['result']) for f in (res.get('findings') or [])}
        for rid, (sid, a) in sorted(asked.items()) if last and res.get('checked') else ():
            if not a.get('answer') and rid not in aside and rid not in named and (sid is None or sid in last['locks']):
                fid = self.carried(rid[5:] if rid.startswith('task:') else rid, sid, last, a.get('why') or 'no answer')
                if fid not in res['left']:
                    more.append(fid)
        if more:
            res['left'] += more
            res['left_by_round'] = more
            if res['verdict'] in passes():          # (`holds`, or `holds?` where the record cannot tell of everything: neither stands with a finding)
                res['verdict'] = 'findings'
                res['why'] = 'nothing below the shots that go on stands on a replaced version, but NOT VERIFIED: %d author(s) the round asked again gave ' \
                             'no answer (a finding each): %s' % (len(more), ', '.join(more[:8]))
        uses = (last or {}).get('use') or {}
        for r in res.get('listed') or []:           # an author kept on its own statement: who was asked, beside the row
            if r.get('result') in uses:             # what the record called its work when the round asked: why it was asked, or not
                r['use'] = uses[r['result']]
            st = r.get('statement') if isinstance(r.get('statement'), dict) else None
            if r.get('state') == 'carried' and r.get('ground') == 'statement' and st and not r.get('lapsed'):
                r['asked'] = dict(task=st.get('said_by') or st.get('by'), answer=st.get('answer') or 'nothing depends', statement=st.get('says'))
                r['checks'] = self.pointer(last, shot.get(r['result']))      # beside the statement: where what the round itself checked on the kept version is
        lib.write_json(self.folder / 'gate.json', dict(res, version=sim.version(), own='every lock that goes on was given the version in use'))
        # the film's delivery record: every piece of work that goes on unchanged on its author's statement, said as what it is
        rows = [dict(session=rid, shot=shot.get(rid), asked=st.get('said_by') or st['by'], answer=st['answer'], says=st['says'], record=st['record'],
                     data_from=last['from']['version'], data_to=last['to']['version'], checks=self.pointer(last, shot.get(rid)))
                for rid, st in sorted(stated.items())]
        new = len([r for r in rows if r['answer'] != 'nothing depends'])
        # (a sentence of the delivery record is cut at 400 characters: this one is 384 with three-digit numbers)
        deliver.told('reopen_statements', rows and '%d author(s) wrote work that goes on with the earlier data in view (version %d -> %d) and are kept on an '
                     'answer: %d that nothing in it depends on the change%s. Each is %s; what the round checked on the kept version is in its record '
                     '(`checks`: path, key); neither stands for the other'
                     % (len(rows), last['from']['version'], last['to']['version'], len(rows) - new, ', %d %s' % (new, WRITTEN_AGAIN) if new else '', STATEMENT),
                     rows and '; '.join('%s (asked as %s): %s' % (r['session'], r['asked'], r['says']) for r in rows), items=rows or None)
        said = 'the dependency record was NOT CHECKED before the farm (%s); the scheduler\'s own check held: every lock that goes on was given ' \
               'version %d of the data' % (res['why'], sim.version())
        deliver.told('reopen_gate', None if res['checked'] else 'the data of this scene was reopened and ' + said)
        if not res['checked']:
            lib.log(STAGE, said)
            return
        lib.log(STAGE, 'the dependency record before the farm:', res['verdict'], ':', res['why'], '; kept by a recorded decision:', res['carried'] or 'nothing',
                '; not asked again, left as a finding:', res['left'] or 'nothing')
        self.require(res['ok'], 'the dependency record: %s' % res['why'])

    # ------------------------------------------------------------ what stays open says what it would need (reopen_report)
    def report(self, fx):
        """The scene's end, AFTER the ledger's (upstream calls it): every finding that stays open with an upstream
        reach gets the record of the refusal (the item's `upstream`). Its reason: the stage's own sentence where the
        finding was open until that end, else the reason it was left with. A later start makes the same records."""
        self.rows = None
        if not reports(self.cfg):
            return None
        pin = simlane.pinned(self.run)
        gone = kinds(self.run, stale(self.run, pin)) if pin else dict(locks=[], finishes=[], other_tasks=[], sessions=[])
        going = sorted(Path(f['dir']).parents[1].name for f in ((fx or {}).get('shots') or {}).values() if f.get('dir'))
        ran = (self.run / 'stage' / '6-farm.json').is_file()
        rows, was = [], (getattr(self, 'at_end', None) or {}).get('open') or ()
        with closure.ledger(self.run) as d:
            mine = [it for it in d['items'] if it.get('state') in ('left', 'open') and reach_of(it)]
            cost = estimate(self.run, self.cfg, going, sum((len(it['seats']) if isinstance(it.get('seats'), (list, tuple)) else 0) or 2 for it in mine if reach_of(it) == 'data'))
            for it in mine:
                reach, said = reach_of(it), it.get('open_reason') if isinstance(it.get('open_reason'), dict) else {}
                names = said.get('needs') or (['set:' + it['owner'].split(':', 1)[1]] if str(it.get('owner')).startswith('package:') else [])
                tried = it.get('reopen') if isinstance(it.get('reopen'), dict) else {}
                same = tried.get('outcome') == UNCHANGED      # a kept round did not change what it shows: still there by the same bytes (a finding its seats had not found: nobody has said)
                own, old = said.get('detail') or (tried.get('says') if same else None), (it.get('upstream') or {}).get('reason')      # the stage's own sentence; the reason an earlier start recorded
                rec = dict(reach=reach, reason=(own if own and (it['id'] in was or own == old) else it.get('why') if it['state'] == 'left' else own) or 'not settled', needs=NEEDS[reach], names=names)
                rec['class'] = said.get('class') or (('unverified' if tried.get('watch') else 'still') if same else 'upstream_refused' if it.get('reopen') else 'upstream_not_offered')
                if reach == 'data':
                    rec.update(stale=dict(locks_that_go_on=going, locks=len(gone['locks']), finishes=len(gone['finishes']), other_tasks=len(gone['other_tasks']),
                                          sessions=len(gone['sessions']), frames=ran, sound=ran and self.cfg.get('sound') == 'follow',
                                          proof=ran and bool(self.cfg.get('proof')), film=ran), cost=cost)
                if it.get('reopen'):
                    rec['tried'] = it['reopen']
                it['upstream'] = rec
                rows.append(dict(id=it['id'], shot=it.get('shot'), text=str(it.get('text'))[:300], **rec))
        self.rows = rows
        return rows

    def counted(self, closed):
        """The scene's end, after the ledger's (sched.py; closed: what checks/closure.py `end` returned, None with
        closure off): what stays open upstream is recorded and counted (upstream), and the stage's sentences, said
        before the ledger's end (end), are read once more on the ledger as that end left it (sentences, after: the
        delivery says what stands). The second reading is made in a scheduler that made the first, and whatever
        becomes of the count."""
        try:
            return self.upstream(closed)
        finally:
            if getattr(self, 'at_end', None) is not None:
                self.sentences(self.at_end['fx'], after=True)

    def upstream(self, closed):
        """The scene's end, after the ledger's (counted; closed: what checks/closure.py `end` returned, None with
        closure off). The scene's last line counts what the film lacks, one sentence a lack, and a finding that
        stays open with an upstream reach is ONE fact:
          - the rows of report(), all of them and complete, stand in the entry `upstream` BESIDE `lacks`
            (told_by reopen; what; items; counted: which lack counts each id). That entry is no lack
          - a finding the ledger's end names (`closed.left`, the lack `closure`) is counted there, once
          - only a finding the ledger's end does not name (no ledger's end in this scene, or one that left it
            out) is a lack of its own: `lacks.upstream` (what, why, ids: those findings; the rows are in the
            entry)."""
        import deliver
        if not reports(self.cfg):
            return None
        rows = (self.report(self.at_end['fx']) if getattr(self, 'at_end', None) is not None else self.rows) or []     # the scene's end (end) was here: the records are made now
        named = {x.get('id') for x in ((closed or {}).get('left') or []) if isinstance(x, dict)}
        own = [r for r in rows if r['id'] not in named]
        what = '%d finding(s) need a change of a locked upstream result and stay open'
        note = dict(told_by='reopen', what=what % len(rows), items=rows,
                    counted=dict(closure=[r['id'] for r in rows if r['id'] in named], upstream=[r['id'] for r in own])) if rows else None
        deliver.told('upstream', own and what % len(own), own and '; '.join('%s (%s): %s' % (r['id'], r['reach'], r['reason']) for r in own),
                     ids=[r['id'] for r in own] or None)
        if note or (deliver.folder() / 'delivery.json').is_file():
            r = deliver.read()
            if r.get('upstream') != note and (note or 'upstream' in r):
                if note is None:
                    del r['upstream']
                else:
                    r['upstream'] = note
                deliver._save(r)                    # (an entry that is no lack: the door has no call for it; as `reopen_carried`)
        return note
