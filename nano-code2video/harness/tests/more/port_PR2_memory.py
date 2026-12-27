# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The scheduler's side of one local machine: the seconds of a frame, and a render that does not fit the memory of
its GPU (common/lib.py machine_facts, frame_stretch, submit, short, wait, MemoryShort; sched.py: the config at its
start, farm_refused, farm_samples, ways_on). No GPU here: the machine's facts and the records are written by the
test; what a real card does is measured in jobs on GPU nodes.

0. A run without a stamp: a failed task whose record carries the receipt `gpu_memory_short` is a failed task, as
   it was. Nothing is put aside and nothing is raised.
1. Seconds, on a machine whose GPU needs twice the time of the reference card for one sample (`factor` 2.0, the
   site's `local.frame_seconds` left at "stretched"). A code task with a GPU gets twice its minutes; a code task
   without a GPU and a model session keep theirs. The scheduler multiplies `budget`, `view_s` and `reel_min` and
   no other key, and writes what was asked and what is in force to RUN/frame_seconds.json. With "reference" the
   seconds stay and the file says so. A machine whose speed was not measured stops the scheduler with the reason:
   it never renders as if the factor were 1. What a session is told of the machine is this machine, in
   AGENTS.md and in CLAUDE.md alike (a Claude session reads the second); a run without a stamp has the kit's
   text in both.
2. Samples (farm_samples). The stage's record says what the frames reached of the samples they asked for. The
   frames their time limit ended are a fact of the delivery (`samples_reached`) in every mode, with one line of
   the log: the reference card ends frames by their limit too. They are a loss (`lacks.samples`, counted by the
   scene's last line) only on measured ground: "reference" on a card measured slower than the reference, or not
   measured at all (every such frame); "reference" on a card as fast as the reference, the frames that shared the
   card with another compute program; "stretched", the frames the worker rendered once more because the card
   was not as it was measured and whose longer limit ended them again. On a free, measured card "stretched"
   tells no loss, and neither does "reference" on a card as fast as the reference. A frame the second render
   brought to its samples is no loss. A frame that stopped early by itself (adaptive sampling) is not counted
   as cut. Sentence and fact go when a later farm has no such frame.
3. A code task that did not fit its GPU (lib.wait). The record with the receipt raises MemoryShort: one sentence
   with the task, the card, its size, what was free and what other programs held, and the render's own words;
   two ways on; the task's record and journal are put aside so that it is handed out anew with its whole time.
   The scene's marker (gate.block) carries the kind, the numbers and the task. Another failure is a failed task.
4. The farm (farm_refused). While a card of the machine still works, nothing. Once every card has ended its work
   on the farm: memory short on one of them makes the scene wait with the numbers and the frames kept; any other
   reason ends the farm with the reasons. Old files of an earlier farm do not count.

Part 0 is the test itself: the fixture's folder as a run without a stamp, under the site file of a local machine.
Parts 1 to 4 are a child of this test (`python3 THIS TREE local`; tests/more/_port_PR2.py, child_of): a process, a
fixture and a run folder of its own, so that no folder that was run without a stamp is made local afterwards.
How the local run of the child is made: by pool/mkrun.py itself (tests/more/_port_PR2.py, made_local), on the
child's own fixture's run folder, before anything asks for its stamp; the other runs of the pool (`other()`)
are made by mkrun too, each in a new folder, and get the facts their row is about from the test, under the site file of a local machine. Its stamp is
mkrun's where this tree's mkrun writes one, else siteconf.stamp() of the config mkrun wrote; the test writes no
key into the config. Which of the two it is is ASSERTED by the helper (stamp_by: where this
tree's mkrun.py names the stamp it writes, the test lays none); the line "the run ..." says it."""
import json
import os
import sys
import time
from pathlib import Path

for k in ('PILOT_FAKE', 'PILOT_TEST_GPUS'):
    os.environ.pop(k, None)
tree = Path(sys.argv[1]).resolve()
LOCAL = sys.argv[2:3] == ['local']                  # the child of this test: parts 1 to 4, in a process, on a fixture and a run of its own
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _port_PR2 as P  # noqa: E402
P.local_site(tree, gpus=[0])
sys.path.insert(0, str(tree / 'tests' / 'core'))
from fixture import *  # noqa: E402,F401,F403
import c2vtree  # noqa: E402,F401
import gate  # noqa: E402
import hold  # noqa: E402
import siteconf  # noqa: E402
import machine  # noqa: E402
import simlane  # noqa: E402

lib.pace = lambda *a, **k: None
RECEIPT = dict(step='task', limit=machine.WORD, measured=300.0, allowed=24564.0, unit='MiB', said='Error: Out of memory in CUDA queue enqueue (integrator_shade_surface)')
MEM = dict(total_mb=24564, peak_mb=24400, free_mb=300, card='TEST CARD 24GB', alone=True)


def hidden(folder):
    return sorted(n for n in os.listdir(folder) if n.startswith('.short.'))


def ran(name, **rec):
    """A node took the task from the queue, ran it and reported this."""
    for pre in ('g_', 'c_'):
        (run / 'q/todo' / (pre + name + '.json')).unlink(missing_ok=True)
    return record(run / 's' / name, **rec)


kit_text = (lib.KIT / 'AGENTS.md').read_text()
if not LOCAL:
    # ---- 0. no stamp: as it was
    lib.code_task('plain', [], 'true', ngpu=1, minutes=10)
    assert lib.read_json(run / 'tasks/plain.json')['minutes'] == 10 and not (run / 'machine.json').exists()
    ran('plain', rc=1, failure=RECEIPT, gpu_mem=MEM)
    got = lib.wait(['plain'])
    assert got['plain']['rc'] == 1 and (run / 'q/done/plain.json').exists() and not hidden(run / 'q/done') and not hidden(run / 'tasks'), got
    assert (run / 's/plain/work/AGENTS.md').read_text() == kit_text + simlane.agents(lib.KIT), 'a run without a stamp gets the kit\'s text as it is'
    assert (run / 's/plain/work/CLAUDE.md').read_text() == kit_text + simlane.agents(lib.KIT), 'a run without a stamp: CLAUDE.md is the kit\'s text as it is'
    assert siteconf.site().backend == 'local' and not (run / 'stamp.json').exists() and not hold.local_run(run)
    print('0 ok: under the site file of a local machine, without a stamp a failed task is a failed task and a task gets the kit\'s text as it is', flush=True)

    # ---- 1 to 4. in a child of this test: a process, a fixture and a run folder of its own (tests/more/_port_PR2.py, child_of)
    P.child_of(__file__, tree, 'port_PR2_memory: parts 1 to 4 ok (the child)')
    print('port_PR2_memory ok')
    sys.exit(0)

# ---- 1. seconds (from here on: the child, whose run is a run of one local machine from its first moment, as pool/mkrun.py makes one)
MADE = P.made_local(tree, run, pinned=True)
print('1: the run of this child is ' + MADE, flush=True)
machine.write(root, P.facts(1, factor=2.0))
assert lib.frame_stretch() == 2.0 and machine.read(run) == machine.read(root)
lib.code_task('gpu', [], 'true', ngpu=1, minutes=10)
lib.code_task('cpu', [], 'true', ngpu=0, minutes=10)
d = lib.new_session('sess', 'a prompt', 'author', pool=None)
lib.submit('sess', d, kind='claude', ngpu=1, minutes=10)
t = {n: lib.read_json(run / 'tasks' / (n + '.json')) for n in ('gpu', 'cpu', 'sess')}
assert (t['gpu']['minutes'], t['cpu']['minutes'], t['sess']['minutes']) == (20, 10, 10), t
assert abs(t['gpu']['deadline'] - t['gpu']['born'] - 1200) < 1 and abs(t['sess']['deadline'] - t['sess']['born'] - 600) < 1
told = (d / 'work' / 'AGENTS.md').read_text()
assert told == machine.told(kit_text, machine.read(run)) + simlane.agents(lib.KIT) and told != kit_text + simlane.agents(lib.KIT)
# a Claude session reads CLAUDE.md, not AGENTS.md: the two are one text, also on a local machine
assert (d / 'work' / 'CLAUDE.md').read_text() == told, 'CLAUDE.md of a local session is not the text that was made true of its machine (AGENTS.md is)'
assert (run / 's/gpu/work/CLAUDE.md').read_text() == (run / 's/gpu/work/AGENTS.md').read_text() == told, 'a code task of a local run: the same text in both'

s = module('sched')
asked = dict(budget=dict(wide=80, medium=90, close=150), view_s=1, reel_min=12)
force = dict(budget=dict(wide=160, medium=180, close=300), view_s=2, reel_min=24)
# loading the scheduler asks for no stamp and changes nothing: its start does it (main(), behind lib.init: local_start())
assert {k: s.CFG[k] for k in asked} == asked and not (run / 'frame_seconds.json').exists(), 'the scheduler stretched its config when it was loaded, before its start'
held = s.CFG
assert s.local_start() is None
assert s.CFG is held and s.FLOOR.cfg is held and s.MEDIUM.cfg is held, 'what was made from the config when the scheduler was loaded holds another dict than the one in force'
assert {k: s.CFG[k] for k in asked} == force, {k: s.CFG[k] for k in asked}
assert (s.CFG['lead_min'], s.CFG['lock_min'], s.CFG['frames'], s.CFG['shot_min']) == (17, 16, 9, 22), 'only the seconds of rendering are stretched'
assert lib.read_json(run / 'frame_seconds.json') == dict(mode='stretched', factor=2.0, asked=asked, in_force=force)
keep = (lib.C.RUN, lib.C.S, lib.C.Q)


def other(name, facts):
    """Another run of this pool, made on a machine with these facts: (its folder, the scheduler after its start's
    step for a local run, or the error that step ended with)."""
    r = root / name
    for sub in ('q/done', 'q/run', 'q/todo', 's', 'hand', 'lease', 'tasks', 'stage', 'set', 'reports'):
        (r / sub).mkdir(parents=True)
    write(r / 'config.json', dict(res=[256, 144], frames=9, fable=False, view_s=1))
    P.made_local(tree, r)                           # (made by pool/mkrun.py as the run above; mkrun gives it the facts of the pool)
    machine.write(r, facts)                         # the facts of the machine it was made on are this row's subject: written by the test
    try:
        s = module('sched', r)
        assert not (r / 'frame_seconds.json').exists() and s.local_start() is None
        return r, s
    except machine.MachineError as exc:
        return r, exc
    finally:
        lib.C.RUN, lib.C.S, lib.C.Q = keep


r2, s2 = other('ref', P.facts(1, factor=2.0, mode='reference'))
assert {k: s2.CFG[k] for k in asked} == asked and lib.read_json(r2 / 'frame_seconds.json') == dict(mode='reference', factor=2.0, asked=asked, in_force=asked)
r3, err = other('unmeasured', P.facts(1, factor=None))
assert isinstance(err, machine.MachineError) and 'was not measured against the reference card' in str(err) and not (r3 / 'frame_seconds.json').exists(), err
r4, s4 = other('same', P.facts(1, factor=1.0))
assert {k: s4.CFG[k] for k in asked} == asked and lib.read_json(r4 / 'frame_seconds.json')['factor'] == 1.0
print('1 ok: the seconds of a frame are stretched by the measured factor, or kept and said', flush=True)


# ---- 2. samples
def frame(i, shot, reached, seconds, limit=100.0, samples=2048, **more):
    return dict(frame=1000 + i, shot=shot, samples=samples, samples_reached=reached, time_limit_s=limit, render_s=seconds, wid='w', node='n', **more)


def tried(i, shot, first, reached, seconds, ground, by, limit=100.0, others=0):
    """A frame the worker rendered twice (node/pworker.py again()): the first render reached `first` samples in its
    limit; the second, with the limit times `by`, reached `reached` in `seconds`."""
    return frame(i, shot, reached, limit + 0.4 + seconds + 0.3, limit * by, try_s=seconds, others=others,
                 first_try=dict(samples_reached=first, time_limit_s=limit, try_s=limit + 0.4, others=others, ground=ground, by=by, most=4.0))


def farm(pub, **facts):
    """The farm's last word on these records, on a machine with these facts: (the stage's record, the row
    `lacks.samples` or None, the fact `samples_reached` or None, the scheduler's log lines, the scene's last line)."""
    if facts:
        machine.write(run, P.facts(1, **facts))
    said, end = [], []
    s.log = lambda *a: said.append(' '.join(str(x) for x in a))
    got = s.farm_samples(pub)['samples_reached']
    d = lib.read_json(run / 'film' / 'delivery.json') or {}
    assert s.deliver.last(0, lambda *a: end.append(' '.join(str(x) for x in a))) == 0
    return got, (d.get('lacks') or {}).get('samples'), d.get('samples_reached'), said, [x for x in end if 'LACKS' in x]


CARD = machine.REFERENCE['card']
plain = [frame(1, 'S1', 2048, 60.0), frame(2, 'S1', 900, 100.4), frame(3, 'S2', 1200, 101.0), frame(4, 'S2', 700, 40.0),
         dict(frame=1005, shot='S2', samples=2048, render_s=50.0, wid='w', node='n')]
alone = [dict(x, try_s=x['render_s'] - 0.2, others=0) if 'samples_reached' in x else x for x in plain]      # as the worker writes them now
# a. "stretched" on a free, measured card: the limit ended two frames, as it does on the reference card. A fact, no loss.
for pub in (plain, alone):
    got, row, fact, said, end = farm(pub, factor=2.0, free=True)
    assert (got['frame_seconds'], got['factor'], got['measured_free'], got['frames'], got['frames_with_count'], got['ended_by_time_limit'], got['least']) \
        == ('stretched', 2.0, True, 5, 4, 2, [900, 2048]), got
    assert (got['with_another_program'], got['rendered_twice'], got['made_good'], got['lost'], got['ground']) == (0, 0, 0, 0, None), got
    assert got['by_shot'] == dict(S1=dict(asked=2048, least=900, mean=1474.0, ended_by_time_limit=1), S2=dict(asked=2048, least=700, mean=950.0, ended_by_time_limit=1)), got
    assert row is None and end == [] and fact == got, 'on a free, measured card a frame its limit ended is a fact and no loss: %r %r' % (row, end)
    assert 'The reference card (%s) ends frames by their time limit too' % CARD in got['note'] and 'not by itself a loss' in got['note'] \
        and '"stretched" a frame had 2.0 times its seconds, the factor measured on a free card' in got['note'], got['note']
    assert len(said) == 1 and said[0].startswith('2 of the 5 frames were ended by their time limit, the least with 900 of 2048 samples') \
        and 'stretched, factor 2.0, measured on a free card' in said[0] and said[0].endswith('a fact, no loss'), said
got = farm(plain, factor=2.0)[0]
assert got['measured_free'] is None and 'the driver did not say whether it was free' in got['note'], 'facts of before the measure said it: not known, not "free"'
# b. "stretched", the card not as it was measured: the worker rendered three frames once more. One reached its samples
#    (made good, no loss); two were ended by the longer limit again: the loss, with its ground and its numbers.
busy = [frame(1, 'S1', 2048, 60.0, try_s=59.8, others=1), tried(2, 'S1', 900, 2048, 180.0, ['program'], 2.5031, others=1),
        tried(3, 'S2', 400, 1500, 400.2, ['measure', 'program'], 4.0, others=1), tried(4, 'S2', 800, 1900, 281.9, ['measure'], 2.816),
        frame(5, 'S2', 1000, 100.3, try_s=100.1, others=0)]
got, row, fact, said, end = farm(busy, factor=2.0, free=False)
assert (got['ended_by_time_limit'], got['least'], got['with_another_program'], got['rendered_twice'], got['made_good'], got['lost'], got['ground']) \
    == (3, [1000, 2048], 1, 3, 1, 2, 'again'), got
assert row['what'] == '2 of the 5 frames of the film were ended by their time limit twice, on a card that was not as it was measured' \
    and (row['frames'], row['least'], row['ground']) == (2, [1500, 2048], 'again'), row
for words in ('The least such a frame reached: 1500 of 2048 samples', '"stretched" (factor 2.0)', 'the card was in use by another program while it was measured (2 frames)',
              'another compute program was on the card when 1 of them rendered', 'rendered once more', '(4 times at most)', 'the limit ended it again',
              'may have fewer samples than the reference card (%s) gives' % CARD):
    assert words in row['why'], (words, row['why'])
assert 'measured on a card that another program used then' in got['note'] and fact == got
assert len(end) == 1 and 'THIS SCENE LACKS 1 THING IT WAS ASKED TO CARRY' in end[0] and row['what'] in end[0] and '1500 of 2048 samples' in end[0], end
assert len(said) == 1 and '3 of the 5 frames were ended by their time limit, the least with 1000 of 2048' in said[0] and '1 of them with another compute program on the card' in said[0] \
    and '3 frames were rendered once more and 1 of those reached their samples' in said[0] and 'a LOSS of the film, `lacks.samples` (2 frames, ground `again`)' in said[0], said
#    (frame 5 was ended by its limit with nobody else on the card, on a card whose measure is the ground: the worker tries
#    such a frame; a record without `first_try` is a frame no ground was seen for, and it is in the fact alone)
only = [tried(2, 'S1', 900, 1400, 250.5, ['program'], 2.5031, others=1), frame(3, 'S1', 2048, 50.0, try_s=49.0, others=0)]
got, row, fact, said, end = farm(only, factor=1.0, free=True)
assert got['lost'] == 1 and 'another compute program was on the card when they rendered' in row['why'] and 'while it was measured' not in row['why'], row
good = [tried(2, 'S1', 900, 2048, 180.0, ['program'], 2.5031, others=1), frame(3, 'S1', 2048, 50.0, try_s=49.0, others=0)]
got, row, fact, said, end = farm(good)
assert row is None and end == [] and (got['ended_by_time_limit'], got['least'], got['rendered_twice'], got['made_good'], got['lost']) == (0, None, 1, 1, 0) and fact == got, \
    'a frame the second render brought to its samples is no loss; that it was rendered twice is in the fact'
assert len(said) == 1 and said[0].startswith('0 of the 2 frames were ended by their time limit (the seconds') and '1 frames were rendered once more and 1 of those' in said[0], said
#    the seconds of the second render alone decide whether its limit ended it: this one stopped early by itself
early = [tried(2, 'S1', 1500, 1700, 120.0, ['program'], 1.5019, others=1)]
assert early[0]['render_s'] >= early[0]['time_limit_s'] > early[0]['try_s'], 'both renders together took longer than the second limit; the second alone did not'
got, row, fact, said, end = farm(early)
assert row is None and got['ended_by_time_limit'] == 0 and got['made_good'] == 1, got
# c. "reference" on a card measured slower than the reference: every frame its limit ended is the loss (the site chose it)
got, row, fact, said, end = farm(alone, factor=2.0, mode='reference', free=True)
assert got['frame_seconds'] == 'reference' and (got['lost'], got['ground']) == (2, 'slower') and fact == got, got
assert row['what'] == '2 of the 5 frames of the film were ended by their time limit with fewer samples than the reference card reaches' \
    and (row['frames'], row['least'], row['ground']) == (2, [900, 2048], 'slower'), row
assert '`local.frame_seconds` is "reference"' in row['why'] and CARD in row['why'] and '2.00 times as long' in row['why'] \
    and 'The least such a frame reached: 900 of 2048 samples' in row['why'], row
assert len(end) == 1 and 'LACKS 1 THING' in end[0] and row['what'] in end[0] and '`lacks.samples` (2 frames, ground `slower`)' in said[0], (end, said)
assert 'one sample takes 2.00 times as long' in got['note'] and 'about 1/2.00 of the samples' in got['note'], got['note']
#    ... and where no measure could be taken at all
got, row, fact, said, end = farm(alone, factor=None, mode='reference')
assert got['ground'] == 'unmeasured' and 'was not measured' in row['why'] and len(end) == 1, row
# d. "reference" on a card measured as fast as the reference or faster: a fact, no loss ...
got, row, fact, said, end = farm(alone, factor=1.0, mode='reference', free=True)
assert row is None and end == [] and fact == got and got['ended_by_time_limit'] == 2 and got['lost'] == 0, 'a card as fast as the reference loses nothing by keeping its seconds'
assert 'as fast as the reference card or faster (within %d %%' % round(100 * machine.SAME) in got['note'] and 'its frames have what the reference card gives' in got['note'], got['note']
#    ... but not for the frames that shared the card with another compute program
shared = [dict(x, others=1) if x.get('frame') == 1003 else x for x in alone]
got, row, fact, said, end = farm(shared)
assert (got['lost'], got['ground'], got['with_another_program']) == (1, 'program', 1), got
assert row['what'].startswith('1 of the 5 frames of the film were ended by their time limit while another compute program was on the card') \
    and 'measured as fast as it, alone; these frames shared it' in row['why'] and 'The least such a frame reached: 1200 of 2048' in row['why'] and len(end) == 1, row
# e. a later farm without a frame its limit ended takes the sentence and the fact back
got, row, fact, said, end = farm([frame(1, 'S1', 2048, 60.0), frame(2, 'S1', 700, 40.0)])
assert row is None and fact is None and said == [] and end == [], 'a later farm without a frame cut by its limit takes the sentence and the fact back'
assert s.farm_samples([dict(frame=1, shot='S1', samples=64, render_s=1.0)])['samples_reached']['least'] is None
machine.write(run, P.facts(1, factor=2.0))
print('2 ok: what the frames reached is a fact of the delivery; a loss only on measured ground, with the ground and the numbers, and the last line counts it', flush=True)

# ---- 3. a code task that did not fit its GPU
lib.code_task('render', [], 'true', ngpu=1, minutes=1)
born = lib.read_json(run / 'tasks/render.json')['born']
ran('render', rc=1, failure=RECEIPT, gpu_mem=MEM)
try:
    lib.wait(['render'])
    raise AssertionError('a render that did not fit its GPU was taken for a failed task')
except lib.MemoryShort as exc:
    e = exc
said = str(e)
for words in ('GPU memory is short', 'task render', 'TEST CARD 24GB, 24564 MiB', '300 MiB were free on it when the render began', '24264 MiB were held by other programs',
              'Out of memory in CUDA queue enqueue', 'Nothing is rendered smaller, with fewer samples, with fewer frames or on the CPU', 'the scene waits'):
    assert words in said, (words, said)
assert e.gpu_mem == MEM and e.task == 'render' and e.only and len(e.resume) == 2 and '--resume' in e.resume[0] and 'docs/SITE.md' in e.resume[1], e.resume
assert not (run / 'q/done/render.json').exists() and not (run / 'tasks/render.json').exists() and 'render' not in lib.C.SUB
assert len(hidden(run / 'q/done')) == 1 and len(hidden(run / 'tasks')) == 1 and not hidden(run / 'tasks')[0].endswith('.json')
assert s.ways_on(e) == e.resume
assert gate.block(run, '2-build', e, s.ways_on(e), kind=type(e).__name__, gpu_mem=e.gpu_mem, task=e.task) == gate.EXIT
mark = lib.read_json(run / 'blocked.json')
assert (mark['kind'], mark['gpu_mem'], mark['task'], mark['stage']) == ('MemoryShort', MEM, 'render', '2-build') and mark['reason'] == ' '.join(said.split()), mark
alarm = (gate.pool_of(run) / 'alarm.log').read_text()             # the pool the run belongs to, by gate's own rule
assert 'GPU memory is short' in alarm and 'does not fit its GPU' in alarm, alarm
assert gate.resume(run)['stage'] == '2-build'
hold._cache.clear()
lib.code_task('render', [], 'true', ngpu=1, minutes=1)             # the scene goes on: the same task, handed out anew
again = lib.read_json(run / 'tasks/render.json')
assert again['born'] > born and again['minutes'] == 2 and lib.read_json(run / 'q/todo/g_render.json') == again and 'attempt' not in again, again
ran('render', rc=1, failure=dict(RECEIPT, limit='frames'), gpu_mem=MEM)
got = lib.wait(['render'])
assert got['render']['rc'] == 1 and len(hidden(run / 'q/done')) == 1, 'a task that failed for another reason is a failed task'
lib.code_task('unseen', [], 'true', ngpu=1, minutes=1)
ran('unseen', rc=1, failure=RECEIPT, gpu_mem=dict(total_mb=24564, peak_mb=0, card='TEST CARD 24GB', alone=True))
try:
    lib.wait(['unseen'])
    raise AssertionError('not raised')
except lib.MemoryShort as exc:
    assert 'what was free on it when the render began was not seen' in str(exc), exc
print('3 ok: a render that does not fit its GPU makes the scene wait, with the numbers', flush=True)

# ---- 4. the farm
bad = s.FARM / 'bad'
bad.mkdir(parents=True, exist_ok=True)
t0 = time.time() - 50
assert s.farm_refused(t0, 12, 48) is None
write(bad / 'old.json', dict(frame=7, reason=machine.WORD, wid='w0', gpu_mem=MEM, said='Out of memory in cuMemAlloc'))
os.utime(bad / 'old.json', (t0 - 500, t0 - 500))
assert s.farm_refused(t0, 12, 48) is None, 'the file of an earlier farm ended this one'
write(bad / 'nodeA-gpuX-1.json', dict(frame=1003, reason='black frame', wid='w1'))
try:
    s.farm_refused(t0, 12, 48)
    raise AssertionError('not raised')
except lib.MemoryShort:
    raise AssertionError('a rejected frame was taken for a card out of memory')
except RuntimeError as exc:
    assert 'every GPU of this machine has ended its work on this farm (12/48 frames)' in str(exc) and 'frame 1003, black frame' in str(exc), exc
write(bad / 'nodeA-gpuX-1.json', dict(frame=1003, reason=machine.WORD, wid='w1', gpu_mem=dict(MEM, alone=None), said='Out of memory in cuMemAlloc'))
try:
    s.farm_refused(t0, 12, 48)
    raise AssertionError('not raised')
except lib.MemoryShort as exc:
    said = str(exc)
    for words in ('GPU memory is short', 'frame 1003 of the farm does not fit its GPU (TEST CARD 24GB, 24564 MiB)', '300 MiB were free on it when the worker began',
                  'Out of memory in cuMemAlloc', '12 of 48 frames are rendered and stay', 'Nothing is rendered smaller'):
        assert words in said, (words, said)
    assert exc.task == 'farm' and exc.only and 'the farm goes on with the frames that are left' in exc.resume[0], exc.resume
machine.write(run, P.facts(2, factor=2.0))                          # a machine with two cards: one of them still works
assert s.farm_refused(t0, 12, 48) is None
write(bad / 'nodeA-gpuY-1.json', dict(frame=1004, reason='black frame', wid='w2'))
try:
    s.farm_refused(t0, 12, 48)
    raise AssertionError('not raised')
except lib.MemoryShort as exc:
    assert 'frame 1003' in str(exc)
print('port_PR2_memory: parts 1 to 4 ok (the child)')
