# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""One model on every seat of a run: what its rules count, and what its records and its words say.

The models mode of a run is `codex`, `claude` or `both`. It is a fact of the RUN, fixed when the run is made:
mkrun.py keeps it in RUN/stamp.json, and a run without that file was made with both models (siteconf.made). This
module reads the run and never the site file, so every program that reads a run without a site file (report.py,
the ledger, the pilots' record) still does, and a record says what the run was judged by, not what a site says
on the day it is read. A run of both models is not touched by anything here: mode() is None, every dict this
module gives is empty, every text comes back as it went in, every row and record is left as it was made. Its
tasks, prompts, votes, rules and records are what they were.

How the programs call it: the line of a program that makes a row, a record or a sentence stays as it is, and a
line after it hands the thing to a function of this module, which does nothing in a run of both models. The
stamp of a run is asked of siteconf.made at every question, and siteconf.made is the one place that keeps it (it
never changes after the run is made): it looks at the file once per process and run folder, whoever asks. This
module keeps no stamp and never looks at stamp.json itself. So a program on the old path asks the file system
for one file more, once, and for nothing else.

Two kinds of process ask. A scheduler (it has imported lib, so it holds a site and starts sessions) asks the seat
seam of lib for the tool of a seat and for the effort of the review seats. A reader that starts no session
(report.py, a tool that reads a ledger or the pilots' record) never imports lib for the question, because lib reads
the site file: it says what the records of the run already say (recorded), and "not recorded" where none says it.

The mode of a LIVING run is the seam's word, not the keeper's. In a scheduler whose tree has the seat seam, the
mode of the run the process works on is what lib.models_mode() says with no argument: the mode the process
STARTED its run in, for as long as it lives. The keeper tells what the file says now ("no stamp" once the file is
gone); the seam compares that with what it started in where a session would start, refuses the session and lets
the run wait when they differ. So what such a process writes while its run waits is written in the mode it
started in: no row and no record changes its mode half way, a record written before keeps its mark, and a stamp
that goes, or turns into what is no stamp, ends no process through a line of this module. Nothing is kept here
for that. Another run than the process's own, and every reader, ask the keeper.

A report is a reader and does not end (report.py): where it cannot know the mode of its run (the stamp is no
stamp, or the stamp and the records of the run do not say the same) it says so in one line and goes on with the
mode NOT KNOWN (unread, unread_line). It then claims nothing that depends on the mode: its record says `mode`:
"not known" and what the run's own records say about who judged, nothing derived; and every line it prints after
that passes Unsaid, which puts the sentences of the harness that speak of model families (WORDS) into words that
claim neither two models nor one (UNSAID). The start of a scheduler is not a reader: it still refuses a file that
is no stamp in one line (start).

In the modes `codex` and `claude` every seat is sat by that one tool (lib.seat). The seat names `codex` and
`claude` stay what they are in the lists of seats, in the names of the tasks and in the records: the same seats,
as many of them, the same thresholds. They are then two PANELS of one model, and this is the one place that says so:

    stamp(run)           the stamp of the run ({} for a run of both models on slurm), as siteconf.made keeps it
    mode(run)            'codex' or 'claude' in a one-model run, else None
    mark(cfg, run)       {'judged_by': {mode, tool, model, effort, effort_from, seats, note}} for a record that holds
                         votes or a verdict that rests on them. The effort is the one the review seats were started
                         with: lib.review_effort, the function the seat seam starts them by, and no second rule
    tool(seat, run)      {'tool': ...} for a row that names its seat (`model`, `family`): the name is the panel,
                         `tool` is the kind of session that sat on it (lib.sat_by, the seat seam, says which)
    tools(rows, key)     the same, put into a row or into each row of a list where the program has just made it
    looks(records, run)  the records of a close look say `one_model`, `panels`, and `tool` in each panel's votes
    words(text, run)     a sentence that speaks of model families or of every family, in the words of a one-model run:
                         it names the one model and speaks of its panels (reword: the same, for one place of a list)
    dropped(seat, why)   a control twin was not asked: written down in a one-model run (controls: for a record)
    stage(record, since) both for the record of a stage (mark and controls); nothing for a record that carries a
                         receipt of itself: the function that takes the receipt puts them in before it
    line(cfg, run)       one sentence for a log, a report and the last line of a run
    unread(run, read)    for a report: {} when the stamp of the run can be gone by, else its `judged_by` with the
                         mode "not known" (unread_line: its one line; Unsaid, unsaid: what it prints afterwards)
    one_panel(cfg, one)  what a one-model run without its second panel (`fable`: false) says before it starts

run: the folder of a run; left out, the run this process works on (lib.C.RUN). cfg: its config; left out, this
run's own.

What the rules do (the reading that was chosen and the others, for the owner: docs/ONEMODEL.md):

    close look (pilots.outcome)   the two names are two panels of three: `address` is a majority of each panel,
                                  `advise` a majority of one, or one item failed by two judges. It is the arithmetic
                                  of a run of both models on the same seats; the record says `one_model`. What reads
                                  `address` (the fix that must address, the rule of closure, its rounds, what is
                                  left, the gate of a revision) fires on the same answers as before.
    pooled counts                 the fix vote, the elections, lighting, cameras, finishes, the keep rule: every
                                  seat is counted as before. None of them ever read a family.
    versions, photo controls      two seat groups stay two (versions.judges, photofloor.calibrate): as many seats
                                  and as many controls as with both models.

Equal arithmetic is not an equal jury. Asked about the same pictures the two models do not answer alike (LIMIT and
STRENGTH below, measured on runs of both), and two panels of one model are a third instrument: a count of a
one-model run is never agreement between models, and it is not the count a run of both would have given. Every
record and report of such a run says which model it was and at which effort its review seats ran.
"""
import sys
from pathlib import Path

import siteconf                                     # (made(): the stamp a run keeps. No site file is read here)

TOOLS = ('codex', 'claude')
FIELD = 'judged_by'
NAMES = dict(codex='Codex', claude='Claude')

# Measured on runs of both models (docs/ONEMODEL.md has the table). Said wherever a reader sees the counts of a
# one-model run. No conclusion is drawn about which of the two models is right: that was not measured.
LIMIT = ('Equal seats and thresholds are not an equal jury. In 168 close looks of 21 delivered runs of both models (504 '
         'answers of each) the Claude seats, at effort high, rejected 119 answers (23.6 %) and the Codex seats, at effort '
         'medium, 13 (2.6 %); a majority of the three Claude seats rejected in 39 looks, of the three Codex seats in 4, of '
         'both in 1. They did not reject the same things: 54 looks were rejected only by Claude seats, 5 only by Codex '
         'seats, 3 by both. Asked again about unchanged pictures the count moved on 6 of 12 elements, every change a '
         'Claude seat. Which of the two is right was not measured.')
STRENGTH = dict(
    codex='By that record two panels of Codex seats are a much milder jury than the two model families of a run of both: '
          'expect far fewer rejections, fewer findings and fewer fix rounds, and do not read a low count as a clean film. '
          'At effort high the Codex seats of another project rejected 12 of 48 answers (25 %; the Claude seats 30 of 53 '
          'there): other scenes and an earlier tree, not a controlled comparison.',
    claude='By that record two panels of Claude seats reject far more than the Codex half of a run of both, and both '
           'panels of one model will reject the same element more often than two families did (1 of 168 looks): expect '
           'more rejections, more fix rounds and more items left than a run of both would have.')

# Two panels are not two juries of the same kind, and the effort on record is what was asked for.
SPLIT = ('Two panels of one model are six like seats split by name. Where the rule of the two families operates with '
         'one model on both, at equal prompt, pictures and effort, was measured in no run.')
ASKED = '`effort` is what the review seats were asked to work at; what a session ran at is in its own record.'

# The words of a run of both models and what a one-model run says in their place: whole phrases, each a sentence
# of the harness itself (never applied to what a judge or an author wrote). {one} is the name of the one model.
# A text without them comes back unchanged.
WORDS = (
    ('by judges of both model families', 'by two panels of judges of one model, {one}'),
    ('the judges of every family', 'the {one} judges of both panels'),
    ('one family rejected it', 'one panel of {one} judges rejected it'),
    ('no family passed the controls', 'no panel of {one} judges passed the controls'),
    ('no family with answers in both orders', 'no panel of {one} judges with answers in both orders'),
    ('a majority of one family rejects it', 'a majority of one panel of {one} judges rejects it'),
    ('the veto needs two judge families', 'the veto needs two panels of judges'),
)
ALONE = ('by two panels of judges of one model', 'by one panel of judges of one model')      # a run that removed its second panel
# The same sentences, in the same order, where the mode of the run is NOT KNOWN (a report on a run whose stamp is no
# stamp, or not what its records say): they claim neither two models nor one. tests/more/port_pm2_report.py reads the
# programs of the tree for every sentence that speaks of model families and holds it to WORDS, so an eighth one fails there.
UNSAID = (
    'by judges of both seat groups (mode not known)',
    'the judges of every seat group (mode not known)',
    'one seat group rejected it (mode not known)',
    'no seat group passed the controls (mode not known)',
    'no seat group with answers in both orders (mode not known)',
    'a majority of one seat group rejects it (mode not known)',
    'the veto needs two seat groups of judges (mode not known)',
)
NOT_KNOWN = 'not known'                             # the `mode` a report records for a run whose mode it cannot know (unread)
DROPPED = 'controls_dropped'                        # the field, and RUN/controls_dropped.json: the control twins that were not asked
RECEIPT = 'receipt'                                 # a stage record with this key holds a digest of itself, which its program checks later (the cut of a film, the owner stage)
MISMATCH = 'stamp mismatch for %s: %s'              # the one line that stops a run whose stamp cannot be gone by (as the seat seam says it at the start)
SEAM = ('models_mode', 'review_effort', 'sat_by')   # the seat seam of lib: what seats the sessions of a one-model run (another part of the tree)
NO_SEAM = 'this tree has no seam for one model'


def _run(run):
    if run is None:
        lib = sys.modules.get('lib')                # (no program is imported for the question: a process without lib works on no run)
        run = lib.C.RUN if lib else None
    return run


def _seam(run, lib):
    """lib.models_mode where the seat seam is the one to ask for the mode: in a scheduler (lib is imported) whose tree
    has the seam, for the run this process works on (its folder as the process names it: the same object, the same
    text, or the same path). None otherwise: another run, a reader, a tree without the seam ask the keeper."""
    own = lib.C.RUN if lib is not None else None
    if own is None or not (run is own or str(run) == str(own) or Path(run) == own):
        return None
    return getattr(lib, 'models_mode', None)


def _started(seam, run, lib):
    """What the seam says the process started its run in. A process that was bound to its run by hand and never
    started meets a file that is no stamp here, at its first question: it ends with the sentence, as a scheduler
    ends at its start, and not with an error that a `try` of an advisory step would pass over."""
    try:
        return seam()
    except ValueError as exc:
        raise lib.release.Mismatch(MISMATCH % (run, exc)) from None


def _cfg(cfg):
    """The config to ask: the one given, else this run's own (lib.cfg reads its config.json once). A process that
    works on no run (a tool, a test of one function) has none: {} then."""
    if cfg is None:
        lib = sys.modules.get('lib')
        if not lib or (lib.C.CFG is None and lib.C.RUN is None):
            return {}
        lib.cfg('fable')
        cfg = lib.C.CFG
    return cfg if isinstance(cfg, dict) else {}


def stamp(run=None):
    """The stamp the run was made with (siteconf.made: {} for a run of both models on slurm, which has no file).
    Nothing is kept here. siteconf.made keeps its answer for each run folder for the life of the process, and it is
    the one keeper: this function asks it each time, so it can never hold an answer that siteconf has replaced
    (a writer's fresh read), and this module makes no look of its own at stamp.json.
    A scheduler has looked when it started (start(): lib.init), so its later questions get the kept answer and no
    file is read. A file that is no stamp is never read as `both`, and never as an error that a step may pass
    over (a `try` around an advisory step): the process ends here with the sentence, as a scheduler ends at its
    start.
    A living run whose stamp no longer says what the process started in (the file went, is no stamp any more, or
    names another mode: the seam refuses the next session and the run waits) is not read as what the file says
    now: {'models': the mode it started in} for a one-model run, without the backend, which only the file knew;
    {} for a run that started with both."""
    run = _run(run)
    if run is None:
        return {}
    lib = sys.modules.get('lib')
    seam = _seam(run, lib)
    try:
        made = siteconf.made(run)
    except ValueError as exc:
        if seam is None:                            # (in a scheduler it is the error its start gives, which no step of a scheduler treats as its own failure)
            raise (lib.release.Mismatch if lib else SystemExit)(MISMATCH % (run, exc)) from None
        made = None
    if seam is not None:                            # a living run: the mode is what the process started in (see the top)
        started = _started(seam, run, lib)
        if made is None or made.get('models', siteconf.MODES[0]) != started:
            return dict(models=started) if started in TOOLS else {}     # the run waits: the keeper's word is not gone by, and it is the only one that knows the backend
    return made


def start(run=None):
    """The start of a scheduler (lib.init), before anything is written into the run: the stamp of the run is looked
    at here (siteconf.made keeps the answer, so every later question of this process reads no file; where the seat
    seam of lib has looked first, this is already the kept answer). Two things stop the run here in one line, as a
    run of another install is stopped (release.Mismatch; sched.py prints it and starts nothing):
      a stamp.json that is not a stamp;
      a stamp that names a one-model mode in a tree that has no seat seam (SEAM: lib.models_mode, lib.review_effort,
      lib.sat_by): this module says what such a run counts and records, the seam is what seats its sessions, and
      without it the sessions of both tools would be started under a stamp that says one.
    Nothing is checked, read or written for a run without a stamp. A program that is started on its own for a run
    (checks/realcheck.py RUN) calls it for that run as well."""
    lib = sys.modules.get('lib')
    run = _run(run)
    if lib is None or run is None:
        return
    try:
        made = siteconf.made(run)
    except ValueError as exc:
        raise lib.release.Mismatch(MISMATCH % (run, exc)) from None
    if made.get('models') in TOOLS and not all(hasattr(lib, name) for name in SEAM):
        raise lib.release.Mismatch(MISMATCH % (run, 'the run was made in the models mode "%s" and %s (lib.%s): no session is started'
                                               % (made['models'], NO_SEAM, ', lib.'.join(n for n in SEAM if not hasattr(lib, n)))))


def two_modes(run, record):
    """A revision (`adopt`): '' when this run and the delivered run it adopts were made in the same models mode,
    else the sentence that refuses it. A revision runs in the mode of the run it adopts: one run tree never holds
    the votes of two modes. record: a stage record of the delivered run that the caller has read anyway (a
    one-model run writes `judged_by` into every stage record, a run of both into none), so nothing is read here
    for the delivered run, and for this run only the stamp that is kept."""
    mine = mode(run) or siteconf.MODES[0]
    theirs = ((record or {}).get(FIELD) or {}).get('mode') if isinstance(record, dict) else None
    theirs = theirs if theirs in TOOLS else siteconf.MODES[0]
    if mine == theirs:
        return ''
    return ('the delivered scene was made in the models mode "%s" and this run in the mode "%s": a revision runs in the mode of the '
            'run it adopts (make the run with `models`: "%s")' % (theirs, mine, theirs))


def mode(run=None):
    """The one model that sits on every seat of the run, 'codex' or 'claude'; None in a run of both models (a run
    without RUN/stamp.json, or whose stamp says both) and in a process that works on no run. For the run a
    scheduler works on, in a tree with the seat seam: the mode the process started it in (lib.models_mode()), and
    the keeper is not asked."""
    lib = sys.modules.get('lib')
    if run is None:                                 # (stamp() written out: this is asked at every row and rule, and costs one kept answer)
        run = lib.C.RUN if lib else None
        if run is None:
            return None
        seam = getattr(lib, 'models_mode', None)    # (_seam() written out for the run nobody names: the process's own)
    else:
        seam = _seam(run, lib)
    if seam is not None:                            # a living run: what the process started it in, the seam's word (see the top)
        m = _started(seam, run, lib)
        return m if m in TOOLS else None
    try:
        m = siteconf.made(run).get('models')
    except ValueError:
        m = stamp(run).get('models')                # (a file that is no stamp: stamp() ends the process with the sentence)
    return m if m in TOOLS else None


def panels(cfg=None):
    """The seat names a one-model run has: both, or the first alone when its config removed the seats of the second
    (`fable`: false, whose meaning no mode changes)."""
    return TOOLS if _cfg(cfg).get('fable', True) else TOOLS[:1]


def recorded(run=None):
    """What a record of the run already says about who judged: the `judged_by` of its first stage record, else of
    the pilots' record, the ledger or the delivery record. None when none has it. For a reader that starts no
    session: it repeats what the scheduler wrote and decides nothing itself."""
    import json
    run = _run(run)
    if run is None:
        return None
    run = Path(run)
    for p in sorted((run / 'stage').glob('*.json')) + [run / 'pilots.json', run / 'findings.json', run / 'film' / 'delivery.json']:
        try:
            got = json.loads(p.read_text()).get(FIELD)
        except (OSError, ValueError, AttributeError):
            got = None
        if isinstance(got, dict) and got.get('mode') in TOOLS:
            return got
    return None


def model_id(tool, run=None):
    """The name of the model the run asked the tool for, without a new look at a site file. Codex: the model line
    of the settings the run's review homes are made of (mkrun.py --model; settings, not a login). Else, in a
    scheduler, the site this scheduler already holds (the one its sessions are asked with). Else what an earlier
    record of the run says. None when none of them knows: the harness does not read a model back from an answer."""
    import re
    run = _run(run)
    if tool == 'codex' and run:
        texts = []
        for p in [Path(run) / 'homes' / '.seed' / 'med.toml'] + sorted((Path(run) / 'homes' / 'med').glob('*/config.toml'))[:1]:
            try:
                texts.append(p.read_text())
            except OSError:
                pass
        for text in texts:
            m = re.search(r'^model = "([^"]+)"', text, re.M)
            if m:
                return m.group(1)
    lib = sys.modules.get('lib')
    if lib is not None and getattr(lib, 'SITE', None) is not None:
        return getattr(lib.SITE, tool + '_model', None)
    return (recorded(run) or {}).get('model')


def line(cfg=None, run=None):
    """One sentence about who judged, for a log, a report and the last line of a run ('' in a run of both models)."""
    by = mark(cfg, run).get(FIELD)
    if not by:
        return ''
    one, eff, src = by['mode'], by.get('effort'), by.get('effort_from')
    return ('JUDGED BY ONE MODEL: %s (model %s; review effort %s) sat on every seat. %s no count of this run is agreement '
            'between models. %s %s'
            % (NAMES[one], by.get('model') or 'not recorded', '%s, from %s' % (eff, src) if eff else src,
               'The seat names "codex" and "claude" are two panels of it, six like seats split by name;' if len(by.get('seats') or {}) == 2 else
               'Its config removed the seats of the second panel (`fable`: false), so one panel judged, "address" could not be reached and',
               LIMIT, STRENGTH[one]))


def mark(cfg=None, run=None):
    """For a record of a one-model run: {'judged_by': {...}}, to be merged into it. {} in a run of both models.
    `effort` and `effort_from` are what lib.review_effort says, the one function the review seats are started by
    (an effort of None is said by `effort_from`: 'cli default'). A reader that starts no session (lib is not
    imported) repeats what a record of the run says; where none says it, `effort_from` is 'not recorded'."""
    one = mode(run)
    if not one:
        return {}
    lib = sys.modules.get('lib')
    if lib is None:
        got = recorded(run)
        if got:
            return {FIELD: got}
        eff, src = None, 'not recorded'
    else:
        r = _run(run)                               # (the process's own run is named to the seam as lib names it, whatever name it came here by: the seam
        eff, src = lib.review_effort(None, lib.C.RUN if _seam(r, lib) is not None else r)      # then says the effort of the mode the process started in)
    seats = {n: one for n in panels(cfg)}
    note = ('One model sat on every seat of this run. `model` and `family` in a row of this record name the panel of a seat '
            '("codex", "claude"); `tool` says which kind of session sat on it. Two panels of one model are not two model '
            'families: where a rule asks for every family it had both panels of the one model, and no count here is '
            'agreement between models. ')
    if len(seats) == 1:
        note = ('One model sat on every seat of this run, and its config removed the seats of the second panel (`fable`: '
                'false): one panel judged. The level "address" of the close look needs both panels and could not be reached; '
                'no count here is agreement between models. ')
    return {FIELD: dict(mode=one, tool=one, model=model_id(one, run), effort=eff, effort_from=src, seats=seats,
                        note=note + (SPLIT + ' ' if len(seats) == 2 else '') + LIMIT + ' ' + STRENGTH[one] + ' ' + ASKED)}


def tool(seat, run=None):
    """For a row that names its seat: {'tool': the kind of session that sat on it}. {} in a run of both models, and
    for a name that is no seat. In a scheduler the seat seam says which tool it is (lib.sat_by: the one place that
    knows); a reader that starts no session, or that looks at another run, says the one tool of the run."""
    one = mode(run) if seat in TOOLS else None
    if not one:
        return {}
    lib = sys.modules.get('lib')
    if lib is not None and (run is None or Path(run) == lib.C.RUN):
        return lib.sat_by({}, seat)
    return dict(tool=one)


def tools(rows, key='model', run=None):
    """Say on a row, or on each row of a list, which kind of session sat on the seat it names under `key` (`model`,
    `family`): `tool` is put into the row (tool()). Called on the line after the one that made the rows. Nothing
    is done in a run of both models. Returns rows."""
    if mode(run):
        for r in ([rows] if isinstance(rows, dict) else rows or []):
            if isinstance(r, dict):
                r.update(tool(r.get(key), run))
    return rows


def looks(records, run=None):
    """The records of a close look ({element: what pilots.outcome made}) in a one-model run: each says `one_model`
    and `panels`, and the votes of each panel say `tool`. Its `address` is both panels of one model, never two
    families. The level and every count are what outcome() made: nothing is counted here. Nothing is done in a
    run of both models. Returns records."""
    one = mode(run)
    if one:
        for rec in records.values():
            votes = rec.get('votes') if isinstance(rec, dict) else None
            if isinstance(votes, dict):
                for name, v in votes.items():
                    v.update(tool(name, run))
                rec.update(one_model=one, panels=len(votes))
    return records


def say(text, one):
    """A sentence of the harness in the words of a run whose one model is `one`, whatever run this process works
    on (words() asks the run)."""
    for old, new in WORDS:
        text = text.replace(old, new.format(one=NAMES[one]))
    return text


def words(text, run=None):
    """A sentence of the harness in the words of the run: in a one-model run, where it speaks of model families, of
    every family or of one family, it speaks of the panels of the one model (of its one panel, where the run's
    config removed the second). Unchanged in a run of both models, and where it has no such phrase."""
    one = mode(run)
    if not text or not one:
        return text
    text = say(text, one)
    if ALONE[0] in text:
        cfg = None
        if run is not None:                         # (another run than this process's own may be meant: its own config says)
            import json
            try:
                cfg = json.loads((Path(run) / 'config.json').read_text())
            except (OSError, ValueError):
                cfg = {}
        if len(panels(cfg)) == 1:
            text = text.replace(*ALONE)
    return text


def reword(holder, key, run=None):
    """holder[key] in the words of the run (words()): for a sentence of the harness that already stands in a list
    or a dict. Nothing is done in a run of both models."""
    if mode(run):
        holder[key] = words(holder[key], run)


def dropped(seat, why, run=None):
    """A control twin of the judge seat `seat` was not asked (lib._control: no prepared home was left for it, or the
    session could not be made). In a one-model run that is written down: RUN/controls_dropped.json, {seat: {why,
    at}}, and from there into the records (controls). With one model on every seat each twin needs a home of the
    same pool as the seats that count, so this is likely there. Nothing in a run of both models: such a run says
    what it said, a line of its log."""
    import json
    import os
    import time
    run = _run(run)
    if run is None or not mode(run):
        return
    p = Path(run) / (DROPPED + '.json')
    try:
        rows = json.loads(p.read_text())
    except (OSError, ValueError):
        rows = {}
    if seat not in rows:
        rows[seat] = dict(why=str(why)[:200], at=time.time())
        tmp = p.with_name('.%s.%d.tmp' % (p.name, os.getpid()))
        tmp.write_text(json.dumps(rows, indent=1, sort_keys=True))
        os.replace(tmp, p)


def controls(run=None, since=None):
    """For a record of a one-model run: {'controls_dropped': {'n': how many control twins were not asked, 'why': why}}
    for the whole run, or since a time (the start of a stage). {} when none was dropped, and in a run of both models."""
    import json
    run = _run(run)
    if run is None or not mode(run):
        return {}
    try:
        rows = json.loads((Path(run) / (DROPPED + '.json')).read_text())
    except (OSError, ValueError):
        return {}
    rows = [r for r in rows.values() if since is None or r.get('at', 0) >= since]
    if not rows:
        return {}
    return {DROPPED: dict(n=len(rows), why='; '.join(sorted({r.get('why') or 'no reason given' for r in rows})))}


def stage(record, since=None, name=None, run=None):
    """For the record of a stage in a one-model run: who judged (mark) and which control twins of its judges were not
    asked since the stage began (controls), to be merged into it. {} in a run of both models.
    A record that carries a receipt of itself is closed when the receipt is taken: its program checks later that
    the record holds what the receipt was taken of and nothing else (drivers/film.py for 3-cut, checks/owner_stage.py
    for 4-owner). So nothing is added to such a record afterwards: {} for a record that has a receipt, which is what
    lib.stage gets when it asks for every record after the stage's function has returned. The function that takes
    the receipt asks on a line BEFORE the receipt, with the name of its stage (the start of the stage is the time
    lib.stage wrote into RUN/stage/.<name>.start), so the receipt guards who judged as it guards the rest."""
    one = mode(run)
    if not one or not isinstance(record, dict) or RECEIPT in record:
        return {}
    if since is None and name is not None:
        since = sys.modules['lib'].read_stamp(Path(_run(run)) / 'stage' / ('.%s.start' % name))
    return dict(mark(None, run), **controls(run, since))


def unsaid(text):
    """A text in the words of a report that does not know the mode of its run: each sentence of the harness that
    speaks of model families (WORDS) says "seat group" and "(mode not known)" (UNSAID). Any other text comes back
    as it went in: what a judge or an author wrote, and a sentence of a one-model run that names its model, are the
    records' own words."""
    for (old, _), new in zip(WORDS, UNSAID):
        if old in text:
            text = text.replace(old, new)
    return text


class Unsaid:
    """What a report prints through once it has found that it cannot know the mode of its run (sys.stdout = Unsaid(
    sys.stdout)): every text that is written passes unsaid(), whoever prints it and wherever the sentence comes
    from (a line of the ledger, a line of a delivery record, a line of the report itself)."""

    def __init__(self, out):
        self.out = out

    def write(self, text):
        return self.out.write(unsaid(text) if isinstance(text, str) else text)

    def __getattr__(self, name):
        return getattr(self.out, name)


def unread(run, read=()):
    """For a READER of a run that starts no session and does not end on what it finds (report.py): {} when the
    stamp of the run can be gone by; else, for its record, {'judged_by': {mode: "not known", why, recorded, note}}.
    The stamp cannot be gone by in two cases:
      the file is no stamp (`why` is the keeper's sentence about it; `recorded` is what the records of the run say
      about who judged, recorded());
      the stamp and the records do not say the same: a record the reader has read anyway (read: stage records, a
      delivery record) carries the `judged_by` of a one-model run, and the stamp says another mode or there is
      none. That is a run whose stamp went or was changed after its scheduler started (such a run waits: the seat
      seam starts no session for it). Nothing is read for this question: a run of both models has no such record,
      and the reader asks the file system for nothing it did not ask before.
    `recorded` is the `judged_by` a scheduler wrote, or None: read from the records, not derived from a mode.
    Nothing else is said: no tool, no panel, no count."""
    note = ('The mode this run was made in is not known to this report (%s), and nothing in the report depends on it: whether one '
            'tool or two judged is not said, a count is a count of seats and of nothing more, and which tool sat on a seat is what '
            'the rows of the run\'s own records say (`tool`; a row without it does not say). `recorded` is what the records of the '
            'run say about who judged; none of it is derived here.')
    try:
        said = siteconf.made(run).get('models', siteconf.MODES[0])
    except ValueError as exc:
        return {FIELD: dict(mode=NOT_KNOWN, why=str(exc), recorded=recorded(run), note=note % 'its stamp is no stamp')}
    for rec in read:
        got = rec.get(FIELD) if isinstance(rec, dict) else None
        if isinstance(got, dict) and got.get('mode') in TOOLS and got['mode'] != said:
            return {FIELD: dict(mode=NOT_KNOWN, recorded=got, note=note % 'its stamp and its records do not say the same',
                                why='the stamp of the run %s and a record of the run says it was judged by one model, "%s"'
                                    % ('says the models mode "%s"' % said if said in TOOLS else
                                       'names no one-model mode (there is no %s, or it says "%s")' % (siteconf.MADE, siteconf.MODES[0]), got['mode']))}
    return {}


def unread_line(by):
    """The one line of a report that cannot know the mode of its run (by: what unread() gave, or its `judged_by`)."""
    by = (by or {}).get(FIELD) or by or {}
    if by.get('mode') != NOT_KNOWN:
        return ''
    rec = by.get('recorded')
    return ('MODE NOT KNOWN: %s. This report goes on and says nothing that depends on the mode: whether one tool or two judged this '
            'run is not said here, a count below is a count of seats and of nothing more, and which tool sat on a seat is what the rows '
            'of the run\'s own records say (`tool`; a row without it does not say). The records of the run: %s.'
            % (' '.join(str(by.get('why')).split()),
               'their `judged_by` says one model, %s (model %s; review effort %s)'
               % (NAMES[rec['mode']], rec.get('model') or 'not recorded', rec.get('effort') or rec.get('effort_from') or 'not recorded') if rec else
               'none says who judged (no `judged_by` in a stage record, the pilots\' record, the ledger or the delivery record)'))


def controls_line(run=None):
    """One sentence about the control twins that were not asked ('' when there is none to say)."""
    got = controls(run).get(DROPPED)
    if not got:
        return ''
    return ('CONTROLS NOT ASKED: %d control twin(s) of judge seats were not asked in this run (%s). A twin decides nothing; what is '
            'missing is the check that a judge sees two like pictures as alike. The seats are listed in %s.json of the run.'
            % (got['n'], got['why'], DROPPED))


def one_panel(cfg, one, film=False):
    """What a run whose one model is `one` says before it starts when its config removes the seats of the second
    panel (`fable`: false): the lines mkrun.py prints and keeps in RUN/preflight.json (profiles.preflight). [] for
    every other run: a run of both models with `fable`: false says what it said before, nothing. film: cfg is a
    film's own config, and the lines are about the film's own seats (its scenes have their own config)."""
    if one not in TOOLS or cfg.get('fable', True):
        return []
    if film:
        return ['The run uses one model, "%s", and `fable` is false in the film\'s own config: the seats of the second panel are '
                'removed from the film\'s own votes. What that drops: the third seat on the continuity of its cuts.' % one]
    return ['The run uses one model, "%s", and `fable` is false: the seats of the second panel are removed, and ONE panel of %s '
            'seats judges. What that drops:' % (one, NAMES[one]),
            '  close look: "address" needs both panels and cannot be reached. No fix is told what it must address, closure opens no '
            'round for a rejected element and leaves none as still rejected, and the close-look veto of a revision cannot fire',
            '  votes: no third seat on cameras, lighting, shot pairs, the hero, the fix, the finishes, graphics and photographs; '
            'no motion seats unless `motion_judges` names some',
            '  round two: no critic reads the shots',
            '  versions and photo controls: one group of seats, half the seats and half the controls',
            '  Leave `fable` out to keep both panels of the one model.']
