#!/usr/bin/env python3
# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Common parts of the version-2 schedulers: sched.py (one scene), film.py (several scenes), hero.py (an experiment).

A scheduler is a program, not an agent. It owns the task graph of one run folder, the hand-over of files between
stages, the clocks and the votes. It can be killed at any moment and started again, on any node:

  - every task it hands out is first written to RUN/tasks/NAME.json (the journal). When the scheduler is started
    again it walks through the same stage code; a task that is in the journal is not handed out a second time and
    keeps its deadline, a session folder that was completely made is not made again;
  - only one scheduler works on a run: the one that holds the newest term file in RUN/lease/ (created with O_EXCL).
    It writes RUN/lease/hb every few seconds. A node agent that finds the heartbeat stale creates the next term
    and starts a scheduler; the old one, if it is still alive, sees the newer term and stops.
Standard library only (the film stage of sched.py uses numpy)."""
import fcntl
import hashlib
import json
import os
import random
import re
import shutil
import socket
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # the install root: c2vtree.py and the folders it answers for
import c2vtree  # noqa: E402,F401  (the modules in the group folders of the install are found from here on)
import release  # noqa: E402
import hold  # noqa: E402  (a pool-wide hold while an account refuses work)
import ask  # noqa: E402  (how judges are asked: pictures inside the message, the same picture twice, controls)
import records  # noqa: E402  (the film's event file)
import homes  # noqa: E402  (session homes: prepared, or made from the run's seed when a session takes one)
import fileio  # noqa: E402
import siteconf  # noqa: E402  (this cluster's paths, read from the site file)
import onemodel  # noqa: E402  (a one-model run: its records say who judged; every call below gives {} in a run of both models)

V2 = Path(__file__).resolve().parent.parent
KIT, ROLES, JUDGE = V2 / 'kit', V2 / 'roles', V2 / 'judge'
SITE = siteconf.site()
WARM = Path(SITE.gpu_cache) / 'ComputeCache'
FF = SITE.ffmpeg
ME = os.environ.get('PILOT_NODE_NAME') or '%s-%s' % (socket.gethostname(), os.environ.get('SLURM_JOB_ID', str(os.getpid())))
CLAUDE_READ = ('The pictures are files in the current folder: %s. Open each of them with your Read tool before you '
               'answer; you have no other tool and need none.\n\n')


class C:                                  # the run this process works on
    RUN = Q = S = None
    SUB = {}
    T0 = 0.0
    TERM = 0
    CFG = None                            # the run's config.json, read once (cfg)
    SAME = {}                             # judge seats that were not asked: both pictures are the same (judge)
    CTL = {}                              # control twins of judge seats, until their answers are written down
    ENDS = [0, 0]                         # tasks waited for since the stage started: all, and those ended by their clock


# ---------------------------------------------------------------- small tools
def log(*a):
    line = '%s [%5.1f min] %s' % (time.strftime('%H:%M:%S'), (time.time() - C.T0) / 60, ' '.join(str(x) for x in a))
    print(line, flush=True)
    try:
        with open(C.RUN / 'sched.log', 'a') as f:
            f.write(line + '\n')
    except OSError:
        pass


def write_json(path, obj):
    fileio.write_json(path, obj, indent=1, ensure_ascii=False)


def read_stamp(path):
    """A time written by write_json(path, time.time()). A stamp that a kill left empty counts from the file's own age."""
    try:
        return float(Path(path).read_text())
    except (OSError, ValueError):
        try:
            return Path(path).stat().st_mtime
        except OSError:
            return time.time()


def fresh(p, now=None, seconds=60):
    """True when the file was written within the last seconds. A file that has just been removed (a worker that
    leaves takes its heartbeat with it) is not fresh; it must never raise: a scheduler once died of that stat."""
    try:
        return (now or time.time()) - os.stat(p).st_mtime < seconds
    except OSError:
        return False


from fileio import read_json


def compiles(p):
    try:
        compile(Path(p).read_text(), str(p), 'exec')
        return True
    except Exception:
        return False


def fill(text, **kw):
    for k, v in kw.items():
        text = text.replace('@%s@' % k, str(v))
    keeps = {'@%s@' % k for k, v in kw.items() if v == '@%s@' % k}      # a name the caller fills later, per version: no warning
    left = sorted(set(re.findall(r'@[A-Z][A-Z_0-9]*@', text)) - keeps)
    if left:
        log('WARNING: placeholders not filled:', left)
    return text


def cut(text, tag, keep=True):
    """Text between <!--TAG--> and <!--/TAG-->: kept without the markers, or removed with them."""
    pat = re.compile(r'<!--%s-->\n?(.*?)<!--/%s-->\n?' % (tag, tag), re.S)
    return pat.sub((lambda m: m.group(1)) if keep else '', text)


_SAID = set()


def words_language(cfg):
    """The language of every word a film shows (laid on the picture, drawn in a sequence, readable in a set), when
    its config names one (`words_language`: a film setting, passed by the film driver to each of its scenes).
    None when it names none: then no text says anything about language. A value that is not the name of a
    language in a few plain words is not used, and said once."""
    raw = (cfg or {}).get('words_language')
    v = re.sub(r'\s+', ' ', str(raw or '')).strip()
    if re.fullmatch(r"[^\W\d_][\w '(),-]{1,39}", v):
        return v
    if raw and repr(raw) not in _SAID:
        _SAID.add(repr(raw))
        say = 'WARNING: config key "words_language" is not used: %s is not the name of a language' % repr(raw)[:80]
        log(say) if C.RUN else print(say, file=sys.stderr)      # a tool that reads a lane text has no run to log to
    return None


WORDS_STYLE_MAX = 2500     # characters of a film's scheme of words (the scheme a revision director wrote for a film of ten scenes had 1,734)


def words_style(cfg):
    """The scheme by which a film sets every word it lays on a picture or draws in a sequence (`words_style`: a
    film setting in free text, given with the film or written once by whoever plans its words, and passed by the
    film driver to each of its scenes): which typeface, how large, where, how words come and go. One paragraph
    of plain text, or None when the film has none: then no text says anything about it. A scheme longer than
    WORDS_STYLE_MAX characters is used up to its last whole sentence within them, and that is said once: a
    scheme that is left out makes every team choose alone, which costs the film more than its last sentences. A
    value that is no plain text (not a string, too short, too long without the end of a sentence, or with the
    marks and placeholders of the role texts in it) is not used, and said once."""
    raw = (cfg or {}).get('words_style')
    v = re.sub(r'\s+', ' ', raw).strip() if isinstance(raw, str) else ''
    cut = len(v) > WORDS_STYLE_MAX
    if cut:
        end = v.rfind('. ', 0, WORDS_STYLE_MAX)
        v = v[:end + 1] if end >= 20 else ''
    if 20 <= len(v) <= WORDS_STYLE_MAX and not re.search(r'<!--|-->|@[A-Z][A-Z_0-9]*@|[\x00-\x1f\x7f]', v):
        if cut and repr(raw) not in _SAID:
            _SAID.add(repr(raw))
            say = 'WARNING: config key "words_style" is longer than %d characters: it is used up to its last whole sentence within them' % WORDS_STYLE_MAX
            log(say) if C.RUN else print(say, file=sys.stderr)
        return v
    if raw and repr(raw) not in _SAID:
        _SAID.add(repr(raw))
        say = 'WARNING: config key "words_style" is not used: %s is not one paragraph of plain text (20 to %d characters)' % (repr(raw)[:80], WORDS_STYLE_MAX)
        log(say) if C.RUN else print(say, file=sys.stderr)
    return None


def words_beats(cfg):
    """Where the beats of the film's music fall in the shots of a scene, as one sentence for the sessions that
    time words ('' when the scene was given none). `words_beats` is written by the film driver where it knows
    the place of a scene's shots in the film: {shot id: {"beats": [frames of the shot], "bars": [those of them
    on which a bar begins]}}."""
    raw = (cfg or {}).get('words_beats')
    rows = []
    for sid, v in sorted(raw.items(), key=lambda kv: [int(x) if x.isdigit() else x for x in re.split(r'(\d+)', str(kv[0]))]) if isinstance(raw, dict) else []:
        try:
            beats, bars = sorted({int(x) for x in v['beats']}), {int(x) for x in v.get('bars') or []}
        except (TypeError, ValueError, KeyError, AttributeError):
            continue
        if beats and re.fullmatch(r'[A-Za-z0-9_.-]{1,24}', str(sid)):
            rows.append('%s: %s' % (sid, ', '.join(('[%d]' if b in bars else '%d') % b for b in beats[:400])))
    if not rows:
        return ''
    return (' In this scene the beats of the film\'s music fall on these frames of each shot as it plays in the film (a bar begins on the '
            'frames in brackets): ' + '; '.join(rows) + '.')


def words(text, cfg):
    """A role, lane or judge text with its lines on the words a film shows. The line on their language (between
    the marks WORDS) is kept, with the language filled in, when the config names one. The line on the scheme
    they are set by (between the marks WORDSTYLE) is kept, with the scheme filled in, when the film has one. A
    line whose setting is not there is cut with its marks, so that the text is then byte for byte what it is
    without the line."""
    lang = words_language(cfg)
    text = cut(text, 'WORDS', keep=bool(lang))
    if lang:
        text = text.replace('@WORDS_LANGUAGE@', lang)
    style = words_style(cfg)
    text = cut(text, 'WORDSTYLE', keep=bool(style))
    return text.replace('@WORDS_STYLE@', style + words_beats(cfg)) if style else text


def words_cfg(cfg, show=None):
    """What a film passes to each of its scenes about the words it shows: their language and the scheme they are
    set by, each only when the film has it ({} with neither). The scheme is the one given in the film's config,
    else the one its planner wrote (show: the record of the film's plan)."""
    lang = words_language(cfg)
    style = words_style(cfg) or words_style(show if isinstance(show, dict) else None)
    return dict(dict(words_language=lang) if lang else {}, **(dict(words_style=style) if style else {}))


def codex_off(film_cfg=None):
    """True when a run starts no Codex session at all (`no_codex`: true, a setting of a film or of a run; the film
    driver writes it into the config of each of its scenes). Every session that would be a Codex session is then
    a Claude session: the same folder, the same task, the same sandbox. It takes no prepared Codex home, a judge
    gets its pictures as a Claude judge does, and a production session gets the effort and the extra passes of a
    Claude one. The names of seats and the records of votes go on calling the seats of the first family `codex`;
    which kind of session answered is the `kind` of the task's own record, and that is what the reports and the
    bill read. film_cfg: a config to ask instead of this run's own."""
    return bool(cfg('no_codex', False) if film_cfg is None else film_cfg.get('no_codex', False))


def seat(model, author=False, film_cfg=None):
    """The kind of session that sits where a caller names `model` ('codex' or 'claude') in this run. author: the seat
    writes (a production session). `authors`: "claude" in the config gives every such seat to a Claude session and
    leaves the seats that judge and review to the families they had: the picture is written by one model and looked
    at by both. Without the key, and for every seat that does not write, the rule is the one of `no_codex` alone.
    film_cfg: a config to ask about `no_codex` instead of this run's own (a reader that holds one)."""
    if model != 'claude' and (codex_off(film_cfg) or (author and cfg('authors') == 'claude')):
        return 'claude'
    return model


def models_cfg(film_cfg):
    """What a film passes to each of its scenes about the kinds of session it uses ({} when it says nothing)."""
    return dict(no_codex=True) if codex_off(film_cfg or {}) else {}


# ---------------------------------------------------------------- the models mode: which tool sits on a seat
# One question, asked here and nowhere else: which tool (the Codex CLI, Claude Code) runs the session of a seat in
# this run. seat() answers it for a caller that names a family, submit() for a caller that names a kind, and
# new_session() gives the session the home its tool needs. The mode is a fact of the run, written when the run was
# made (RUN/stamp.json, siteconf.made; a film hands its own to each scene):
#   both    as it always was: a seat is sat by the tool of its name, unless `no_codex` or `authors` move it;
#   claude  no Codex session at all: codex_off() is true, and everything follows the rule of `no_codex`;
#   codex   no Claude session at all: claude_off() is true. The mirror of `no_codex`: every seat is kept, a seat
#           named `claude` is sat by a Codex session, and the names of seats and the records of votes go on
#           calling it `claude`; the tool that answered is the `kind` of the task's own record.
# What differs between the two tools is behind that question, in small pieces that were there before the modes:
#                 a Codex session                                   a Claude session
#   home          a home of the run (homes.py): the login copy      an empty folder; the login copy is made at
#                 and config.toml with the model and the effort     launch (mkchome.py)
#                 of its pool (hi: sessions that write, med:
#                 sessions that review)
#   effort        the one its home says (review_effort() for a      --effort (`claude_effort`, `review_effort`)
#                 session that reviews in the mode `codex`)
#   pictures      attached to its message (-i), in order            inside its one message (ask.first_message), or
#                                                                   opened with the Read tool
#   answer        the file named by -o, in the form of              the result line's structured_output, written to
#                 --output-schema                                   answer.json by the node
#   tools         all of its own, inside the sandbox                --tools, --disallowedTools
#   the web       --search                                          WebSearch and WebFetch left on
# (node/agent.py command() and after_session() are the node's side of the same table.)
CLAUDE_ONLY = ('tools', 'effort', 'model', 'max_px')      # options of a task that only a Claude session takes
# The config keys whose value is the NAME of a seat, and the keys that act on the sessions of one tool only, are ONE
# table, in common/needs.py (SEAT_KEYS, NO_EFFECT): seat_names() and say_mode() read it there. That module is loaded
# by a run of one tool only; a run of both tools never asks either function (tests/more/port_pm1_bound.py).
REVIEW_ROLES = ('judge', 'critic')                        # the roles of the sessions that review: they answer by a schema
REVIEW_EFFORT = 'high'                                    # the mode `codex`: the effort of such a session when the config names none
READ_LINE = 'Open every one of them with your Read tool before you answer.'      # roles/CRITIC.md: how a Claude reviewer gets its pictures
SENT_LINE = 'They are attached to this message as well, in this order: %s. Look at every one of them before you answer.'
ONE_MODEL = {'HERO.md': '\nIn this run both sessions that work on this package are sessions of the same model. The other version is the '
                        'work of a second, separate session, not of a different model.\n'}


_CFGS = {}                  # the config of another run that was asked about (review_effort), read once for this process: the folder -> its config


class StampMismatch(release.Mismatch):
    """A run that must not start because its stamp and its config, or its stamp and its film's, do not agree, or
    because it is a film with a stamp and runs.txt already holds the name of one of its scene runs (stamp_checks).
    It is a release.Mismatch, so the scene scheduler ends on it as on another install: one line and 78 (sched.py
    main). A driver that calls init() bare ends the same way when it has said end_as_scene()."""


class StampChanged(BaseException):
    """The stamp of the run is not the one this process started the run with (still_made): nothing of the run is
    started, and the run stops and waits (stamp_wait; gate.py), which is not a failure. Not an Exception: the tree
    catches Exception, SystemExit, NoHome and release.Mismatch around steps a scene can go without (an advisory
    step, a control twin, an empty seat), and a refusal caught there would be a seat left out in silence while the
    run went on as something its folder no longer names. So the first thing that would start stops the run. resume:
    the way on, said by the refusal itself (only: sched.py ways_on adds nothing to it)."""

    def __init__(self, reason, resume=()):
        super().__init__(reason)
        self.resume, self.only = list(resume), True


ENDS = [False]              # True in a program that has said end_as_scene()


def end_as_scene():
    """Said by a driver whose main() calls init() with no handler around it (drivers/film.py), in the line before
    that call. A run whose stamp says it must not start (start_mode) then ends this process as it ends the scene
    scheduler, which has a handler of its own (sched.py main): the one line on stderr and 78, nothing written
    into the run. A driver that does not say it ends on such a run as it ends on a run of another install: the
    line and 1 (release.Mismatch is a SystemExit). Nothing else changes: main() stays the function its file
    defines, no name is bound again, and every other error passes as it did."""
    ENDS[0] = True


try:                        # what a run of one tool counts and writes down is the module common/onemodel.py (the rules of such
    import onemodel         # noqa: E402  a run): onemodel.dropped(name, why) puts a control twin that was not asked into the
    onemodel.dropped        # run's record, and writes nothing in a run of both tools. A tree that has not got the module,
except (ImportError, AttributeError):       # or not this function of it: the twin is not asked, as it always was, and
    class onemodel:         # noqa: N801  nothing counts it
        dropped = staticmethod(lambda name, why: None)


SEAT = dict(seat=seat, codex_off=codex_off)      # the two functions above as the tree before the modes wrote them: what lib.seat and lib.codex_off ARE in a run of both tools
BOUND = [None, None]                             # the run (its folder, as text) and the mode the seam was last bound for (bind); None: no run, no mode named
_MADE = {}                                       # the stamp this process STARTED its own run with: {the run's folder, as text: the stamp}. One run at a time; the keeper is asked for it once (own_stamp)
_SWITCH = {}                                     # the connector switch of this process's own run: {the run's folder, as text: (on, why)}. Decided once, at the start (connectors)


def _seat_codex(model, author=False, film_cfg=None):
    """lib.seat in a run of the mode `codex`: every seat is sat by a Codex session, a seat named `claude` too."""
    return 'codex' if _bound() else seat(model, author, film_cfg)


def _codex_off_claude(film_cfg=None):
    """lib.codex_off in a run of the mode `claude`: that mode is the rule of `no_codex` under its new name, and
    nothing else is written for it."""
    return True if _bound() else codex_off(film_cfg)


ONE = dict(seat=_seat_codex, codex_off=_codex_off_claude)      # what a run of one tool puts in the place of one of the two


def _bound():
    """Asked by the two functions of a run of one tool, each time: is this process still at work on the run they
    were bound for? If it is not (a program that binds another run by hand; lib.init binds by itself), the seam
    is bound for the run it works on now, and the caller asks the name again: a function bound for one run never
    answers for another."""
    if C.RUN is not None and BOUND[0] == str(C.RUN) and BOUND[0] in _MADE:
        return True
    bind({}) if C.RUN is None else own_stamp()
    return False


def bind(made):
    """Put the seam in place for the run this process works on, made with this stamp. A run of both tools has
    none: lib.seat and lib.codex_off are then the functions the tree had before the modes, the same objects, and a
    call of them costs what it did; nothing is assigned here unless a run of one tool was bound before in this
    process. The mode `codex` puts its own seat() in the place of the first, the mode `claude` its own
    codex_off() in the place of the second. Called by own_stamp() whenever the run it is asked about is not the
    run that is bound: at the start of a scheduler (start_mode), and at the first question about the mode in a
    program that binds a run by hand. For one run it is called once: the seam is never bound again for the run
    this process started. Callers ask lib.seat and lib.codex_off by these names at the moment of the
    call, so they get what is bound; nothing in the tree keeps one of the two functions (tests/more/port_pm1_seam.py)."""
    g, mode = globals(), made.get('models')
    for name, mine in ONE.items():
        if g[name] is mine:                         # bound for another run before: the tree's own function is back
            g[name] = SEAT[name]
    if mode == 'codex':
        g['seat'] = _seat_codex
    elif mode == 'claude':
        g['codex_off'] = _codex_off_claude
    BOUND[:] = [None if C.RUN is None else str(C.RUN), mode]


def own_stamp():
    """The stamp this process STARTED its own run with ({} for a run without the file and for a program that is
    bound to no run). The keeper (siteconf.made: RUN/stamp.json) is asked for it once: when the scheduler starts
    (init: start_mode), or at the first question of a program that never calls init, or when a program binds
    another run by hand. The answer is kept here (_MADE) for as long as the process works on that run, and the
    seam is bound by it (bind). So models_mode() without a run, claude_off(), lib.seat and lib.codex_off answer
    the mode the process started in for its whole life and ask nobody: a stamp that goes, appears or changes
    while the run works changes no seat and no record. The keeper goes on telling what the folder says; its
    later answers are held against this one where something of the run would start (still_made), and a
    difference stops the run there. Another run (models_mode(run)) and every reader ask the keeper."""
    if C.RUN is None:
        return {}
    key = str(C.RUN)
    if key not in _MADE:                            # the start of a run; another run bound by hand; a test that says a new process begins (_MADE.clear())
        made = dict(siteconf.made(C.RUN))
        _MADE.clear()
        _MADE[key] = made
        bind(made)
    return _MADE[key]


def still_made():
    """Asked where something of the run would start (new_session, submit, hand_stamp), before anything is written:
    does the folder still hold the stamp this process started the run with, its backend and its models mode? A
    process that started a run without a stamp (slurm, both tools) asks nothing here. One that started with a
    stamp asks the keeper once (siteconf.made), and any other answer (no stamp; a file that is no stamp; another
    backend; another mode) raises StampChanged with one sentence: the run, what it was started as, what the file
    says now. This is the one place that judges a changed stamp, for the mode and for the backend: a part that
    keeps a fact of the stamp for itself takes it from started_stamp() and compares nothing. Never a change in a
    living process, and never the old stamp kept in silence: the other processes of the run read the folder and
    would answer otherwise. A process that is refused here ends: a scheduler and a film stop and wait
    (stamp_wait, exit code 2), any other program ends with the sentence and exit code 1. The way on is a new
    process, which asks the keeper anew; the keeper of a process that lived on might keep "no stamp" for good."""
    made = own_stamp()
    if not made:
        return
    says = stamp_says(C.RUN, made)
    if says is None:
        return
    file = C.RUN / siteconf.MADE
    raise StampChanged('stamp changed for %s: this process started the run as backend "%s", models "%s" and %s now says %s; nothing of the run is started until the file '
                       'says the same again' % (C.RUN, made['backend'], made['models'], file, says), [stamp_way(C.RUN, made)])


def stamp_says(run, made):
    """Does the folder of `run` hold the stamp `made` (a stamp that names something: never {})? None when the keeper
    answers that stamp. Else the words for what RUN/stamp.json says now: another backend or mode; nothing, the
    file is gone; what is no stamp. The one place that judges a changed stamp and words it. Two ask here: a
    living process where something of its run would start (still_made), and gate.py for a person who lets a run
    go on that waits because its stamp changed (stamp_door). The keeper is asked once; the file system is asked
    only to tell "gone" from "says slurm and both", through the keeper's own question (siteconf.there)."""
    try:
        now = siteconf.made(run)
        if now == made:
            return None
        if now or siteconf.there(run):              # (a file that says slurm and both is read as no stamp: {})
            return 'backend "%s", models "%s"' % (now.get('backend', siteconf.BACKENDS[0]), now.get('models', siteconf.MODES[0]))
        return 'nothing: the file is gone'
    except (ValueError, OSError) as exc:
        return 'what is no stamp (%s)' % ' '.join(str(exc).split())[:200]


def stamp_way(run, made):
    """The way on for a run that waits because its stamp changed, as one sentence: the stamp back, then the resume."""
    return 'put %s back as the run was made: %s; then python3 %s %s --resume' % (Path(run) / siteconf.MADE, json.dumps(made, sort_keys=True), c2vtree.find('gate.py'), run)


def stamp_door(run, marker):
    """gate.py asks here before it moves the marker of a run that waits because its stamp changed (the marker's
    kind is StampChanged; stamp_wait wrote it with the stamp of the start in its field `stamp`). None: the folder
    holds that stamp again, the run may go on. Else the one sentence that refuses the resume: what the run was
    started as, what the file says now, the way on. A marker of that kind without the field was written before
    the marker carried it: it is refused too, in its own sentence, and never let go on a guess. Nothing is
    written here and the marker is not touched."""
    run, made = Path(run), marker.get('stamp')
    if not (isinstance(made, dict) and sorted(made) == ['backend', 'models'] and made.get('backend') in siteconf.BACKENDS and made.get('models') in siteconf.MODES
            and (made['backend'], made['models']) != (siteconf.BACKENDS[0], siteconf.MODES[0])):
        return ('%s is not resumed: it waits because its stamp changed, and its marker does not carry the stamp the run was started with (a marker written before '
                'markers carried it), so nothing here can tell whether %s says that again. The marker\'s own `resume` says how the run was made (python3 %s %s shows '
                'it); put the file back so, then start the run\'s driver in this shell with --resume: its start holds the config against the stamp'
                % (run, run / siteconf.MADE, c2vtree.find('gate.py'), run))
    says = stamp_says(run, made)
    if says is None:
        return None
    return ('%s is not resumed: the run was started as backend "%s", models "%s" and %s now says %s; %s'
            % (run, made['backend'], made['models'], run / siteconf.MADE, says, stamp_way(run, made)))


def started_stamp():
    """The stamp this process started its own run with, as own_stamp() keeps it ({} for a run without the file), or
    None when the process has not started a run (none bound, or its stamp not asked for yet). It asks nobody. For a
    part that keeps a fact of the stamp of its own (is this a run of one local machine): it fills that from here,
    behind lib.init, and puts no second question to the keeper."""
    made = None if C.RUN is None else _MADE.get(str(C.RUN))
    return None if made is None else dict(made)


def connectors(run_cfg=None):
    """The connector switch of this process's own run: (on, why), the answer and the words of the one function
    that decides it (siteconf.connectors), asked with the config of the run and the stamp the process started
    with. On: no Claude session of the run gets the claude.ai connectors of the account its login belongs to.
    Decided once and kept: at the start of a run (stamp_checks gives the config the check of the install has just
    read, so no file is opened for it), and every later question is answered from here and reads nothing.
    A program that never starts through init (it binds a run by hand) decides at its first question after lib
    holds the config: the program set it (C.CFG), or cfg() has read it for the program's own reasons, or a film
    driver hands its own config in where it makes a scene (hand_stamp). For a run WITHOUT a stamp this function
    never opens a file: with no config held it answers (False, None) and keeps nothing, so the question is
    decided, the config first, as soon as the config is held. (The corner: in such a program a run of slurm and
    both whose config names `no_connectors`: true is taken as off until then.) For a run with a stamp of a new
    mode and no config held it reads the config through cfg(), once.
    (False, None) also for a run whose switch nothing chose, and for a program that is bound to no run."""
    if C.RUN is None:
        return False, None
    key = str(C.RUN)
    if run_cfg is not None or key not in _SWITCH:   # a start (run_cfg given) decides anew; a question keeps what stands
        if not isinstance(run_cfg, dict):
            if C.CFG is None and not own_stamp():   # no config in hand, none kept, a run without a stamp (slurm and both): nothing is read for the switch and nothing is kept; a run of before the switch makes no file call more in a program that never starts through init
                return False, None
            cfg('no_connectors')
            run_cfg = C.CFG
        answer = siteconf.connectors(run_cfg, own_stamp())
        _SWITCH.clear()
        _SWITCH[key] = answer
    return _SWITCH[key]


def say_connectors():
    """What a run whose connector switch is on, or whose config names the key, says once at the end of its start
    (init): one line in its scheduler's log, and RUN/connectors.json = {"on", "why"}, the one place a reader finds
    the fact (written whole, by a rename; a restart that decides the same leaves the file as it is). The state and
    the words are those of connectors(). A run whose switch nothing chose says nothing, writes nothing and looks
    for nothing here: such a run has no connectors.json."""
    on, why = connectors()
    if why is None:
        return
    log('the connector switch (`no_connectors`) is %s: %s' % ('on' if on else 'off', why))
    fact = dict(on=on, why=why)
    if read_json(C.RUN / siteconf.CONNECTORS) != fact:
        write_json(C.RUN / siteconf.CONNECTORS, fact)


def stamp_wait(stage, exc):
    """A scheduler or a film whose stamp changed while it worked (StampChanged) stops and waits, by the tree's one
    way to do so (gate.py), as a run without homes does: RUN/blocked.json with the sentence and the way on, one
    line in the pool's alarm.log, exit code 2. While the marker is there the pool starts no scheduler for the run,
    a film counts the scene as held, and the clocks of its tasks stand still. Not a failure: nothing is written
    off. Called from the handler main() has for it (sched.py, drivers/film.py); returns the exit code."""
    import gate
    guard()
    (C.RUN / 'stop.flag').unlink(missing_ok=True)
    log('WAITING at stage', stage, ':', exc)
    return gate.block(C.RUN, stage, exc, exc.resume, kind=type(exc).__name__, stamp=dict(own_stamp()))      # (the stamp of the start as a field of the marker: gate.py holds the folder against it before it lets the run go on, stamp_door)


def seat_names(key):
    """The names of the seats a key of needs.SEAT_KEYS gives ('codex', 'claude'), as the program that reads the key takes
    it: the value of the config or the default; for show_model, editor_model, revise_model and hero_second the
    name `claude` counts only in a run with `fable`; closure_seat without a value is `claude` with `fable`, else
    `codex`; plan_readers is a list of seats, without a value one of that same name (checks/animatic.py readers)."""
    import needs
    default, with_fable = needs.SEAT_KEYS[key]
    fable = cfg('fable', True)
    if key == 'plan_readers':
        named = cfg(key)
        return list(dict.fromkeys(named)) if isinstance(named, list) and named and all(x in ('codex', 'claude') for x in named) else ['claude' if fable else 'codex']
    if key == 'closure_seat':
        return [cfg(key) or ('claude' if fable else 'codex')]
    name = cfg(key) or default
    return [name if (fable or not with_fable) else 'codex']


def seat_name(key):
    """The name of the one seat a key of needs.SEAT_KEYS gives (the first of seat_names)."""
    return seat_names(key)[0]


def say_mode():
    """What a run of one tool says once, in its scheduler's log, at the end of its start (init): the config keys
    that act on sessions of the other tool only and so have no effect here, and each seat that keeps the other
    tool's name (needs.SEAT_KEYS) and is sat by the tool of the run. Nothing in a run of both tools. A config that asks
    for the other tool where it is no seat's default never gets here: mkrun.py refuses it (needs.refusals)."""
    mode = models_mode()
    if mode == siteconf.MODES[0]:
        return
    import needs                                    # (a run of one tool: the one table of the keys; never loaded by a run of both tools)
    idle = [k for k in needs.NO_EFFECT[mode] if cfg(k) is not None]
    if mode == 'codex' and idle:
        log('models mode codex: no Claude session is started, so these config keys are not used:', ', '.join(idle))
    if mode == 'claude':
        log('no Codex session is started, so no prepared home of this run is taken: what mkrun.py made of --hi, --med, --ult, --effort, --med-effort and '
            '--model is not used%s (models mode claude)' % (', and these config keys are not used: ' + ', '.join(idle) if idle else ''))
    for key in needs.SEAT_KEYS:
        for name in seat_names(key):
            if name != mode:
                log('seat %s ("%s") is sat by %s in this run (models mode %s)' % (key, name, mode, mode))


def run_stamp(run):
    """The stamp another run was made with (siteconf.made, which reads the file once for this process and keeps
    the answer by the run's folder: a stamp does not change after its run was made)."""
    return siteconf.made(run)


def models_mode(run=None):
    """The models mode of this run: 'both', 'codex' or 'claude' (see above). It is a fact of the run and not of the
    machine that looks at it: the stamp the run was made with (RUN/stamp.json, written by mkrun.py; a film hands
    its own to each of its scenes). No site file is asked, so a finished run reads the same anywhere. A run
    without the file is `both`, and so is a program that is bound to no run. The config that made the run has
    passed the checks of its older keys against the mode (mkrun.py); nothing is checked again here. For this
    process's own run the stamp is the one read at its start (own_stamp). run: the folder of another run to ask
    instead of this one (its file is read once for this process, run_stamp)."""
    if run is not None and run != C.RUN:
        return run_stamp(run).get('models', siteconf.MODES[0])
    return own_stamp().get('models', siteconf.MODES[0])


def start_mode():
    """The start of a program that binds itself to a run (init), before anything is written into the run: the stamp
    of the run is read and held against the run's config and its film (stamp_checks). A run that must not start
    raises StampMismatch here; the scene scheduler ends on it with its one line and 78 (sched.py main). In a
    driver that has said end_as_scene() that end is made here: the line on stderr and the exit code 78."""
    read = release.READ                                # [run, config]: what the check of the install has just read (init: release.verify is the line before this start)
    try:                                               # taken only when it is the read of THIS run: the two paths are compared as they are spelled, no file is looked at
        stamp_checks(read[1] if len(read) == 2 and read[0] == C.RUN else None)
    except StampMismatch as exc:
        if not ENDS[0]:
            raise
        print(exc, file=sys.stderr, flush=True)
        raise SystemExit(78) from None


def stamp_held(run_cfg, made, bound=False):
    """None when the config of a run and its stamp agree, else why the run must not start: the second half of the
    one sentence that begins `stamp mismatch for RUN: `. This is the one comparison of the two. For the models
    mode: a config that names a mode its stamp does not have, and a stamp of one tool beside a config that names
    no mode. For the backend: siteconf.backend_held, in the same two directions. It reads nothing: the caller
    gives the config and the stamp it holds ({} for a run without one). Asked at a start (stamp_checks) and by a
    program that binds a run by hand (stamp_bound, with bound=True). Not every such program checks the install
    first (the two commands under checks/ that take in what arrived late read no pin), so there a stamp beside a
    config that names nothing may also be a run made by a tree of before the rule: for it the second reason of
    each kind is worded so that it is true of both. The same runs are refused either way, and the sentences of a
    start are not changed."""
    mode, named = made.get('models', siteconf.MODES[0]), run_cfg.get('models')
    if named is not None and named != mode:
        return ('its config says `models`: "%s" and %s; a run starts only with the stamp it was made with, in the mode its config names'
                % (named, 'its stamp says "%s"' % mode if made else 'it has no stamp.json (the stamp is gone, or the run was made as slurm, both)'))
    if named is None and mode != siteconf.MODES[0] and bound:
        return ('its stamp says "%s" and its config names no `models`; a run of one tool is made with both, so either this stamp was put there later or the run '
                'was made by a tree of before that rule, and this command works on a run only as a start would take it' % mode)
    if named is None and mode != siteconf.MODES[0]:    # the other half: a stamp of one tool beside a config that names no mode. No door makes such a run
        return ('its stamp says "%s" and its config names no `models`; a run of one tool is made with both, so this stamp was put '
                'there later, and a run starts only as it was made' % mode)
    return siteconf.backend_held(run_cfg, made, bound)      # the same rule for the backend: a config that names a backend its stamp lacks, and a stamp of another backend beside a config that names none


def stamp_bound(run_cfg=None):
    """For a program that binds a run by hand and never starts through init (redo.py, drivers/second.py,
    drivers/proofrun.py --collect, and the two commands under checks/ that take in what arrived late; this
    file does not name them: tests/more/real_off.py holds that one of them is named in its own lines only, and
    docs/ARCHITECTURE.md names the five): the run it bound is held to its stamp
    as a start holds it (stamp_held). The config is the one the program has in hand (run_cfg), or the one it gave
    lib where it bound (C.CFG); the stamp is the one this process read for the run (own_stamp). A run whose stamp
    is gone, is another one, or was laid into its folder later raises StampMismatch here: one line, exit code 1.
    No file is opened for a run of slurm and both: with no config in hand and none held, a run WITHOUT a stamp is
    not looked at. (The corner: in such a program a run whose config names a mode or a backend and whose stamp is
    gone is not seen.) A run with a stamp and no config held reads its config through cfg(), once. A process
    that is bound to no run holds nothing."""
    if C.RUN is None:
        return
    made = own_stamp()
    if not isinstance(run_cfg, dict):
        if C.CFG is None and not made:
            return
        cfg('models')
        run_cfg = C.CFG
    why = stamp_held(run_cfg, made, bound=True)
    if why:
        raise StampMismatch('stamp mismatch for %s: %s' % (C.RUN, why))


def stamp_checks(run_cfg=None):
    """What start_mode() checks; it raises StampMismatch. The stamp of the run is read, once
    for this process (own_stamp keeps it). Five things stop a run here in one line, as a run of another install
    is stopped (release.verify): a stamp.json that is not a stamp; a config that names a models mode its stamp
    does not have (every door that makes a run of one tool writes the mode into its config beside the stamp:
    mkrun.py, a film for each of its scenes, second.py, a continued scene, variant.py; so a run whose stamp is
    gone, or is another one, is never read as `both` and starts no session of a tool it was not made for); a
    stamp that names one tool beside a config that names no mode (the other half of the same rule: no door makes
    such a run, so the stamp was put there after the run was made, and a run of both tools is not turned into a
    run of one tool by a file laid into its folder); the same two for the backend (the config key `backend` is
    the witness of the backend a run was made by; siteconf.backend_held is the one place that compares the two
    and words the reasons: a local run whose stamp is gone is never read as a run of slurm, and a run of slurm
    is not turned into a local run by a file laid into its folder); and a
    film without a stamp one of whose scene runs has one (that scene was made
    with another site file than its film: the film's stamp is the scene's, in both directions).
    What is read here and nowhere later: the run's stamp.json, once; for a film without a stamp the stamp.json of
    each of its scene runs, once. config.json is not read here at a start: run_cfg is the config the check of the
    install has just read (release.READ), so a start opens that file as often as it did before the modes, and
    cfg() reads it at the first question, as it did, into an object of its own. run_cfg is only read here, never
    changed. Asked without it (no check of the install before this start, or the check read another run, or a
    test), the checks take the config cfg() keeps: they read the run's own config.json.
    A film that has a stamp hands it to its scenes: it stops here as well, in one line, when POOL/runs.txt already
    holds the name of one of its scene runs (names_held; runs.txt is read once, and the config of a scene whose
    name it holds, to see whether this film made that scene itself before a restart)."""
    if not isinstance(run_cfg, dict):
        cfg('models')
        run_cfg = C.CFG
    try:
        made = own_stamp()
        theirs = {} if made else {name: run_stamp(C.RUN.parent / name) for name in run_cfg.get('scene_runs') or []}
    except (ValueError, OSError) as exc:
        raise StampMismatch('stamp mismatch for %s: %s' % (C.RUN, exc)) from exc
    why = stamp_held(run_cfg, made)                    # the config and the stamp, held against each other for the models mode and for the backend: the one comparison, which a program that binds a run by hand asks too (stamp_bound)
    if why:
        raise StampMismatch('stamp mismatch for %s: %s' % (C.RUN, why))
    for name, stamp in theirs.items():
        if stamp:
            raise StampMismatch('stamp mismatch for %s: its scene run %s was made with %s and the film with no stamp (slurm, both); a scene runs as its film does'
                                   % (C.RUN, name, json.dumps(stamp, sort_keys=True)))
    if made and run_cfg.get('scene_runs'):             # a film that hands its stamp to its scenes: before the first of them is made, none of their names is one
        held = names_held(C.RUN.parent)             # runs.txt holds already (names_held), but for a scene this film has made itself before a restart
        mine = str(C.RUN / 'scenes') + os.sep
        for name in run_cfg['scene_runs']:
            scene = C.RUN.parent / name
            if str(scene) in held and not str((read_json(scene / 'config.json', {}) or {}).get('scene') or '').startswith(mine):
                raise StampMismatch('%s: %s names its scene run %s already, and a run that gets a stamp (%s) does not take the name of an earlier run of its pool; '
                                    'choose another film name' % (C.RUN, C.RUN.parent / 'runs.txt', name, json.dumps(made, sort_keys=True)))
    connectors(run_cfg)                             # the connector switch of the run is decided here, once, from the config in hand and the stamp just read (siteconf.connectors): nothing more is read for it


def claude_off(run=None):
    """True when a run starts no Claude session at all: the models mode `codex`, the mirror of codex_off(). Every
    session that would be a Claude session is then a Codex session: the same folder, the same task, the same
    sandbox. It takes a home of the run as every Codex session does (new_session), its pictures are attached to
    its message, and it works at the effort its home says. run: another run to ask instead of this one."""
    return models_mode(run) == 'codex'


def review_effort(kind=None, run=None):
    """The effort a session that reviews (a judge, a critic: REVIEW_ROLES) is started with, and where that comes
    from: (effort, effort_from). The one place that decides it: new_session() starts the session by it, and the
    records of a run of one tool say it by it (`judged_by`).
      a Claude session, in every mode   (`review_effort` of the config, 'review_effort'), else (None, 'cli default'):
                                        no --effort is passed and the CLI works at its own default;
      a Codex session, mode `codex`     (`review_effort` of the config, 'review_effort'), else (REVIEW_EFFORT,
                                        'models: codex'): both panels of judges are Codex sessions there, and they
                                        work at the effort the Claude seats have in the other modes, not at the
                                        milder one of the homes of pool med;
      a Codex session, mode `both`      (None, 'home'): the effort its home was made with (mkrun.py --med-effort),
                                        as it always was.
    kind: 'codex' or 'claude', the tool of the session; None: the one tool of a run in the mode `codex` or `claude`."""
    mode = models_mode(run)
    kind = kind or (mode if mode != siteconf.MODES[0] else None)
    if kind not in siteconf.TOOLS:
        raise ValueError('review_effort: a run of both tools has two kinds of session that review: say which (codex or claude)')
    if run is None or run == C.RUN:
        said = cfg('review_effort') or None
    else:                                           # another run: its config is read once for this process, as its stamp is
        if str(run) not in _CFGS:
            _CFGS[str(run)] = read_json(Path(run) / 'config.json', {}) or {}
        said = _CFGS[str(run)].get('review_effort') or None
    if kind == 'claude':
        return (said, 'review_effort') if said else (None, 'cli default')
    if mode != 'codex':
        return None, 'home'
    return (said, 'review_effort') if said else (REVIEW_EFFORT, 'models: codex')


def review_home(home):
    """The mode `codex`: the home a session that reviews has just taken says the effort of review_effort(). The
    effort of a Codex session is what the config.toml of its own home says, and from the moment a session takes a
    home that folder is its own: this writes the one line there. The run's seed and the homes of other sessions
    are not touched, so what mkrun.py --med-effort made stays what a run of both tools gets. A home without the
    file (a stand-in session) is left as it is."""
    f = Path(home) / 'config.toml'
    try:
        text = f.read_text()
    except OSError:
        return
    line = 'model_reasoning_effort = "%s"' % review_effort('codex')[0]
    new, n = re.subn(r'^model_reasoning_effort = "[^"]*"', line, text, count=1, flags=re.M)
    if not n:                                       # a home made another way: the key goes first, before any table
        new = line + '\n' + text
    if new != text:
        f.write_text(new)


def codex_options(d, kw):
    """The options of a task that was written for a Claude session, for the Codex session that sits in its place
    (claude_off). What only the Claude CLI takes is left out (CLAUDE_ONLY): the tools it may use (a Codex session
    has its own, inside the same sandbox), its effort and model (those of the home the session took). A session
    that was to open the pictures of its folder with the Read tool gets them attached to its message instead, in
    the order they were handed in. What was left out is written into the task as `dropped` ({option: its value}),
    so the record of the task says what its caller asked for and the session did not get. d: the session folder."""
    out = {k: v for k, v in kw.items() if k not in CLAUDE_ONLY}
    if 'Read' in str(kw.get('tools') or '').replace(',', ' ').split() and not out.get('images'):
        pictures = [n for n in (read_json(d / 'attachments.json') or {}) if Path(n).suffix.lower() in ask.MEDIA]
        if pictures:
            out['images'] = pictures
    left = {k: kw[k] for k in CLAUDE_ONLY if k in kw}
    if left:                                        # said in the task's own record (tasks/NAME.json), not only left out: it is no part of the question
        out['dropped'] = left
    return out


def reader_text(text, names):
    """The text of a reviewer that is told to open its pictures with the Read tool (roles/CRITIC.md), as the
    session that reads it needs it. A Claude session reads it as it is written. In the models mode `codex` a Codex
    session sits there and has its pictures attached (codex_options): the one sentence about the tool says that
    instead, with their order. A text without that sentence is not one this function knows, and it says so
    rather than send a Codex session to look for a tool it does not have. names: the pictures, in order."""
    if not claude_off():
        return text
    if text.count(READ_LINE) != 1:
        raise ValueError('reader_text: the text does not say once how its pictures are opened: %r' % READ_LINE)
    return text.replace(READ_LINE, SENT_LINE % ', '.join(names))


def models_note(name):
    """What a role text gets added in a run of one tool (the modes `codex` and `claude`): the one sentence that
    makes true what the role file says about two models (ONE_MODEL). The role files stay as they are. '' in a
    run of both tools and for every role that says nothing of the kind. name: the role file."""
    return ONE_MODEL.get(name, '') if models_mode() != siteconf.MODES[0] else ''


def sat_by(row, model, author=False):
    """A row of a record about a seat: in a run of one tool it also says which tool sat there (`tool`), because
    `model` is the name of the seat. In a run of both tools the row is returned as it is. author: as for seat()."""
    if models_mode() != siteconf.MODES[0]:
        row['tool'] = seat(model, author=author)
    return row


def hand_stamp(scene_run, scene_cfg=None, own_cfg=None):
    """A film hands its stamp to a scene where it hands the scene its config (film.py): the scene is made by the
    same backend and in the same models mode as its film. The film's stamp is the scene's in both directions: a
    film without a stamp (slurm and both) writes nothing and looks at nothing here; that none of its scene runs
    has a stamp of its own was seen when the film started (start_mode).
    The order is stamp, config, register: the stamp is written here, before the caller writes the scene's config,
    and the mode of a run of one tool is put into that config (scene_cfg) as well. The scene's scheduler holds the
    two against each other when it starts (start_mode), so a scene that lost its stamp does not start as `both`.
    own_cfg: the film's OWN config, as its driver holds it. It is looked at only where the connector switch of the
    film is not decided yet (a process that did not start through init): the switch is then decided from it here,
    by the full order, and nothing is read. It is never the scene's config: that one receives the state, and may
    name the key already from another hand (mkrun.py for the site, the film's `scene_cfg`)."""
    made = own_stamp()
    if made:
        still_made()                                # a film hands on the stamp it started with only while its own folder still holds that stamp
        write_json(Path(scene_run) / siteconf.MADE, made)
        siteconf.made(scene_run, fresh=True)        # the one keeper of a run's stamp is told what was just written
        if scene_cfg is not None and made['models'] != siteconf.MODES[0]:
            scene_cfg['models'] = made['models']
        if scene_cfg is not None and made['backend'] != siteconf.BACKENDS[0]:      # and the witness of the backend, as mkrun.py writes it into the config of a run it makes (siteconf.backend_held)
            scene_cfg['backend'] = made['backend']
    on, why = connectors() if own_cfg is None or str(C.RUN) in _SWITCH else connectors(own_cfg)      # what the start decided stands; a process that did not start through init decides here, from the film's own config in hand
    if scene_cfg is not None and why is not None:   # the film's connector switch is its scenes' switch: where a key or the stamp chose it, its state goes into the scene's config. A film whose switch nothing chose writes nothing
        scene_cfg['no_connectors'] = on


def like_parent(parent):
    """What a run that mkrun.py makes from another run (second.py) adds to its config: the models mode of the run
    it is made from, so that it is made in that mode whatever the site names today. {} for a parent without a
    stamp and for one whose stamp says `both`: nothing is added, and the config is the one it was."""
    mode = run_stamp(parent).get('models', siteconf.MODES[0])
    return dict(models=mode) if mode != siteconf.MODES[0] else {}


def same_stamp(parent, child, name=None):
    """A run made from another run was made by the same backend and in the same models mode as that run. If the
    two stamps differ (the site file changed in between) this says so in one line: the new run is not used.
    The parent's stamp is the one like_parent read; the new run's is read here, once, and kept (run_stamp).
    name: the folder the new run is to be named (second.py makes it under another name first). A run that has a
    stamp does not take a name its pool's runs.txt already holds (names_held): refused here in one line, before
    the folder has that name. A run without a stamp reads nothing for this."""
    a, b = run_stamp(parent), run_stamp(child)
    if a != b:
        say = lambda m: json.dumps(m, sort_keys=True) if m else 'no stamp (slurm, both)'
        raise ValueError('stamp mismatch: %s was made with %s and the new run with %s; a run made from another runs as that one does'
                         % (parent, say(a), say(b)))
    if name is not None and b and str(name) in names_held(Path(name).parent):
        raise ValueError('%s: %s names this run already, and a run that gets a stamp (%s) does not take the name of an earlier run of its pool; choose another name'
                         % (name, Path(name).parent / 'runs.txt', json.dumps(b, sort_keys=True)))


def names_held(pool):
    """The run folders POOL/runs.txt names, every one that was ever registered in the pool, removed since or not
    (the file is read once here). The stamp of a run is kept by its folder for the life of a process
    (siteconf.made), and a kept "no stamp" is never asked again: a supply that lives would go on taking a run of
    one tool for a run of both if such a run came under the name of an earlier one. So every door that gives a
    name to a run that gets a stamp refuses a name this set holds: mkrun.py, second.py (same_stamp) and a film
    for its scenes (start_mode). A run without a stamp never asks."""
    p = Path(pool) / 'runs.txt'
    return {x.strip() for x in p.read_text().split('\n') if x.strip()} if p.exists() else set()


def files_of(folder, rel='out'):
    import simlane                                  # a folder that holds motion data (FOLDER/data): its three files travel with it
    import carry                                    # a set with the folders a solo author's modules read (FOLDER/carried.json): they travel with it
    return ([(p, '%s/%s' % (rel, p.name)) for p in sorted(Path(folder).iterdir()) if p.is_file() and not p.name.startswith('.')]
            + simlane.files(folder, rel) + carry.files(folder, rel))


def copy_into(src, dst):
    dst = Path(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name('.%s.%d.tmp' % (dst.name, os.getpid()))
    shutil.copyfile(src, tmp)
    os.replace(tmp, dst)


def home_free_gb():
    try:
        st = os.statvfs(SITE.home)
        return st.f_bavail * st.f_frsize / 1e9
    except OSError:
        return None


# ---------------------------------------------------------------- the lease
def _terms():
    out = []
    for n in os.listdir(C.RUN / 'lease'):
        m = re.match(r'term-(\d+)$', n)
        if m:
            out.append(int(m.group(1)))
    return out


def own():
    try:
        return max(_terms() or [0]) <= C.TERM
    except OSError:
        log('cannot verify lease ownership')
        return False


def guard():
    release.verify(C.RUN)
    if not own():
        log('no confirmed ownership of this run (my term %d): stopping' % C.TERM)
        os._exit(0)


def _beat():
    while True:
        try:
            guard()
        except release.Mismatch as exc:
            print(exc, file=sys.stderr, flush=True)
            os._exit(78)
        try:
            write_json(C.RUN / 'lease' / 'hb', dict(t=time.time(), term=C.TERM, host=ME, pid=os.getpid()))
        except OSError:
            pass
        time.sleep(5)


def init(run, term=None):
    """Bind this process to a run folder and take (or confirm) the lease on it."""
    C.RUN = Path(run).resolve()
    release.verify(C.RUN)
    start_mode()                                    # the models mode of the run: its stamp, read here once for this process (a config that names another mode stops here)
    hold.begin(C.RUN, started_stamp())              # the backend of the run: node/hold.py is filled from that same stamp, so no rule of the backend asks the keeper again in this process
    C.Q, C.S = C.RUN / 'q', C.RUN / 's'
    onemodel.start()                                # the run's stamp is looked at here, once (siteconf.made keeps it): a file that is no stamp, or a one-model stamp in a tree without the seat seam, stops here
    for d in (C.Q / 'todo', C.Q / 'run', C.Q / 'done', C.Q / 'agents', C.S, C.RUN / 'stage', C.RUN / 'tasks', C.RUN / 'lease',
              C.RUN / 'dailies'):
        d.mkdir(parents=True, exist_ok=True)
    t0 = C.RUN / 'T0'
    if not t0.exists():
        write_json(t0, time.time())                 # written whole or not at all
    C.T0 = read_stamp(t0)
    if term is None:
        while True:
            term = max(_terms() or [0]) + 1
            try:
                fd = os.open(C.RUN / 'lease' / ('term-%06d' % term), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, ME.encode())
                os.close(fd)
                break
            except FileExistsError:
                continue
    C.TERM = int(term)
    threading.Thread(target=_beat, daemon=True).start()
    hf = home_free_gb()
    if not (C.RUN / 'home_start').exists() and hf is not None:
        (C.RUN / 'home_start').write_text('%.4f' % hf)
    log('scheduler %s, term %d, pid %d, home free %s GB' % (ME, C.TERM, os.getpid(), None if hf is None else round(hf, 2)))
    say_mode()                                      # a run of one tool says once which config keys do not act in it and which seats keep the other tool's name (nothing in a run of both)
    say_connectors()                                # a run whose connector switch is on, or whose config names the key, says so once and writes RUN/connectors.json (nothing in a run whose switch nothing chose)


# ---------------------------------------------------------------- sessions and tasks
class NoHome(RuntimeError):
    """No prepared home is left for a session (morehomes.py adds some to a run), or the ones that are left are kept
    for the seats that count."""


HOME_RESERVE = 20       # prepared homes of the judges' pool that advisory seats and control twins leave (config: home_reserve)


def homes_left(pool):
    return homes.left(C.RUN, pool)


def take_home(pool):
    """A home for one session (homes.py): a prepared one, or one made now from the run's seed."""
    try:
        return homes.take(C.RUN, pool)
    except homes.NoneLeft:
        raise NoHome('no CODEX_HOME left in pool ' + pool)


class QuestionChanged(RuntimeError):
    """A logical seat already exists with other inputs. Do not overwrite it or reuse it."""


from fileio import fingerprint


def question(prompt, role, files):
    import evidence
    # Preserve order (including flipped pairs) and the final overlay at each destination.
    attached = {}
    for src, rel in files:
        p = Path(src)
        if p.is_dir():
            for f in sorted(p.rglob('*')):
                if f.is_file():
                    attached[str(Path(rel) / f.relative_to(p))] = evidence.digest(f)
        elif p.is_file():
            attached[str(rel)] = evidence.digest(p)
    return session_key(prompt, role, attached), attached


def session_key(prompt, role, attached):
    items = list(attached.items()) if role in ('judge', 'critic') else sorted(attached.items())
    return fingerprint([role, prompt, items])


def check_inputs(d, prompt, attached):
    import evidence
    if (d / 'PROMPT.md').read_bytes() != prompt.encode():
        raise QuestionChanged('prompt changed: ' + d.name)
    # Only an author may change their working copies. The seed must always match.
    folders = ['inputs']
    if (d / 'inputs/ROLE').read_text().strip() in ('code', 'judge', 'critic') and (d / 'work').resolve() != d / 'inputs':
        folders.append('work')
    for rel, expected in attached.items():
        for folder in folders:
            p = d / folder / rel
            if not p.is_file() or evidence.digest(p) != expected:
                raise QuestionChanged('attachment changed: %s/%s' % (d.name, rel))


def task_question(d, kind, opt):
    import evidence
    # Include the actual command, model, attachment order and read-only render inputs.
    prompt = (d / 'PROMPT.md').read_bytes().decode()
    role = (d / 'inputs/ROLE').read_text().rstrip('\n')
    attached = read_json(d / 'attachments.json')
    if not isinstance(attached, dict) or session_key(prompt, role, attached) != (d / '.made').read_text():
        raise QuestionChanged('session receipt changed: ' + d.name)
    check_inputs(d, prompt, attached)
    seed = {str(p.relative_to(d / 'inputs')): evidence.digest(p) for p in (d / 'inputs').rglob('*')
            if p.is_file() and str(p.relative_to(d / 'inputs')) not in attached}
    # max_px: the size the node reduces a judge's pictures to before it sends them (ask.first_message). Another limit is
    # another question: the judge would see other pictures.
    keys = ('cmd','model','images','schema','tools','effort','kit','ro','web','answer','topup','max_px')
    if opt.get('proof'):
        keys += ('proof',)
        if opt.get('against'):
            keys += ('against',)
    mounts = []
    if kind == 'cmd':
        for spec in opt.get('ro', []):
            src, _, rel = spec.partition(':')
            for path in sorted(Path(src).glob('*.blend')):
                if rel + '/' + path.name in opt['cmd']:
                    mounts.append((rel, path.name, evidence.digest(path)))
    direct = [(n, evidence.digest(d / 'work' / n)) for n in list(opt.get('images') or []) + [opt.get('schema')] if n]
    return fingerprint([seed, direct, (d / '.made').read_text(), kind,
                        {k:opt.get(k) for k in keys}, mounts])


def new_session(name, prompt, role, files=(), pool='hi', warm=True, agents=True, kit=None):
    """Make the folder of a session or code task. pool: the pool of prepared Codex homes to take one from; None for
    code tasks and for Claude sessions (their login copy is made by the node agent at launch). Made once: when the
    scheduler is restarted, a folder that was completed is returned as it is."""
    guard()
    still_made()                                    # a run with a stamp: its folder still holds the stamp this process started it with, or nothing is made (StampChanged: the run waits)
    if pool and codex_off():                        # this run starts no Codex session: no prepared home is taken
        pool = None
    if not pool and role != 'code' and claude_off():      # this run starts no Claude session: the session is a Codex session and takes a home as one
        pool = 'med' if role in REVIEW_ROLES else cfg('pool', 'hi')      # a session that reviews; one that writes (the run's `pool`)
    d = C.S / name
    files = list(files)
    key, attached = question(prompt, role, files)
    if (d / '.made').exists():
        if (d / '.made').read_text() != key:
            raise QuestionChanged('session inputs changed: ' + name)
        check_inputs(d, prompt, attached)
        return d
    if d.exists():
        os.rename(d, C.S / ('%s.old%d' % (name, time.time_ns())))
    (d / 'work' / 'out').mkdir(parents=True)
    (d / 'cache').mkdir()
    (d / 'log').mkdir()
    if agents:
        text = ((kit or KIT) / 'AGENTS.md').read_text()
        if hold.local_run(C.RUN):                   # S12: what the text says of the machine is true of this machine
            import machine
            text = machine.told(text, machine_facts())
        import simlane
        text += simlane.agents(kit or KIT)          # a data-led scene: the other case of motion ('' for every other scene)
        (d / 'work' / 'AGENTS.md').write_text(text)
        (d / 'work' / 'CLAUDE.md').write_text(text)
    (d / 'PROMPT.md').write_text(prompt)
    (d / 'work' / 'ROLE').write_text(role + '\n')
    if pool:
        os.rename(take_home(pool), d / 'home')
        if role in REVIEW_ROLES and claude_off():   # the mode `codex`: both panels are Codex sessions and review at the effort of review_effort()
            review_home(d / 'home')
    else:
        (d / 'home').mkdir()
    if warm:
        (d / 'cache' / 'nv').mkdir()
        shutil.copytree(WARM, d / 'cache' / 'nv' / 'ComputeCache')
    for src, rel in files:
        dst = d / 'work' / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        if Path(src).is_dir():
            shutil.copytree(src, dst, dirs_exist_ok=True)
        elif Path(src).exists():
            shutil.copyfile(src, dst)
    # One immutable seed per session. Only a successful attempt becomes its output.
    (d / 'work').rename(d / 'inputs')
    (d / 'work').symlink_to('inputs')
    check_inputs(d, prompt, attached)
    write_json(d / 'attachments.json', attached)
    dep = _deps()
    if dep:                                         # where each file was taken from (config `deps`, docs/DEPS.md)
        dep.sources(d, files, C.RUN, _deps_cfg(), c2vtree.ROOT)
    marker = d / ('.made.%d.tmp' % os.getpid())
    marker.write_text(key)
    os.replace(marker, d / '.made')
    return d


def _queued(name):
    q = C.Q
    if (q / 'done' / (name + '.json')).exists():
        return True
    bases = ('g_%s.json' % name, 'c_%s.json' % name)
    if any((q / 'todo' / b).exists() for b in bases):
        return True
    try:
        for fn in os.listdir(q / 'run'):
            if fn.partition('@')[0] in bases or (fn.startswith('.take.') and fn.endswith(bases)):
                return True
    except OSError:
        return True
    return (q / 'done' / (name + '.json')).exists()      # it may have finished while we were looking


SUBMIT_GAP = float(os.environ.get('PILOT_SUBMIT_GAP', '0.7'))


class StartBusy(RuntimeError):
    """The start slot is taken. The caller will retry from its next poll."""


def pace(block=True, until=None):
    """Sessions are handed out at most one per SUBMIT_GAP seconds over all the runs of a pool, so that no stage can
    start a burst (465 judges handed out at once started 23 sessions a second on nodes whose own spacing failed, and
    432 of the starts were refused by the service and had to be tried again). A slot is taken by creating its file
    exclusively in POOL/starts, or in the folder that every pool of the same account shares (PILOT_STARTS,
    hold.starts_dir)."""
    d = hold.starts_dir(C.RUN.parent)
    try:
        d.mkdir(exist_ok=True)
    except OSError:
        return
    for _ in range(4000):
        n = int(time.time() / SUBMIT_GAP)
        try:
            os.close(os.open(d / ('s%d' % n), os.O_CREAT | os.O_EXCL | os.O_WRONLY))
        except FileExistsError:
            if not block or (until is not None and time.time() >= until):
                raise StartBusy()
            delay = SUBMIT_GAP * (0.25 + 0.5 * random.random())
            time.sleep(delay if until is None else min(delay, max(0, until - time.time())))
            continue
        except OSError:
            return
        for k in range(n - 170, n - 160):
            try:
                os.unlink(d / ('s%d' % k))
            except OSError:
                pass
        return


def slot():
    """One try at a start slot, without waiting (see pace): True when this caller has the slot of this moment, or
    when no slots can be kept at all; False when another start has it. For a caller that must not stand still (the
    late sound is moved on from the farm's poll loop): it sets C.paced while it hands its session out, and tries
    again at its next step when there was no slot."""
    d, n = hold.starts_dir(C.RUN.parent), int(time.time() / SUBMIT_GAP)
    try:
        d.mkdir(exist_ok=True)
        os.close(os.open(d / ('s%d' % n), os.O_CREAT | os.O_EXCL | os.O_WRONLY))
    except FileExistsError:
        return False
    except OSError:
        return True
    for k in range(n - 170, n - 160):               # as pace(): the slots of two minutes ago are taken away
        try:
            os.unlink(d / ('s%d' % k))
        except OSError:
            pass
    return True


def submit(name, d, kind='codex', ngpu=1, minutes=10.0, grace=75, clock=None, queue_min=40.0, defer_if_busy=False, submit_before=None, **kw):
    """Hand a task to the node agents. Replay-safe: a task already in the journal is not handed out again and keeps
    its deadline; if it is in the journal but nowhere in the queue (the scheduler died in between), it is queued.
    clock='start': the task's minutes count from the moment a node starts it, not from now (a task that wants a GPU
    of its own may have to queue; it may wait up to queue_min minutes). The node writes the new deadline into the
    task's file in q/run."""
    guard()
    still_made()                                    # as in new_session: nothing of a run with a stamp is queued once its folder holds another stamp, or none
    if kind == 'claude' and claude_off():           # this run starts no Claude session (claude_off): a Codex session in its place
        kind, kw = 'codex', codex_options(d, kw)
    # `review_effort`: the reasoning effort of a Claude session that judges or reviews (it answers by a schema: judges,
    # critics, readers, close looks). Without the key such a session runs at the CLI's default, as before; the effort
    # of the Codex seats that review is the one their prepared homes were made with (mkrun.py --med-effort).
    if kw.get('schema') and 'effort' not in kw and cfg('review_effort') and (kind == 'claude' or (kind == 'codex' and codex_off())):
        kw['effort'] = cfg('review_effort')
    if kind == 'codex' and codex_off():             # this run starts no Codex session (codex_off): a Claude session in its place
        kind = 'claude'
        if cfg('claude_effort') and 'effort' not in kw:
            kw['effort'] = cfg('claude_effort')
    j = C.RUN / 'tasks' / (name + '.json')
    t = read_json(j)
    key = task_question(d, kind, kw)
    if j.exists() and (not t or t.get('question') != key or task_question(d, t['kind'], t) != key):
        raise QuestionChanged('journal mismatch: ' + name)
    done = read_json(C.Q / 'done' / (name + '.json'))
    if done is not None and (not t or done.get('question') != key):
        raise QuestionChanged('completion mismatch: ' + name)
    if t is None:
        asked = time.time()
        if kind != 'cmd' and not getattr(C, 'paced', False):      # C.paced: the caller took its slot itself (slot())
            if defer_if_busy:
                pace(block=False)
            elif submit_before is not None:
                pace(until=submit_before)
            else:
                pace()
        now = time.time()
        if submit_before is not None and now >= submit_before:
            raise StartBusy()                       # preparing attachments or pacing used up the remaining time
        if kind == 'cmd' and ngpu and hold.local_run(C.RUN):     # a `local` run: a code task with a GPU gets its minutes as this machine's GPU needs them
            minutes = minutes * frame_stretch()
        slack = queue_min * 60 if clock == 'start' else 0
        t = dict(name=name, dir=str(d), question=key, kind=kind, ngpu=ngpu, deadline=now + minutes * 60 + slack, hard=now + minutes * 60 + grace + slack,
                 minutes=minutes, grace=grace, born=now, **kw)
        # a Claude task that is one short call writes its prompt cache at the five-minute price (ask.short_call). The
        # mark is not part of the question: the request is the same, only what its cache write is billed at differs.
        if ask.short_call(t) and cfg('claude_cache_5m', True):
            t['cache_5m'] = True
        if kind == 'claude' and connectors()[0]:    # the connector switch of the run is on: the node agent starts this Claude session without the claude.ai connectors of its account. Like the mark above it is not part of the question
            t['no_connectors'] = True
        if clock:
            t['clock'] = clock
        write_json(j, t)
        records.event(C.RUN, 'out', task=name, kind=kind, ngpu=ngpu, minutes=minutes, asked=asked, paced=now - asked)
    C.SUB[name] = t
    # A node returning a claim takes this same lock. Replay must see the claim or the time it returned.
    with j.open() as journal:
        fcntl.flock(journal, fcntl.LOCK_EX)
        if _queued(name):
            return t
        fn = ('g_' if t['ngpu'] else 'c_') + name + '.json'
        tmp = C.Q / ('.' + fn)
        tmp.write_text(json.dumps(t))
        os.replace(tmp, C.Q / 'todo' / fn)
    return t


def _hard(n):
    """When a task must have ended: for a task whose clock starts on the node, what the node wrote."""
    t = C.SUB[n]
    if t.get('clock') == 'start':
        for pre in ('g_', 'c_'):
            for p in (C.Q / 'run').glob(pre + n + '.json@*'):
                r = read_json(p)
                if r and r.get('hard') and hold.local_run(C.RUN):      # what stood still since its claim (a break) is added, as below
                    return r['hard'] + hold.shift(C.RUN.parent, t.get('kind'), r['hard'] - float(t.get('minutes') or 0) * 60 - float(t.get('grace') or 0),
                                                  run=C.RUN)
                if r and r.get('hard'):
                    return r['hard']
    # a hold on its account (hold.py) and the time this run stopped to wait (gate.py) do not count against its time
    return t['hard'] + hold.shift(C.RUN.parent, t.get('kind'), hold.born(t), run=C.RUN)


def machine_facts():
    """The facts of the machine a `local` run was made on (RUN/machine.json, node/machine.py). mkrun.py copies them
    into the run; a run that another program made takes the pool's at its first use and keeps them."""
    import machine
    return machine.read(C.RUN) or machine.to_run(C.RUN.parent, C.RUN)


def frame_stretch():
    """By how much a render time is multiplied on the machine of this run: 1.0 for every run that the backend
    `local` did not make, and for a local run that keeps the reference seconds; else the measured factor (never
    below 1). A local machine whose speed was not measured is an error, never 1."""
    if not hold.local_run(C.RUN):
        return 1.0
    import machine
    facts = machine_facts()
    machine.stretched({}, facts)
    return machine.stretch(facts)


def stood(n):
    """Rule W for a wait of the scheduler that is counted from the hand-out of one task: the seconds that task's
    clock stood still since then (hold.shift: a break, a hold on its account, a wait for a person, its own wait
    in the queue). 0.0 for a run that was not made by the backend `local`."""
    t = C.SUB.get(n)
    if not t or not hold.local_run(C.RUN):
        return 0.0
    return hold.shift(C.RUN.parent, t.get('kind'), hold.born(t), run=C.RUN)


class MemoryShort(RuntimeError):
    """A run of the backend `local`: a render did not fit the memory of its GPU although it had the card to itself
    among the tasks of the harness (node/agent.py: the receipt `gpu_memory_short`). A scene stops and waits with
    this sentence (sched.py) and the task runs again when the scene goes on; another driver ends with it. Nothing
    is rendered smaller, with fewer samples, with fewer frames or on the CPU to get past it.
    `gpu_mem`: the numbers of the record; `resume`: the ways on; `task`: its name."""
    only = True                                     # it names every way on itself (sched.ways_on)

    def __init__(self, reason, resume, gpu_mem, task):
        super().__init__(reason)
        self.resume, self.gpu_mem, self.task = list(resume), gpu_mem, task


def short(n, rec):
    """wait() on a `local` run, for the record of a task that did not end well. Nothing for any record but one
    that carries the receipt `gpu_memory_short`. That task has not merely failed: its record and its line in the
    journal are put aside (RUN/q/done/.short.NAME.T and RUN/tasks/.short.NAME.T: names that no reader of `*.json`
    takes for a task), so that it is handed out anew, with its whole time, when the run goes on, and MemoryShort is
    raised with the numbers."""
    import machine
    got = rec.get('failure')
    if not (isinstance(got, dict) and got.get('limit') == machine.WORD):
        return
    mem = rec.get('gpu_mem') or {}
    total, free = mem.get('total_mb'), mem.get('free_mb')
    card = '%s, %s MiB' % (mem.get('card') or 'its card', total)
    if free is None:
        was = 'what was free on it when the render began was not seen'
    else:
        was = '%d MiB were free on it when the render began (%d MiB were held by other programs), and the render needs more' % (free, total - free)
    reason = ('GPU memory is short: the render of task %s does not fit its GPU (%s): %s. The task had the GPU to itself among the tasks of the '
              'harness. Its output says: %s. Nothing is rendered smaller, with fewer samples, with fewer frames or on the CPU to get '
              'past this: the scene waits' % (n, card, was, got.get('said') or '(no line)'))
    resume = ['free memory on that GPU (`nvidia-smi` lists the programs that hold it), then python3 %s %s --resume: the task runs again '
              'as it was, with its whole time' % (V2 / 'gate.py', C.RUN),
              'if the GPU was empty and the render still does not fit, the scene needs more GPU memory than this card has: docs/SITE.md '
              '(the group `local`, GPU memory) lists what changes no pixel and what does']
    stamp = '%s.%d' % (n, time.time())
    for folder in (C.Q / 'done', C.RUN / 'tasks'):
        try:
            os.replace(folder / (n + '.json'), folder / ('.short.' + stamp))
        except OSError:
            pass
    C.SUB.pop(n, None)
    log('GPU MEMORY SHORT', n, json.dumps(mem))
    records.event(C.RUN, 'short', task=n, gpu_mem=mem, said=got.get('said'))
    raise MemoryShort(reason, resume, mem, n)


def finish_lost(n, now):
    """Publish a lost result atomically with respect to an agent finishing the task."""
    with (C.RUN / 'tasks' / (n + '.json')).open() as journal:
        fcntl.flock(journal, fcntl.LOCK_EX)
        rec = read_json(C.Q / 'done' / (n + '.json'))
        if rec is not None:
            if rec.get('question') != C.SUB[n]['question']:
                raise QuestionChanged('wrong result: ' + n)
            return rec
        for pre in ('g_', 'c_'):
            try:
                os.unlink(C.Q / 'todo' / (pre + n + '.json'))
            except OSError:
                pass
        rec = dict(name=n, question=C.SUB[n]['question'], rc=-9, lost=True, start=None, end=now)
        write_json(C.Q / 'done' / (n + '.json'), rec)
        log('LOST', n)
        records.event(C.RUN, 'lost', task=n)
        return rec


def wait(names, tick=None, every=30, progress=None):
    pending, out, last = set(names), {}, 0.0
    while pending:
        now = time.time()
        for n in list(pending):
            rec = read_json(C.Q / 'done' / (n + '.json'))
            if rec is not None:
                if rec.get('question') != C.SUB[n]['question']:
                    raise QuestionChanged('wrong result: ' + n)
                if rec.get('rc') and hold.local_run(C.RUN):     # a `local` run: a render that did not fit its GPU is not merely a failed task
                    short(n, rec)
                out[n] = rec
                pending.discard(n)
            elif now > _hard(n) + 180:                   # nobody ran it, or its node died with too little time left
                out[n] = finish_lost(n, now)
                pending.discard(n)
        if progress:
            progress(out)                               # work dependent on these results, with errors propagated
        if tick and now - last > every:
            last = now
            try:
                tick()
            except Exception as e:
                log('tick error', repr(e))
        if pending:
            time.sleep(2)
    C.ENDS[0] += len(out)                                # for the record of why a stage ended (stage)
    C.ENDS[1] += sum(1 for r in out.values() if r.get('lost') or r.get('rc') == 124)
    return out


def code_task(name, files, cmd, ngpu=1, minutes=10.0, excl=False, ro=None, kit=None, submit_before=None, proof=None, against=None, review=None):
    d = new_session(name, '', 'code', files=files, pool=None, kit=kit)
    kw = dict(cmd=cmd)
    if proof:
        kw['proof'] = proof
        if against:
            kw.update(against=against, review=review)   # the versions and rules enter the question, the clocks can change
    if submit_before is not None:
        kw['submit_before'] = submit_before
    if excl:
        kw['excl'] = True
    if ro:
        kw['ro'] = ro
    if kit:
        kw['kit'] = str(kit)
    submit(name, d, kind='cmd', ngpu=ngpu, minutes=minutes, grace=30, clock='start' if excl else None, **kw)
    return d


def cfg(key, default=None):
    """A key of this run's configuration. The options of the judge call are read here and not in each scheduler
    program, because every one of them asks its judges through judge()."""
    if C.CFG is None:
        C.CFG = read_json(C.RUN / 'config.json', {}) or {}
    v = C.CFG.get(key)
    return default if v is None else v


def judge_text(prompt, names, model):
    """The whole question of a judge session, as judge() writes it and ballot() checks it."""
    if model != 'claude':
        return prompt
    return (ask.INLINE_HEAD if cfg('judge_inline', True) else CLAUDE_READ) % ', '.join(names) + prompt


def _ask(name, prompt, pictures, schema, minutes, model, submit_before=None):
    files = [(src, n) for src, n in pictures] + [(JUDGE / schema, 'schema.json')]
    names = [n for _, n in pictures]
    if model == 'claude':
        d = new_session(name, judge_text(prompt, names, model), 'judge', files=files, pool=None, warm=False, agents=False)
        if cfg('judge_inline', True):               # the pictures are part of its first message; it has no tool at all (ask.py)
            submit(name, d, submit_before=submit_before, kind='claude', ngpu=0, minutes=minutes, grace=30, images=names, schema='schema.json', answer='answer.json',
                   tools='', max_px=int(cfg('judge_max_px', ask.MAX_PX)))
        else:                                       # the earlier way: it opens the files with a Read tool
            submit(name, d, submit_before=submit_before, kind='claude', ngpu=0, minutes=minutes, grace=30, schema='schema.json', answer='answer.json', tools='Read')
    else:
        d = new_session(name, prompt, 'judge', files=files, pool='med', warm=False, agents=False)
        submit(name, d, submit_before=submit_before, ngpu=0, minutes=minutes, grace=30, images=names, schema='schema.json', answer='answer.json')
    return d


_measured = {}


def _strips(pictures):
    return len(pictures) == 4 and [n for _, n in pictures[2:]] == ['LEFT_TIME.png', 'RIGHT_TIME.png']


def _same(pictures, schema):
    """The answer of a seat whose two pictures are the same picture (ask.py: mean and peak difference under the
    limits same_mean and same_peak of the configuration), or None: then the seat is asked. Only for questions whose
    schema can say "tie" on every choice. The measure is taken once for each pair of files."""
    if _strips(pictures):                           # no tie on identical stills when the two versions move differently
        a, b = _same(pictures[:2], schema), _same(pictures[2:], schema)
        return dict(a, strips=b['measure']) if a and b else None
    if len(pictures) != 2 or not cfg('same_pairs', True):
        return None
    if ask.tie_answer(read_json(JUDGE / schema), '') is None:
        return None
    import evidence
    a, b = Path(pictures[0][0]), Path(pictures[1][0])
    key = tuple(sorted((evidence.digest(a), evidence.digest(b))))
    if key not in _measured:
        ask.FF = FF
        _measured[key] = (0.0, 0, 0.0) if key[0] == key[1] else ask.difference(a, b)
    m = _measured[key]
    if not ask.same(m, cfg('same_mean', ask.SAME_MEAN), cfg('same_peak', ask.SAME_PEAK)):
        return None
    text = 'identical pictures, not sent to a judge: mean difference %.3f of 255, largest %d' % (m[0], m[1])
    return dict(ask.tie_answer(read_json(JUDGE / schema), text), identical=True, measure=dict(mean=round(m[0], 4), peak=m[1], share=round(m[2], 6)))


def _control(name, prompt, pictures, schema, minutes, model):
    """A control twin for a small share of the pair seats: the same question with one of the seat's pictures on both
    sides. Its answer is written down (judged) and counted in no decision."""
    share = float(cfg('control_share', ask.CONTROL_SHARE))
    if share <= 0 or (len(pictures) != 2 and not _strips(pictures)) or ask.tie_answer(read_json(JUDGE / schema), '') is None:
        return
    take, side = ask.is_control(name, share)
    if not take:
        return
    pics = []
    for i in range(0, len(pictures), 2):            # same side in the stills and any accompanying strips
        src, name_on_side = pictures[i + side]
        pics.extend((src, Path(n).stem + Path(name_on_side).suffix) for _, n in pictures[i:i + 2])
    try:
        if model != 'claude' and homes_left('med') < int(cfg('home_reserve', HOME_RESERVE)):
            onemodel.dropped(name, 'no prepared home was left for it')
            return                                  # the prepared homes are for the seats that count
        _ask(name + 'k', prompt, pics, schema, minutes, model)
    except (NoHome, QuestionChanged, OSError) as exc:
        log('no control for', name, repr(exc)[:120])
        onemodel.dropped(name, repr(exc)[:120])
        return
    C.CTL[name + 'k'] = dict(seat=name, prompt=prompt, pictures=pics, schema=schema, model=model, shows=pictures[side][1])


def judge(name, prompt, pictures, schema, minutes=6, model='codex', advisory=False, submit_before=None):
    """A fresh session that sees only its pictures. pictures: list of (source file, name inside the session).
    model 'codex': a Codex session with the pictures attached; 'claude': a Claude session with the pictures inside
    its first message. Returns the session folder, or None when nobody is asked because the two pictures of the
    pair are the same picture: judged() then gives that seat the answer of _same().
    advisory: a seat whose answer decides nothing (a pilot's shadow judge or close look, a reader of the plan). It
    raises NoHome instead of taking one of the last `home_reserve` prepared homes: a run whose homes run out waits
    for a person, and what does not count must not bring that about. It gets no control twin: the answer of a twin
    is written down by the judged() of its seat, and an advisory seat is read by its pilot, not by judged()."""
    model = seat(model)                             # a run without Codex sessions asks a Claude judge in every seat
    files = [(src, n) for src, n in pictures] + [(JUDGE / schema, 'schema.json')]
    if not pictures or any(not Path(p).is_file() for p,_ in files):
        raise QuestionChanged('missing judge input: ' + name)
    same = _same(pictures, schema)
    if same is not None:
        C.SAME[name] = dict(same, model=model)
        onemodel.tools(C.SAME[name])                # a one-model run: the row of an answer nobody was asked for says which tool the seat is (nothing otherwise)
        return None
    C.SAME.pop(name, None)                          # a seat of this name whose pictures were the same before is asked now
    if advisory and model != 'claude' and not (C.S / name / '.made').exists():      # asked already: it has its home
        left = homes_left('med')
        if left < int(cfg('home_reserve', HOME_RESERVE)):
            raise NoHome('%d prepared homes left in pool med, kept for the seats that count: %s is not asked' % (left, name))
    d = _ask(name, prompt, pictures, schema, minutes, model, submit_before)
    if not advisory:
        _control(name, prompt, pictures, schema, minutes, model)
    return d


def answer(name):
    import evidence
    a = evidence.admit(C.S / name, lambda out: read_json(out.parent / 'answer.json'))
    return a if isinstance(a, dict) else None


# Schemas here use only closed objects, arrays, strings and integer enums.
# UNSEEN finds wording that reads like "the pictures did not reach me". It is a note for the log and never a reason to
# drop a ballot (see wording() below): a judge who has seen the pictures may well write "no frame shows a splice".
# Whether the pictures arrived before the answer is decided from the session's own record, in ballot().
UNSEEN = re.compile(
    r"\b(?:^placeholder(?: answer| vote)?[.!;]?$|unseen (?:images?|pictures?)|"
    r"(?:no|(?:don't|do not|didn't|did not|cannot|can't|couldn't|could not) (?:have|get|gain))"
    r" (?:any )?(?:visual )?access to (?:any |the |either |both )?(?:images?|pictures?|frames?|files?|attachments?)|"
    r"(?:images?|pictures?|files?|frames?|attachments?|pngs?|jpe?gs?) (?:didn't|did not|failed to|wouldn't|won't|couldn't) (?:load|open|download|display|appear|come through)|"
    r"(?:only (?:see|saw|received|have) (?:the )?(?:text|file ?names?|paths?|prompts?)|"
    r"(?:unable to|can't|cannot|couldn't|could not) (?:see|view|access) (?:anything|either|both)(?:[.!?,]|$))|"
    r"(?:pending|awaiting) (?:images?|pictures?|reads?)|"
    r"(?:images?|pictures?|files?|frames?) (?:are |were |have |have been )?not (?:yet )?"
    r"(?:seen|read|viewed|evaluated|inspected|received|delivered|supplied|accessible|provided|available)|"
    r"(?:never|not|haven't|hadn't|have not|had not) (?:yet )?(?:seen|received|supplied|given|shown|viewed|provided|sent)"
    r" (?:any |the |either |both )?(?:images?|pictures?|frames?|files?)|"
    r"without (?:seeing|viewing|access to)|pending (?:a )?(?:read|view)|"
    r"(?:no|neither|missing|absent|unavailable|unreadable) (?:actual |visible |attached |input |provided |source |usable |accessible |left |right )*"
    # "No frame shows a splice" describes pictured content. "No frames" alone denies delivery.
    r"(?:images?|pictures?|attachments?|frames?(?! (?:shows?|depicts?|contains?) (?:a|an|the|any) )|photos?|visuals?|files?)|"
    r"(?:cannot|can't|can not|couldn't|could not|don't|do not|did not|didn't|haven't|have not|unable to|failed to)"
    r" (?:actually |yet |directly |been able to )?(?:see|read|view|open|inspect|access|load|receive|received|seen|have|compare|get)"
    r"(?: (?:the|either|both|any|of|actual|two|provided|attached|first|second|these|those|input|your|a|an))*"
    r" (?:left|right|sides?|images?|pictures?|files?|attachments?|photos?|frames?|visuals?|them)|"
    r"(?:images?|pictures?|files?|attachments?|photos?|frames?) (?:are |is |were |was |have been |has been )?"
    r"(?:missing|unavailable|absent|unreadable|inaccessible|not (?:available|provided|visible|attached|included|loaded|received|shown|accessible|delivered)|"
    r"(?:could not|cannot|can't) be (?:seen|opened|read|viewed)))\b", re.I)


def valid_answer(value, schema):
    kind = schema['type']
    if kind == 'object':
        return (isinstance(value, dict) and set(value) == set(schema['required']) and
                all(valid_answer(v, schema['properties'][k]) for k, v in value.items()))
    if kind == 'array':
        return isinstance(value, list) and all(valid_answer(x, schema['items']) for x in value)
    if kind == 'string':
        if not isinstance(value, str) or not value.strip():
            return False
    elif kind != 'integer' or type(value) is not int:
        return False
    return 'enum' not in schema or value in schema['enum']


def wording(value):
    """The phrases of an answer that read like a judge who did not get the pictures. For the log only."""
    found = []
    todo = [value]
    while todo:
        v = todo.pop()
        if isinstance(v, dict):
            todo += list(v.values())
        elif isinstance(v, list):
            todo += v
        elif isinstance(v, str):
            m = UNSEEN.search(' '.join(v.replace('’', "'").split()))
            if m:
                found.append(m.group(0))
    return found


def decodes_image(raw):
    import subprocess
    decoder = FF if Path(FF).is_file() else 'ffmpeg'
    try:
        p = subprocess.run([decoder, '-nostdin', '-v', 'error', '-xerror', '-threads', '1',
                            '-i', 'pipe:0', '-map', '0:v:0', '-frames:v', '1',
                            '-abort_on', 'empty_output_stream', '-f', 'null', '-'],
                           input=raw, capture_output=True, timeout=45)
        return p.returncode == 0 and not p.stderr
    except (OSError, subprocess.SubprocessError):
        return False


def claude_saw(path, files, ans):
    """Read results interleave with blocks of a single assistant message. Snapshot at its first block."""
    import base64
    reads, starts, seen, reading = {}, {}, set(), set()
    decision = final = None
    with path.open() as stream:
        for line in stream:
            event = json.loads(line)
            kind = event['type']
            if kind == 'result':
                if final or event.get('is_error') or event.get('structured_output') != ans:
                    return False
                final = decision
            if kind not in ('assistant', 'user'):
                continue
            msg = event['message']
            if kind == 'assistant':
                mid = msg['id']
                starts.setdefault(mid, seen.copy())
            for part in msg['content']:
                if not isinstance(part, dict):
                    continue
                if kind == 'assistant' and part['type'] == 'tool_use':
                    if part['name'] == 'Read':
                        reading.add(mid)
                        p = Path(part['input']['file_path'])
                        if p.parent in (Path('.'), Path('/home/c2v/work')):
                            reads[part['id']] = p.name
                    elif part['name'] == 'StructuredOutput':
                        decision = mid if part['input'] == ans else None
                if kind == 'user' and part['type'] == 'tool_result' and not part.get('is_error'):
                    name = reads.pop(part.get('tool_use_id'), None)
                    for item in part.get('content') or []:
                        if name and isinstance(item, dict) and item.get('type') == 'image':
                            src = item.get('source') or {}
                            if src.get('type') == 'base64' and src.get('media_type','').startswith('image/'):
                                raw = base64.b64decode(src['data'], validate=True)
                                if raw.startswith((b'\xff\xd8', b'\x89PNG', b'GIF8', b'RIFF')) and decodes_image(raw):
                                    seen.add(name)
    return bool(final and final == decision and final not in reading and set(files) <= starts[final])


def ballot(name, prompt, pictures, schema, model):
    model = seat(model)                             # as judge() asked it
    d = C.S / name
    ans = answer(name)
    rec = read_json(C.Q / 'done' / (name + '.json')) or {}
    files = [f for _,f in pictures]
    text = judge_text(prompt, files, model)
    key, inputs = question(text, 'judge', list(pictures) + [(JUDGE / schema, 'schema.json')])
    if (d / '.made').read_text() != key:
        raise QuestionChanged('ballot inputs changed: ' + name)
    check_inputs(d, text, inputs)
    try:
        if (not ans or not files or rec.get('kind') != model or rec.get('is_error')
                or not valid_answer(ans, read_json(JUDGE / schema))):
            return None
        if model == 'claude' and C.SUB[name].get('images'):      # its pictures were inside its one message (ask.py)
            if C.SUB[name]['images'] != files or not ask.delivered(d, rec, files, ans):
                return None
        elif model == 'claude':
            i = 10 * rec.get('attempt', 0) + rec.get('tries', 1) - 1
            trace = d / 'log' / ('events%s.jsonl' % ('.%d' % i if i else ''))
            if not claude_saw(trace, files, ans):
                return None
        elif C.SUB[name].get('images') != files:
            return None
        noted = wording(ans)
        if noted:                                  # the hard rule above has passed: the ballot counts, the wording is noted
            log('ballot kept, wording noted:', name, model, noted[:3])
        return ans
    except (KeyError, AttributeError, TypeError, ValueError, OSError):
        return None


def judged(names, again=True, **kw):
    """Wait for judge sessions; a judge that gave no answer is asked once more (same pictures, a fresh session).
    names: list of (name, prompt, pictures, schema, model). Returns {name: answer or None}.
    A seat that judge() did not ask, because its two pictures are the same picture, gets its answer here: a dict
    with identical=True and "tie" on every choice of the schema. It is an answer, not a missing ballot: it is not
    asked again, votes_for() counts it as a tie, and it is a vote for neither side."""
    same = {n[0]: C.SAME[n[0]] for n in names if n[0] in C.SAME}
    names = [n for n in names if n[0] not in same]
    mine = {n[0] for n in names}
    # The control twins of these seats are waited for with them. Not the twins of other seats (another contest, the
    # advisory seats of the pilots, which nobody passes through here): a vote that counts does not wait for those.
    twins = [k for k, c in C.CTL.items() if c['seat'] in mine]
    wait([n[0] for n in names] + twins)
    out, redo = {}, {}
    for n, prompt, pictures, schema, model in names:
        out[n] = ballot(n, prompt, pictures, schema, model)
        unseen = schema == 'revisej_schema.json' and out[n] and out[n].get('asked') == out[n].get('fits') == 'cannot tell'
        if again and (out[n] is None or unseen):
            try:
                judge(n + 'r', prompt, pictures, schema, model=model, **kw)
            except NoHome as exc:
                log('empty seat', n, exc)
                continue
            redo[n] = (prompt, pictures, schema, model)
    if redo:
        log('judges without an answer, asked again:', len(redo))
        again_twins = [k for k, c in C.CTL.items() if c['seat'][:-1] in redo and c['seat'].endswith('r')]
        wait([n + 'r' for n in redo] + again_twins)
        for n in redo:
            out[n] = ballot(n + 'r', *redo[n]) or out[n]
        twins += again_twins
    # the twins of other seats that have ended by now are written down too (without their seat's answer), not waited for
    _note_controls(twins + [k for k in list(C.CTL) if k not in twins and (C.Q / 'done' / (k + '.json')).exists()],
                   dict(out, **{n + 'r': out[n] for n in redo}))
    # RUN/reports/identical.json is a running record of the run, not the product of a stage: redo.py leaves it, so a
    # seat is written down once however often its stage is made again. A seat that is asked now (its pictures differ
    # after a redo) leaves the record.
    known = read_json(C.RUN / 'reports' / 'identical.json', {}) if (same or (C.RUN / 'reports' / 'identical.json').exists()) else {}
    known = known if isinstance(known, dict) else {}
    asked = [n[0] for n in names if n[0] in known]
    if same or asked:
        for n, a in same.items():
            if n not in known:
                records.event(C.RUN, 'identical', seat=n, mean=a['measure']['mean'], peak=a['measure']['peak'])
        write_json(C.RUN / 'reports' / 'identical.json', dict({k: v for k, v in known.items() if k not in asked}, **same))
    if same:
        log('pairs that are the same picture, not sent to a judge:', len(same), 'of', len(same) + len(names), 'seats')
    out.update(same)
    return out


def _note_controls(twins, out):
    """Write down what the control twins answered (RUN/reports/controls.jsonl). Report only: no caller sees them."""
    for k in twins:
        c = C.CTL.pop(k, None)
        if c is None:
            continue
        try:
            a = ballot(k, c['prompt'], c['pictures'], c['schema'], c['model'])
        except (QuestionChanged, OSError):
            a = None
        seat = out.get(c['seat'])
        line = dict(control=k, seat=c['seat'], model=c['model'], shows=c['shows'], t=time.time(),
                    answer={q: v for q, v in a.items() if v in ('L', 'R', 'tie')} if isinstance(a, dict) else None,
                    seat_answer={q: v for q, v in seat.items() if v in ('L', 'R', 'tie')} if isinstance(seat, dict) else None)
        onemodel.tools(line)                        # a one-model run: the line of a control twin says which tool sat on it (nothing otherwise)
        try:
            (C.RUN / 'reports').mkdir(exist_ok=True)
            with open(C.RUN / 'reports' / 'controls.jsonl', 'a') as f:
                f.write(json.dumps(line) + '\n')
        except OSError:
            pass


RESEARCH = [
    ('facts', 'codex', 'FACTS.md',
     'the facts a careful viewer or an engineer would check. What the thing is; exact dimensions and proportions; '
     'materials, colours and markings; how it works and how it moves; the place, the date and the hour, the weather '
     'and the light at that hour; numbers with units. Prefer primary and official sources (the maker, the operator, '
     'space and aviation agencies, museums, standards, scientific papers) to retellings'),
    ('look', 'codex', 'LOOK.md',
     'what the real thing looks like, from photographs. Collect 15 to 30 reference photographs (the whole, the parts, '
     'the surfaces close up, the place around it, the light), look at each one, and write down what you see that a '
     'model builder would get wrong from memory: proportions, how parts join, where wear and dirt sit, colours as '
     'sRGB values read from the pictures, what is never tidy, what the background really contains'),
    ('cinema', 'claude', 'CINEMA.md',
     'how good films, documentaries and photographers have shown this subject or subjects like it. Which angles, '
     'lens lengths and camera heights make it read; which light and hour they chose; how shots are ordered and how '
     'long they last; what moves in the frame; what sound carries it. Describe ten to twenty specific shots worth '
     'learning from (the source, what is in the frame, why it works). These are for study: the film must not copy '
     'a shot, a design or a logo of another film, so say what belongs to the genre and what would be a copy'),
    ('meaning', 'claude', 'MEANING.md',
     'what gives the subject its meaning. The story around it; who made or used it and why; what was at stake; the '
     'moments and the small telling details that people who know it care about (a mark, a repair, a ritual, a '
     'number, an inscription); what an expert would smile at when seeing it done right. End with ten concrete '
     'details that would make the film richer and five common mistakes or cliches to avoid'),
]


def research(text, ref, minutes, fable=True, pool='hi', kit=None):
    """The reference pack of a film or a scene: four research sessions with access to the web, each with its own
    part, at the same time; what they leave is copied into the folder ref (one file each, pictures in ref/img)."""
    names = {}

    def start(nm, tag, model, fname, brief, mins):
        d = new_session(nm, fill((ROLES / 'RESEARCH.md').read_text(), SUBJECT=text, TAG=tag, FILE=fname, BRIEF=brief, REF_MIN=int(mins)),
                        'research ' + tag, pool=None if model == 'claude' else pool, warm=False, kit=kit)
        (d / 'work' / 'out' / 'img').mkdir(exist_ok=True)
        submit(nm, d, kind=model, ngpu=0, minutes=mins, web=True, topup=1)
        names[nm] = (tag, model, fname, d)
    for tag, model, fname, brief in RESEARCH:
        start('ref_' + tag, tag, 'codex' if (model == 'claude' and not fable) else model, fname, brief, minutes)
    recs = wait(list(names))
    import evidence
    again = {}
    for nm, (tag, model, fname, d) in list(names.items()):       # a part that left nothing gets one more session, of the other kind
        f = d / 'work' / 'out' / fname
        if not (evidence.admit(d) and f.is_file() and f.stat().st_size > 400):
            other = 'claude' if (model == 'codex' and fable) else 'codex'
            log('research part', tag, 'left no file (%s, rc %s): once more with %s' % (model, recs[nm].get('rc'), other))
            if models_mode() != 'both':                 # a run of one tool: `codex` and `claude` name the two panels here, and the second ask goes to the other panel
                log('research part', tag, ': both asks are %s sessions (models mode %s)' % (seat(other), models_mode()))
            del names[nm]
            brief = [x[3] for x in RESEARCH if x[0] == tag][0]
            start('ref2_' + tag, tag, other, fname, brief, max(4, int(minutes * .6)))
            again['ref2_' + tag] = nm
    if again:
        recs.update(wait(list(again)))
    (ref / 'img').mkdir(parents=True, exist_ok=True)
    got, lines = {}, ['# Reference pack', '', 'Made by research sessions from the web. For looking at and building from; nothing here goes into the film.', '']
    for nm, (tag, model, fname, d) in names.items():
        out = d / 'work' / 'out'
        src = out / fname
        ok = bool(evidence.admit(d) and src.is_file() and src.stat().st_size > 400)
        if ok:
            shutil.copyfile(src, ref / fname)
        n = 0
        imgs = sorted((out / 'img').glob('*')) if ok else []
        for p in imgs:
            try:
                if p.name == 'INDEX.md':
                    shutil.copyfile(p, ref / 'img' / ('INDEX_%s.md' % tag))
                elif p.suffix.lower() in ('.jpg', '.jpeg', '.png', '.webp') and 2000 < p.stat().st_size < 4e6 and n < 40:
                    shutil.copyfile(p, ref / 'img' / (p.name if p.name.startswith(tag + '_') else '%s_%s' % (tag, p.name)))
                    n += 1
            except OSError:
                pass
        got[tag] = dict(model=model, rc=recs[nm].get('rc'), file=ok, lines=len(src.read_text(errors='replace').split('\n')) if ok else 0, pictures=n)
        sat_by(got[tag], model)                         # `model` is the name of the seat; the tool that sat on it, in a run of one tool
        about = [x[3] for x in RESEARCH if x[0] == tag][0]
        lines.append('- `%s`: %s%s' % (fname, about.split('.')[0], '' if ok else ' (MISSING: this session left no file)'))
        if n:
            lines.append('  %d pictures `img/%s_*`, listed in `img/INDEX_%s.md`' % (n, tag, tag))
    (ref / 'README.md').write_text('\n'.join(lines) + '\n')
    log('research:', got)
    return got


def stage(name, fn):
    guard()
    p = C.RUN / 'stage' / (name + '.json')
    if p.exists():
        log('stage', name, 'already done')
        return read_json(p)
    t = time.time()
    first = C.RUN / 'stage' / ('.%s.start' % name)
    if first.exists():
        t = read_stamp(first)
        log('=== stage', name, 'continues (scheduler restarted)')
    else:
        write_json(first, t)
        log('=== stage', name, 'starts')
    C.ENDS[:] = [0, 0]
    records.event(C.RUN, 'stage', stage=name, what='start')
    try:
        res = fn() or {}
    except BaseException as exc:
        records.event(C.RUN, 'stage', stage=name, what='stopped', why=repr(exc), minutes=(time.time() - t) / 60)
        raise
    guard()
    res['_start'], res['_end'] = t, time.time()
    res.update(onemodel.stage(res, t))              # a one-model run: every stage record says who judged, and which control twins of its judges were not asked
    #                                                 ({} in a run of both models; {} for a record that carries a receipt of itself: its function put them in before the receipt)
    write_json(p, res)
    log('=== stage', name, 'done in %.1f min' % ((time.time() - t) / 60))
    records.event(C.RUN, 'stage', stage=name, what='end', minutes=(time.time() - t) / 60, tasks=C.ENDS[0], by_clock=C.ENDS[1],
                  why='clock' if C.ENDS[1] else 'all in')
    dep = _deps()
    if dep:                                         # what this stage made, and from what (config `deps`, docs/DEPS.md)
        dep.stage_end(C.RUN, name, _deps_cfg(), log)
    return res


def _deps_cfg():
    """The run's configuration for the dependency record, read without keeping it: cfg() keeps the first reading for
    the whole run, and a run that does not ask for the record must not get its configuration read any earlier."""
    if C.CFG is not None:
        return C.CFG
    return (read_json(C.RUN / 'config.json', {}) or {}) if C.RUN is not None else {}


def _deps():
    """common/deps.py when this run keeps the record of what was made from what (config `deps`), else None."""
    if not _deps_cfg().get('deps'):
        return None
    import deps
    return deps


def daily(tag, folder, pattern='*.png'):
    dst = C.RUN / 'dailies' / tag
    dst.mkdir(parents=True, exist_ok=True)
    n = 0
    for p in sorted(Path(folder).glob(pattern)):
        shutil.copyfile(p, dst / p.name)
        n += 1
    return n


def votes_for(items):
    """items: list of (answer, flip); left is the second candidate when flip. Returns [first, second, ties]."""
    v = [0, 0, 0]
    for ans, flip in items:
        if ans == 'L':
            v[1 if flip else 0] += 1
        elif ans == 'R':
            v[0 if flip else 1] += 1
        elif ans == 'tie':
            v[2] += 1
    return v


def failed(run, e):
    """The end of an experiment driver whose stage raised e, called while e is handled: the traceback, the line in
    the log and RUN/failed.flag. Returns the exit code."""
    import traceback
    traceback.print_exc()
    log('FAILED:', repr(e))
    (run / 'failed.flag').write_text(repr(e))
    return 1


def finish(rc, what='run', before_stop=None):
    guard()
    hf, h0 = home_free_gb(), read_json(C.RUN / 'home_start')
    if hf is not None and h0 is not None:
        log('home free space: %.2f GB at the start, %.2f GB now (change %+.0f MB)' % (h0, hf, (hf - h0) * 1000))
        write_json(C.RUN / 'home.json', dict(start_gb=h0, end_gb=hf, change_mb=(hf - h0) * 1000))
    if before_stop is not None:           # a reader may take stop.flag as the last write of this run
        result = before_stop()
        if rc == 0 and result:
            (C.RUN / 'failed.flag').write_text('could not publish the delivery record')
            return result
    if rc == 0:
        (C.RUN / 'stop.flag').write_text(str(time.time()))
    return rc
