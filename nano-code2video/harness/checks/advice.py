# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Advice that arrives after a lane has started (config `advice`, off by default).

A stage hands its sessions what is known when it begins. What becomes known a minute later reaches nobody who is
already at work: the reader of the plan answers after the simulation session has started, with the version of the
plan review that says "no reading yet"; an early phase of the proof ends while the fix session is writing. With
`advice: true` such a statement is put where the sessions that are running can read it:

  RUN/advice/pub/NNN_<source>.md   one note per statement, numbered in the order of arrival; the folder is shown
                                   read-only to every production session at ~/work/advice (as RUN/supply and the
                                   real check's folder are), and the session's text says to look there before it
                                   hands in and to list what it read in out/ADVICE.md
  RUN/advice/log.json              every note (source, stage, minute of the scene, the sessions that were running when
                                   it was written) and, when those sessions have ended, which of them named the note
                                   in their out/ADVICE.md
  RUN/advice/log.json.unreadable-N a log.json that was there and could not be read as that record: kept as it was
                                   found, under a number no kept file has, and never written over (log_of)

Advice is advice: nothing waits for it, no session is stopped or started for it, and a session that does not
mention a note has not failed. A note that reached a running session and that the session's hand-in does not
mention becomes an item of the ledger (source `advice`, left: nobody is known to have read it), so that late advice
is never lost without a record. With the key off nothing here writes, mounts or adds a word to a prompt.
"""
import hashlib
import json
import os
import re
import time
from pathlib import Path

PUB = Path('advice') / 'pub'
LOG = Path('advice') / 'log.json'
CARD = ('\n\n**Advice that arrives while you work.** Other parts of this scene may learn something after you have '
        'started (a reading of the plan, a check of the data). It is put into `~/work/advice/` as numbered notes '
        '(`NNN_<source>.md`); the folder may be empty. Look there once in the middle of your work and once before you '
        'hand in. It is advice, not a rule: use what helps, and write `out/ADVICE.md` with one line per note you read '
        '(its file name, and what you did with it or why you left it).\n')


def on(cfg):
    return (cfg or {}).get('advice') is True


def validate(cfg):
    if 'advice' in (cfg or {}) and type(cfg['advice']) is not bool:
        raise ValueError('advice must be true or false')


def _read(path, default=None):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return default


def _write(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name('.%s.%d.tmp' % (path.name, time.time_ns()))
    tmp.write_text(json.dumps(obj, indent=1, sort_keys=True) + '\n')
    tmp.replace(path)


def _aside(path):
    """A file that could not be read is kept beside itself under a name no kept file has; returns that name."""
    n = 1
    while True:
        kept = path.with_name('%s.unreadable-%d' % (path.name, n))
        try:
            os.link(path, kept)                          # refused where the name is taken: a kept file is never replaced
            break
        except FileExistsError:
            n += 1
    path.unlink()
    return kept.name


def log_of(run, say=None):
    """The record of the notes, as every reader and every writer of it gets it. Only a missing file means that
    nothing was recorded yet. A file that is there and is no such record (it cannot be read, it is no JSON object,
    its `notes` are no list or its `sessions` no object) is never written over: it is kept beside (_aside), a new
    record begins that names every file kept so (`unreadable`: the file, why it could not be read, the notes that
    lay in the folder at that moment) and `say` gets one line. collect() makes each kept file an item."""
    path = Path(run) / LOG
    try:
        d = json.loads(path.read_text())
        why = None if isinstance(d, dict) and isinstance(d.setdefault('notes', []), list) and isinstance(d.setdefault('sessions', {}), dict) \
            else 'it holds no record of notes and sessions'
    except FileNotFoundError:
        return dict(notes=[], sessions={})
    except (OSError, ValueError) as e:
        why = repr(e)[:200]
    if why is None:
        return d
    pub = Path(run) / PUB
    there = sorted(f.name for f in pub.glob('[0-9][0-9][0-9]_*.md')) if pub.is_dir() else []
    kept = _aside(path)
    older = sorted(f.name for f in path.parent.glob(path.name + '.unreadable-*') if f.name != kept)
    d = dict(notes=[], sessions={}, unreadable=[dict(kept=k, why='the record that said why could not be read later itself', notes=None) for k in older]
             + [dict(kept=kept, why=why, at=time.time(), notes=there)])
    _write(path, d)
    if say:
        say('the record of the notes could not be read (%s): it is kept as advice/%s and a new record begins; which of the %d note(s) in the folder '
            'it held, which sessions were at work and which of them named a note is not known' % (why, kept, len(there)))
    return d


def post(run, source, key, title, text, stage=None, minute=None, running=()):
    """One statement becomes one note, once: the same (source, key) again writes nothing. Returns the note's entry.
    The file is written whole under a temporary name and renamed, so that a session never reads half a note."""
    run = Path(run)
    d = log_of(run)
    old = next((n for n in d['notes'] if n.get('source') == source and n.get('key') == key), None)
    if old:
        return old
    lost = [f for u in d.get('unreadable') or [] if isinstance(u, dict) for f in u.get('notes') or []]
    n = len(d['notes']) + 1 + max([0] + [int(f[:3]) for f in lost])    # after the notes of a record that could not be read: no file is replaced
    name = '%03d_%s.md' % (n, re.sub(r'[^A-Za-z0-9_]+', '_', str(source))[:40])
    body = '# %s\n\n%s\n' % (title, text.rstrip())
    (run / PUB).mkdir(parents=True, exist_ok=True)
    tmp = run / PUB / ('.%s.tmp' % name)
    tmp.write_text(body)
    tmp.replace(run / PUB / name)
    entry = dict(n=n, file=name, source=source, key=key, title=title, at=time.time(), stage=stage, min=minute,
                 sha256=hashlib.sha256(body.encode()).hexdigest(), running=sorted(running), acks={})
    d['notes'].append(entry)
    _write(run / LOG, d)
    return entry


class Advice:
    """The hooks of sched.py. ns: the scheduler's own names. With `advice` off every method returns at once what
    leaves the scene as it is; no method raises."""

    def __init__(self, ns):
        self.ns = ns

    @property
    def cfg(self):
        return self.ns['CFG']

    @property
    def run(self):
        return Path(self.ns['RUN'])

    def on(self):
        return on(self.cfg)

    def log(self, *a):
        self.ns['log']('advice:', *a)

    def minute(self):
        try:
            return round((time.time() - self.ns['C'].T0) / 60, 1)
        except Exception:
            return None

    # ------------------------------------------------------------ what a session is given
    def card(self):
        """The paragraph an author's text ends with ('' when off)."""
        return CARD if self.on() else ''

    def task_kw(self, kw, name=None):
        """The folder of notes, read-only at ~/work/advice, and the session written down as one that can be reached."""
        if not self.on():
            return kw
        try:
            (self.run / PUB).mkdir(parents=True, exist_ok=True)
            kw['ro'] = list(kw.get('ro') or []) + ['%s:advice' % (self.run / PUB)]
        except Exception as e:
            self.log('the folder of notes was not shown to', name, repr(e)[:200])
            return kw
        try:
            if name:
                d = log_of(self.run, self.log)
                if name not in d['sessions']:
                    d['sessions'][name] = dict(started=time.time(), stage=self.ns['NOW'].get('stage'), min=self.minute())
                    _write(self.run / LOG, d)
        except Exception as e:                           # the folder is shown; no note is recorded as one that reached this session
            self.log('the folder of notes was shown to', name, 'and the session was not written down as one a note can reach:', repr(e)[:200])
        return kw

    def running(self):
        """The production sessions that have started and not ended."""
        d = log_of(self.run, self.log)
        return [n for n in sorted(d['sessions']) if not (self.run / 'q' / 'done' / (n + '.json')).exists()]

    # ------------------------------------------------------------ what arrives
    def tell(self, source, key, title, text, later=False):
        """A statement for whoever is at work now. Nothing is written when no session is running: the next stage's
        sessions get it the usual way, at their start. later=True: a statement no stage hands to anybody (a
        verdict of the proof): the note is written in any case, and the sessions that start after it find it in
        the folder."""
        if not self.on():
            return None
        try:
            who = self.running()
            if not who and not later:
                return None
            e = post(self.run, source, key, title, text, stage=self.ns['NOW'].get('stage'), minute=self.minute(), running=who)
            if later and not e.get('later'):
                d = log_of(self.run, self.log)
                for n in d['notes']:
                    if n['n'] == e['n']:
                        n['later'] = True
                _write(self.run / LOG, d)
                e['later'] = True
            if e.get('at', 0) > time.time() - 5:
                self.log('note %s (%s) at %.1f min for the sessions at work: %s' % (e['file'], title, e.get('min') or 0, ', '.join(who)))
            return e
        except Exception as e:
            self.log('a note of', source, 'was not written:', repr(e)[:200])
            return None

    def tick(self):
        """Called while the scheduler waits for sessions: is there something the sessions at work were not given?
        The plan review with a reading that came after the running stage got its version; an early phase of the
        proof that has ended (config proof_at)."""
        if not self.on():
            return
        try:
            self._plan()
        except Exception as e:
            self.log('the plan review was not looked at:', repr(e)[:200])
        try:
            self._proof()
        except Exception as e:
            import lib
            if isinstance(e, lib.QuestionChanged):
                raise
            self.log('the proof was not looked at:', repr(e)[:200])

    def _plan(self):
        import animatic
        plan, stage = self.run / 'plan', self.ns['NOW'].get('stage')
        state = _read(plan / 'state.json')
        got = ((state or {}).get('stages') or {}).get(stage)
        if not state or 'built' not in state or not isinstance(got, dict):
            return
        ans = animatic.answers_of(state)
        if len(ans) <= int(got.get('readings') or 0):
            return
        names = sorted(ans)
        m = _read(plan / 'animatic' / 'measures.json')
        text = animatic.render(m, [(n, next(r['model'] for r in state['readers'] if r['name'] == n), ans[n]) for n in names],
                               asked=len(state.get('readers') or []))
        self.tell('plan_review', '%s_%d' % (stage, len(names)),
                  'The plan review, with %d reading(s) that came after stage %s had begun (it began with %d)' % (len(names), stage, int(got.get('readings') or 0)),
                  text)

    def _proof(self):
        import proofrun
        for phase in proofrun.phases(self.cfg):
            if phase == 'farm':
                continue
            note = proofrun.phase_note(self.run, phase, self.cfg, station=dict(stage=self.ns['NOW'].get('stage'), min=self.minute()), log=self.ns['log'])
            if not note or note.get('state') != 'done':
                continue
            small = [(r, x) for r in note.get('sizes') or [] for x in r.get('rows') or [] if x.get('state') not in ('can be told', 'can be compared', 'not moved by the data')]
            if note.get('summary') == 'verified' and not small:
                continue
            saw = dict(data='the chosen data and its program', lock='the frames of the elected lock')[phase]
            lines = ['The proof was run early, on %s. It is a verdict about what it saw, not about the film.' % saw, '']
            lines += ['- not as expected: %s. %s' % (x['test'], x['why']) for x in note.get('failed_why') or []]
            lines += ['- could not be checked: %s. %s' % (x['test'], x['why']) for x in note.get('not_verified') or []]
            if note.get('motions'):
                lines += ['', 'The picture of each motion the contract names:', '']
                lines += ['- %s, %s: %s (%s)' % (m['shot'], m['motion'], m['state'], m['why']) for m in note['motions']]
            if small:
                lines += ['', 'How large the motion the data gives each named part is in the picture (pixels of the delivered frame). A motion that is '
                          'too small in this framing can still be changed by the framing and the lens of the shot, or by the amplitude of the simulation:', '']
                lines += ['- %s, %s through %s at %s lines: %s. RMS about its mean %s px, largest step %s px, travel %s px. %s' % (
                    r.get('shot'), x['part'], r.get('camera'), r.get('lines'), x['state'], proofrun._n(x.get('rms')), proofrun._n(x.get('step_max')),
                    proofrun._n(x.get('travel')), x['why']) for r, x in small]
            e = self.tell('proof_' + phase, phase, 'The proof on %s: %s' % (saw, note.get('summary')), '\n'.join(lines), later=True)
            if e:
                self._handed(phase, e)

    def _handed(self, phase, e):
        """What an early phase found and what is now in a note: the items say so (a note is no cure: the end of the
        scene leaves them unless a later phase puts their question again)."""
        import closure
        for it in closure.items(self.run, source='proof'):
            if it.get('phase') == phase and it['state'] == 'left' and it.get('by') == 'intake' and (it.get('open_reason') or {}).get('class') == 'bounds':
                closure.settle(self.run, it['id'], 'note', 'intake', 'it is in the note advice/%s for the sessions at work (%s) and those that start later'
                               % (e['file'], ', '.join(e.get('running') or []) or 'none at that moment'),
                               handed={'to': 'the sessions that read the folder of notes', 'in': 'advice/' + e['file']}, open_reason=None)

    # ------------------------------------------------------------ what became of it
    def collect(self):
        """When the scene ends: which session named which note in its out/ADVICE.md; a note that reached a session
        at work and is named by none of them becomes an item of the ledger, and so does every record that could not
        be read and is kept beside (log_of). Returns the log."""
        if not self.on():
            return None
        try:
            run = self.run
            d = log_of(run, self.log)
            for e in d['notes']:
                reach = list(e.get('running') or [])
                if e.get('later'):                         # the sessions that started after the note was there
                    reach += [n for n, srow in sorted(d['sessions'].items()) if srow.get('started', 0) >= e.get('at', 0) and n not in reach]
                e['reached'] = reach
                for name in reach:
                    if name in (e.get('acks') or {}):
                        continue
                    if not (run / 'q' / 'done' / (name + '.json')).exists():
                        continue
                    try:
                        said = (run / 's' / name / 'work' / 'out' / 'ADVICE.md').read_text(errors='replace')
                    except OSError:
                        said = None
                    line = next((ln.strip() for ln in (said or '').splitlines() if e['file'] in ln or e['file'][:3] in ln.split()[:2]), None)
                    e.setdefault('acks', {})[name] = dict(read=bool(line), line=(line or '')[:300] or None,
                                                         why=None if line else ('the session wrote no out/ADVICE.md' if said is None else 'its out/ADVICE.md does not name the note'))
            _write(run / LOG, d)
            import intake
            for e in d['notes']:
                acks = e.get('acks') or {}
                if e.get('reached') and not any(a.get('read') for a in acks.values()):
                    intake.put(run, 'advice', None, '%03d_%s' % (e['n'], e['source']), '%s: no session that was at work when it arrived names it' % e['title'],
                               kind='advice', question='Did a session at work read this note', evidence=[str(LOG), str(PUB / e['file'])],
                               raised_by=[e['source']], station=dict(stage=e.get('stage'), min=e.get('min')),
                               left=('unexamined', 'the note reached the folder of %s at %s min and none of them names it in its hand-in'
                                     % (', '.join(e['reached']), e.get('min'))))
            for u in d.get('unreadable') or []:
                if not isinstance(u, dict) or not u.get('kept'):
                    continue
                there = u.get('notes')
                intake.put(run, 'advice', None, 'record_' + str(u['kept']).rsplit('-', 1)[-1],
                           'The record of the notes could not be read and a new one was begun: which notes it held, which sessions were at work and '
                           'which of them named a note is not known', kind='advice', question='What did the record of the notes say',
                           evidence=[str(LOG.with_name(u['kept']))] + [str(PUB / f) for f in there or []], raised_by=['advice'],
                           left=('unexamined', 'it is kept as advice/%s (%s); the notes in the folder at that moment: %s'
                                 % (u['kept'], u.get('why'), 'not recorded' if there is None else ', '.join(there) or 'none')))
            return d
        except Exception as e:
            self.log('what became of the notes was not read:', repr(e)[:300])
            return None
