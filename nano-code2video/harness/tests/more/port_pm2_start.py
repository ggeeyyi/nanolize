# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The stamp of a run is looked at once, at the start of a scheduler, and a stamp that cannot be gone by stops the
run there with one sentence.

siteconf.made is the one keeper of a run's stamp. onemodel keeps none: it asks siteconf.made at every question.
lib.init asks first (onemodel.start), before anything is written into the run, so every later question of the
process reads no file. Cases, each a process of its own.

EVERY run of this test is made the way a run is made: by the tree's own pool/mkrun.py (--no-auth: no login, no
session) on a made-up site of the kind the case is about (_port_pm2.site_run): slurm and both tools (none, junk,
writer), the backend `local` (local), slurm and one tool, `models.mode` in the site file (codex, claude). The
folder is as that command left it: its config (what the test gave the command, and whatever the command writes
beside it), its pin, its homes, its queue folders, and its stamp where the command of the tree writes one. No
config is written by this test and no key is added to one. What this test still does by hand is said in the
line of the case that does it: a stamp laid where the tree's command writes none (a tree without that line of
another part: there no command makes a local run or a run of one tool), the files that are no stamp (junk), the
stamps that come and go (writer), and the two runs a process is bound to without a start (junk, writer); and
what it puts into a run or takes out of one after its command (the folder real/, the start files of two stages,
the queue of the run `bare`): the whole list is below, WHAT THIS TEST DOES BY HAND.

none     a run without RUN/stamp.json. lib.init makes the listed look (Path.exists, Path.is_symlink: two calls, no
         open) and after it no call of the process names stamp.json: onemodel, lib (a stage record, the seat seam
         where the tree has one), the ledger and hold (where it asks) get the kept answer, under the names a
         program has for the folder (a Path, a str, a slash or `/.` at its end, relative to the folder above it).
         A name with `..` in it is not among them: the keeper does not fold `..` (what such a name is only the
         file system knows), so it is a name of its own with a look of its own, and no program builds one for a
         run. Nothing is refused, nothing is added.
         EVERY call to the file system is counted too (_port_pm2.every: os.stat, os.lstat, os.access,
         os.readlink, os.getcwd and Python's audit events for opens, listings and changes), whichever file it
         names: onemodel.start on a run nobody has asked about makes the two calls of the look (stat and lstat
         of RUN/stamp.json) and NO other; inside lib.init the line makes those two or, where the seat seam asked
         first, none, and no call that names another file; each later question makes no call at all (a relative
         name: the current directory is asked, no file).
         The cut of a film and the owner stage ask who judged with the NAME of their stage (drivers/film.py for
         3-cut, checks/owner_stage.py for 4-owner), and the start of that stage is a file, RUN/stage/.NAME.start:
         in a run of both the QUESTION does not read that file and makes no other call, with the file there (the
         question for the mode comes first; counted with every call of the process). The owner stage itself
         reads the start of its stage once in every run, as on the reference (checks/owner_stage.py); that
         line is not this question and is not counted here.
         checks/realcheck.py started on its own makes the same look once for its run, before any other call
         below the run folder, with `real_check` off and with it on.
local    the same with the stamp local + both: the look is Path.exists and ONE read of the file (read_text or
         open: the keeper's choice), once. After it the file is not looked for and not read again by any method
         of a Path (see _port_pm2.counting for what a keeper may still ask of a kept stamp: where it holds a
         kept stamp to its file, a question is one os.stat of that file and nothing else).
         The runs of this case are made on a made-up site whose backend is `local`. Where the command writes the stamp
         of the run it makes, each folder is as the command left it: its stamp, and its config with whatever
         the command writes into it beside what it was given (the case's line says what; the owner of that
         line holds it). Where the command writes no stamp (a tree without that line of another part: there no
         command makes a local run), the folder and its config are the command's and this test lays the stamp,
         what siteconf.stamp says on that site; the case's line says so. The process of the case stays on the
         site of the tests: the stamp is a fact of the run, and nothing here asks the site.
junk     a stamp.json that is no stamp (not JSON, a list, a field missing, a field too many, a mode that is none):
         lib.init stops with release.Mismatch and the sentence `stamp mismatch for RUN: ...`, sched.main prints it
         and returns 78, and nothing is written into the run: no folder, no lease, no task. Where no start came
         first (a process bound to a run without lib.init) the first question ends the process with the same
         sentence and the same class (release.Mismatch, which sched.main turns into 78; a bare SystemExit would
         be 1), and no `try` of an advisory step passes it over: checks/animatic.py start and begin and
         sched.aside (each catches Exception) let it through. An error is not kept: the repaired file is read.
         checks/realcheck.py started on its own (its Real.guarded catches SystemExit) ends at its start.
         No command writes a file that is no stamp: each run of this case is a run of slurm and both tools as the
         command left it (no stamp), and the file is put into it by this test (damaged). It stands for a stamp
         that was damaged or changed by hand after the run was made. The run of the first question (`late`) is
         bound by hand, with the folders a start would have made: a process that did not start is that row.
codex    a one-model stamp. In a tree without the seat seam (lib.models_mode, lib.review_effort, lib.sat_by) lib.init
claude   refuses the run: `this tree has no seam for one model`, 78, nothing written, no task. With the seam (the
         tree's own, else the stand-in of _port_pm2.py) lib.init goes through and the look is made once. In a tree
         that has the seam the refusal is shown with one of its names taken away for the test. The seam is all
         three names: with none, with each one and with each two of them in lib the start refuses and its
         sentence names the ones that are not there (7 sets). checks/realcheck.py started on its own with
         `real_check` on is refused the same way without the seam and goes on with it. Each run of these cases
         is made on a made-up site of slurm whose `models.mode` is that tool. Where the command writes the stamp
         of the run it makes, the folder is as it left it: the stamp, and in its config whatever the command
         writes for a run of one tool (the case's line says what; a start of such a tree holds the two against
         each other). Where the command writes no stamp, this test lays it (what siteconf.stamp says on that
         site) and the config stays the command's: it names no mode, and nothing in such a tree reads one.
writer   a run that gets its stamp after it was first asked (a film that hands its stamp to a scene; a test): the
         one that writes says fresh=True to the keeper, and from then on EVERY function of onemodel that a row,
         a record or a sentence passes through says the new stamp (mode, stamp, tool, tools, mark, stage, looks,
         words, line), and says `both` again when the stamp is taken away the same way. Before the fresh read
         nothing looks at the new file. So no function of onemodel keeps an answer of its own, under any name.
         The two runs are runs of slurm and both tools as the command left them. The process is bound to `home`
         by hand (it looks at `late`, it starts nothing), and the stamps of `late` are written and taken away by
         this test: that is the writer.

lib.init is called as a scheduler calls it, pin and all: every run has the pin its command wrote, and the start
verifies it (release.verify itself; this test counts how often it found a pin right, and a start that went
through has verified). One thing is replaced: the heartbeat thread, which would write into the run at times of
its own while every call to the file system is counted. No session, no Blender.

THE QUEUE OF A RUN, BOTH WAYS. The command that makes a run makes its four queue folders (QDIRS), so on a folder
as the command left it neither "a stopped start made no queue" nor "a start that goes on made the queue" can be
read from what the folder holds afterwards. Both are held again, each where it can fail:
  a start that is STOPPED at the stamp (lib.init, and sched.main with its 78) writes nothing into the run
    (refused): by what the folder holds, the same names and for each name the same inode, size and time of
    writing (state: no name came or went, no file the command left was written again); and by what the start DID,
    of every call it made to the file system: none makes, moves or removes a name at or below the run (changes:
    a folder that is there made again leaves no trace in the folder), and none of ANY kind names RUN/q or a path
    below it. The counter is shown such calls before its empty list is trusted (junk: by hand; codex, claude: by
    the start that goes on).
  a start that GOES ON makes the queue of its run (queue_made; none, local, codex, claude): a run of the case's
    kind as its command left it, from which THIS TEST takes RUN/q and its four empty folders away by hand (bare:
    no command leaves such a folder, and the line of the case says so), is started, and the four are there after
    it. On the folder as the command left it the same start is seen to make the four again (the calls; codex,
    claude).

WHAT THIS TEST DOES BY HAND to a run its command had made is said, whole, in the line of each case and in the
last line (HAND): the folder real/ of the photograph check put into the runs that check is started on, the
start files of two stages, the queue taken out of `bare`, the files that are no stamp, the folders of the run
that did not start, the stamps of the writer, and a stamp where the tree's command writes none. Every other
folder is as its command left it.

PINS OF TODAY'S LEAVINGS (a reading rule for a join, no rule of this part). Three rows hold what pool/mkrun.py
leaves in a run TODAY, because the test says "as the command left it": the last row of refused() (the queue of a
run that was stopped holds exactly the four empty folders QDIRS: a command that leaves a fifth, or none, fails
it); in _port_pm2.site_run the three rows on whether a stamp.json is there (none in a run of slurm and both
tools; one where the tree's mkrun.py names siteconf.stamp, none where it does not), and its two last rows (the
stamp is the one of that site; config.json holds every key it was given). A door that changes one of these
leavings fails these rows on purpose: the row is then read again with the owner of the door, it is not a fault
found in the stamp. And on a tree whose mkrun.py writes the stamp, the word `laid` in a line of this test is a
finding (the last line and the lines of local, codex, claude say `mkrun` there; this test uses that word for
a stamp it lays and for nothing else).

WHAT THE ROAD OF THESE RUNS IS NOT (_port_pm2.site_run makes them). The real door is tools/launch.sh (scene),
which calls the same pool/mkrun.py with a login and `--hi 160 --med 1500 --effort ultra --script sched.py`; here:
--no-auth (the homes are empty, and whatever the command of a tree does only with a login is walked by no run
of this test: in a tree whose mkrun.py has a branch for a run of one tool that it takes with a login alone,
that branch), a pool that was not measured, `--hi 1 --med 1`. The command runs in a child on the made-up site;
every START of this test runs in the test's own process, whose site is the site of the tests (slurm, both
tools), not the site the run was made on: the stamp is a fact of the run, and a start asks the run. Runs made
by other doors (a film's scenes, drivers/second.py, drivers/variant.py, a scene that is continued) are not made
here.
python3 port_pm2_start.py TREE"""
import contextlib
import io
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'core'))
import _port_pm2 as P  # noqa: E402

CASES = ('none', 'local', 'junk', 'codex', 'claude', 'writer')
if len(sys.argv) < 3:
    got = P.each(__file__, Path(sys.argv[1]).resolve(), CASES)
    assert got['none']['look'] == P.NO_FILE and got['local']['look'] == got['codex']['look'] == got['claude']['look'] and got['local']['look'] in P.READ, got
    assert all(got[c]['after'] == [] for c in ('none', 'local', 'codex', 'claude')), got
    assert got['none']['every'] == [2, 0] and got['codex']['sets'] == got['claude']['sets'] == 7, got
    assert got['local']['how'] in ('mkrun', 'laid') and got['codex']['how'] == got['claude']['how'] == got['local']['how'], got      # a stamp: the command's, or laid where the tree's command writes none
    assert all(got[c]['how'] == 'mkrun' for c in ('none', 'junk', 'writer')) and [got[c]['runs'] for c in CASES] == [7, 7, 9, 6, 6, 2], got
    assert all(got[c]['pins'] >= 1 for c in ('none', 'local', 'codex', 'claude')) and got['writer']['pins'] == 0, got      # every start that went through verified the pin its command wrote (the writer starts nothing)
    assert got['junk']['untouched'] == 2 * got['junk']['shapes'] and got['codex']['untouched'] == got['claude']['untouched'] == 2, got      # every start that was stopped at the stamp: lib.init and sched.main
    assert all(got[c]['queue_seen'] for c in ('junk', 'codex', 'claude')), got      # ... and in each of those processes the counter was shown a queue folder made again
    assert all(got[c]['queue_made'] == 4 for c in ('none', 'local', 'codex', 'claude')), got      # a start that goes on made the four queue folders of a run that had none
    assert all(got[c]['hand'] for c in CASES), got  # what the case did by hand to a run its command had made (`nothing` where it did nothing)
    print('port_pm2_start ok: the stamp is looked at once, in lib.init (%s without the file, %s with it), and %d later questions of onemodel, lib, the '
          'ledger%s name stamp.json in no call; %d files that are no stamp and a one-model stamp without the seat seam stop the run at its start with '
          'the sentence, 78 and nothing written; no `try` of animatic.start, animatic.begin or sched.aside passes an unreadable stamp over; '
          'the seat seam was %s; hold %s; of ALL calls to the file system onemodel.start makes %d on a run without a stamp (stat and lstat of '
          'stamp.json) and %d later questions make %d; the start refuses with each of the %d sets of seam names that are not all three; '
          'after a writer\'s fresh read %d questions of onemodel say the new stamp; checks/realcheck.py on its own looks once, with real_check off and on; '
          'the %d runs of the case local were made by the tree\'s own pool/mkrun.py on a made-up site with the backend local: %s. '
          'The %d runs of the five other cases were made by that command too, none by hand: %d on a made-up site of slurm and both tools (none, junk, writer: as the '
          'command left them, no stamp; the files that are no stamp and the stamps of the writer were put there by this test, and say so), %d on made-up sites of '
          'slurm and one tool (codex, claude): %s. The pin of a run is the one its command wrote and is not replaced: release.verify found it right %d times '
          'at the starts of this test. A start that is stopped at the stamp has not touched the queue of its run: the %d stopped starts of this test (lib.init '
          'and sched.main, on %d files that are no stamp and on a one-model stamp without the seam in codex and claude) named no path under RUN/q in ANY call '
          'they made to the file system (every call of the process is counted; in each of the three cases the counter was first shown a queue folder that is '
          'there made again: by hand in junk, by the start that goes on in codex and claude). That is held by what the start did, not by what the folder '
          'holds afterwards, which cannot show it: the command that makes a run makes those four folders. The same %d stopped starts made, moved or removed '
          'no name at or below their run in any call, and after each the folder held the same names, each with the inode, size and time of writing it had: '
          'that is "nothing written". A start that goes on MAKES the queue of its run: on %d runs out of which this test had taken RUN/q and its four empty '
          'folders by hand (the run `bare` of none, local, codex, claude) lib.init went through and the four were there after it. What this test did BY HAND '
          'to a run its command had made, whole, case by case: %s. Every other folder of the %d runs is as its command left it'
          % (' + '.join(got['none']['look']), ' + '.join(got['local']['look']), got['none']['asked'], ' and hold' if got['none']['hold'] else '',
             got['junk']['shapes'], 'a stand-in of this test' if got['codex']['stood'] else "the tree's own",
             'asked too (%s)' % got['none']['hold'] if got['none']['hold'] else 'does not ask for the stamp in this tree',
             got['none']['every'][0], got['none']['questions'], got['none']['every'][1], got['codex']['sets'], got['writer']['asked'],
             got['local']['runs'], got['local']['said'], sum(got[c]['runs'] for c in CASES if c != 'local'),
             sum(got[c]['runs'] for c in ('none', 'junk', 'writer')), got['codex']['runs'] + got['claude']['runs'],
             got['codex']['said'] if got['codex']['said'] == got['claude']['said'] else 'codex: %s; claude: %s' % (got['codex']['said'], got['claude']['said']),
             sum(got[c]['pins'] for c in CASES), sum(got[c]['untouched'] for c in ('junk', 'codex', 'claude')), got['junk']['shapes'],
             sum(got[c]['untouched'] for c in ('junk', 'codex', 'claude')), sum(1 for c in CASES if got[c].get('queue_made')),
             ' / '.join('%s: %s' % (c, got[c]['hand']) for c in CASES), sum(got[c]['runs'] for c in CASES)))
    sys.exit(0)

CASE = sys.argv[2]
from fixture import *  # noqa: E402,F401,F403
sys.path.insert(0, str(tree / 'kit' / 'animatic'))
import animatic  # noqa: E402
import closure  # noqa: E402
import onemodel  # noqa: E402
import siteconf  # noqa: E402

quiet = lambda *a, **k: None
CFG = dict(res=[256, 144], frames=9, fable=True, view_s=1)
lib._beat = lambda: None                             # no heartbeat thread: it would write into the run at times of its own, and every call is counted below
PINS, _verify = [], lib.release.verify               # the pin is NOT replaced: each run has the one its command wrote, and lib.init verifies it. Counted here: the runs whose pin a start of this process found right


def _counted(run, *a, **k):
    _verify(run, *a, **k)                            # (release.verify itself: it ends the start with release.Mismatch where the pin is not the one of these programs)
    PINS.append(str(run))


lib.release.verify = _counted
P.counting()
P.every()
assert not hasattr(onemodel, '_made'), 'onemodel keeps an answer of its own beside siteconf.made'
mine = lambda got, r: [c for c in got if c[1] == str(r / siteconf.MADE)]      # of every call to the file system: those that name the stamp of r


HOWS = []                                           # how each run of this case came: (how its stamp came, what its config says beside what it was given), P.site_run
HAND = []                                           # what this test did BY HAND to a run its command had made, in words: said in the line of the case and in the last line, whole
QDIRS = ('q/agents', 'q/done', 'q/run', 'q/todo')   # the queue folders pool/mkrun.py makes in a run: empty until a start
MAKES = ('os.mkdir', 'os.rmdir', 'os.remove', 'os.rename', 'os.symlink', 'os.link', 'os.truncate', 'os.mkfifo', 'os.mknod', 'shutil.', 'tempfile.')      # the calls that make, move or remove a name (Python's audit events, P.every)


def a_run(name, backend='slurm', models='both', **more):
    """A run of this test with the config CFG and `more`, made by the tree's own pool/mkrun.py on a made-up site of
    this backend and this models mode, with that config given to the command (P.site_run, which says how the
    stamp came and what the command wrote into the config beside what it was given). Nothing is written into the
    folder here: no config, no key of one, no stamp where the command writes it. (lib.init binds the resolved
    name of a run: the folder below which the runs are made is resolved, so the test speaks of the same name.)"""
    r, how, added = P.site_run(tree, root.resolve(), name, dict(CFG, **more), backend, models)
    HOWS.append((how, added))
    return r


def damaged(name, raw, **more):
    """A run of slurm and both tools as the command left it (a_run: it has no stamp), into which THIS TEST puts a
    stamp.json with the bytes `raw`. No command writes a file that is no stamp: it stands for a stamp that was
    damaged or changed by hand after the run was made. Nothing asks the keeper."""
    r = a_run(name, **more)
    (r / siteconf.MADE).write_bytes(raw)
    return r


def real_put(r):
    """THIS TEST puts an empty folder real/ into the run r, by hand: the photograph check's own folder, which a
    scene that runs with the check on makes itself (checks/realcheck.py) and no command that makes a run does. It
    is there so that the check started on its own finds its folder. Said in the line of the case (HAND)."""
    (r / 'real').mkdir()
    HAND.append('an empty folder real/ put into `%s` (the photograph check\'s own folder: a scene with the check on makes it, no command that makes a run does)' % r.name)


def bare(name, backend='slurm', models='both', **more):
    """A run as its command left it (a_run), from which THIS TEST takes the queue away by hand: the four empty
    folders the command made (QDIRS) and RUN/q itself. No command leaves such a folder. It is the folder on which
    it can be seen IN THE FOLDER that a start makes the queue of its run: on a folder that has the four they are
    there whether the start makes them or not. Said in the line of the case (HAND)."""
    r = a_run(name, backend, models, **more)
    for d in QDIRS:
        os.rmdir(str(r / d))                        # (rmdir: each is empty, as the command left it, or this fails)
    os.rmdir(str(r / 'q'))
    HAND.append('RUN/q and its four empty folders taken out of `%s` before its start (no command leaves a run without its queue)' % r.name)
    return r


def how_made(backend='slurm', models='both'):
    """How the runs of this case were made (HOWS), for its line and for the last line of the test: out['how'],
    out['runs'] and, in words, out['said']; and what this test did by hand to a run its command had made, whole:
    out['hand'] (HAND; `nothing` where it did nothing)."""
    assert HOWS and len({h for h, _ in HOWS}) == 1, HOWS
    out['how'], out['runs'] = HOWS[0][0], len(HOWS)
    if out['how'] == 'laid':
        HAND.append('a stamp laid beside the command\'s config in each of its %d runs (this tree\'s mkrun.py writes none)' % len(HOWS))
    out['hand'] = '; '.join(HAND) if HAND else 'nothing'
    beside = ' / '.join(sorted({json.dumps(m, sort_keys=True) if m else 'nothing' for _, m in HOWS}))
    if (backend, models) == ('slurm', 'both'):
        assert out['how'] == 'mkrun', HOWS
        out['said'] = 'each folder is as that command left it (a run of slurm and both tools has no stamp); beside what it was given its config.json says %s' % beside
    elif out['how'] == 'mkrun':
        out['said'] = ('each folder is as that command left it, with its stamp; beside what it was given its config.json says %s (a line of another part, not held here)'
                       % beside)
    else:
        out['said'] = ('this tree\'s mkrun.py writes no stamp (that line is another part\'s, and without it no command makes %s), so each folder and its '
                       'config are the command\'s and the stamp beside them was laid by this test, as siteconf.stamp says on that site'
                       % ('a local run' if backend == 'local' else 'a run of one tool'))
    return out['said']


def listing(r):
    return sorted(str(p.relative_to(r)) for p in r.rglob('*'))


def state(r):
    """What the run folder r holds, closer than its names (listing): for the folder itself and for every name below
    it, whether it is a folder, its inode, its size (a file) and the time it was last written, in ns (a folder: the
    time a name was last put into it or taken out of it). A file that is written again under its own name, in
    place or by a new file moved over it, has another inode or another time; a name made and taken away again
    leaves another time on its folder. One thing no folder shows: a folder that is there made again (mkdir with
    exist_ok). That is held by the calls (changes)."""
    got = []
    for p in [r] + sorted(r.rglob('*')):
        st = os.lstat(str(p))
        folder = (st.st_mode & 0o170000) == 0o040000
        got.append((str(p.relative_to(r)), 'folder' if folder else 'file', st.st_ino, 0 if folder else st.st_size, st.st_mtime_ns))
    return got


def init(r):
    """lib.init as a scheduler calls it: the pin of the run is verified (its command wrote it); no heartbeat thread."""
    lib.C.CFG = None
    lib.init(r)


def under(r, got):
    """Of the calls `got` to the file system (P.calls): those that name the folder r or a path below it."""
    name = str(r)
    return [c for c in got if isinstance(c[1], str) and (c[1] == name or c[1].startswith(name + '/'))]


def queue_calls(r, got=None):
    """Of EVERY call this process made to the file system since the last question (P.calls; or of the calls `got`):
    those that name the queue of the run r, RUN/q or a path below it."""
    return under(r / 'q', P.calls() if got is None else got)


def changes(r, got):
    """Of the calls `got`: those that make, move or remove a name at the run r or below it (MAKES: mkdir first of
    all, which on a folder that is there leaves no trace in the folder)."""
    return [c for c in under(r, got) if c[0].startswith(MAKES)]


UNTOUCHED = []                                      # the starts that were stopped at the stamp and had named no path under RUN/q in any call: (lib.init or sched.main, the run)


def refused(r, *words):
    """lib.init stops with release.Mismatch and the sentence; sched.main prints it and returns 78; nothing is
    written into the run. For each of the two starts that is held
      by what the folder holds: the same names (listing), and for each name the same inode, size and time of
        writing (state): no name came or went and no file the command left was written again;
      by what the start DID, of every call it made to the file system (P.every): none makes, moves or removes a
        name at or below the run (changes), and none of ANY kind names RUN/q or a path below it: the start had not
        touched the queue of the run when it stopped. The command that makes a run makes the four queue folders
        (QDIRS) and the homes, so what the folder holds after a stopped start is the same whether the start made
        them again before it looked at the stamp or not: only the calls show it.
    (The test's own listings of the run are made outside the two counted spans.) The LAST row holds what the
    command leaves in a run today (the four empty queue folders and no other name under q/): a pin of today's
    leavings of pool/mkrun.py, see the docstring of this test."""
    was, held = listing(r), state(r)
    P.calls()
    try:
        init(r)
    except lib.release.Mismatch as exc:
        text = str(exc)
    else:
        raise AssertionError('lib.init went on with the stamp %r' % (r / siteconf.MADE).read_bytes()[:80])
    span = P.calls()
    touched, made = queue_calls(r, span), changes(r, span)
    assert not touched, 'lib.init was stopped at the stamp of its run and had touched the queue of the run before it looked: %s' % touched[:8]
    assert not made, 'lib.init was stopped at the stamp of its run and had made, moved or removed a name in the run before it looked: %s' % made[:8]
    UNTOUCHED.append(('lib.init', str(r)))
    assert text.startswith('stamp mismatch for %s: ' % r) and all(w in text for w in words) and '\n' not in text, text
    assert listing(r) == was, 'something was written into a run that was stopped at its start: %s' % sorted(set(listing(r)) - set(was))
    assert state(r) == held, 'a run that lib.init was stopped in is not the folder it was (name, kind, inode, size, time of writing): %s' % sorted(set(state(r)) ^ set(held))[:8]
    s = module(path=r)
    was, held, err = listing(r), state(r), io.StringIO()
    P.calls()
    with contextlib.redirect_stderr(err):
        rc = s.main()
    span = P.calls()
    touched, made = queue_calls(r, span), changes(r, span)
    assert rc == 78 and err.getvalue().strip() == text, (rc, err.getvalue())
    assert not touched, 'sched.main was stopped at the stamp of its run and had touched the queue of the run before it looked: %s' % touched[:8]
    assert not made, 'sched.main was stopped at the stamp of its run and had made, moved or removed a name in the run: %s' % made[:8]
    UNTOUCHED.append(('sched.main', str(r)))
    assert listing(r) == was and not (r / 'tasks').exists() and not (r / 'lease').exists(), listing(r)
    assert state(r) == held, 'a run that sched.main was stopped in is not the folder it was (name, kind, inode, size, time of writing): %s' % sorted(set(state(r)) ^ set(held))[:8]
    assert sorted(x for x in listing(r) if x.startswith('q/')) == sorted(QDIRS), 'the queue of a run that was stopped at its start holds more than the four empty folders its command made: %s' % listing(r)      # (a pin of what pool/mkrun.py leaves today)
    return text


def queue_made(name, backend='slurm', models='both'):
    """A start that goes on MAKES the queue of its run. Shown on a run of this kind from which this test has taken
    the queue away (bare): lib.init goes through, its pin verified, and the four folders are there after it.
    (On the folder as the command left it they are there before the start: nothing there can show it.)"""
    r = bare(name, backend, models)
    assert not (r / 'q').exists(), listing(r)
    init(r)
    gone = [d for d in QDIRS if not (r / d).is_dir()]
    assert not gone, 'lib.init went through on a run without its queue and did not make %s' % gone
    assert str(r) in PINS and lib.C.RUN == r.resolve(), 'lib.init went through and did not verify the pin of the run: %s' % PINS
    out['queue_made'] = len(QDIRS)


out = dict(case=CASE, stood=False, hold=None)

# ================================================================ a run of both models: the listed look, once
if CASE in ('none', 'local'):
    STAMP = dict(backend='local', models='both') if CASE == 'local' else {}
    KIND = ('local', 'both') if STAMP else ('slurm', 'both')      # the site its runs are made on
    file_of = lambda r: str(r / siteconf.MADE)
    listed = lambda got, r: (got == [('stat', file_of(r)), ('lstat', file_of(r))] if not STAMP else       # the look, and no other call: without the file stat + lstat;
                             got[:1] == [('stat', file_of(r))] and [c[0] for c in got].count('open') == 1      # with it: it is there, ONE open of it,
                             and all(c[1] == file_of(r) or c[0] == 'fstat' for c in got))                      # and nothing that names another file
    kept = lambda got, r: got == [] if not STAMP else all(c[0] == 'stat' and str(c[1]).endswith('/' + siteconf.MADE) for c in got)      # a later question: no call (a kept stamp may be held to its file: a stat of it)
    # the counter of every call is shown the look by the keeper itself, and then onemodel.start on a run nobody has asked about
    r0, r1 = a_run('counter', *KIND), a_run('direct', *KIND)
    P.calls()
    assert siteconf.made(r0) == STAMP
    first = P.calls()
    assert listed(first, r0), 'the counter of every call does not see the listed look: %s' % first
    onemodel.start(r1)
    direct = P.calls()
    assert listed(direct, r1), 'onemodel.start made other calls to the file system than the look at the stamp: %s' % direct
    r = a_run('scene', *KIND)
    P.looks()
    spans, real_start = [], onemodel.start

    def start(*a, **k):
        i = len(P.ALL)
        try:
            return real_start(*a, **k)
        finally:
            spans.append(P.ALL[i:])
    onemodel.start = start
    P.calls()
    init(r)
    whole = P.calls()
    onemodel.start = real_start
    out['look'] = P.looks()
    assert out['look'] in P.READ if STAMP else out['look'] == P.NO_FILE, 'lib.init did not make the listed look: %s' % out['look']
    assert len(spans) == 1 and listed(mine(whole, r), r), 'lib.init did not look at the stamp once: %s' % mine(whole, r)
    assert listed(spans[0], r) or kept(spans[0], r), 'the line of lib.init made a call to the file system that is not the look at the stamp: %s' % spans[0]
    assert (r / 'q' / 'todo').is_dir() and (r / 'lease').is_dir() and lib.C.RUN == r.resolve()      # (q/todo: the command made it, so here this shows only that the start left it there; that a start MAKES the queue is held by queue_made below)
    assert str(r) in PINS, 'lib.init went through and did not verify the pin of the run: %s' % PINS
    asked = questions = 0
    os.chdir(str(r.parent))                         # (a relative name without `..`: the folder above is the current one)
    for name in (None, r, str(r), str(r) + '/', str(r) + '/.', Path(r.name)):
        P.calls()
        assert onemodel.stamp(name) == STAMP and onemodel.mode(name) is None and onemodel.mark(CFG, name) == {} and onemodel.tool('codex', name) == {}
        assert onemodel.tools([dict(model='codex')], run=name) == [dict(model='codex')] and onemodel.line(CFG, name) == ''
        assert onemodel.words('the judges of every family', name) == 'the judges of every family' and onemodel.controls(name) == {}
        assert onemodel.stage(dict(votes=1), 0.0, run=name) == {} and onemodel.looks(dict(t0=dict(votes={})), name) == dict(t0=dict(votes={}))
        got = [c for c in P.calls() if not (c[0] == 'getcwd' and name is not None and not str(name).startswith('/'))]      # (a relative name: where the process stands is asked, no file)
        assert kept(got, r), 'a question about the stamp of %r made a call to the file system: %s' % (name, got)
        asked += 10
        questions += 10
        out.setdefault('every', [len(direct), 0])[1] += len(got)
    out['questions'] = questions
    os.chdir(str(root))
    # who judged, asked with the NAME of a stage as the cut of a film and the owner stage ask it: the start of that stage is a file, and in a
    # run of both it is not read (nor is anything else): the question for the mode comes first
    (r / 'stage').mkdir(exist_ok=True)
    for name in ('3-cut', '4-owner'):
        lib.write_json(r / 'stage' / ('.%s.start' % name), 1000.0)
        P.calls()
        assert onemodel.stage(dict(votes=1), name=name) == {} and onemodel.stage(dict(votes=1), name=name, run=r) == {}
        assert onemodel.stage(dict(votes=1, receipt='x'), name=name) == {} and onemodel.stage(dict(votes=1), name=name, run=str(r)) == {}
        got = P.calls()
        assert kept(got, r), 'who judged, asked with the name of the stage %s in a run of both, made a call to the file system: %s' % (name, got)
        asked += 4
    out['named'] = 8
    onemodel.start()
    lib.stage('port_pm2_start', lambda: dict(votes=dict(a=1)))
    assert sorted(lib.read_json(r / 'stage' / 'port_pm2_start.json')) == ['_end', '_start', 'votes']
    with closure.ledger(r) as d:
        d['items'] = d.get('items', [])
    closure.add(r, 'election', 'S1', 'k', 'a finding', version='S1a')
    asked += 4
    if hasattr(lib, 'models_mode'):                 # the seat seam of the tree asks the same keeper
        assert lib.models_mode() == 'both' and lib.models_mode(r) == 'both' and lib.seat('codex') == 'codex'
        asked += 3
    import hold  # noqa: E402
    if callable(getattr(hold, 'local_run', None)):  # where hold asks for the stamp of a run (another part of the tree), it asks the same keeper
        assert not hold.local_run(r) or STAMP.get('backend') == 'local'
        out['hold'] = 'hold.local_run'
        asked += 1
    out['after'] = P.looks(low=True)
    assert out['after'] == [], 'after the start a call named stamp.json again: %s' % out['after']
    assert sorted(json.loads((r / 'findings.json').read_text())) == sorted(['items', 'version'] + list(STAMP))
    out['asked'] = asked
    # the photograph check started on its own (python3 checks/realcheck.py RUN) is a start of its own: the same look, once,
    # before any other call below the run folder, with `real_check` off and with it on (its folder there: it polls)
    import realcheck  # noqa: E402
    for i, more in enumerate(({}, dict(real_check='notes'), dict(real_check='notes'))):
        r2 = a_run('real%d' % i, *KIND, **more)     # (its config is CFG and `more`, given to the command that makes the run)
        if i == 2:
            real_put(r2)
        P.looks(), P.calls()
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            assert realcheck.main([str(r2)]) == 0
        assert ('real_check is off' in said.getvalue()) == (i == 0), said.getvalue()[-300:]
        assert P.looks() == out['look'] and onemodel.mode() is None and lib.C.RUN == r2, 'checks/realcheck.py did not make the listed look once'
        below = [c for c in P.calls() if isinstance(c[1], str) and c[1].startswith(str(r2) + '/')]
        assert below[:1] == [('stat', file_of(r2))] and listed(mine(below, r2), r2), 'checks/realcheck.py did not look at the stamp first: %s' % below[:4]
    queue_made('bare', *KIND)                           # a start that goes on makes the queue of its run: on a run this test took the queue out of
    HAND.insert(0, 'the start files of two stages written into `scene` after its start (stage/.3-cut.start, stage/.4-owner.start: the file a stage writes when it starts)')
    how_made(*KIND)                                     # how the runs of this case were made, said in its line and in the last line of the test
    assert out['runs'] == 7, HOWS
    print('%s: lib.init looked once (%s); %d later questions named stamp.json in no call; who judged, asked with the name of a stage (3-cut, 4-owner) '
          '%d times, read no file; its %d runs were made by pool/mkrun.py on a made-up %s: %s. A start that goes on makes the queue of its run: on the run '
          '`bare`, out of which this test had taken RUN/q, lib.init went through and the %d queue folders were there after it. By hand, to a run its command '
          'had made, this test did (whole): %s'
          % (CASE, ' + '.join(out['look']), asked, out['named'], out['runs'], 'local site' if STAMP else 'site of slurm and both tools', out['said'],
             out['queue_made'], out['hand']), flush=True)

# ================================================================ a file that is no stamp
elif CASE == 'junk':
    SHAPES = (b'{', b'[]', b'', json.dumps(dict(backend='local')).encode(), json.dumps(dict(backend='local', models='codex', more=1)).encode(),
              json.dumps(dict(backend='local', models='gpt')).encode(), json.dumps(dict(backend='cloud', models='both')).encode())
    stopped = []
    for i, raw in enumerate(SHAPES):
        r = damaged('junk%d' % i, raw)
        refused(r)
        stopped.append(str(r))
    out['shapes'] = len(SHAPES)
    # a process bound to a run that no start looked at: the first question ends it, and no `try` passes that over
    out['untouched'] = len(UNTOUCHED)
    assert UNTOUCHED == [(what, r) for r in stopped for what in ('lib.init', 'sched.main')], UNTOUCHED
    r = damaged('late', b'{"models": ')
    P.calls()
    for d in ('q/done', 'q/run', 'q/todo', 's', 'hand', 'lease', 'tasks', 'stage', 'homes/med/a'):      # bound by hand, with the folders a start would have made (the queue folders are the command's)
        (r / d).mkdir(parents=True, exist_ok=True)
    span = P.calls()
    seen = queue_calls(r, span)                     # the counter of every call is shown a queue folder that is there made again (here by hand, three of them), before its empty list is trusted
    assert [c for c in seen if c[0] == 'os.mkdir'] == [('os.mkdir', str(r / d)) for d in ('q/done', 'q/run', 'q/todo')], 'the counter of every call does not see a queue folder made again: %s' % seen
    assert {('os.mkdir', str(r / d)) for d in ('q/done', 'q/run', 'q/todo', 's', 'hand', 'lease', 'tasks', 'stage', 'homes/med/a')} <= set(changes(r, span)), \
        'the counter of every call does not see a folder made in a run, or made again: %s' % changes(r, span)
    out['queue_seen'] = 'by hand, on the run of the first question: %d calls under RUN/q, 3 of them os.mkdir, among %d calls that make a name in the run' % (len(seen), len(changes(r, span)))
    lib.C.RUN, lib.C.S, lib.C.Q, lib.C.CFG = r, r / 's', r / 'q', None
    sentence = 'stamp mismatch for %s: ' % r
    for ask in (onemodel.mode, onemodel.stamp, onemodel.mark, lambda: onemodel.tools(dict(model='codex')), lambda: onemodel.words('the judges of every family'),
                lambda: onemodel.tool('codex', r), lambda: onemodel.line(CFG, str(r))):
        try:
            ask()
        except SystemExit as exc:
            assert str(exc.code).startswith(sentence), exc.code
            assert isinstance(exc, lib.release.Mismatch), 'the first question on a file that is no stamp ends the process as %s, not as release.Mismatch (78)' % type(exc).__name__
        else:
            raise AssertionError('a file that is no stamp was read as a stamp')
    plan = json.loads((tree / 'tests' / 'data' / 'plan' / 'booth.json').read_text())
    write(r / 'hand' / 'contracts.json', plan['contract'])
    write(r / 'hand' / 'regions.json', plan['regions'])
    cfg = dict(CFG, plan_readers=['codex', 'claude'], plan_reel=False)
    asked, said = [], []
    fake = lambda name, text, pics, schema, minutes=10, model='codex': asked.append(name)
    s = module(path=r)
    s.log = lambda *a: said.append(' '.join(map(str, a)))
    steps = (('animatic.begin', lambda: animatic.begin(r, r / 'hand', cfg, log=lambda *a: said.append(' '.join(map(str, a))), ask=fake)),
             ('sched.aside', lambda: s.aside(animatic.begin, r, r / 'hand', cfg, log=lambda *a: said.append(' '.join(map(str, a))), ask=fake)))
    for what, step in steps:
        try:
            got = step()
        except SystemExit as exc:
            assert str(exc.code).startswith(sentence), exc.code
            assert isinstance(exc, lib.release.Mismatch), '%s met a file that is no stamp and ended as %s, not as release.Mismatch (78)' % (what, type(exc).__name__)
        else:
            raise AssertionError('%s passed an unreadable stamp over: %r; it said %s' % (what, got, said[-2:]))
        assert not (r / 'plan' / 'state.json').exists() and not any('not asked' in x or 'left out' in x or 'not started' in x for x in said), said
    assert len(asked) == 2, asked                   # (each step asked its first reader before the row was made; a scheduler never comes here: its start stops it)
    # an error is not an answer and is not kept: the repaired file is read at the next question
    (r / siteconf.MADE).unlink()
    assert onemodel.mode() is None and onemodel.stamp() == {}
    # the photograph check started on its own is a start too, here with `real_check` on: it ends in one line before its own
    # `try` (Real.guarded, which catches SystemExit: nothing there may stop a scene) can pass the file over
    import realcheck  # noqa: E402
    r2 = damaged('real', b'[1]', real_check='notes')
    real_put(r2)
    was = listing(r2)
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            realcheck.main([str(r2)])
    except SystemExit as exc:
        assert str(exc.code).startswith('stamp mismatch for %s: ' % r2), exc.code
        assert isinstance(exc, lib.release.Mismatch), type(exc)
    else:
        raise AssertionError('checks/realcheck.py went on with a file that is no stamp')
    assert listing(r2) == was, sorted(set(listing(r2)) - set(was))
    HAND.insert(0, 'a stamp.json that is no stamp put into each of its %d runs' % len(HOWS))
    HAND.insert(1, '`late` bound without a start, with the folders a start would have made (s, lease, tasks, stage, three of the queue made again), with hand/, '
                   'homes/med/a and the plan of a hand; its stamp.json taken away again at the end')
    how_made()
    assert out['runs'] == len(SHAPES) + 2, HOWS
    print('junk: %d files that are no stamp stop lib.init and sched.main (78, the sentence, nothing written); the first question of a process that '
          'did not start ends it; animatic.begin, animatic.start and sched.aside let it through; checks/realcheck.py started on its own ends at '
          'its start; its %d runs were made by pool/mkrun.py on a made-up site of slurm and both tools: %s. The file that is no stamp was put into '
          'each by this test, by hand: no command writes one, it stands for a stamp damaged or changed after the run was made; and the run of the '
          'first question was bound by hand, without a start, which is that row. The %d stopped starts (lib.init and sched.main of each file) named no path '
          'under RUN/q in any call they made to the file system and made, moved or removed no name at or below the run; after each the folder held the same '
          'names, each with the inode, size and time of writing it had; the counter was shown a queue folder made again %s. By hand, to a run its command had '
          'made, this test did (whole): %s'
          % (len(SHAPES), out['runs'], out['said'], out['untouched'], out['queue_seen'], out['hand']), flush=True)

# ================================================================ a one-model stamp: refused without the seat seam
elif CASE in ('codex', 'claude'):
    import itertools
    import realcheck  # noqa: E402
    STAMP = dict(backend='slurm', models=CASE)
    own = all(hasattr(lib, n) for n in onemodel.SEAM)
    taken = {}
    if own:                                         # a tree with the seam: one name is taken away to show the refusal
        taken['sat_by'] = lib.sat_by
        del lib.sat_by
    r = a_run('noseam', 'slurm', CASE)
    text = refused(r, onemodel.NO_SEAM, '"%s"' % CASE, 'no session is started')
    out['untouched'] = len(UNTOUCHED)
    assert UNTOUCHED == [('lib.init', str(r)), ('sched.main', str(r))], UNTOUCHED
    # the photograph check started on its own, `real_check` on: refused the same way, in one line, nothing written
    r2 = a_run('realno', 'slurm', CASE, real_check='notes')
    real_put(r2)
    was = listing(r2)
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            realcheck.main([str(r2)])
    except SystemExit as exc:
        assert str(exc.code).startswith('stamp mismatch for %s: ' % r2) and onemodel.NO_SEAM in str(exc.code), exc.code
    else:
        raise AssertionError('checks/realcheck.py went on with a one-model stamp in a tree without the seat seam')
    assert listing(r2) == was, sorted(set(listing(r2)) - set(was))
    for k, v in taken.items():
        setattr(lib, k, v)
    # the seam is ALL three names: with none, with each one and with each two of them the start refuses, and names the others
    have = {n: getattr(lib, n) for n in onemodel.SEAM if hasattr(lib, n)}
    out['sets'] = 0
    r3 = a_run('sets', 'slurm', CASE)
    try:
        for k in range(len(onemodel.SEAM)):
            for names in itertools.combinations(onemodel.SEAM, k):
                for n in onemodel.SEAM:
                    if n in names:
                        setattr(lib, n, have.get(n) or quiet)
                    elif hasattr(lib, n):
                        delattr(lib, n)
                gone = [n for n in onemodel.SEAM if n not in names]
                try:
                    onemodel.start(r3)
                except lib.release.Mismatch as exc:
                    assert str(exc).startswith('stamp mismatch for %s: ' % r3) and str(exc).endswith(
                        '%s (lib.%s): no session is started' % (onemodel.NO_SEAM, ', lib.'.join(gone))), (names, str(exc))
                else:
                    raise AssertionError('a tree with %s of the three names of the seat seam passed for a tree with the seam' % (list(names) or 'none'))
                out['sets'] += 1
    finally:
        for n in onemodel.SEAM:
            if n in have:
                setattr(lib, n, have[n])
            elif hasattr(lib, n):
                delattr(lib, n)
    out['stood'] = P.seam(lib)
    assert out['stood'] == (not own)
    onemodel.start(r3)                              # with all three: the start goes through
    queue_made('bare', 'slurm', CASE)               # ... and a start that goes on makes the queue of its run: on a run this test took the queue out of
    r = a_run('seam', 'slurm', CASE)
    assert json.loads((r / siteconf.MADE).read_bytes()) == STAMP      # (the stamp of that site: the command's, or laid by P.site_run where the tree's command writes none)
    P.looks()
    P.calls()
    init(r)
    span = P.calls()
    seen = queue_calls(r, span)                     # the counter of every call is shown the queue folders made again, by the start that goes on
    assert {str(r / d) for d in QDIRS} <= {c[1] for c in seen if c[0] == 'os.mkdir'}, 'the counter of every call does not see the start that goes on make the four queue folders again: %s' % seen
    assert {('os.mkdir', str(r / d)) for d in QDIRS + ('s', 'lease', 'tasks', 'stage')} <= set(changes(r, span)), 'the counter of every call does not see the folders a start makes in its run: %s' % changes(r, span)
    out['queue_seen'] = 'by the start that goes on: %d calls under RUN/q, %d of them os.mkdir, among %d calls that make a name in the run' % (
        len(seen), sum(1 for c in seen if c[0] == 'os.mkdir'), len(changes(r, span)))
    out['look'] = P.looks()
    assert out['look'] in P.READ, out['look']
    assert onemodel.mode() == CASE == onemodel.mode(r) and onemodel.tool('claude') == dict(tool=CASE) and (r / 'q' / 'todo').is_dir()      # (q/todo: left there by the start; made by a start: queue_made above)
    assert str(r) in PINS, 'lib.init went through and did not verify the pin of the run: %s' % PINS
    by = P.marked(onemodel.mark(CFG)['judged_by'], CASE)
    lib.stage('port_pm2_start', lambda: dict(votes=dict(a=1)))
    assert lib.read_json(r / 'stage' / 'port_pm2_start.json')['judged_by'] == by
    out['after'] = P.looks(low=True)
    assert out['after'] == [], out['after']
    # the photograph check on its own in a tree with the seam, `real_check` on: it looks once at its start and goes on
    r2 = a_run('real', 'slurm', CASE, real_check='notes')
    real_put(r2)
    P.looks()
    with contextlib.redirect_stdout(io.StringIO()):
        assert realcheck.main([str(r2)]) == 0
    assert P.looks() in P.READ and onemodel.mode() == CASE and lib.C.RUN == r2, 'checks/realcheck.py did not make the listed look once'
    how_made('slurm', CASE)
    assert out['runs'] == 6, HOWS
    print('%s: without the seat seam the run is refused at its start (%s); so it is with each of %d sets of its names; with it (%s) lib.init goes '
          'through and the stamp is looked at once; its %d runs were made by pool/mkrun.py on a made-up site of slurm whose models.mode is %s: %s. '
          'The %d stopped starts (lib.init and sched.main without the seam) named no path under RUN/q in any call they made to the file system and made, '
          'moved or removed no name at or below the run; after each the folder held the same names, each with the inode, size and time of writing it had; '
          'the counter was shown the queue folders made again %s. A start that goes on makes the queue of its run: on the run `bare`, out of which this test '
          'had taken RUN/q, lib.init went through and the %d queue folders were there after it. By hand, to a run its command had made, this test did (whole): %s'
          % (CASE, text.split(': ', 1)[1][:110], out['sets'], 'a stand-in of this test' if out['stood'] else "the tree's own", out['runs'], CASE, out['said'],
             out['untouched'], out['queue_seen'], out['queue_made'], out['hand']), flush=True)

# ================================================================ a stamp written after the run was first asked
else:
    home, r = a_run('home'), a_run('late')
    lib.C.RUN, lib.C.S, lib.C.Q, lib.C.CFG = home, home / 's', home / 'q', None      # this process works on a run of both; `late` is a run it looks at
    out['stood'] = P.seam(lib)
    word = 'the judges of every family'
    asked = 0

    def says(one):
        """Every function of onemodel that a row, a record or a sentence passes through, asked about `late`."""
        global asked
        for name in (r, str(r)):
            assert onemodel.mode(name) == one and onemodel.stamp(name).get('models') == one, (one, onemodel.mode(name), onemodel.stamp(name))
            assert onemodel.tool('claude', name) == (dict(tool=one) if one else {})
            assert onemodel.tools(dict(model='claude'), run=name) == (dict(model='claude', tool=one) if one else dict(model='claude'))
            assert onemodel.tools([dict(family='codex')], 'family', name) == [dict(family='codex', tool=one) if one else dict(family='codex')]
            for got in (onemodel.mark(CFG, name), onemodel.stage(dict(votes=1), 0.0, run=name)):
                assert (P.marked(got['judged_by'], one) and sorted(got) == ['judged_by']) if one else got == {}, got
            assert onemodel.stage(dict(votes=1, receipt='x'), 0.0, run=name) == {}
            look = onemodel.looks(dict(t0=dict(votes=dict(codex=dict(fail=1)))), name)['t0']
            assert (look.get('one_model') == one and look['votes']['codex'].get('tool') == one) if one else look == dict(votes=dict(codex=dict(fail=1))), look
            assert (onemodel.words(word, name) != word and bool(onemodel.line(CFG, name))) if one else (onemodel.words(word, name) == word and onemodel.line(CFG, name) == '')
            asked += 10

    says(None)                                      # asked first: whoever kept an answer of its own has kept `both` now
    for one in ('codex', 'claude'):
        (r / siteconf.MADE).write_text(json.dumps(dict(backend='slurm', models=one), sort_keys=True))
        P.looks()
        if one == 'codex':
            says(None)                              # the file is there and nobody has said so: the keeper's answer stands, and nothing of onemodel looks
            assert P.looks(low=True) == [], 'a question of onemodel looked at the file by itself'
        assert siteconf.made(r, fresh=True) == dict(backend='slurm', models=one)      # the writer says so to the one keeper
        says(one)
        P.looks()
        says(one)
        assert P.looks(low=True) == []
    (r / siteconf.MADE).unlink()
    assert siteconf.made(r, fresh=True) == {}
    says(None)
    assert onemodel.mode() is None and onemodel.mark() == {} and onemodel.stamp() == {}      # the run this process works on was a run of both all the time
    out['asked'] = asked
    HAND.append('`late` given a stamp.json of codex, then of claude, then none again; this process bound to `home` without a start')
    how_made()
    assert out['runs'] == 2, HOWS
    print('writer: %d questions of onemodel about a run say the stamp its writer has told the keeper (both, codex, claude, both again); none '
          'looks at the file by itself; its %d runs were made by pool/mkrun.py on a made-up site of slurm and both tools: %s. This process was bound '
          'to the one by hand (it starts nothing), and the stamps of the other were written and taken away by this test, by hand: that is the writer'
          % (asked, out['runs'], out['said']), flush=True)

out['pins'] = len(PINS)                             # how often a start of this case found the pin of a run right (a start that a stamp stops may come before or after that look: the tree's order)
print('OUT ' + json.dumps(out))
