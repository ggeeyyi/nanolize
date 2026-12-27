# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Stand-ins for the reopen stage (reopen.py, config `reopen_rounds`) in the fake data-led scene: PLUG of _scene.py,
on top of the stand-ins of _data_scene.py (and of _closure_scene.py for the tasks of the ledger's own checks).
Used by reopen_scene.py, reopen_left.py, reopen_label.py, reopen_seen.py, reopen_credit.py, reopen_same.py, reopen_gate.py
and reopen_off.py.

The fix session of S1 leaves one problem of its review to the data (a line `DATA FIXED:` in its FIXNOTES.md), as a
fix author of a real scene does. The session that reopens the simulation is the stand-in simulation session with
another damping (kit/fake.py: every tag but `a`), so its data differs from the version in use; the scheduler's run
of its program is carried out for real; the locks that are made again get the data rules of _data_scene.py; the
seats that look at a finding again answer as REOPEN_CASE says.
REOPEN_CASE (environment, words separated by spaces):
  still       the seats answer "still there"
  still1      the seats of round 1 answer "still there" (the seats of a later round see it cured)
  worse       the seats answer "worse"
  unverified  the seats answer "unverified"
  clock       the program the reopened session hands in depends on the clock: two runs give different bytes
  same        the reopened session hands in the version in use, unchanged
  rule        the locks that are made again fail a rule that held before (camera_ok)
  ruleS1, ruleS2
              ... only the lock of that shot does
  heldS1, heldS2
              the lock a round makes again of that shot reports another shutter than the lock before (a value the
              shot holds: reopen.held), the modules being the same
  checkone    with still, worse or unverified: only the first seat of each question of a round answers so
              (reopencheck<round>_<point>_0); the other seats see the finding cured
  leftwork    a CONSTRUCTED answer of Reopen.authors, as a tree with the dependency record gives it for an author
              below a shot that goes on who wrote by eye, left no program and gave no answer: `left` names one
              result that nothing can answer for (this tree alone has no dependency record: common/deps.py)
  nolabel     the fix session leaves nothing to the data
  both        the fix session of S2 leaves a problem to the data as well
  asknone     an author who is asked again hands in no answer
  askchange   the author of S1 changes its module (and says so)
  askbroken   the author of S1 says it changed its module and hands in one that does not compile
  askdepends  the author of S1 says a value in its module depends on what changed, and changes nothing
  askother    the authors of other work than a shot's module (asked with the dependency record only) say DEPENDS
  askorigin   the authors from whose work the module of S1 descends (the candidate the fix was made from; asked
              with the dependency record only) say DEPENDS
  askboth     the fix session of S1 hands in, beside its module, a helper module that is a module of the set byte
              for byte: the author of those bytes lies behind the lock of S1 twice, as an author of the shot's
              modules and behind the set. Asked again (with the dependency record only), that author says DEPENDS
  fixlost     the judges of the fix of S2 prefer the version before: the fix of S2 is not kept, the elected
              candidate goes on, and the author of the fix is the author of a result that does not go on
  passwins    every seat of the vote of the surface pass over the whole set prefers the set with the pass: the
              pass wins its vote, its module goes into the set and the scheduler writes the note set/LAYERS.md
              (in the plain scene the seats are split and no pass wins)
  motionwins  the same for the motion pass over the whole set
  nouse       a planted fault of the record: the dependency record (common/deps.py, where the tree has it) no longer
              says what a result is to the film (`use` of deps.invalid is empty)
  seatlabel   a finding of S1 that the verify seats found still there and whose author named no reach, put to the
              label seat (the form of checks/closing.py: left by label, reach data, reach_by "label seat, ...")
  seattwo     with seatlabel: the label seat names the data and the set (reach is a list)
  lookearlier with lookitem: the look was made at the ELECTED version (`version`), and the fix of the shot is kept:
              another version goes on. Without this word the look was made at the version that goes on
  lookmeasured
              with lookitem: the item states what was measured of the version that GOES ON (`measured_on`: {<the
              fix version>: the finding as measured there}), in the form in which the intake of the ledger's other
              package keeps a measurement on a finding (checks/intake.py). No part of this tree's stage reads it;
              the closing standard of that package lets no answer of a seat stand against it (checks/closing.py
              measured_there)
  farqc       a finding the check of a PREVIEW raised on S1 (frames of the preview, outside the samples of every view
              of the lock), to which the label seat gave the reach data: no pair of locks can show it
  nearqc      with farqc: the same finding at frames the views of the lock hold
  orderany    a planted fault: the door of the round (Reopen.checkable) lets every item into the order
  seatearlier with seatlabel: the reach was said of the ELECTED version (`version` and `reach_of` name it), and the
              fix of the shot is kept: another version goes on. Without this word the stand-in item says what
              the module's own item says after the seat was asked of the version that goes on (`version`: the
              elected one, `reach_of`: <shot>fix)
  seatbare    with seatlabel: the item names no version at all (neither `version` nor `reach_of`)
              With either word the item is ANOTHER WRITER's (`reach_by` OTHER_WRITER), not the label seat's: a
              reach said of another version than the one that goes on, or of none, is not what the label seat
              of checks/closing.py leaves on an item (that module takes such a reach of its own seat off the
              item before this stage, _reach_stale). The stage reads any writer's item by its fields
  seatreal    with seatearlier or seatbare: the item says all the same that the label seat gave the reach (the
              words of checks/closing.py), as a tree whose label check leaves such a reach on the item has it
  verifystill, verifyworse, verifycured, verifyblind
              with seatlabel: the item carries the answer of seats who were shown the version that goes on (the
              field `verify` of checks/closing.py: version, before, outcome, votes, question, why): still there,
              worse, cured, unverified
  verifyother with seatlabel: it carries such an answer (still there) about ANOTHER version, the elected one
  verifypin   with one of those words: the record names the file its seats were asked of (`pin`), and it is ANOTHER
              saved file than the one the lock of that version name holds
  seencured, seenblind, seenworse
              the seats of the first question (the tasks reopenseen0_*: is the finding still there in the version
              that goes on?) answer cured / unverified / worse. Without a word the stand-in session answers
              "still there" (kit/fake.py)
  firstonly   with one of those words: only the seats of the first item of the order answer so (reopenseen0_1_*)
  seenone     with one of those words: only the FIRST seat of each point answers so (reopenseen0_<point>_0); the
              other seats answer as the stand-in session does ("still there")
  seenthirdblind  the THIRD seat of each point of the first question (reopenseen0_<point>_2) cannot tell
              (unverified), whatever the other words make the seats answer
  seenlate    the seats of the first question end after the clock of the reopen stage (the stand-in sleeps where it
              is started until the clock is over; the scene sets `reopen_min`): no answer comes inside the clock,
              by construction and not by a race
  seenmute    every seat of the first question after the first of its point (reopenseen0_<point>_1, _2, ...) hands
              in what is no answer of the form (an outcome that is none of the four): a seat that gives no valid
              answer
  watchback, watchblind
              the seats that are asked again of the new lock of a round, about a finding they did not find in the
              version that goes on (the tasks reopenwatch<round>_*: does the trial view show it cured?), answer
              still there / unverified. Without a word the stand-in session answers "cured" (kit/fake.py)
  watchone    with watchback or watchblind: only the FIRST seat of each point answers so
              (reopenwatch<round>_<point>_0); the other seats answer as the stand-in session does ("cured")
  watchmix    the first seat of each point of those seats cannot tell (unverified) and every other seat finds the
              finding still there: the worst answer of the row is `unverified`, and one seat saw it there
  proofshot   a finding a rule raised on the frames of the ELECTED lock of S1 (`version`: that version; `verify_by`:
              rule proof, phase lock), with the reach data, while the fix of the shot is kept
  proofnow    with proofshot: the rule raised it on the frames of the version that goes on (`version`: <shot>fix)
  seenany     a planted fault: the stage takes every item as said of the version that goes on (Reopen.sighting)
  closestill, closeworse, closeblind
              the seats that are not a round's, asked of the new lock after a round was kept (the tasks
              reopenclose<round>_*: is the finding cured there, or still there?), answer still there / worse /
              unverified. Without a word the stand-in session answers "cured" (kit/fake.py)
  closeone    with one of those words: only the first of those seats answers so (reopenclose<round>_<point>_0)
  recordone   with hookcured: the record the stand-in of the other package writes about the new lock names ONE seat
  closelate   those seats end after the clock of the reopen stage (the stand-in sleeps until the clock is over;
              the scene sets `reopen_min`)
  twoseats    with seatlabel: the item names two seats (`seats`), so every question about it is put to two sessions
  threeseats  with seatlabel: the item names THREE seats of its own (`seats`), more than the number the first
              question takes in a run that sets no `closure_drop`: every question about it is put to three sessions
  seatclaude  with seatlabel: the item names ONE seat, of the family claude (the scene itself has Codex judges
              only: a seat the first question adds is a Codex seat, so the two are of two families)
  verifyone   with verifycured (or another of those words): the record names ONE seat, not two
  recordghost, recordhalf, recordtasks, recordfailed
              with a word that plants a `verify` record (verify..., hook..., notevoted): WHO the record names
              (voters). Without one of these words every voter is a judging seat of the run that was started and
              ended. recordghost: NOBODY was started under the names the record states (ghost_<version>_<k>):
              the run has no task of those names. recordhalf: the first voter is such a seat, the second name is
              nobody's. recordtasks: the names are tasks of the run that are no judging seats: the program's
              task that made the elected lock of the shot, and the session that made the elected version.
              recordfailed: both voters were started as judges, and the session of the second FAILED (exit
              code 1): the record of its end is no end with an answer
  hookcured, hookstill, hookworse, hookblind
              the tree's other package has checked the new locks before the stage reads them (a stand-in for
              checks/closure.py `checks_of`, which Reopen.again calls): every finding that waits carries the
              answer of its seats about the NEW lock (`verify`: version, before, outcome, votes, question, pin)
  hooknameless the same (cured), and one of its two votes carries no name: `closing.by` could not be exactly the names
              of its votes, so it is no credit
  hookother   the same, and the answer (cured) is about the lock the round REPLACED: no answer about the new one
  hookround   the same, and the answer (cured) names the round's own seats as its votes: no outside answer
  hookpin     the same, and the answer (still there) is about ANOTHER saved file than the new lock's own check
              states (`pin`): no answer about what goes on, the stage asks; and it stands under the new lock's name
  hookleft    that package has settled the finding itself meanwhile (left by `verify`, still there)
  againother  the program that makes the check again reports of the version IN USE (its `about` names the chosen
              data and the locks before the round), and says cured
  againlimits it says cured with other limits than the finding was raised with
  againbare   it says cured and names neither rule nor limits nor what it read (the form of a program that does
              not know the contract)
  qcnote      a finding the check of a PREVIEW raised on S1 that went to the fix author: a NOTE by the triage seat
              (`by` qcsort, `version` lock_<the elected version>), no reach, no closing; and, CONSTRUCTED, the record
              of the check of the farm's frames as stage 6b-qc leaves it where it was read whole and found no
              fault (stage/6b-qc.json; this scene has no `qc_act`: nothing else writes or reads that file)
  plainnote   a NOTE of another source on S1 (a critic's, in the review of the fix session), no reach, no closing
  notevoted   with plainnote: that note is a note BY THE ANSWER OF SEATS: it carries `verify`, cured, about the
              fix version (the version that goes on before any round), by two voters (as the record words above
              say who they are); `by` verify
  notecured   with verifyseats and qcnote: the seats of closure_verify see the problem of that note cured in EVERY
              version they are asked of (so it carries their `cured` about the fix version, before a round)
  newfileS1, newfileS2
              when the first seat of round 1 has answered, a NEW file (extra.txt) is put into the out folder of the
              lock that shot went on with before the round (the lock a kept round replaces)
  overS2      ... the saved file of that lock of S2 (the elected candidate went on) is written over
  goneS2      ... a file of that lock's folder (check/strip.png) is TAKEN AWAY
  latefileS2  a new file is written into that folder LATER: when the first seat that is not the round's has answered
              (reopenclose1_1_0), which is after the stage's own hold on the replaced lock (Reopen.after) and
              before the hold before the farm (Reopen.gate)
  asklate     the session of an author who is asked again (reask<round>_*) ends after the clock of the reopen stage
              (the stand-in sleeps where it is started until the clock is over; the scene sets `reopen_min`)
  seatprogram a planted fault: the stage hands a finding a SEAT raised (seatlabel) to the program that makes a
              rule again, and that program says cured in the full form
  plantabout, plantlimits, plantseat
              planted faults of the stage's reading of such a program's `cured` (Reopen.ruled): it does not hold
              what the report is about / the limits on both sides / that a rule raised the finding
  sawmark     when the checks of the ledger's other package are called for the new locks (Reopen.again), what the
              ledger says of every item at that moment, and what the stage's record on disk says goes on
              (stage/5-reopen.json: written or not, and the version of every shot a round locked again), is
              written to RUN/reopen/hook_saw.json; the checks themselves are made as the tree (or another word
              here) makes them
  verifyseats in a tree whose ledger has the seats of closure_verify (checks/closing.py; tasks verify_<version>_<seat>):
              every such seat answers every problem it is shown `still there` of a version before a round, and
              `cured` of a lock a round made again (<version>re<n>)
  stopcredit  the scheduler is killed at the first call of the credit step (Reopen.credit): after the checks of the
              ledger's other package on the new locks and the restating, before any finding that waits is settled
  stopagain   the scheduler is killed at the first call of the step after the stage (Reopen.again): the stage's
              record is written, and nothing of that step is made (no check of the other package, no restating)
  stopsettle  the scheduler is killed at the first call of Reopen.settle: the record of every round of the stage is
              written (reopen/r<k>/round.json), and nothing is settled (no item written, no record of the stage)
  stopcounted the scheduler is killed at the first call of Reopen.counted: the ledger's end has been made (the
              ledger is closed, its standard has spoken), and the stage has not read its sentences again
  plantcredit a planted fault: the stage closes a finding on the answer of the round's own seats (Reopen.credit
              asks nobody)
  samefix     the lock of the fix of S1 holds, as the view of a finding (strip.png), the same bytes as the lock of
              the ELECTED version: the fix changed nothing that those frames show
  sameS1, sameS2
              the lock a round makes again of that shot holds, as that view, the same bytes as the lock it replaces:
              the round changed nothing that a finding of the shot shows
  samefoundS1 the lock a round makes again of S1 holds, as that view, the same bytes as the lock of the ELECTED
              version, the one a finding was found in
  plantbeside a planted fault: the stage does not look for another answer under the version name its seats were
              asked of (reopen.beside finds none): their `cured` closes the item whatever `verify` says there
  plantsame   a planted fault: the check of the views does not mark the same bytes (owner_views.checks as it is for a
              stage that reads identical views as "could not be checked")
  norecord    a planted fault: the stage does not tell the dependency record when a round is kept (reopen.recorded)
  plantkeeptwo  a planted fault: the stage does not end its loop of rounds at a kept round (the line `break  # a
              stage keeps one round` of Reopen.stage is taken out), so with rounds left it goes on to the next
  plantskipS2 a CONSTRUCTED state, one that no run of the tree reaches: when a round selects the locks to make again
              (Reopen.relock), it reads for S2 the files of the set IN USE where it reads the trial's for every other
              shot, as if the lock of S2 were given no file that the round changed. The lock of S2 then goes on as it
              is and the round makes the others again. (In the tree every lock is given the whole data, so a round
              of the data makes every lock again.)
  againnew    the check made again shows its own test cured and another test of its list newly failed
  noagain     the tree has no program that makes the check of such an item again (proofrun.again is hidden, as in a
              tree without it)
  againblind  the program is there and its task leaves no report that answers: unverified. In a tree that has the
              program itself (drivers/proofrun.py `again`) that one is used: its task finds no report in this scene
"""
import hashlib
import os
import re
import runpy
import shutil
from pathlib import Path

import lib

HERE = Path(__file__).resolve().parent
DATA = runpy.run_path(str(HERE / '_data_scene.py'))
CLOSURE = runpy.run_path(str(HERE / '_closure_scene.py'))
CASE = (os.environ.get('REOPEN_CASE') or '').split()

if os.environ.get('LABEL'):
    runpy.run_path(str(HERE / '_reopen_label.py'))['install']()      # the check of a fix author's label answers as the environment says
RAISED = 'proof:-:energy@data'                       # an item a check raised with its reach (the form of an early phase of the proof)
SEAT = 'review:S1:sway'                              # an item the label seat left with its reach (checks/closing.py, closure_label with closure_verify)
SHOT_RULE = 'proof:S1:energy_s1@lock'                # an item a rule raised on the frames of a lock of S1
FAR = 'qc:S1:reel_flash_4-9' if 'nearqc' in CASE else 'qc:S1:reel_flash_201-201'      # an item of a stage whose pictures are not a lock's
QCNOTE, PLAIN = 'qc:S1:reel_judder_4-9', 'critic:S1:tint'      # two NOTES of S1 that nobody asks again after a round (qcnote, plainnote)
QCTEXT = 'the picture judders between frames 4 and 9 of the preview'
if 'orderany' in CASE:
    import reopen
    reopen.Reopen.checkable = lambda self, it: None
if 'seenany' in CASE:
    import reopen
    reopen.Reopen.sighting = lambda self, it: dict(on=self.current[it['shot']]['name'] if it.get('shot') else None, of=reopen.said_of(it), how='said of it', seen=True,
                                                   why='planted')
if 'plantskipS2' in CASE:
    import reopen
    _want = reopen.Reopen.want
    reopen.Reopen.want = lambda self, sid, folder=None: _want(self, sid, None if sid == 'S2' else folder)
LEFT_WORK = dict(result='task:S1a', how='by eye', files=[], why='its author gave no answer when asked again (it was not asked), and it wrote with the earlier '
                                                                'version in view and left no program')
if 'leftwork' in CASE:
    import reopen
    reopen.Reopen.authors = lambda self, version, after, t: dict(checked=True, parts=[], stated=[], rewritten=[], by_program=[], carry=[], left=[dict(LEFT_WORK)])
LIMITS = dict(test='energy', tolerance=0.02, frames=[4, 9])      # the limits the stand-in rule was raised with
RAISED_IN = 'proof_at/data/proof.json'              # the record that raised the stand-in item
PROGRAM = 'proof_data_trial1'                       # the task of the stand-in program that makes the rule again
if 'again' in CASE or 'seatprogram' in CASE:
    # the program that makes the check of such an item again on a trial version (lanework/reopen.py rechecks: drivers/
    # proofrun.py `again`): it is given the folder of the trial version and the new locks, and says what it made
    # again (the rule, its limits, the limits the finding was raised with) and what it read
    import proofrun

    def again(run, cfg, item, version, locks, until=None):
        import simlane
        assert until and until > lib.time.time() - 86400, until
        tests = {RAISED: dict(rule='proof', phase='data', test='energy'), SHOT_RULE: dict(rule='proof', phase='lock', test='energy: S1')}
        assert 'seatprogram' in CASE or item.get('verify_by') == tests.get(item['id']), item
        assert simlane.pinmap(version) != simlane.pinmap(Path(run) / 'data' / 'chosen'), 'the check was not given the trial version'
        assert locks and all((Path(d) / 'check' / 'check.json').is_file() and Path(d).parents[1].name.endswith('re1') for d in locks.values()), locks
        # the program's own task: a task of the run as any other (kind cmd; its journal record and its end record), as
        # drivers/proofrun.py `again` starts its test. One task for every item the round puts to the program
        if not (Path(run) / 'q' / 'done' / (PROGRAM + '.json')).exists():
            lib.code_task(PROGRAM, [], 'true', ngpu=0, minutes=2, submit_before=until)
            lib.wait([PROGRAM])
        out = dict(outcome='still there' if 'againstill' in CASE else 'cured', reason='the test "energy", made again on the trial version',
                   by=[PROGRAM], record='reopen/r1/proof_energy.json', newly_failed=['program'] if 'againnew' in CASE else [])
        if 'againbare' in CASE:
            return out
        about = dict(version=str(version), locks={sid: str(d) for sid, d in locks.items()})
        if 'againother' in CASE:                     # what it read is the version in use: the chosen data, the locks before the round
            fx = lib.read_json(Path(run) / 'stage' / '5-fix.json')['shots']
            about = dict(version=str(Path(run) / 'data' / 'chosen'), locks={sid: fx[sid]['dir'] for sid in locks})
        return dict(out, rule='proof', limits=dict(LIMITS, tolerance=0.5) if 'againlimits' in CASE else dict(LIMITS),
                    raised=dict(record=RAISED_IN, limits=dict(LIMITS)), about=about)
    proofrun.again = again
if 'seatprogram' in CASE:
    import reopen
    _label = reopen.label

    def label(res, fid, cfg=None, it=None):
        out = _label(res, fid, cfg, it)
        return dict(out, order=True, verify='check') if fid == SEAT else out
    reopen.label = label
    reopen.rechecks = lambda it: again
if 'plantabout' in CASE or 'plantlimits' in CASE or 'plantseat' in CASE:
    import reopen
    _ruled = reopen.Reopen.ruled

    def ruled(self, it, r, version, after):
        r = dict(r)
        if 'plantabout' in CASE:                     # ... as if every report were of the trial version and its locks
            r['about'] = dict(version=str(version), locks={sid: str(e['dir']) for sid, e in after.items()})
        if 'plantlimits' in CASE:                    # ... as if the limits were never compared
            r['limits'] = (r.get('raised') or {}).get('limits')
        return _ruled(self, it, r, version, after)
    reopen.Reopen.ruled = ruled
    if 'plantseat' in CASE:                          # ... as if a rule had raised the seat's finding
        _rule_of = reopen.rule_of
        reopen.rule_of = lambda it: _rule_of(it) or ('proof' if it.get('id') == SEAT else None)
if 'plantcredit' in CASE:
    import reopen

    def credit(self, result):
        import closure
        rnd = max(row.get('round') or 0 for row in result['shots'].values())
        for it in closure.items(self.run):
            if (it.get('reopen') or {}).get('credit') == 'pending':
                lock = self.ns['locked'](result['shots'][it['shot']]['name'], it['shot'])
                self.credited(it, lock, rnd, dict(how='seats', record='reopen/r%d/round.json' % rnd, outcome='cured', version=lock['name'], by=list(it['round_cure']['by']),
                                                   shown=dict(original=None, trial=lock['name']), reason='planted: the round\'s own answer'))
        return {x['id']: x['reopen_credit'] for x in closure.items(self.run) if x.get('reopen_credit')}
    reopen.Reopen.credit = credit
if 'plantbeside' in CASE:
    import reopen
    reopen.beside = lambda it, version, pin=None: None
if 'plantsame' in CASE:
    import owner_views
    _checks = owner_views.checks
    owner_views.checks = lambda *a, **kw: _checks(*a, **dict(kw, same=False))
if 'norecord' in CASE:
    import reopen
    reopen.recorded = lambda *a, **kw: None
if any(w.startswith('hook') for w in CASE):
    import closure

    def checks_of(self, shots):
        """A stand-in for the checks of the ledger's other package on the new locks (Reopen.again calls it with
        [(shot, the out folder before the round, the out folder of the new lock)])."""
        word = next(w for w in CASE if w.startswith('hook'))
        tag = lambda d: Path(d).parents[1].name[len('lock_'):]
        for sid, old, new in shots:
            pin = lib.read_json(Path(new) / 'check' / 'check.json')['blend_sha256']
            for x in closure.items(lib.C.RUN, shot=sid):
                r = x.get('reopen') or {}
                if r.get('credit') != 'pending':
                    continue
                if word == 'hookleft':
                    closure.settle(lib.C.RUN, x['id'], 'left', 'verify', 'still there on %s, the version that goes on (stand-in)' % tag(new),
                                   open_reason={'class': 'still', 'detail': 'the verify seats still see it', 'needs': []}, after='still', after_version=tag(new))
                    continue
                out = dict(hookcured='cured', hookstill='still there', hookworse='worse', hookblind='unverified', hookother='cured', hookround='cured', hooknameless='cured',
                           hookpin='still there')[word]
                if word == 'hookpin':
                    pin = OTHER_FILE
                of = tag(old) if word == 'hookother' else tag(new)
                names = list(x['round_cure']['by']) if word == 'hookround' else ['verify_%s_%s_%d' % (sid, of, k) for k in ((1,) if 'recordone' in CASE else (1, 2))]
                if word != 'hookround':              # (hookround: the round's own seats, tasks of the run already)
                    names = voters(names, out, [(Path(old) / 'check' / 'strip.png', 'original.png')] + ([] if word == 'hookother' else [(Path(new) / 'check' / 'strip.png', 'trial.png')]),
                                   'Is this still to be seen: "%s"' % x['text'], 'stand-in: %s in %s' % (out, of), sid, of)
                if word == 'hooknameless':
                    names[1] = None
                why = dict(why='the seats that were shown the frames of the problem could not tell (stand-in)') if out == 'unverified' else {}
                with closure.ledger(lib.C.RUN) as d:
                    for y in d['items']:
                        if y['id'] == x['id']:
                            y['verify'] = dict(version=of, before=tag(old), outcome=out, question='Is this still to be seen: "%s"' % x['text'], pin=pin,
                                               votes=[dict(dict(name=n) if n else {}, outcome=out, reason='stand-in: %s in %s' % (out, of)) for n in names], **why)
    closure.Closure.checks_of = checks_of
if 'sawmark' in CASE:
    import closure
    _checks_of = getattr(closure.Closure, 'checks_of', None)

    def checks_of_seen(self, shots):
        # what the ledger says of every item at the moment the checks of the other package are called for the new locks
        rec = lib.read_json(lib.C.RUN / 'stage' / '5-reopen.json')
        lib.write_json(lib.C.RUN / 'reopen' / 'hook_saw.json', dict(shots=[list(map(str, x)) for x in shots], items={
            x['id']: dict(state=x['state'], by=x.get('by'), reopen=x.get('reopen')) for x in closure.items(lib.C.RUN)},
            stage=dict(written=isinstance(rec, dict), final={sid: f.get('version') for sid, f in ((rec or {}).get('final') or {}).items()
                                                             if isinstance(f, dict) and f.get('reopen')})))
        return _checks_of(self, shots) if _checks_of else None
    closure.Closure.checks_of = checks_of_seen
if 'stopcredit' in CASE:
    import signal
    import reopen
    _credit = reopen.Reopen.credit

    def credit_once(self, result):
        mark = self.folder / 'stopcredit.flag'
        if not mark.exists():
            mark.write_text('the first call of the credit step')
            print('KILL before the credit step', flush=True)
            os.kill(os.getpid(), signal.SIGKILL)
        return _credit(self, result)
    reopen.Reopen.credit = credit_once
if 'stopsettle' in CASE:
    import signal
    import reopen
    _settle = reopen.Reopen.settle

    def settle_once(self, items, trials, kept):
        mark = self.folder / 'stopsettle.flag'
        if not mark.exists():
            mark.write_text('the first call of settle')
            print('KILL before the stage settles', flush=True)
            os.kill(os.getpid(), signal.SIGKILL)
        return _settle(self, items, trials, kept)
    reopen.Reopen.settle = settle_once
if 'stopcounted' in CASE:
    import signal
    import reopen
    _counted = reopen.Reopen.counted

    def counted_once(self, closed):
        mark = self.folder / 'stopcounted.flag'
        if not mark.exists():
            mark.write_text('the first call of counted')
            print('KILL after the ledger\'s end', flush=True)
            os.kill(os.getpid(), signal.SIGKILL)
        return _counted(self, closed)
    reopen.Reopen.counted = counted_once
if 'plantkeeptwo' in CASE:
    import inspect
    import textwrap
    import reopen
    _src = textwrap.dedent(inspect.getsource(reopen.Reopen.stage))
    _line = [x for x in _src.splitlines() if x.strip().startswith('break') and 'a stage keeps one round' in x]
    assert len(_line) == 1, ('the line that ends the loop of rounds at a kept round is not where the plant looks for it', _line)
    _made = {}
    exec(compile(_src.replace(_line[0], _line[0].replace('break', 'pass ', 1)), reopen.__file__, 'exec'), vars(reopen), _made)
    reopen.Reopen.stage = _made['stage']
if 'stopagain' in CASE:
    import signal
    import reopen
    _again = reopen.Reopen.again

    def again_once(self, result, fx):
        mark = self.folder / 'stopagain.flag'
        if not mark.exists():
            mark.write_text('the first call of the step after the stage')
            print('KILL before the step after the stage', flush=True)
            os.kill(os.getpid(), signal.SIGKILL)
        return _again(self, result, fx)
    reopen.Reopen.again = again_once
if 'noagain' in CASE:
    import proofrun
    if hasattr(proofrun, 'again'):
        del proofrun.again
if 'againblind' in CASE:
    import proofrun
    if not hasattr(proofrun, 'again'):               # (this tree has no such program: one that answers as the real one does when its task leaves no report)
        proofrun.again = lambda run, cfg, item, version, locks, until=None: dict(
            outcome='unverified', reason='its task left no report that answers this list (stand-in)', by=['proof_again_data_0000000000'],
            record='proof_at/again/proof_again_data_0000000000', phase='data', test='energy', newly_failed=[])
ANSWERS = dict(still=('still there', 'The weight still hardly swings in these frames.'), worse=('worse', 'The weight now leaves the frame.'),
               unverified=('unverified', 'The weight is too small in both views to tell.'))
FIRST = dict(seencured=('cured', 'The weight swings through the light in the trial view.'), seenblind=('unverified', 'The weight is too small in both views to tell.'),
             seenworse=('worse', 'The weight leaves the light earlier in the trial view.'))
CLOSED = dict(closestill=('still there', 'The weight leaves the light in the trial view between frames 4 and 9.'),
              closeworse=('worse', 'The weight leaves the frame in the trial view.'), closeblind=('unverified', 'The weight is too small in both views to tell.'))
WATCHED = dict(watchback=('still there', 'The weight leaves the light in the trial view as it did in the original view.'),
               watchblind=('unverified', 'The weight is too small in both views to tell.'))
VERIFY = dict(verifystill='still there', verifyworse='worse', verifycured='cured', verifyblind='unverified', verifyother='still there')
OTHER_FILE = hashlib.sha256(b'another saved file under this version name').hexdigest()      # (verifypin, hookpin)


def elected(sid):
    """The version of a shot that its review saw (the winner of stage 4)."""
    return lib.read_json(lib.C.RUN / 'stage' / '4-shots.json')['shots'][sid]['winner']


LABEL_SEAT = 'label seat, author named none'         # `reach_by` of the label seat (checks/closing.py REACH_BY)
OTHER_WRITER = 'another check, author named none'    # `reach_by` of a stand-in item whose reach was not said of the version that goes on


def said_by():
    """Who a stand-in item says gave its reach: the label seat where the reach is said of the version that goes on
    (as checks/closing.py leaves it), another writer where it is said of another version or of none (seatearlier,
    seatbare; the case word seatreal keeps the label seat's words there too)."""
    return OTHER_WRITER if ('seatearlier' in CASE or 'seatbare' in CASE) and 'seatreal' not in CASE else LABEL_SEAT


def said_of(sid):
    """What a stand-in item of the label seat says of its versions, as the case words say (seatearlier, seatbare)."""
    if 'seatbare' in CASE:
        return {}
    return dict(version=elected(sid), reach_of=elected(sid) if 'seatearlier' in CASE else sid + 'fix')


SEATED = {}                                         # {task: (outcome, reason)}: what the stand-in voters of a `verify` record answer (task_done)
FAILING = set()                                     # the voters whose session fails (recordfailed): exit code 1, as the node records it


def seat(names, outcome, pictures, question, reason):
    """The voters of a stand-in `verify` record are JUDGING SEATS OF THE RUN, as the seats of checks/closing.py are:
    each is started as a judge (lib.judge: its journal record RUN/tasks/<name>.json with `schema` and `answer`, its
    session folder, and its end record RUN/q/done/<name>.json), is shown `pictures` and answers the finding's own
    question in the form of judge/owner_check_schema.json with `outcome` (task_done). A record whose voters are
    no tasks of the run names nobody who answered. Asked once: a seat that has ended is not asked again."""
    for n in names:
        if n and not (lib.C.RUN / 'q' / 'done' / (n + '.json')).exists():
            SEATED[n] = (outcome, reason)
            lib.judge(n, question, pictures, 'owner_check_schema.json', model='claude', advisory=True)
            lib.wait([n])


def voters(names, outcome, pictures, question, reason, sid, of):
    """The names a stand-in `verify` record states, and who of them answered, as the case words say (recordghost,
    recordhalf, recordtasks, recordfailed; without one of them every voter is a judging seat that was started and
    ended: seat). names: the voters as the seats of the other package would be called; of: the version the
    record is about. Returns the names as the record states them."""
    ghosts = ['ghost_%s_%d' % (of, k) for k in range(len(names))]
    if 'recordghost' in CASE:
        return ghosts
    if 'recordtasks' in CASE:                        # (two tasks of the run that ended, and neither judged: a program's, and the author's session)
        return ['lock_' + elected(sid), elected(sid)]
    if 'recordhalf' in CASE:
        seat(names[:1], outcome, pictures, question, reason)
        return names[:1] + ghosts[1:]
    if 'recordfailed' in CASE:
        FAILING.update(names[1:])
    seat(names, outcome, pictures, question, reason)
    return names


def verified(sid, text):
    """The answer of seats to the finding's own question, as checks/closing.py writes it on the item (`verify`), where a case word plants one."""
    word = next((w for w in VERIFY if w in CASE), None)
    if not word:
        return {}
    out, of = VERIFY[word], elected(sid) if word == 'verifyother' else sid + 'fix'
    why = dict(why='the seats that were shown the frames of the problem could not tell (stand-in)') if out == 'unverified' else {}
    if 'verifypin' in CASE:
        why['pin'] = OTHER_FILE
    names = ['verify_%s_%s_%d' % (sid, of, k) for k in ((1,) if 'verifyone' in CASE else (1, 2))]
    # (the item is planted when the fix session ends, before the lock of its version is made: the stand-in seats are shown the
    # one picture of the shot there is by then, the strip of the elected lock. What they answer is what the case word says)
    names = voters(names, out, [(lib.C.RUN / 's' / ('lock_' + elected(sid)) / 'work/out/check/strip.png', 'original.png')],
                   'Is this still to be seen: "%s"' % text, 'stand-in: %s in %s' % (out, of), sid, of)
    return dict(verify=dict(version=of, before=elected(sid), outcome=out, question='Is this still to be seen: "%s"' % text,
                            votes=[dict(name=n, outcome=out, reason='stand-in: %s in %s' % (out, of)) for n in names], **why))


BOTH = 'shot_s1_stand.py'                           # askboth: a helper module of S1 whose bytes are a module of the set
if 'nouse' in CASE:
    import deps
    _invalid = deps.invalid
    deps.invalid = lambda *a, **kw: [dict(r, use=None) for r in _invalid(*a, **kw)]


def kind_of(by, going):
    """What the dependency record (common/deps.py) says the session `by` IS to the shots that go on (going: {shot:
    version}); never its name, never its files. The shots whose module descends from its work; []: an author of
    other work. None: this tree has no record.
      - where the dependency module says it itself (deps.origins: {author: the author that goes on and whose work
        descends from it}): the shots whose lock is made of that author's result;
      - else, and for an author the film is made of in its own right (that field does not say through what): the
        shots whose lock, as it goes on, is made of authors' results alone down to this session's, each link one
        the record is sure of, unless the record finds that session behind what the lock took besides (the set,
        the plan, the data) as well.
    (Written here a second time, on purpose: the scheduler's own reading is Reopen.viewers, and a scene fails
    where the two disagree.)"""
    try:
        import deps
    except ImportError:
        return None
    g, out = deps.graph(lib.C.RUN), []

    def authors(rec):
        return [e['id'] for e in (rec or {}).get('from') or [] if e.get('basis') in ('hash', 'record', 'path') and (g.current(e['id']) or {}).get('class') == 'authored']
    top = deps.origins(g, ['shot:' + sid for sid in sorted(going)]).get('task:' + by) if callable(getattr(deps, 'origins', None)) else None
    if top:
        return [sid for sid, version in sorted(going.items()) if top in authors(g.current('lock:' + version))]
    for sid, version in sorted(going.items()):
        lock = g.current('lock:' + version) or {}
        chain, todo = set(), authors(lock)
        while todo:
            x = todo.pop()
            if x not in chain:
                chain.add(x)
                todo += authors(g.current(x))
        besides, todo = set(), [e['id'] for e in lock.get('from') or [] if e['id'] not in authors(lock)]
        while todo:
            x = todo.pop()
            if x not in besides:
                besides.add(x)
                todo += [e['id'] for e in (g.current(x) or {}).get('from') or []]
        if 'task:' + by in chain and 'task:' + by not in besides:
            out.append(sid)
    return out


def task_done(name, t, w, role):
    out = w / 'out'
    if name in SEATED:                              # a voter of a stand-in `verify` record (seat): its answer, in the form of its schema
        DATA['write'](w / 'answer.json', dict(outcome=SEATED[name][0], reason=SEATED[name][1], render='no'))
        if name in FAILING:                         # (recordfailed: its session failed; the node records the exit code)
            return 1
    if not lib.cfg('data'):
        return
    if 'verifyseats' in CASE and name.startswith('verify_') and (w / 'answer.json').is_file():
        # a seat of closure_verify (checks/closing.py): the problems it is shown are numbered V<n> in its prompt
        try:
            text = (lib.C.RUN / 's' / name / 'PROMPT.md').read_text(errors='replace')
        except OSError:
            text = ''
        said = 'cured' if re.search(r're\d+$', name.split('_')[1]) else 'still there'
        rows = [(i, 'cured' if 'notecured' in CASE and QCTEXT in words else said)      # (notecured: that one problem is seen cured in every version)
                for i, words in re.findall(r'^(V\d+)\. The problem as it was stated:(.*)$', text, re.M)]
        DATA['write'](w / 'answer.json', dict(items=[dict(id=i, outcome=o, reason='stand-in: %s in %s' % (o, name.split('_')[1])) for i, o in rows]))
    if role[0] == 'fix' and role[1] == 'S1' and 'askboth' in CASE:
        shutil.copyfile(sorted((lib.C.RUN / 'set').glob('region_*.py'))[0], out / BOTH)
    if role[0] == 'judge' and name.startswith('fj_S2_') and 'fixlost' in CASE:
        a = lib.read_json(w / 'answer.json')         # (_scene.py lets the fix win, whoever sits left: here the version before wins)
        for k in ('better', 'more_real'):
            if a.get(k) in ('L', 'R'):
                a[k] = 'R' if a[k] == 'L' else 'L'
        DATA['write'](w / 'answer.json', a)
    vote = re.fullmatch(r'(sj_set|mv_S\d+)_01_(\d+)_(\d+)[a-z]*', name)      # a seat of the vote between the set without a pass and the set with it
    if vote and ('passwins' if vote[1] == 'sj_set' else 'motionwins') in CASE and (w / 'answer.json').is_file():
        a = lib.read_json(w / 'answer.json')         # (sched.tournament: the set with the pass is RIGHT unless the seat is flipped)
        side = 'L' if (int(vote[2]) + int(vote[3])) % 2 else 'R'
        a.update(better=side, **{'more_real' if vote[1] == 'sj_set' else 'more_alive': side})
        DATA['write'](w / 'answer.json', a)
    if role[0] == 'fix' and 'nolabel' not in CASE and (role[1] == 'S1' or 'both' in CASE) and (out / 'FIXNOTES.md').is_file():
        with open(out / 'FIXNOTES.md', 'a') as f:
            f.write('DATA FIXED: 1. the weight hardly swings between frames 4 and 9\n')
    if role[0] == 'fix' and role[1] == 'S1' and 'proofitem' in CASE:
        import closure
        it = closure.add(lib.C.RUN, 'proof', None, 'energy@data', 'the test "energy" of the data fails: the weight gains energy between frames 4 and 9',
                         kind='test failed', phase='data', reach='data', reach_by='proof', verify_by=dict(rule='proof', phase='data', test='energy'))
        assert it['id'] == RAISED, it['id']
        if it['state'] == 'open':
            closure.settle(lib.C.RUN, RAISED, 'left', 'proofrun', 'a test of the data fails; its cure lies in the data',
                           open_reason={'class': 'upstream_not_offered', 'detail': 'the test reads the data alone', 'needs': ['data'], 'rule': 'proof'})
    if role[0] == 'fix' and role[1] == 'S1' and 'proofshot' in CASE:      # a rule raised it on the frames of the ELECTED lock of the shot (the form of a later phase of the proof)
        import closure
        it = closure.add(lib.C.RUN, 'proof', 'S1', 'energy_s1@lock', 'the test "energy: S1" fails on the frames of the elected lock: the weight gains height between frames 4 and 9',
                         kind='test failed', phase='lock', version='S1fix' if 'proofnow' in CASE else elected('S1'), reach='data', reach_by='proof',
                         verify_by=dict(rule='proof', phase='lock', test='energy: S1'))
        assert it['id'] == SHOT_RULE, it['id']
        if it['state'] == 'open':
            closure.settle(lib.C.RUN, it['id'], 'left', 'proofrun', 'a test of the motion fails on the frames of the elected lock; the row says its cure lies in the data',
                           open_reason={'class': 'upstream_not_offered', 'detail': 'the row names the data', 'needs': ['data'], 'rule': 'proof'})
    if role[0] == 'fix' and role[1] == 'S1' and 'lookitem' in CASE:      # a finding a look raised with its reach: open, no author's label, no rule
        import closure
        closure.add(lib.C.RUN, 'look', 'S1', 'drift', 'the weight drifts sideways between frames 4 and 9', frames=[4, 9], reach='data', reach_by='look',
                    version=elected('S1') if 'lookearlier' in CASE else 'S1fix',      # (a look at the version that goes on, or at the one the review saw)
                    open_reason={'class': 'upstream_not_offered', 'detail': 'found by the look at the motion'},
                    **({'measured_on': {'S1fix': dict(text='the weight drifts sideways between frames 4 and 9', drift_m=0.4)}} if 'lookmeasured' in CASE else {}))
    if role[0] == 'fix' and role[1] == 'S1' and 'qcnote' in CASE:      # the check of the preview found it; the triage seat sent it to the fix author: a note, no reach
        import closure
        it = closure.add(lib.C.RUN, 'qc', 'S1', QCNOTE.split(':', 2)[2], QCTEXT, frames=[4, 9], version='lock_' + elected('S1'))
        assert it['id'] == QCNOTE, it['id']
        if it['state'] == 'open':
            closure.settle(lib.C.RUN, QCNOTE, 'note', 'qcsort', 'no planned moment explains it; it is in the review of the shot\'s fix session')
        # CONSTRUCTED: what stage 6b-qc records where the check of the farm's frames was read whole and found no fault
        lib.write_json(lib.C.RUN / 'stage' / '6b-qc.json', dict(state='done', left=[], reports=[dict(task='qc_scene', frames=240, review=1)]))
    if role[0] == 'fix' and role[1] == 'S1' and 'plainnote' in CASE:   # a note of another source, in the review of the fix session
        import closure
        it = closure.add(lib.C.RUN, 'critic', 'S1', PLAIN.split(':', 2)[2], 'the light on the weight is too cold between frames 4 and 9', frames=[4, 9], version=elected('S1'))
        assert it['id'] == PLAIN, it['id']
        if it['state'] == 'open' and 'notevoted' in CASE:      # a note by the answer of seats who saw it cured on the fix version, before any round
            of, q = 'S1fix', 'Is this still to be seen: "the light on the weight is too cold between frames 4 and 9"'
            names = voters(['verify_S1_%s_%d' % (of, k) for k in (1, 2)], 'cured', [(lib.C.RUN / 's' / ('lock_' + elected('S1')) / 'work/out/check/strip.png', 'original.png')],
                           q, 'stand-in: cured in %s' % of, 'S1', of)
            closure.settle(lib.C.RUN, PLAIN, 'note', 'verify', 'its question was asked of %s: cured (stand-in)' % of)
            with closure.ledger(lib.C.RUN) as d:
                next(y for y in d['items'] if y['id'] == PLAIN)['verify'] = dict(
                    version=of, before=elected('S1'), outcome='cured', question=q, votes=[dict(name=n, outcome='cured', reason='stand-in: cured in %s' % of) for n in names])
        elif it['state'] == 'open':
            closure.settle(lib.C.RUN, PLAIN, 'note', 'ck_' + elected('S1'), 'in the review of the fix session')
    if role[0] == 'fix' and role[1] == 'S1' and 'farqc' in CASE:      # the check of the preview found it; the label seat gave it the reach
        import closure
        fr = [int(x) for x in FAR.rsplit('_', 1)[1].split('-')]
        it = closure.add(lib.C.RUN, 'qc', 'S1', FAR.split(':', 2)[2], 'the picture flashes at frame %d of the preview' % fr[0], frames=fr,
                         reach='data', needs=['data#ch:bob'], reach_by=said_by(), **said_of('S1'))
        assert it['id'] == FAR, it['id']
        if it['state'] == 'open':
            closure.settle(lib.C.RUN, FAR, 'left', 'label', 'still there on the version that goes on; its cure needs the motion of the weight',
                           open_reason={'class': 'upstream_not_offered', 'detail': 'the label seat: only another motion cures it', 'needs': ['data#ch:bob']})
    if role[0] == 'fix' and role[1] == 'S1' and 'seatlabel' in CASE:      # as checks/closing.py leaves it (the label seat, after the verify seats)
        import closure
        two = 'seattwo' in CASE                      # (the cure needs two locked results: `reach` is then a list)
        text = 'the weight sways out of the light between frames 4 and 9'
        it = closure.add(lib.C.RUN, 'review', 'S1', 'sway', text, frames=[4, 9],
                         reach=['data', 'set'] if two else 'data', needs=['data#ch:bob'] + (['set:BB'] if two else []), reach_by=said_by(),
                         **({'seats': [dict(name='review_a', model='codex'), dict(name='review_b', model='codex')]} if 'twoseats' in CASE else
                            {'seats': [dict(name='review_a', model='codex'), dict(name='review_b', model='codex'), dict(name='review_d', model='codex')]} if 'threeseats' in CASE else
                            {'seats': [dict(name='review_c', model='claude')]} if 'seatclaude' in CASE else {}),
                         **said_of('S1'), **verified('S1', text))
        assert it['id'] == SEAT, it['id']
        if it['state'] == 'open':
            closure.settle(lib.C.RUN, SEAT, 'left', 'label', 'still there on the version that goes on; its cure needs the motion of the weight',
                           open_reason={'class': 'upstream_not_offered', 'detail': 'the label seat: only another motion cures it', 'needs': ['data#ch:bob']})
    if role[0] == 'reask':                           # an author asked again on the new version (kit/fake.py: nothing depends)
        import simlane
        assert (w / 'CHANGED.md').is_file() and 'data/channels.npz' in (w / 'CHANGED.md').read_text() and not (w / 'before').exists(), 'what the author asked again was given'
        assert (w / 'ORDERS.md').is_file() and (w / 'SIM_NOTES.md').is_file(), sorted(x.name for x in w.iterdir())
        # The form of the question follows what the asked author IS, and this stand-in takes that from the record,
        # never from a name or from the files of a session: the author of a shot in this round is asked by the
        # shot's id (the contract's); of any other session the dependency record says whether the module of a shot
        # that goes on descends from its work (kind_of) or whether it made other work.
        shots = [x['id'] for x in lib.read_json(lib.C.RUN / 'hand' / 'contracts.json')['shots']]
        fx = lib.read_json(lib.C.RUN / 'stage' / '5-fix.json')['shots']
        wrote = None if role[1] in shots else kind_of(role[1], {sid: f['version'] for sid, f in fx.items() if f.get('dir')})
        module = out / ('shot_%s.py' % role[1].lower())
        if role[1] in shots:                         # the author of the shot in this round: the module as it goes on, which it may change
            assert module.is_file() and not (w / 'own').exists() and not (w / 'now').exists(), module
        elif wrote is None:
            raise AssertionError('%s was asked again in a tree without the dependency record: nothing names it' % role[1])
        elif wrote:                                  # an author the delivered module of a shot descends from: that module as it goes on, its own for reference
            for sid in wrote:
                goes = lib.C.RUN / 's' / fx[sid]['version'] / 'work' / 'out' / ('shot_%s.py' % sid.lower())
                assert (out / goes.name).read_bytes() == goes.read_bytes(), 'the author of %s was not given the module of %s as it goes on' % (role[1], sid)
                assert (w / 'own' / goes.name).is_file() and (w / 'proof' / sid).is_dir(), 'the author of %s was not given its own module for reference' % role[1]
            assert simlane.pinmap(out) != simlane.pinmap(lib.C.RUN / 'data' / 'chosen') and (out / 'data' / 'channels.npz').is_file() and not (w / 'now').exists(), 'not the trial version'
            if 'askorigin' in CASE and 'S1' in wrote:
                (out / 'REASK.md').write_text('DEPENDS: the frame at which the camera cuts in was read off the earlier swing\n')
        else:                                        # the author of other work: its own files as it left them, the new version of the data
            assert not list(out.glob('shot_*.py')) and (w / 'own').is_dir() and [q for q in (w / 'own').rglob('*') if q.is_file()], 'the author of %s was not given its own work' % role[1]
            assert simlane.pinmap(w / 'now') != simlane.pinmap(lib.C.RUN / 'data' / 'chosen') and (w / 'now' / 'data' / 'channels.npz').is_file(), 'not the trial version'
            if 'askother' in CASE:
                (out / 'REASK.md').write_text('DEPENDS: the height of the stand was taken from the lowest point of the earlier swing\n')
            twice = [q for q in lib.C.RUN.glob('s/*/work/out/' + BOTH)]
            if 'askboth' in CASE and twice and [q for q in (w / 'own').rglob('*.py') if q.read_bytes() == twice[0].read_bytes()]:
                (out / 'REASK.md').write_text('DEPENDS: the width of the stand was taken from the widest point of the earlier swing\n')
        if 'asknone' in CASE:
            (out / 'REASK.md').unlink()
        if 'askchange' in CASE and role[1] == 'S1':
            module.write_text(module.read_text() + '    sc.view_settings.exposure += 0.1\n')
            (out / 'REASK.md').write_text('CHANGED: the exposure of the moment the weight passes, from the earlier swing to the new one\n')
        if 'askbroken' in CASE and role[1] == 'S1':
            module.write_text('def build(:\n')
            (out / 'REASK.md').write_text('CHANGED: the aim of the camera\n')
        if 'askdepends' in CASE and role[1] == 'S1':
            (out / 'REASK.md').write_text('DEPENDS: the frame at which the light is switched was read off the earlier swing\n')
    if role[0] == 'sim' and role[1].startswith('re'):
        if 'same' in CASE:
            shutil.copyfile(w.parent / 'inputs/out/simulate.py', out / 'simulate.py')
            DATA['program'](w)
        if 'clock' in CASE:
            DATA['faulty'](out / 'simulate.py', DATA['CLOCK'])
            DATA['program'](w)
    DATA['task_done'](name, t, w, role)
    if name.startswith('lock_') and (out / 'check' / 'strip.png').is_file():      # the view of a finding, made the same bytes as another lock's
        sid = re.search('S[1-9]', name)[0]
        again = name[-3:-1] == 're'
        src = elected(sid) if (name == 'lock_S1fix' and 'samefix' in CASE) or (again and 'samefound' + sid in CASE) else name[len('lock_'):-3] if again and 'same' + sid in CASE else None
        if src:
            shutil.copyfile(lib.C.RUN / 's' / ('lock_' + src) / 'work' / 'out' / 'check' / 'strip.png', out / 'check' / 'strip.png')
    if name.startswith('lock_') and name[-3:-1] == 're' and ('rule' in CASE or 'rule' + re.search('S[1-9]', name)[0] in CASE):
        chk = DATA['read'](out / 'check/check.json')
        chk['rules']['camera_ok'] = False
        chk['rules_failed'] = sorted(k for k, v in chk['rules'].items() if v is not True)
        DATA['write'](out / 'check/check.json', chk)
    if name.startswith('lock_') and name[-3:-1] == 're' and 'held' + re.search('S[1-9]', name)[0] in CASE:
        chk = DATA['read'](out / 'check/check.json')      # (the stand-in locks report no shutter: the lock before has none, this one has)
        con = DATA['read'](out / 'contracts.json')  # a report the lock's evidence admits (common/evidence.py lock: by the contract, else the scene's default, else as authored)
        own = next(x for x in con['shots'] if x['id'] == re.search('S[1-9]', name)[0]).get('shutter')
        named = isinstance(own, (int, float)) and not isinstance(own, bool)
        on = own > 0 if named else True
        chk['shutter'] = dict(now=dict(on=on, shutter=own if named else 0.25), why='contract' if named else 'default' if con.get('shutter') else 'none', changed=False,
                              proofs='off' if on else 'as_file')
        chk['timing']['motion_blur'] = on
        DATA['write'](out / 'check/check.json', chk)
    if name.startswith('reopenseen'):                # the first question: is the finding in the version that goes on? (kit/fake.py: still there)
        for word, (outcome, reason) in FIRST.items():
            if word in CASE and ('firstonly' not in CASE or name.startswith('reopenseen0_1_')) and ('seenone' not in CASE or name.endswith('_0')):
                DATA['write'](w / 'answer.json', dict(outcome=outcome, reason=reason, render='no'))
        if 'seenthirdblind' in CASE and name.endswith('_2'):      # the third seat of a point cannot tell
            DATA['write'](w / 'answer.json', dict(outcome='unverified', reason=FIRST['seenblind'][1], render='no'))
        if 'seenmute' in CASE and not name.endswith('_0'):      # a seat that gives no valid answer
            DATA['write'](w / 'answer.json', dict(outcome='perhaps', reason='not one of the answers of the form', render='no'))
        if 'seenlate' in CASE:                       # the seat ends after the stage's clock
            until = lib.read_stamp(lib.C.RUN / 'stage' / '.5-reopen.start') + 60 * float(lib.cfg('reopen_min'))
            lib.time.sleep(max(0.0, until - lib.time.time()) + 1.5)
    if name.startswith('reopenwatch'):               # the same seats on the new lock of a round: is a finding they did not find before cured there too? (kit/fake.py: cured)
        for word, (outcome, reason) in WATCHED.items():
            if word in CASE and ('watchone' not in CASE or name.endswith('_0')):
                DATA['write'](w / 'answer.json', dict(outcome=outcome, reason=reason, render='no'))
        if 'watchmix' in CASE:                       # the first seat cannot tell, every other seat sees the finding
            outcome, reason = WATCHED['watchblind' if name.endswith('_0') else 'watchback']
            DATA['write'](w / 'answer.json', dict(outcome=outcome, reason=reason, render='no'))
    if name.startswith('reopenclose'):               # seats that are not a round's, on the new lock of a kept round: cured there, or still there? (kit/fake.py: cured)
        for word, (outcome, reason) in CLOSED.items():
            if word in CASE and ('closeone' not in CASE or name.endswith('_0')):
                DATA['write'](w / 'answer.json', dict(outcome=outcome, reason=reason, render='no'))
        if 'closelate' in CASE:                      # the seat ends after the stage's clock
            until = lib.read_stamp(lib.C.RUN / 'stage' / '.5-reopen.start') + 60 * float(lib.cfg('reopen_min'))
            lib.time.sleep(max(0.0, until - lib.time.time()) + 1.5)
    if name == 'reopencheck1_1_0':                   # a write into the folder of a lock that the round replaces
        fx = lib.read_json(lib.C.RUN / 'stage' / '5-fix.json')['shots']
        for sid in ('S1', 'S2'):
            if 'gone' + sid in CASE:
                (Path(fx[sid]['dir']) / 'check' / 'strip.png').unlink()
            if 'newfile' + sid in CASE:
                (Path(fx[sid]['dir']) / 'extra.txt').write_text('written after the round began\n')
            if 'over' + sid in CASE:
                q = Path(fx[sid]['dir']) / ('scene_%s.blend' % sid.lower())
                q.write_bytes(q.read_bytes() + b'more')
    if name == 'reopenclose1_1_0':                   # a write into the folder of a lock that the round replaced, after the stage's own hold on it
        fx = lib.read_json(lib.C.RUN / 'stage' / '5-fix.json')['shots']
        for sid in ('S1', 'S2'):
            if 'latefile' + sid in CASE:
                (Path(fx[sid]['dir']) / 'extra.txt').write_text('written after the stage had held the lock\n')
    if role[0] == 'reask' and 'asklate' in CASE:     # the session of an author asked again ends after the stage's clock
        until = lib.read_stamp(lib.C.RUN / 'stage' / '.5-reopen.start') + 60 * float(lib.cfg('reopen_min'))
        lib.time.sleep(max(0.0, until - lib.time.time()) + 1.5)
    if name.startswith('reopencheck'):
        for word, (outcome, reason) in ANSWERS.items():
            if (word in CASE or (word + '1' in CASE and name.startswith('reopencheck1_'))) and ('checkone' not in CASE or name.endswith('_0')):
                DATA['write'](w / 'answer.json', dict(outcome=outcome, reason=reason, render='no'))
    if lib.cfg('closure') in ('report', 'act') and (name.startswith(('pilot_probe_', 'close_', 'closef_')) or name == 'pilot_motion' or name.endswith('_card')):
        CLOSURE['task_done'](name, t, w, role)
