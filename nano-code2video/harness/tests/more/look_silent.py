# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The look at the motion before it is fixed (config `motion_look`): a seat of the FIRST look that leaves no answer
is not a seat that found nothing. Stand-in sessions and seats; the views of the look are real (_look_plug.py; its
`quiet`: a seat that fails and leaves no answer, the second time it is asked as the first).

1. A look that every seat answered and that finds nothing, mode `report`, both stations: the report is the text it
   was before a silent seat was told apart, the log's line counts the seats, the record has no `no_answer`. Their
   digests are printed (ALL-ANSWERED ...), so that two trees can be laid side by side.
2. The same scene with silent seats. At the plan one seat of two is silent and the other names a finding; at the
   data both are silent. The record names the silent seats and the shots nobody judged; the log's line says how
   many answered of how many were asked; the report says so too and does not say that the seats found nothing; the
   review block of the data that was chosen carries the same names.
3. The same rules without a scene: unanswered(), heard_from(), collect() and the text of the report."""
import hashlib
import json

import _look as L
from _look import rj

import motionlook  # noqa: E402

base = L.root('look_silent')
print(base, flush=True)
NOTHING = 'The seats and the program found nothing to change in the motion.'
config = dict(L.BASE, motion_look='report', motion_look_at=['plan', 'data'])


def line(run, station):
    """The look's own line in the scheduler's log, without the clock in front of it."""
    hits = [x[x.index('motion look at station'):] for x in (run / 'sched.log').read_text().splitlines() if 'motion look at station %s:' % station in x]
    assert len(hits) == 1, (station, hits)
    return hits[0]


def report(run, station):
    return (run / 'motionlook' / station / 'REPORT.md').read_text()


def digest(x):
    return hashlib.sha256(x if isinstance(x, bytes) else json.dumps(x, sort_keys=True).encode()).hexdigest()[:16]


def less(x, drop=('seconds',)):
    """A record without the times it took."""
    if isinstance(x, dict):
        return {k: less(v, drop) for k, v in x.items() if k not in drop}
    return [less(v, drop) for v in x] if isinstance(x, list) else x


# ---------------------------------------------------------------- 1. every seat answered: as before
run = base / 'all'
L.killed(run, config, {}, 'before_3-look')
for st, seats in (('plan', ['mlook_plan_S1_codex', 'mlook_plan_S2_codex']), ('data', ['mlook_sim_a_S1_codex', 'mlook_sim_a_S2_codex'])):
    rec = L.record(run, st)
    assert sorted(rec['seats']) == seats and all(isinstance(s['answer'], dict) and s['answer'] for s in rec['seats'].values()), rec['seats']
    assert rec['findings'] == [] and rec['again'] == [] and rec['said_no'] == [] and 'no_answer' not in rec and rec.get('not_judged') is None, rec
    head = motionlook.OPEN_TEXT[st]
    want = '# A look at the motion before it is fixed (station %s)\n\n%s\n\n%s\n' % (st, head[0].upper() + head[1:], NOTHING)
    assert report(run, st) == want, report(run, st)
    assert line(run, st) == 'motion look at station %s: 0 finding(s) from 2 seat(s) and the program: none' % st, line(run, st)
    print('ALL-ANSWERED %s report %s log %s record %s record-less-seconds %s keys %s' % (
        st, digest(report(run, st).encode()), digest(line(run, st).encode()),
        digest({k: rec[k] for k in ('seats', 'findings', 'again', 'said_no')}), digest(less(rec)), ','.join(sorted(rec))), flush=True)
assert 'no_answer' not in rj(run / 'data/choice.json')['look']
print('1 ok: a look that every seat answered', flush=True)

# ---------------------------------------------------------------- 2. silent seats on the first look
run = base / 'quiet'
plug = dict(findings=dict(plan=[L.PLAN_FINDING]), quiet=dict(plan=['mlook_plan_S2_codex'], data=['mlook_sim_a_S1_codex', 'mlook_sim_a_S2_codex']))
L.killed(run, config, plug, 'before_3-look')
tasks = L.tasks(run)
assert all(n + 'r' in tasks for n in ('mlook_plan_S2_codex', 'mlook_sim_a_S1_codex', 'mlook_sim_a_S2_codex')) and 'mlook_plan_S1_codexr' not in tasks, \
    sorted(n for n in tasks if n.startswith('mlook_'))                               # a silent seat was asked twice, the one that answered once
plan, data = L.record(run, 'plan'), L.record(run, 'data')
# the record: who was asked, who did not answer, which shot nobody judged
assert plan['seats']['mlook_plan_S2_codex']['answer'] is None and isinstance(plan['seats']['mlook_plan_S1_codex']['answer'], dict), plan['seats']
assert all(s['answer'] is None for s in data['seats'].values()) and sorted(data['seats']) == ['mlook_sim_a_S1_codex', 'mlook_sim_a_S2_codex'], data['seats']
assert plan.get('no_answer') == dict(seats=['mlook_plan_S2_codex'], not_judged=['S2']), ('the record of the plan', plan.get('no_answer'))
assert data.get('no_answer') == dict(seats=['mlook_sim_a_S1_codex', 'mlook_sim_a_S2_codex'], not_judged=['S1', 'S2']), ('the record of the data', data.get('no_answer'))
assert [(r['shot'], r['raised_by'], r['owner']) for r in plan['findings']] == [('S1', ['mlook_plan_S1_codex'], 'plan')], plan['findings']
assert data['findings'] == [] and data['again'] == [] and data['said_no'] == [] and plan.get('not_judged') is None and data.get('not_judged') is None, data
assert rj(run / 'data/choice.json')['look'].get('no_answer') == data['no_answer'], rj(run / 'data/choice.json')['look']
# the log's line: how many answered of how many were asked
assert line(run, 'plan').startswith('motion look at station plan: 1 finding(s) from 1 of the 2 seat(s) that were asked (no answer from mlook_plan_S2_codex; '
                                    'viewed, not judged: S2) and the program: plan1 BASE_bob (plan)'), ('the log of the plan', line(run, 'plan'))
assert line(run, 'data') == ('motion look at station data: 0 finding(s) from 0 of the 2 seat(s) that were asked (no answer from mlook_sim_a_S1_codex, '
                             'mlook_sim_a_S2_codex; viewed, not judged: S1, S2) and the program: none'), ('the log of the data', line(run, 'data'))
# the report's words
text = report(run, 'plan')
assert '1 of the 2 seat(s) that were asked left no answer (mlook_plan_S2_codex): what follows is not their word. Viewed, not judged: shot S2.\n' in text, ('the report of the plan', text)
assert '## plan1  BASE_bob, shot S1' in text and 'found nothing to change' not in text, ('the report of the plan', text)
text = report(run, 'data')
head = motionlook.OPEN_TEXT['data']
assert text == ('# A look at the motion before it is fixed (station data)\n\n%s\n\n'
                '2 of the 2 seat(s) that were asked left no answer (mlook_sim_a_S1_codex, mlook_sim_a_S2_codex): no seat judged this look. '
                'Viewed, not judged: shots S1 and S2.\n\n'
                'The program found nothing to change in the motion by its own numbers; no seat said so.\n' % (head[0].upper() + head[1:])), ('the report of the data', text)
assert NOTHING not in text and 'seats' not in text.split('\n')[-2].replace('no seat said so', ''), ('the report of the data', text)
print('2 ok: a seat without an answer is not a seat without a finding', flush=True)

# ---------------------------------------------------------------- 3. the same rules without a scene
EMPTY = dict(findings=[], motion_reads='yes')


def asked(**answers):
    return {'mlook_sim_a_%s_codex' % sid: (sid, 'codex', a) for sid, a in answers.items()}


def said(answers):
    """The report of a look at the data that found nothing: its lines below the head."""
    look = motionlook.Look.__new__(motionlook.Look)
    quiet = motionlook.unanswered(answers)
    look.station = 'data'
    look.rec = dict(seats={n: dict(shot=sid, model=m, answer=a) for n, (sid, m, a) in answers.items()}, **({'no_answer': quiet} if quiet['seats'] else {}))
    return look.text([], {}).split('\n')[4:]


both, one, none = asked(S1=EMPTY, S2=EMPTY), asked(S1=EMPTY, S2=None), asked(S1=None, S2=None)
pair = {'mlook_sim_a_S1_codex': ('S1', 'codex', None), 'mlook_sim_a_S1_claude': ('S1', 'claude', EMPTY), 'mlook_sim_a_S2_codex': ('S2', 'codex', EMPTY)}
for answers, quiet, heard, lines in (
        (both, dict(seats=[], not_judged=[]), '2 seat(s)', [NOTHING]),
        (one, dict(seats=['mlook_sim_a_S2_codex'], not_judged=['S2']), '1 of the 2 seat(s) that were asked (no answer from mlook_sim_a_S2_codex; viewed, not judged: S2)',
         ['1 of the 2 seat(s) that were asked left no answer (mlook_sim_a_S2_codex): what follows is not their word. Viewed, not judged: shot S2.', '',
          'The seats that answered and the program found nothing to change in the motion.']),
        (none, dict(seats=['mlook_sim_a_S1_codex', 'mlook_sim_a_S2_codex'], not_judged=['S1', 'S2']),
         '0 of the 2 seat(s) that were asked (no answer from mlook_sim_a_S1_codex, mlook_sim_a_S2_codex; viewed, not judged: S1, S2)',
         ['2 of the 2 seat(s) that were asked left no answer (mlook_sim_a_S1_codex, mlook_sim_a_S2_codex): no seat judged this look. Viewed, not judged: shots S1 and S2.', '',
          'The program found nothing to change in the motion by its own numbers; no seat said so.']),
        (pair, dict(seats=['mlook_sim_a_S1_codex'], not_judged=[]), '2 of the 3 seat(s) that were asked (no answer from mlook_sim_a_S1_codex)',   # the shot's other seat judged it
         ['1 of the 3 seat(s) that were asked left no answer (mlook_sim_a_S1_codex): what follows is not their word.', '',
          'The seats that answered and the program found nothing to change in the motion.']),
        (asked(S1={}), dict(seats=['mlook_sim_a_S1_codex'], not_judged=['S1']), '0 of the 1 seat(s) that were asked (no answer from mlook_sim_a_S1_codex; viewed, not judged: S1)',
         ['1 of the 1 seat(s) that were asked left no answer (mlook_sim_a_S1_codex): no seat judged this look. Viewed, not judged: shot S1.', '',
          'The program found nothing to change in the motion by its own numbers; no seat said so.'])):
    assert motionlook.unanswered(answers) == quiet, (answers, motionlook.unanswered(answers))
    assert motionlook.heard_from(answers, quiet) == heard, (answers, motionlook.heard_from(answers, quiet))
    assert motionlook.collect('data', {}, answers) == ([], [], quiet), (answers, motionlook.collect('data', {}, answers))
    assert said(answers) == lines, (answers, said(answers))
print('3 ok: the rules without a scene', flush=True)
print('look_silent ok')
