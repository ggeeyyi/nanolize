# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Helpers of the tests of the reopen stage (reopen_scene.py, reopen_left.py, reopen_label.py, reopen_off.py): one
start of the stand-in scheduler with the stand-ins of _reopen_scene.py, several scenes side by side, and what the
tests read of a run."""
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

from _revise import tree, here, rj

import c2vtree  # noqa: E402,F401  (the modules in the group folders of the install are found from here on)
import simlane  # noqa: E402

BASE = dict(data=True, closure='report')
ITEM = 'review:S1:motion1'
# A tree that has the check of a fix author's label (checks/closing.py) starts no round unless the check acts
# (reopen.validate). There the scenes of these tests set its key and, where a test gives no answer of its own
# (LABEL), the stand-in of _reopen_scene.py upholds the author's label for the data. A tree without the check
# orders on the author's word and records STAND-IN.
LABELLED = (tree / 'checks' / 'closing.py').is_file()
UPHELD = dict(verdict='upheld', needs=['data#ch:bob'], reach='data', why='only another motion of the weight cures it')


def labelled(config, env):
    """(config, environment) of a scene with rounds, as a tree with the label check needs them."""
    if config.get('reopen_rounds') and (LABELLED or env.get('LABEL')):       # (a test that plays the check itself puts a module of that name in place)
        config = dict(dict(closure_label='act'), **config)
        if LABELLED:
            env = dict(dict(LABEL=json.dumps(UPHELD)), **env)
    return config, env


def start(run, config=None, kill=None, case='', by=None, more=None):
    """One start of the stand-in scheduler on `run`, not waited for. by: another tree than this one."""
    t, d = (by, by / 'tests' / 'more') if by else (tree, here)
    config, more = labelled(dict(BASE, **(config or {})), dict(more or {}))
    env = dict(os.environ, CASE='healthy', PLUG=str(d / '_reopen_scene.py'), CONFIG=json.dumps(config), REOPEN_CASE=case)
    for k in ('KILL', 'DATA_CASE', 'PLAY', 'LABEL'):
        env.pop(k, None)
    env.update(more)
    if kill:
        env['KILL'] = kill
    return subprocess.Popen([sys.executable, '-Bu', str(d / '_scene.py'), str(t), str(run)], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)


def scene(run, config=None, kill=None, case='', by=None, more=None):
    p = start(run, config, kill, case, by, more)
    out = p.communicate(timeout=800)[0]
    return p.returncode, out


def scenes(jobs, width=6):
    """Several scenes, `width` at a time. jobs: {name: (run, keyword arguments of start())}. Returns {name: (exit code, output)}."""
    def one(n):
        p = start(jobs[n][0], **jobs[n][1])
        text = p.communicate(timeout=1500)[0]
        return n, (p.returncode, text)
    with ThreadPoolExecutor(width) as pool:
        return dict(pool.map(one, list(jobs)))


def ended(run, rc, out):
    assert rc == 0 and (run / 'stop.flag').exists() and not (run / 'failed.flag').exists() and not (run / 'blocked.json').exists(), out[-6000:]


def journal(run):
    return {p.stem: rj(p) for p in (run / 'tasks').glob('*.json')}


def st(run, name):
    return rj(run / 'stage' / (name + '.json'))


def ledger(run):
    return {x['id']: x for x in rj(run / 'findings.json')['items']}


def carried_places(run):
    """Where the film's delivery record names the findings a kept round left for work that goes on without its
    author's answer (the ledger's items reopen:*:carried_*, left or open): (the ids in the dependency record's own
    entry `stale`; the ids in the stage's entry `reopen_carried`; all of them). Both entries stand BESIDE `lacks`:
    the matter is no lack of its own. One fact, one place: fails unless every id is in exactly one of the two
    (never both, never neither), and if a lack of that name is there."""
    told, led = rj(run / 'film/delivery.json'), ledger(run)
    ids = sorted(i for i, x in led.items() if x['source'] == 'reopen' and i.split(':', 2)[2].startswith('carried_') and x['state'] in ('left', 'open'))
    entry = told.get('stale') if isinstance(told.get('stale'), dict) else {}
    said = sorted(entry.get('ledger') or [])
    mine = told.get('reopen_carried') or {}
    lack = sorted(mine.get('ledger') or [])
    assert 'reopen_carried' not in (told.get('lacks') or {}), 'the findings a round left are a lack of their own: the scene\'s last line counts the matter twice'
    assert lack == sorted(x['id'] for x in mine.get('items') or []), mine
    assert not set(said) & set(lack), ('a finding of a round is named in two places of the delivery record', sorted(set(said) & set(lack)))
    assert sorted(said + lack) == ids, ('the delivery record does not name every finding a round left, each once', dict(stale=said, reopen_carried=lack, ledger=ids))
    return said, lack, ids


def last_line(run):
    """The scene's last line (the scheduler's log): (the number of things it says the scene lacks, the line); (0, '')
    when the scene says that it lacks nothing."""
    import re
    lines = [x for x in (run / 'sched.log').read_text(errors='replace').splitlines() if 'IT WAS ASKED TO CARRY' in x]
    if not lines:
        return 0, ''
    return int(re.search(r'LACKS (\d+) THING', lines[-1]).group(1)), lines[-1]


def by_bytes(run, name, locks):
    """By bytes, not by the dependency record: what the session `name` made (the files of its out folder that it was
    not given) and which of them lie in the set of the run or were given to one of `locks` (the tasks of the locks
    that go on): dict(made: their number, in_set: [files], in_locks: [files])."""
    import hashlib
    sha = lambda q: hashlib.sha256(q.read_bytes()).hexdigest()
    given = set((rj(run / 's' / name / 'attachments.json') or {}).values())
    out = run / 's' / name / 'work' / 'out'
    mine = {str(q.relative_to(out)): sha(q) for q in sorted(out.rglob('*')) if q.is_file() and '__pycache__' not in q.parts}
    mine = {k: h for k, h in mine.items() if h not in given}
    in_set = {sha(q) for q in (run / 'set').rglob('*') if q.is_file() and '__pycache__' not in q.parts}
    in_locks = {h for n in locks for h in (rj(run / 's' / n / 'attachments.json') or {}).values()}
    return dict(made=len(mine), in_set=sorted(k for k, h in mine.items() if h in in_set), in_locks=sorted(k for k, h in mine.items() if h in in_locks))


def record_path(g, roots, rid):
    """The shortest way the dependency record (its graph `g`) leads from `roots` to the result `rid`, link by link:
    ['shot:S1', 'lock:... [class, how the link is known]', ...]; [] when it leads there on no way."""
    seen, todo = {r: None for r in roots}, list(roots)
    while todo:
        x = todo.pop(0)
        for e in (g.current(x) or {}).get('from') or []:
            if e['id'] not in seen and g.current(e['id']):
                seen[e['id']] = (x, e.get('basis'))
                todo.append(e['id'])
    out, x = [], rid
    while x in seen and seen[x] is not None:
        out.append('%s [%s, %s]' % (x, g.current(x).get('class'), seen[x][1]))
        x = seen[x][0]
    return ([x] + out[::-1]) if out else []


def who_goes_on(run, deps, say=False):
    """Not asking an author whose result goes on would be a loosened check. For the round of a scene, held against
    the record's path and, independent of the record, against the files:
      - every author the round did not ask because its result does not go on (`shown_only`): the record calls its
        work `shown`; the film is not made of it on any way by programs alone (deps.material: not 0, not 2); it is
        the origin of nothing that goes on (deps.origins); and no file it made lies in the set of the run or was
        given to a lock that goes on;
      - every author the record has in view below the shots and of whom a file DOES lie in the set or was given to
        a lock that goes on was asked (as the author of a shot's module, or beside them);
      - the round's rows and the gate's rows say what the record called the work (`use`).
    Returns the number of authors not asked."""
    name = run.name
    re_, went, rec = st(run, '5-reopen'), going(run), rj(run / 'reopen' / 'gate.json') or {}
    tr = re_['trials'][-1]
    g = deps.graph(run)
    want = ['shot:' + sid for sid in sorted(went)]
    tiers = deps.material(g, want)
    up = deps.origins(g, want) if callable(getattr(deps, 'origins', None)) else {}
    locks = ['lock_' + re_['final'][sid]['version'] for sid in sorted(went)]
    others, mods, aside = tr.get('others') or {}, {'task:' + v for v in went.values()}, tr.get('shown_only') or []
    for rid in aside:
        by, way = by_bytes(run, rid[5:], locks), record_path(g, want, rid)
        if say:
            print('  not asked: %s | use %s | material tier %s | origin of %s | by bytes: %s | the record\'s way to it: %s'
                  % (rid, tr['use'].get(rid), tiers.get(rid), up.get(rid), json.dumps(by), ' <- '.join(way)), flush=True)
        assert tr['use'][rid] == 'shown' and tiers.get(rid) not in (0, 2) and rid not in up, (name, rid, tr['use'].get(rid), tiers.get(rid), up.get(rid))
        assert by['made'] and not by['in_set'] and not by['in_locks'], (name, 'a file of an author who was not asked lies in the set or in a lock that goes on', rid, by)
    for rid in sorted(tr['use']):
        by = by_bytes(run, rid[5:], locks) if rid.startswith('task:') else {}
        if by.get('in_set') or by.get('in_locks'):
            assert rid in others or rid in mods, (name, 'an author whose file goes on was not asked', rid, by, tr['use'][rid])
            if say:
                print('  asked: %s | use %s | kind %s | by bytes: %s' % (rid, tr['use'][rid], (others.get(rid) or {}).get('kind', 'the author of a shot'), json.dumps(by)), flush=True)
    for rid, o in others.items():
        assert o['use'] == tr['use'][rid] and o['use'] in ('film', 'gate', 'film?', 'origin'), (name, rid, o)
        assert o['kind'] == 'module' or o['use'] != 'origin' or o.get('origin_of'), (name, rid, o)
        # through WHAT the film is made of the work of an author asked in its own right: the record's own list where the module has it
        # (`ways`: the kind follows from it and from nothing else, and the files agree), else this stage's walk, and the row says so
        if o['use'] in ('film', 'film?') and callable(getattr(deps, 'ways', None)):
            ws, by = o.get('ways'), by_bytes(run, rid[5:], locks)
            assert isinstance(ws, list) and ws and 'kind_by' not in o, (name, 'the record says through what, and the row does not have it', rid, o)
            assert (o['kind'] == 'module') == all(w['kind'] == 'module' for w in ws) and (o['kind'] != 'module' or o['shots'] == sorted({w['shot'] for w in ws})), (name, rid, o)
            assert not [w for w in ws if w['kind'] == 'set'] or by['in_set'], (name, 'the record says the set took its work, and no file of it lies in the set', rid, ws, by)
            assert o['kind'] != 'module' or (by['in_locks'] and not by['in_set']), (name, 'asked as the author of a module only, and the files say otherwise', rid, ws, by)
            if say:
                print('  through what: %s | %s' % (rid, json.dumps(ws)), flush=True)
        elif o['use'] != 'origin' or tr['reading'] == 'walk':
            assert o.get('kind_by') == 'walk' and 'ways' not in o, (name, rid, o)
    for r in rec.get('listed') or []:
        assert r.get('use') == tr['use'].get(r['result']), (name, 'the gate\'s row does not say what the record called the work', r['result'], r.get('use'), tr['use'].get(r['result']))
    return len(aside)


def going(run):
    """{shot: the version the fix stage sent on}."""
    return {sid: f['version'] for sid, f in st(run, '5-fix')['shots'].items() if f.get('dir')}


def farm(run):
    return {g['sid']: g['version'] for g in rj(run / 'farm/plan.json')['groups']}


def round_tasks(t):
    """The tasks only a reopen round makes."""
    return sorted(n for n in t if n.startswith(('sim_re', 'simrun_re', 'reopencheck', 'reopenwatch', 'reask')) or (n.startswith('lock_') and n[-3:-1] == 're'))


def close_tasks(t):
    """The seats that are not a round's: asked of the new lock after a round was kept (Reopen.credit)."""
    return sorted(n for n in t if n.startswith('reopenclose'))


def seated(run, fid):
    """Every name a closing of this stage counts is a TASK OF THE RUN that ended, in the form the ledger's standard
    reads (checks/closing.py, where the tree has it; held here in every tree, so that no stand-in of these tests
    names a voter or a program's task that nothing started):
      - a closing that counts seats (`margin` with `asked`): every name in `closing.by` is a judging seat: its
        journal record RUN/tasks/<name>.json says `name` (that name), a session's `kind` (never "cmd"), `schema`
        and `answer`; its end record RUN/q/done/<name>.json says the same name, rc 0, not lost, no error, and the
        journal's `question`; the name is in no `sessions` map of a stage record (a session that made a version
        answers for nothing of it); and the answer rows (`evidence.votes`) are one for each name, each `cured`;
      - a closing on a rule's report (`reopen.credit: rule`, `margin: null`): every name in `closing.by` is a
        program's task, kind "cmd", with the same end record.
    Returns the names."""
    it, t = ledger(run)[fid], journal(run)
    cl, rule = it['closing'], (it.get('reopen') or {}).get('credit') == 'rule'
    names = list(cl['by'])
    assert names and len(set(names)) == len(names), (fid, 'a closing that names nobody, or one name twice', names)
    authors = {n for p in (run / 'stage').glob('*.json') for m in [(rj(p) or {}).get('sessions')] if isinstance(m, dict) for n in m}
    for n in names:
        j, end = t.get(n) or {}, (rj(run / 'q' / 'done' / (n + '.json')) if (run / 'q' / 'done' / (n + '.json')).is_file() else None) or {}
        assert j.get('name') == n, (fid, '%s is named by the closing and is no task of the run (RUN/tasks/%s.json)' % (n, n), j)
        assert end.get('name') == n and end.get('rc') == 0 and not end.get('lost') and not end.get('is_error') and end.get('question') == j.get('question'), \
            (fid, '%s did not end as a task that answered its question (RUN/q/done/%s.json)' % (n, n), end)
        if rule:
            assert j.get('kind') == 'cmd', (fid, '%s, under a rule\'s credit, is no program\'s task' % n, j.get('kind'))
        else:
            assert j.get('kind') and j['kind'] != 'cmd' and j.get('schema') and j.get('answer') and n not in authors, \
                (fid, '%s is counted as a seat and is no judging seat of the run' % n, {k: j.get(k) for k in ('kind', 'schema', 'answer')}, n in authors)
    if rule:
        assert cl['margin'] is None, (fid, 'a rule\'s closing counts no seat', cl['margin'])
    else:
        rows = it['evidence']['votes']
        assert cl['margin']['asked'] == len(names) == cl['margin']['for'] and [v['session'] for v in rows] == names and all(v['answer'] == 'cured' for v in rows), (fid, cl['margin'], rows)
    return names


def task_records(run, name, kind, question=None):
    """For a section in process, where no scheduler hands a task out: the two records that a task of the run which
    ended leaves, in the form the tree writes them (common/lib.py submit: RUN/tasks/<name>.json; node/agent.py
    publish: RUN/q/done/<name>.json). kind "cmd": a program's task. Any other kind: a judging seat, as lib._ask
    starts one (`schema`, `answer`). A name the section puts into a record that a closing may rest on gets these
    two records first: a voter or a program's task that nothing started is nobody."""
    now, q = time.time(), question or 'the question of ' + name
    seat = {} if kind == 'cmd' else dict(schema='schema.json', answer='answer.json')
    for p, rec in ((run / 'tasks' / (name + '.json'), dict(name=name, dir=str(run / 's' / name), question=q, kind=kind, ngpu=0, deadline=now + 60, hard=now + 90,
                                                             minutes=1, grace=30, born=now, **seat)),
                   (run / 'q' / 'done' / (name + '.json'), dict(name=name, question=q, node='in process', gpus=[], rc=0, start=now, end=now, kind=kind, tries=1,
                                                                 attempt=0, generation='work.1'))):
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(rec, indent=1))


CLOSINGS = ('closed_evidence', 'one_seat_check', 'closed_rule')      # the kinds by which the ledger's standard reads an item as closed on a record
READ = {}                                        # {run: the standard's rows}: read once per run


def standard(run, fid, want=None, never=None):
    """How the ledger's standard reads one item (checks/closing.py classify -> its kind), where the tree has the
    standard for an item of a kept round (closing.round_item): held against `want` (the kinds it may be) or
    `never` (the kinds it must not be). None in a tree without it: nothing is held there."""
    if want and set(want) <= set(CLOSINGS):          # held as closed: then on tasks of the run, whatever tree this is
        seated(run, fid)
    try:
        import closing
    except ImportError:
        return None
    if not hasattr(closing, 'round_item') or not hasattr(closing, 'classify'):
        return None
    if str(run) not in READ:
        READ[str(run)] = {r['id']: r for r in closing.classify(run)}
    row = READ[str(run)].get(fid) or {}
    kind = row.get('kind')
    assert want is None or kind in want, (fid, 'the ledger\'s standard reads it as %s, not as one of %s' % (kind, want), row)
    assert never is None or kind not in never, (fid, 'the ledger\'s standard reads it as %s' % kind, row)
    return kind


def credited(run, fid, how='seats', watch=False):
    """What must hold of a finding that a kept round's own seats saw cured, once seats that are not the round's
    have answered `cured` about the new lock: it waited (open by reopen, `reopen.credit: pending`, in the stage's
    record under `pending` and not under `cured`), and it is closed by the stage on the OUTSIDE answer, with the
    round's own answer kept beside it (`round_cure`). how: `seats` (the stage's own question, tasks reopenclose*)
    or `verify` (the answer the item carries about the new lock). watch: a finding the first question had closed,
    whose lock a round for another finding replaced (a note, not a repair). Returns the item.
    THE NUMBER: a cure is credited on at least two outside seats (reopen.first_number: max(2, closure_drop)), never on
    one; the closing says in words how many seats of which models answered, and where the stage asked them, every
    answer row says its seat and its model. The ledger's standard, where the tree has it, reads the closing as
    closed on evidence, never as a one-seat check."""
    led, re_, t = ledger(run), st(run, '5-reopen'), journal(run)
    it = led[fid]
    new = re_['shots'][it['shot']]['name']
    # (asserted before the closing is read: a finding whose cure was not credited fails here in words, not on a missing key)
    assert (it['state'], it['by']) == ('note' if watch else 'repair', 'reopen') and isinstance(it.get('closing'), dict) and isinstance(it.get('reopen_credit'), dict), \
        (fid, 'no cure was credited to it', it['state'], it['by'], ' '.join(str(it.get('why')).split())[:400])
    r, cure, c, cl, ev = it['reopen'], it['round_cure'], it['reopen_credit'], it['closing'], it['evidence']
    assert fid in re_['pending'] and fid not in re_['cured'], (fid, 'the stage\'s record does not say that it waited', re_['pending'], re_['cured'])
    assert [h for h in it['history'] if h.get('state') == 'open' and h.get('by') == 'reopen' and 'waits for one' in str(h.get('why'))], (fid, 'it never waited', it['history'])
    assert (it['state'], it['by'], it['after'], it['after_version']) == ('note' if watch else 'repair', 'reopen', 'cured', new) and it.get('open_reason') is None, (fid, it['state'], it['by'], it.get('after_version'))
    assert (r['decision'], r['outcome'], r['credit'], r['record']) == ('kept', 'cured', how, 'reopen/r%d/round.json' % r['round']) and bool(r.get('watch')) == watch, (fid, r)
    theirs = 'reopenwatch' if watch else 'reopencheck'
    assert cure['answer'] == 'cured' and cure['asked_of']['version'] == new and cure['by'] and all(x.startswith(theirs) and x in t for x in cure['by']), (fid, cure)
    assert cure['evidence']['record'] == r['record'] and [v['session'] for v in cure['evidence']['votes']] == cure['by'], (fid, cure['evidence'])
    assert cl['by'] and not set(cl['by']) & set(cure['by']) and cl['by'] == c['by'] and cl['asked_of']['version'] == new == c['version'] and cl['answer'] == 'cured', (fid, cl, c)
    assert cl['margin'] == {'asked': len(cl['by']), 'for': len(cl['by']), 'against': 0, 'flip': 1} and cl['asked_of']['proof'] == re_['shots'][it['shot']]['proof'], (fid, cl)
    assert cl['asked_of']['pin'] == rj(run / 's' / ('lock_' + new) / 'work/out/check/check.json')['blend_sha256'], (fid, 'the closing does not name the file that was asked', cl['asked_of'])
    assert (c['how'], c['outcome'], c['round'], c['shown']['trial']) == (how, 'cured', r['round'], new) and ev['round'] == dict(record=r['record'], votes=cure['evidence']['votes']), (fid, c, ev)
    assert (rj(run / 'reopen/restated.json')['result'].get('credit') or {}).get(fid) == c, (fid, 'the record of the step does not hold the answer')
    assert len(cl['by']) >= c['need'] >= 2 and len(set(cl['by'])) == len(cl['by']), (fid, 'a cure was credited on fewer outside seats than the number', cl['by'], c.get('need'))
    assert 'seats_said' in cl and 'seats_said' in ev, (fid, 'the closing of a credit does not say how many seats of which models (closing.seats_said)', sorted(cl), sorted(ev))
    assert cl['seats_said'] == ev['seats_said'] == c['seats_said'] and c['seats_said'] in it['why'], (fid, 'the closing does not say how many seats of which models', cl.get('seats_said'), it['why'])
    assert fid not in json.dumps((rj(run / 'film/delivery.json') or {}).get('lacks', {})), (fid, 'closed, and the film lacks it')
    if how == 'seats':
        mine = close_tasks(t)
        assert cl['by'] == [v['session'] for v in c['seats']] and set(cl['by']) <= set(mine) and all(v['answer'] == 'cured' for v in c['seats']), (fid, c['seats'], mine)
        assert all(v.get('seat') and v.get('model') for v in c['seats']) and [v['seat'] for v in c['seats']][len(c['seats']) - len(c['added']):] == c['added'], (fid, 'every answer row says its seat and its model', c['seats'])
        assert len({(run / 's' / x / 'PROMPT.md').read_text() for x in cl['by']}) == 1, (fid, 'the outside seats were not asked the same question')
        assert c['question_says_a_cure_was_tried'] is False and 'new sessions' in c['sessions'] and all(x in c['sessions'] for x in cure['by']), (fid, c['sessions'])
        assert c['shown']['original'] and c['shown']['original'] != new and c['record'] == 'reopen/restated.json' and c['clock'] is False, (fid, c)
        assert max(t[x]['born'] for x in cure['by']) <= min(t[x]['born'] for x in cl['by']), (fid, 'a seat that is not the round\'s was asked before the round\'s seats')
        text = (run / 's' / cl['by'][0] / 'PROMPT.md').read_text()
        assert c['question'] in text and it['text'] in text and new in text and c['shown']['original'] in text, (fid, text[-700:])
        assert 'to cure' not in text and 'was changed' not in text and 'Is the finding still there in the trial view?' not in text, (fid, 'the question says that a cure was tried', text[-700:])
        assert ev['record'] == 'reopen/restated.json' and [v['session'] for v in ev['votes']] == cl['by'] and ev['lock'] == new, (fid, ev)
    else:
        assert cl['by'] == [v['name'] for v in it['verify']['votes']] and it['verify']['version'] == new and it['verify']['outcome'] == 'cured', (fid, it['verify'])
        assert cl['asked_of']['pin'] == it['verify']['pin'] and c['record'] == 'verify' and not close_tasks(t), (fid, cl['asked_of'], close_tasks(t))
        assert sorted(cl['by']) == sorted(str(v['name']) for v in it['verify']['votes']) and len(set(cl['by'])) == len(cl['by']), (fid, 'the closing does not name exactly the seats of `verify`')
        # the answer rows are the votes of that record restated, one for each and none more, each saying cured; `evidence.record` says where they are from
        assert ev['votes'] == [dict(session=str(v['name']), answer=v['outcome']) for v in it['verify']['votes']] == c['seats'] and ev['record'] == 'verify', (fid, ev['votes'], it['verify']['votes'])
        assert all(v['answer'] == 'cured' for v in ev['votes']) and [v['session'] for v in ev['votes']] == cl['by'], (fid, ev['votes'])
    seated(run, fid)                             # every name of the closing is a seat of the run that answered, in every tree
    if not watch:                                # (a repair by this stage; the standard reads a note by its own rules)
        standard(run, fid, want=('closed_evidence',))      # (two outside seats or more: never a one-seat check)
    return it


def uncredited(run, fid, outcome, cls, how='seats'):
    """What must hold of a finding that a kept round's own seats saw cured and that no seat outside the round saw
    cured on the new lock: the round stays kept, the finding is LEFT by the stage with the reason, nothing closes
    it, and the film's delivery record and the scene's last line say it. Returns the item."""
    led, re_ = ledger(run), st(run, '5-reopen')
    it = led[fid]
    new = re_['shots'][it['shot']]['name']
    r, c = it['reopen'], it['reopen_credit']
    assert fid in re_['pending'] and fid not in re_['cured'] and [x for x in re_['trials'] if x['kept']], (fid, re_['pending'], re_['cured'])
    assert (it['state'], it['by'], it['after_version']) == ('left', 'reopen', new) and 'closing' not in it and it['after'] != 'cured', (fid, it['state'], it['by'], sorted(it))
    assert it['open_reason']['class'] == cls and it['open_reason']['detail'] == it['why'] and 'the cure is not credited' in it['why'] and new in it['why'], (fid, it['open_reason'])
    assert (r['decision'], r['outcome'], r['credit']) == ('kept', 'cured', 'none') and it['round_cure']['answer'] == 'cured', (fid, r)
    assert (c['how'], c['outcome'], c['version']) == (how, outcome, new), (fid, c)
    told = rj(run / 'film/delivery.json')['lacks']['closure']
    assert fid in json.dumps(told) and 'the cure is not credited' in json.dumps(told) and last_line(run)[0] >= 1, (fid, told, last_line(run))
    assert it['round_cure']['by'], (fid, 'left again, and the round\'s own answer does not say who gave it', it['round_cure'])
    standard(run, fid, never=CLOSINGS)
    return it


def untouched(run):
    """The data of a run in which no round was kept is the data stage 2 chose, byte for byte, in every place."""
    first = st(run, '2-build')['data']
    choice = rj(run / 'data/choice.json')
    assert choice == first and 'version' not in choice and 'history' not in choice, sorted(choice)
    assert not (run / 'data/versions').exists(), 'a version was put aside though no round was kept'
    pin = first['pin']
    assert simlane.pinmap(run / 'data/chosen') == pin == simlane.pinmap(run / 'hand') == simlane.pinmap(run / 'set') == simlane.pinned(run)
    return pin


def clock(run):
    """{stage: its seconds}, for the log of a test."""
    return {p.stem: round(rj(p)['_end'] - rj(p)['_start']) for p in sorted((run / 'stage').glob('*.json')) if '_end' in rj(p)}


def chain(run, config, kills, case=''):
    """A scene that is killed at each of `kills` in turn and started again. Returns [(kill, exit code, output, the tasks of a round and
    of the seats asked after it, with the time each was handed out)]; the scene is not run to its end."""
    out = []
    for kill in kills:
        rc, text = scene(run, config, kill=kill, case=case)
        t = journal(run)
        out.append((kill, rc, text, {n: t[n]['born'] for n in round_tasks(t) + close_tasks(t)}))
    return out
