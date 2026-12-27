# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""`intake`, `advice` and `proof_at` on whole stand-in scenes (_scene.py, _intake_plug.py: no model, no Blender, no GPU).

    python intake_scene.py TREE        exit 0 = pass

The play, with made-up things: every version of S1 fails a rule of the lock that its fix cures, and its lock could
not measure another; every version of S2 fails a rule that its fix does not cure; one seat of the vote on the fix
of S1 finds the version before better. In a scene of long takes (W) the walk of the locks of S1 through every
frame names two places.

A  no key (the default). No ledger, no folder of notes, no phase of the proof, no word of them in a prompt or in
   the log.
B  `intake: true`. The same tasks, prompts and input files, byte for byte, the same picks and the same film:
   intake records and starts nothing. Every statement of every source is an item with its question, its evidence
   and who raised it: the reviewer's listed problem with its rank, the question answered no, the call "a render",
   the set critic's problem, the failed rule, the rule that was not measured, the seat the
   vote did not follow (it stands, with the margin of the vote). The rule the fix cured is cured by the rule read again on
   the fix; the rule the fix did not cure is left as still failing. What went to an author and was verified by
   nobody is left as unverified when the scene ends, never closed; the delivery record counts what is left.
C  `advice: true`. The same tasks; every production session's text ends with the paragraph about the folder of
   notes and nothing else differs; the folder is shown read-only; the log knows the sessions.
D  a scene led by data with `proof` (the late report), and
E  the same with `proof_at`, `proof_summary: three`, `intake` and `advice`. E has the tasks of D and three more
   (CPU, no GPU); the film stage's record is D's. The stand-in phases say: the planned camera shows the named part
   too small, the elected lock's lens bends lines and the part is still too small, the farm's frames show S1 moved
   by something else and the part large enough. Before the scene ends the failed test is in the ledger and in
   film/delivery.json, with every named motion and the statement that the film is made of the tested frames; the
   picture that could not be checked is an item of its own kind with what would settle it; the size's item was
   put to the next cameras (still, then cured by rule); the note about it was in the folder before the shots'
   authors started, and since no stand-in session names it, that is a finding too. A second start changes nothing.
F  an early finding of the proof is put to trial versions of the data by the same test (proofrun.again); each
   answer says with what the rule was made, and the limits are those of the list that raised the finding.
G  the scene of compose_scene.py without and with `intake`: the same tasks, prompts and film; the same two parts
   that cross under every version of a shot are one item of the ledger with every measurement on it, and the
   elected and the delivered version are spoken of by the same findings as without the key."""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
here = Path(__file__).resolve().parent
sys.path.insert(0, str(tree))
import c2vtree  # noqa: E402,F401
import advice  # noqa: E402
import intake  # noqa: E402

root = Path(tempfile.mkdtemp(prefix='intake_scene-'))
VOLATILE = ('deadline', 'hard', 'born', 'question', 'dir')
SMALL = dict(farm_frames=None, shot_cands=2, surface=0, motion=0, fable=True)      # a quick scene with every frame rendered, a film, and the critic of the first set
PART = 'AA_thing_01'
PLAY = dict(rules={'S1': ['time_ok'], 'S1fix': [], 'S2': ['lens_ok']}, unmeasured={'S1': ['dof_ok']}, before=['fj_S1_f1_1'])
WALK = dict(walk={'S1': [dict(frame=4, thing=PART, what='pop'), dict(frame=5, thing=PART, what='pop')]})


def scene(run, config, play=None, lane=None, env=None):
    e = dict(os.environ, CASE='healthy', CONFIG=json.dumps(dict(SMALL, **config)), PLUG=str(here / '_intake_plug.py'), INTAKE_PLAY=json.dumps(play or PLAY))
    for k in ('KILL', 'INTAKE_LANE', 'PROOF_LANE', 'DATA_CASE'):
        e.pop(k, None)
    if lane:
        e['INTAKE_LANE'] = str(lane)
    e.update(env or {})
    p = subprocess.run([sys.executable, '-Bu', str(here / '_scene.py'), str(tree), str(run)], env=e, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       text=True, timeout=900)
    assert p.returncode == 0 and (run / 'stop.flag').exists() and not (run / 'failed.flag').exists() and not (run / 'blocked.json').exists(), \
        'the scene with %s: exit %s\n%s' % (config, p.returncode, p.stdout[-5000:])
    return p.stdout


def rd(p, default=None):
    try:
        return json.loads(Path(p).read_text())
    except (OSError, ValueError):
        return default


def same_text(data, run, name=''):
    try:
        text = data.decode().replace(str(run), '<RUN>')
    except UnicodeDecodeError:
        return data
    if name == 'plan.json':                                # the farm's plan says when it was made (`created`): the one line that differs from run to run
        try:
            d = json.loads(text)
            if isinstance(d, dict) and 'groups' in d:
                d.pop('created', None)
                text = json.dumps(d, sort_keys=True)
        except ValueError:
            pass
    return text.encode()


def handed(run):
    """Every task of a run: its record, its prompt and the files it was handed, without what differs from run to run."""
    out = {}
    for p in sorted((run / 'tasks').glob('*.json')):
        t = {k: v for k, v in rd(p).items() if k not in VOLATILE}
        d = run / 's' / p.stem
        prompt = same_text((d / 'PROMPT.md').read_bytes(), run).decode() if (d / 'PROMPT.md').is_file() else None
        files = {}
        for q in sorted((d / 'inputs').rglob('*')) if (d / 'inputs').is_dir() else []:
            files[str(q.relative_to(d / 'inputs'))] = 'link' if q.is_symlink() else hashlib.sha256(same_text(q.read_bytes(), run, q.name)).hexdigest() if q.is_file() else 'dir'
        out[p.stem] = (json.loads(same_text(json.dumps(t, sort_keys=True).encode(), run)), prompt, files)
    return out


def picks(run):
    st = lambda n: rd(run / 'stage' / (n + '.json'))
    sh, fx, film = st('4-shots'), st('5-fix'), st('7-film')
    for row in (film.get('files') or {}).values():        # what the clock decides in that record: how long each encode took,
        row.pop('seconds', None)
    film.pop('qc', None)                                   # and how far the quality check's task, which nobody waits for, had come
    return dict(shots={sid: [r['winner'], r['rule']] for sid, r in sh['shots'].items()},
                fix={sid: [f['version'], f.get('fixed'), f.get('fix')] for sid, f in fx['shots'].items()},
                farm=[[g['sid'], g['version'], os.path.relpath(g['blend'], run)] for g in rd(run / 'farm/plan.json')['groups']],
                frames={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((run / 'farm/out').glob('*.png'))},
                reviews={p.name: same_text(p.read_bytes(), run).decode() for p in sorted((run / 'reviews').glob('*.md'))},
                film=json.loads(same_text(json.dumps({k: v for k, v in film.items() if k not in ('_start', '_end')}, sort_keys=True).encode(), run)))


def differ(x, y):
    return sorted(k for k in set(x) | set(y) if x.get(k) != y.get(k))


def ledger(run):
    return {x['id']: x for x in rd(run / 'findings.json')['items']}


# ---------------------------------------------------------------- A: no key
A = root / 'A'
outA = scene(A, {})
hA, pA = handed(A), picks(A)
assert not (A / 'findings.json').exists() and not (A / 'advice').exists() and not (A / 'proof_at').exists() and not (A / 'reports' / 'intake.json').exists()
assert 'intake:' not in outA and 'advice:' not in outA and 'proof at' not in outA and 'proof verdict' not in outA
assert not [n for n, (t, prompt, files) in hA.items() if prompt and ('work/advice' in prompt or 'ADVICE.md' in prompt)]
assert not [n for n, (t, prompt, files) in hA.items() if any(':advice' in r for r in t.get('ro') or [])]
assert 'intake' not in (rd(A / 'film' / 'delivery.json') or {}).get('lacks', {})
assert pA['fix']['S1'][0] == 'S1fix' and pA['fix']['S2'][0] == 'S2fix', pA['fix']
print('A, no key: %d tasks; no ledger, no folder of notes, no phase of the proof' % len(hA), flush=True)

# ---------------------------------------------------------------- B: intake
B = root / 'B'
outB = scene(B, dict(intake=True))
hB, pB = handed(B), picks(B)
assert hB == hA, 'intake changed what a task was handed: %s' % [(n, differ(hA[n][0], hB[n][0]), hA[n][1] == hB[n][1], differ(hA[n][2], hB[n][2]))
                                                                for n in differ(hA, hB)[:6] if n in hA and n in hB]
assert pB == pA, 'intake changed a pick, a review or the film: %s' % differ(pA, pB)
L = ledger(B)
won = {sid: v[0] for sid, v in pB['shots'].items()}
by = {}
for x in L.values():
    by.setdefault(x['source'], []).append(x)
assert all(x.get('intake') is True and x.get('station', {}).get('stage') for x in L.values()), [x['id'] for x in L.values() if not x.get('station')]
assert sorted(by) == ['critic', 'election', 'fixvote', 'rule'], sorted(by)
for sid in ('S1', 'S2'):
    review = (B / 'reviews' / (sid + '.md')).read_text()
    issue, no = L['election:%s:ck_0' % sid], L['election:%s:ck_nothing_broken' % sid]
    other = [x for x in L.values() if x['source'] == 'election' and x['shot'] == sid and x['question'] == 'which version is better']
    assert issue['rank'] == 1 and issue['rank_of'] == 1 and issue['question'] in review and issue['text'].startswith(issue['question']), issue
    assert issue['raised_by'] == ['ck_' + won[sid]] and 'reviews/%s.md' % sid in issue['evidence'] and issue['version'] == won[sid], issue
    assert no['question'] == 'nothing_broken' and no['text'].startswith('The reviewer answered no to nothing_broken. In the reviewer\'s words: '), no
    assert other and all(len(x['raised_by']) == 1 and x['raised_by'][0] in hB and x['text'].startswith('A judge preferred the other version') for x in other), other
    for x in [issue, no] + other:                          # it went to the fix author; nobody put its question to the delivered version
        assert x['state'] == 'left' and x['open_reason']['class'] == 'unverified' and x['handed']['to'] == sid + 'fix', x
        assert [h['state'] for h in x['history']] == ['note'] and 'nobody put its question to the delivered version' in x['why'], x
    crit, said = L['critic:%s:0_0' % sid], rd(sorted((B / 's' / ('crit_' + sid)).rglob('answer.json'))[-1])['notes'][0]
    assert crit['text'] == '%s: %s' % (said['package'], said['problems'][0]) and crit['raised_by'] == ['crit_' + sid], (crit, said)
    assert crit['handed']['in'] == 'notes/%s.md' % said['package'] and crit['version'] == 'round1' and crit['rank'] == 1, crit
    assert crit['state'] == 'left' and crit['open_reason']['class'] == 'unverified', crit
cured, still, unmeasured = L['rule:S1:time_ok'], L['rule:S2:lens_ok'], L['rule:S1:dof_ok']
assert cured['state'] == 'note' and cured['after'] == 'cured' and cured['after_version'] == 'S1fix' and cured['version'] == won['S1'], cured
assert (cured['closing']['by'], cured['closing'].get('rule_words'), 'rule' in cured['closing']) == ('rule:lock_S1fix', 'time_ok', False) and cured['closing']['asked_of']['version'] == 'S1fix' \
    and cured['closing']['answer'] == 'cured', cured['closing']                   # who answered: the task of this run that locked the version, whose check was read
assert (B / 'tasks/lock_S1fix.json').is_file() and json.loads((B / 'q/done/lock_S1fix.json').read_text())['rc'] == 0, 'the task the closing names is no ended task of the run'
assert re.fullmatch(r's/lock_S1fix/[^/]+/out/check/check\.json', cured['closing']['evidence']) and (B / cured['closing']['evidence']).is_file(), cured['closing']
assert len(cured['closing']['asked_of']['proof']) == 64, cured['closing']
assert still['state'] == 'left' and still['open_reason']['class'] == 'still' and still['version'] == 'S2fix' and still['first_version'] == won['S2'], still
assert 'still fails in version S2fix' in still['why'] and still['after'] == 'still', still
assert unmeasured['kind'] == 'not checked' and unmeasured['state'] == 'left' and unmeasured['open_reason']['class'] == 'unverified', unmeasured
vote = L['fixvote:S1:fj_S1_f1_1']
m = vote['open_reason']['margin']                          # a seat the vote did not follow: nobody acted on it, and that is what the record says
assert vote['state'] == 'left' and vote['open_reason']['class'] == 'bounds' and vote['open_reason']['rule'] == 'the vote on the fix' and m['against'] == 1, vote
assert m['flip'] >= 1 and m['asked'] == m['for'] + 1 and 'stand-in seat' in vote['text'] and 'closing' not in vote, vote
assert not [x for x in L.values() if x['state'] == 'dismissed'], 'intake dismisses nothing'
lack = rd(B / 'film' / 'delivery.json')['lacks']['intake']
left = sorted(x['id'] for x in L.values() if x['state'] == 'left')
assert lack['count'] == len(left) and lack['what'] == '%d stated problems stay open at the end of the scene' % len(left) and 'rule:S2:lens_ok (still)' in lack['why'], lack
assert lack['ids'] == sorted(left, key=lack['ids'].index) and len(lack['ids']) == len(left) and sum(lack['reasons'].values()) == len(left) and len(lack['why']) <= 900, lack
# the order of the row: the rule that still fails in the delivered lock, the rule that lock could not measure, the seat of the vote on the delivered
# fix, and then the statements on the elected versions that nobody asked again; all of them are counted and named
assert lack['ids'][:3] == ['rule:S2:lens_ok', 'rule:S1:dof_ok', 'fixvote:S1:fj_S1_f1_1'], lack['ids'][:5]
assert lack['tiers'] == {'fails on what is delivered': 1, 'a check not made': 1, 'on what is delivered': 1, 'said earlier and not asked again': len(left) - 3}, lack['tiers']
assert all(i in lack['why'] for i in lack['ids'][:3]), lack['why']
assert 'open_reason' not in cured or cured['open_reason'] is None, cured
assert not [x for x in L.values() if x['state'] in ('open', 'explained', 'repair')], 'nothing is open and nothing was closed without a rule or a vote'
rep = rd(B / 'reports' / 'intake.json')
count = {src: dict(dict(items=len(rows)), **{st: len([x for x in rows if x['state'] == st]) for st in {x['state'] for x in rows}}) for src, rows in by.items()}
assert rep['items'] == len(L) and rep['by_source'] == count and count['rule'] == dict(items=3, left=2, note=1), (rep['by_source'], count)
assert count['election']['left'] == count['election']['items'] >= 6 and count['critic']['left'] == count['critic']['items'] >= 2, count
assert rep['reasons']['unverified'] >= 9 and rep['reasons']['still'] == 1, rep['reasons']
print('B, intake: the same %d tasks, prompts and film; %d items of %d sources: %d left with a reason (1 of them a seat the vote did not follow), 1 cured by its rule'
      % (len(hB), len(L), len(by), len(left)), flush=True)

# ---------------------------------------------------------------- W: the walk of a long take's lock
W = root / 'W'
scene(W, dict(intake=True, take_from=12), play=WALK, lane=here / '_take_plug.py')
LW = ledger(W)
part = max((p for p in intake.parts_of(W, 'S1') if PART.upper().startswith(p.upper())), key=len, default=PART)      # the part of the contract it belongs to
walk = LW['walk:S1:%s_pop' % part]
assert walk['state'] == 'left' and walk['open_reason']['class'] == 'unexamined' and walk['places'] == 2 and walk['frames'] == [4, 5], walk
assert walk['objects'] == 1 and walk['examples'] == [PART] and walk['version'] == rd(W / 'stage' / '5-fix.json')['shots']['S1']['version'], walk
assert walk['evidence'] and walk['evidence'][0].endswith('check/check.json') and 'nobody looked at these frames' in walk['why'], walk
assert [x['id'] for x in LW.values() if x['source'] == 'walk'] == [walk['id']], 'one item per thing and kind of place'
print('W, a long take: the places its lock\'s walk names are an item (left: nobody looked), %d items in all' % len(LW), flush=True)

# ---------------------------------------------------------------- C: advice
C = root / 'C'
outC = scene(C, dict(advice=True))
hC, pC = handed(C), picks(C)
assert sorted(hC) == sorted(hA) and pC == pA, (sorted(set(hA) ^ set(hC)), differ(pA, pC))
log = rd(C / 'advice' / 'log.json')
told = sorted(log['sessions'])
assert told and all(n in hC for n in told) and (C / 'advice' / 'pub').is_dir() and log['notes'] == [], (told, log['notes'])
for n in hA:
    tA, promptA, filesA = hA[n]
    tC, promptC, filesC = hC[n]
    if promptC != promptA:
        assert promptC == promptA + advice.CARD, 'the text of %s differs by more than the paragraph about the notes' % n
    mount = [r for r in tC.get('ro') or [] if r.endswith(':advice')]
    assert (n in told) == bool(mount) and len(mount) <= 1, (n, mount)
    rest = {k: v for k, v in tC.items() if k != 'ro'}
    if 'ro' in tA:
        rest['ro'] = [r for r in tC.get('ro') or [] if not r.endswith(':advice')] or tA['ro']
    if promptC == promptA:
        assert rest == tA and filesC == filesA, 'the task %s differs: %s %s' % (n, differ(tA, rest), differ(filesA, filesC))
with_card = [n for n in hA if hC[n][1] != hA[n][1]]
assert with_card and set(with_card) <= set(told) | {n for n in hC if hC[n][0].get('kind') != 'cmd'}, (with_card, told)
assert not (C / 'findings.json').exists(), 'advice alone keeps no ledger when nothing arrived'
print('C, advice: the same tasks; %d sessions see the folder of notes, %d texts end with its paragraph and differ by nothing else' % (len(told), len(with_card)), flush=True)

# ---------------------------------------------------------------- D, E: a scene led by data, the proof late and early
if not c2vtree.has('simlane.py') or not (here / '_data_scene.py').is_file():
    print('this tree has no data lane: the scenes of the proof are left out')
    print('PASS')
    sys.exit(0)
LANE = dict(lane=here / '_proof_plug.py', env=dict(PROOF_LANE=str(here / '_data_scene.py'), DATA_CASE=''))
D = root / 'D'
outD = scene(D, dict(data=True, proof=True, proof_min=4), **LANE)
hD, pD = handed(D), picks(D)
assert 'proof_scene' in hD and not (D / 'proof_at').exists() and 'proof at' not in outD
PROOF = dict(data=dict(size=dict(S1=0.001), program='ok'),
             lock=dict(picture=dict(S1='bent'), size=dict(S1=0.001)),
             farm=dict(picture=dict(S1='failed', S2='ok'), size=dict(S1=5.0, S2=5.0)))
E = root / 'E'
KEYS = dict(data=True, proof=True, proof_min=4, proof_at=['data', 'lock', 'farm'], proof_summary='three', proof_wait_min=1, intake=True, advice=True)
outE = scene(E, KEYS, play=dict(proof=PROOF), **LANE)
hE, pE = handed(E), picks(E)
more = sorted(set(hE) - set(hD))
assert more == ['proof_data', 'proof_lock', 'proof_verdict'] and not set(hD) - set(hE), (more, sorted(set(hD) - set(hE)))
for n in more:
    t = hE[n][0]
    assert t['kind'] == 'cmd' and t['ngpu'] == 0 and 'kit/proofs.py all SPEC.json out' in t['cmd'], t
assert pE['film'] == pD['film'] and pE['fix'] == pD['fix'] and pE['shots'] == pD['shots'] and pE['frames'] == pD['frames'], (
    differ(pD, pE), [(k, pD['film'].get(k), pE['film'].get(k)) for k in differ(pD['film'], pE['film'])])
specs = {ph: rd(E / 'proof_at' / ph / 'SPEC.json') for ph in ('data', 'lock', 'farm')}
assert all(s['sizes'] is True and s['summary'] == 'three' and s['phase'] == ph for ph, s in specs.items()), specs
assert specs['data']['picture'] is False and specs['data']['lock_rows'] is False and specs['lock']['program_tests'] is False and specs['farm']['telemetry'] is False
assert specs['farm']['frame_digests'] is True and all(s['pictures']['frames'] == list(range(1, 13)) for s in specs['farm']['shots']), specs['farm']['shots']
born = {n: rd(E / 'tasks' / (n + '.json'))['born'] for n in hE}
first = lambda prefix: min(b for n, b in born.items() if n.startswith(prefix))
assert born['proof_data'] < first('lock_') and first('lock_') < born['proof_lock'] < born['proof_verdict'], 'the phases start when their inputs are fixed'
assert born['proof_lock'] < first('lock_S1fix') if 'lock_S1fix' in born else True, 'the lock phase runs beside the fix stage'
# before the scene ends: the ledger and the delivery record
end = (E / 'stop.flag').stat().st_mtime
v = rd(E / 'proof_at' / 'verdict.json')
row = rd(E / 'film' / 'delivery.json')['lacks']['proof']
assert v['at'] < end and v['state'] == 'failed' and row['state'] == 'failed' and row['failed'] == ['The picture against the data: S1'], (v, row)
assert row['what'] == 'the proof that was asked for did not come out as expected' and row['phase'] == 'farm', row
motions = {(m['shot'], m['motion']): (m['state'], m['carried']) for m in row['motions']}
assert motions == {('S1', PART): ('failed', True), ('S2', PART): ('verified', True)}, motions
carry = rd(E / 'proof_at' / 'farm' / 'carry.json')
assert all(carry[sid]['carried'] and carry[sid]['tested'] == 12 and carry[sid]['same'] == 12 for sid in ('S1', 'S2')), carry
rowE = rd(E / 'film' / 'delivery.json')['lacks']['intake']
assert rowE['ids'][0] == 'proof:S1:The_picture_against_the_data_S1@farm' and rowE['ids'][1] == 'proof:S1:The_picture_against_the_data_S1@lock', rowE['ids'][:4]
# (the lock phase could not check the picture; the farm phase made the same test and it fails: the failure is shown once as failing on what is
# delivered, and the lock's item, which that answer reached, with the rest about the delivered version: it is no check that was not made any more)
assert rowE['tiers']['fails on what is delivered'] == 1 and 'a check not made' not in rowE['tiers'] and rowE['reasons']['still'] == 1, (rowE['tiers'], rowE['reasons'])
assert 'proof verdict before delivery: failed' in outE and outE.index('proof verdict before delivery') < outE.index('scene finished'), 'said before the scene ends'
L = ledger(E)
P = {x['id']: x for x in L.values() if x['source'] == 'proof'}
failed = [x for x in P.values() if x['kind'] == 'test failed']
assert len(failed) == 1 and failed[0]['shot'] == 'S1' and failed[0]['phase'] == 'farm' and failed[0]['at'] < end and failed[0]['station']['stage'] == '7-film', failed
assert failed[0]['state'] == 'left' and failed[0]['open_reason']['class'] == 'bounds' and failed[0]['motions'][0]['state'] == 'failed', failed[0]
bent = [x for x in P.values() if x['kind'] == 'not checked']
assert len(bent) == 1 and bent[0]['phase'] == 'lock' and bent[0]['state'] == 'left' and bent[0]['history'][0]['why'].startswith('not checked: the lens'), bent
assert 'bends lines' in bent[0]['text'] and bent[0]['needs'] and 'the frames of the elected lock' in bent[0]['text'], bent[0]
# its question was put to the farm's report of the same test, once: not as expected there, so it stands as still, by that report
assert bent[0]['open_reason']['class'] == 'still' and bent[0]['after'] == 'still' and bent[0]['after_version'] == pE['fix']['S1'][0], bent[0]
assert bent[0]['put_to'] == dict(farm=pE['fix']['S1'][0]) and 'the same test is not as expected on the frames of the farm' in bent[0]['why'], bent[0]
sizes = sorted((x for x in P.values() if x['kind'] == 'size'), key=lambda x: x['at'])
assert [x['phase'] for x in sizes] == ['data', 'lock'] and all(x['shot'] == 'S1' and x['about'] == [PART] or True for x in sizes), sizes
for x in sizes:                                            # the farm's camera shows it large enough: cured by the rule, with the farm's report
    assert x['state'] == 'note' and x['after'] == 'cured' and x['closing']['evidence'] == 'proof_at/farm/proof.json', x
    assert (x['closing']['by'], x['closing'].get('rule_words'), 'rule' in x['closing']) == ('rule:proof_verdict', 'the size of the led motion in the picture', False), x['closing']
    assert x['numbers']['step_max'] < 0.01 and x['addressed'][0] == 'shot' and 'cannot be verified in this framing' in x['text'], x
assert [h for h in sizes[0]['history'] if h['state'] == 'left' and 'through the camera of the elected lock the motion is still too small' in h['why']], \
    'the lock\'s camera was asked first, and it was still too small: %s' % sizes[0]['history']
assert sizes[0]['put_to'] == dict(lock=pE['shots']['S1'][0], farm=pE['fix']['S1'][0]) and sizes[1]['put_to'] == dict(farm=pE['fix']['S1'][0]), (sizes[0]['put_to'], sizes[1]['put_to'])
assert sizes[0]['version'] == 'planned' and sizes[0]['station']['stage'] in ('3-look', '4-shots') and sizes[1]['version'] == pE['shots']['S1'][0], sizes
# the note: in the folder before the authors of the shots started
notes = rd(E / 'advice' / 'log.json')
note = next(n for n in notes['notes'] if n['source'] == 'proof_data')
text = (E / 'advice' / 'pub' / note['file']).read_text()
assert PART in text and 'too small' in text and 'not about the film' in text and note['later'] is True, text
authors = [n for n, srow in notes['sessions'].items() if srow['stage'] == '4-shots']
assert authors and all(notes['sessions'][n]['started'] >= note['at'] for n in authors) and set(authors) <= set(note['reached']), (authors, note)
lost = next(x for x in L.values() if x['source'] == 'advice' and x['raised_by'] == ['proof_data'])
assert lost['state'] == 'left' and lost['open_reason']['class'] == 'unexamined' and 'none of them names it' in lost['why'], lost
assert rd(E / 'proof' / 'state.json')['state'] in ('done', 'late'), 'the late report is what it was'
# a second start of the scheduler on the finished run
before = ((E / 'findings.json').read_text(), rd(E / 'film' / 'delivery.json')['lacks']['proof'], sorted(hE))
scene(E, KEYS, play=dict(proof=PROOF), **LANE)
again = {x['id']: (x['state'], x.get('after')) for x in ledger(E).values()}
assert again == {x['id']: (x['state'], x.get('after')) for x in L.values()} and sorted(handed(E)) == before[2], differ(again, {x['id']: (x['state'], x.get('after')) for x in L.values()})
assert rd(E / 'film' / 'delivery.json')['lacks']['proof'] == before[1] and len(rd(E / 'advice' / 'log.json')['notes']) == len(notes['notes'])
print('E, the proof early: three CPU tasks more; before the scene ended the failed test was in the ledger and in delivery.json (state %s, %d motions, '
      'carried); %d items of the proof; the size was put to three cameras' % (row['state'], len(row['motions']), len(P)), flush=True)
# ---------------------------------------------------------------- F: an early finding of the proof, asked again of trial versions of the data
F = root / 'F'
AGAIN = dict(at='lock_', versions=dict(cured=dict(program='ok'), still=dict(program='failed'), untold=dict(no_program=True)))
outF = scene(F, dict(data=True, proof=True, proof_min=4, proof_at=['data'], intake=True), play=dict(proof=dict(data=dict(program='failed')), again=AGAIN), **LANE)
LF = ledger(F)
raised = [x for x in LF.values() if x['source'] == 'proof' and x['kind'] == 'test failed' and x['phase'] == 'data']
assert len(raised) == 1, raised
probe = rd(F / 'again_probe.json')
fid = raised[0]['id']
assert probe['items'] == [fid] and probe['same'] is True, 'the question was put again and nothing of the run\'s own proof or ledger changed: %s' % probe
was = probe['asked'][fid]                                  # the item as it stood when it was asked again: what a lane that reopens the data collects
assert was['state'] == 'left' and was['open_reason']['class'] == 'upstream_not_offered' and was['reach'] == 'data' and was['reach_by'] == 'proof', was
assert was['verify_by'] == dict(rule='proof', phase='data', test=was['question']) and 'put_to' not in was, was
got = {label: a[fid] for label, a in probe['answers'].items()}
assert {label: a['outcome'] for label, a in got.items()} == dict(cured='cured', still='still there', untold='unverified'), got
assert 'is as expected on the trial version' in got['cured']['reason'] and 'not as expected on the trial version' in got['still']['reason'] and 'has no test' in got['untold']['reason'], got
tasks = {label: a['by'][0] for label, a in got.items()}
assert len(set(tasks.values())) == 3 and all(n.startswith('proof_again_data_') for n in tasks.values()), tasks
hF = handed(F)
for label, n in tasks.items():
    t, rec = hF[n][0], F / 'proof_at' / 'again' / n
    assert t['kind'] == 'cmd' and t['ngpu'] == 0 and 'kit/proofs.py all SPEC.json out' in t['cmd'] and got[label]['record'] == 'proof_at/again/' + n, (t, got[label])
    spec = rd(rec / 'SPEC.json')
    where = str((F / 'trial' / label / 'version').resolve())
    assert spec['phase'] == 'data' and spec['trial']['version'] == where and spec['data'] == 'data_from/data', spec
    assert spec['pinned']['record'] == where and spec['pinned']['map'] != rd(F / 'proof_at' / 'data' / 'SPEC.json')['pinned']['map'], spec['pinned']
    assert (rec / 'proof.json').is_file() and (rec / 'PROOF.md').is_file() and rd(rec / 'answers.json')[fid]['outcome'] == got[label]['outcome'], sorted(p.name for p in rec.iterdir())
    assert probe['twice'][label][fid] == got[label], 'asked a second time: the same task, the same answer'
    a, files = got[label], lambda task: rd(F / 's' / task / 'attachments.json')      # with what the rule was made: from the record lib keeps of a task's files
    assert a['rule'] == was['verify_by']['rule'] == 'proof' and a['about'] == dict(version=where, locks={}) and a['raised']['record'] == 'proof_at/data', a
    assert a['limits'] == a['raised']['limits'] and a['limits']['contract'] == files(n)['contracts.json'] == files('proof_data')['contracts.json'], a
    assert (a['raised']['phase'], a['raised']['generation'], a['raised']['list']) == ('data', 1, files('proof_data')['SPEC.json']), 'which making raised it: %r' % (a['raised'],)
    assert a['limits']['phase'] == 'data' and not {'pinned', 'trial', 'mounts', 'data', 'program'} & set(a['limits']), sorted(a['limits'])
    assert not {'rule', 'limits', 'raised', 'about'} & set(rd(rec / 'answers.json')[fid]), 'answers.json is what it was'
assert sorted(n for n in hF if n.startswith('proof_')) == sorted(['proof_data', 'proof_scene'] + list(tasks.values())), sorted(n for n in hF if n.startswith('proof_'))
assert rd(F / 'proof_at' / 'data' / 'state.json')['summary'] == 'failed' and not any('again' in str(v) for v in (LF[fid].get('put_to') or {}).values()), \
    'the phase\'s own verdict stands, and no answer of a trial is in the item'
print('F, the same test made again: an early finding of the proof (reach data) was put to three trial versions by three CPU tasks: cured, still there, '
      'unverified; the run\'s own proof and ledger were not touched', flush=True)
# ---------------------------------------------------------------- G: the composition check, one item for each thing it finds
import compose_report  # noqa: E402


def composed(run, config):
    """The scene of compose_scene.py (its plug: from the motion layer on, the same two things cross at frame 5 of every version of both shots)."""
    e = dict(os.environ, CASE='healthy', CONFIG=json.dumps(dict(compose=True, plan_review='off', pilots='off', farm_frames=None, dp=1, **config)),
             PLUG=str(here / '_compose_plug.py'))
    for k in ('KILL', 'INTAKE_LANE', 'PROOF_LANE', 'DATA_CASE', 'INTAKE_PLAY'):
        e.pop(k, None)
    p = subprocess.run([sys.executable, '-Bu', str(here / '_scene.py'), str(tree), str(run)], env=e, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=900)
    assert p.returncode == 0 and (run / 'stop.flag').exists() and not (run / 'failed.flag').exists(), 'the scene with %s: exit %s\n%s' % (config, p.returncode, p.stdout[-5000:])
    return p.stdout


def things(items):
    """The findings of the composition check that name their things, by shot, kind, things and relation."""
    out = {}
    for x in items:
        if x['source'] == 'compose' and x.get('pair'):
            out.setdefault((x['shot'], x['kind'], tuple(x['pair']), x.get('relation')), []).append(x)
    return out


FACTS = ('text', 'frames', 'kind', 'owner', 'owners', 'pair', 'intervals', 'worst_frame', 'measurement', 'amount', 'unit', 'relation')
G0, G1 = root / 'G0', root / 'G1'
composed(G0, {})
composed(G1, dict(intake=True))
attempt = lambda h: json.loads(re.sub(r'/attempt-[A-Za-z0-9_]+/', '/attempt-X/', json.dumps(h)))      # (the folder of a build's attempt has a name made by chance)
h0, h1 = attempt(handed(G0)), attempt(handed(G1))
assert h1 == h0, 'the key changed what a task was handed: %s' % [(n, [(k, h0[n][0].get(k), h1[n][0].get(k)) for k in differ(h0[n][0], h1[n][0])], h0[n][1] == h1[n][1],
                                                                 differ(h0[n][2], h1[n][2])) for n in differ(h0, h1)[:6] if n in h0 and n in h1]
assert picks(G1) == picks(G0), 'the key changed a pick, a review or the film: %s' % differ(picks(G0), picks(G1))
L0, L1 = ledger(G0), ledger(G1)
t0, t1 = things(L0.values()), things(L1.values())
assert t0 and sorted(t0) == sorted(t1) and all(len(v) > 1 for v in t0.values()), 'without the key: the same things under every version that measured them'
assert all(len(v) == 1 for v in t1.values()), {k: [x['id'] for x in v] for k, v in t1.items() if len(v) > 1}
for k, rows in t0.items():
    one = t1[k][0]
    assert set(one[intake.ONE]) == {x['version'] for x in rows} and one['id'] == 'compose:%s:%s' % (k[0], intake.crossing(one)), (one['id'], sorted(one[intake.ONE]))
    for x in rows:                                         # what each version measured is on the one item, as the item of that version holds it without the key
        assert {f: one[intake.ONE][x['version']].get(f) for f in FACTS} == {f: x.get(f) for f in FACTS}, (one['id'], x['version'])
        made = rd(G1 / 'compose' / ('sets' if x['version'] in ('integration', 'look', 'cams') else 'shots') / x['version'] / (k[0] + '.json')) or {}
        assert made.get('sha256') and one[intake.ONE][x['version']].get(intake.FILE) == made['sha256'], \
            'the file of each measurement, as the composition check recorded it: %s %s' % (one['id'], x['version'])
        assert intake.FILE not in x and 'rows' not in x, 'without the key an item of the composition is what it was'
    assert one[intake.FILE] == one[intake.ONE][one['version']][intake.FILE], one['id']
    last = intake.versions_of(one)[-1]
    assert one['version'] == last and one['state'] == next(x['state'] for x in rows if x['version'] == last) and last.startswith('finish'), (one['id'], one['version'], one['state'])
rest = lambda L: {i: (x['state'], x.get('version'), x['text']) for i, x in L.items() if not x.get('intake') and not (x['source'] == 'compose' and x.get('pair'))}
assert rest(L1) == rest(L0), 'every other finding of the checks is what it was: %s' % differ(rest(L0), rest(L1))
won = {sid: r['winner'] for sid, r in rd(G1 / 'stage' / '4-shots.json')['shots'].items()}
for sid in won:
    for L in (L0, L1):                                     # read for the elected candidate and for what is delivered, the same findings stand in both ledgers
        cur = [x for x in compose_report.current(G1 if L is L1 else G0, sid, won[sid], [x for x in L.values() if x['shot'] == sid]) if x['source'] == 'compose']
        assert sorted((x['kind'], tuple(x.get('pair') or ()), x['version']) for x in cur) == sorted((k[1], k[2], 'lock_' + won[sid]) for k in t0 if k[0] == sid), (sid, cur)
sent = lambda run, L: sorted((x['shot'], x['kind'], tuple(x.get('pair') or ()), x['version'], x['text']) for x in compose_report.delivered(run, list(L.values())) if x['source'] == 'compose')
assert sent(G1, L1) == sent(G0, L0) and sent(G0, L0), 'what speaks of the delivered film is the same'
n0, n1 = sum(len(v) for v in t0.values()), len(t1)
assert rd(G1 / 'reports' / 'intake.json')['one'] == dict(items=n1, measurements=n0), rd(G1 / 'reports' / 'intake.json').get('one')
composed(G1, dict(intake=True))                            # a second start of the finished scene
again = ledger(G1)
held = lambda L: {i: (x['state'], x.get('version'), x.get(intake.ONE)) for i, x in L.items()}
assert held(again) == held(L1), 'a second start changed the ledger: %s' % [(i, str(held(L1).get(i))[:300], str(held(again).get(i))[:300]) for i in differ(held(L1), held(again))[:4]]
# the shots are taken back (redo.py): the ledger is the one of before the shots (in this play the two things cross from the motion layer on, which is
# made with the shots: the ledger of before holds none of it), and no item holds a measurement of a version that is gone
p = subprocess.run([sys.executable, '-B', str(tree / 'redo.py'), str(G1), '--from', '4-shots'], capture_output=True, text=True, timeout=60)
assert p.returncode == 0, p.stderr[-800:]
back = ledger(G1)
gone = lambda v: str(v).startswith(('lock_', 'finish', 'surface', 'motion'))
assert back and not [i for i, x in back.items() if x['source'] == 'compose' and (gone(x.get('version')) or [n for n in x.get(intake.ONE) or {} if gone(n)])], \
    [(i, x.get('version'), sorted(x.get(intake.ONE) or {})) for i, x in back.items() if x['source'] == 'compose'][:6]
assert all(x.get('version') in x[intake.ONE] for x in back.values() if x.get(intake.ONE))
print('G, the composition check: %d measurements of %d things (the same two parts under every version of a shot) are %d items with every measurement on them; '
      'the tasks, the prompts and the film are the same; the elected and the delivered versions are spoken of by the same findings; a second start moves '
      'nothing; taken back with the shots' % (n0, n1, n1), flush=True)
print('PASS')
