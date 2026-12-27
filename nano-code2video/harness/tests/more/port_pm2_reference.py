# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""A run of both models does at every place that goes by model family what it does on the reference, v0.1.0.

The places are those of the design's table: lib.seat, pilots.sat and pilots.outcome, whole close looks and what
closure reads from them, sched.silent and its line, an election, the versions vote, the photo controls, and what
the launch says (profiles). Each is printed in four runs without a stamp: both families; the older key
`no_codex` (every seat a Claude session, ONE family: the reading of the reference, which the modes `codex` and
`claude` must not move); `fable`: false; and the two together (_port_pm2_ref.py makes the print).

The expected values are not written in this test. tests/data/port_pm2_reference.json is what the same print
gave under a clone of v0.1.0, and the job that tests a commit of this part makes that print again under a
fresh clone of v0.1.0 and compares it with the file byte for byte. This test compares the print of the tree
under test with the file, place by place and case by case, and says where they part.

It also holds the file itself to one thing: at each place where the reference reads a run with `no_codex`
otherwise than a run of both families, the file shows that difference. A print that could not tell the two
readings apart would hold nothing.

The print is made three times: with nothing said about the models mode, and after the maker of the run has said
`both`, or no mode (profiles.models). All three must be the print of the reference.

Two more prints are held the same way, in the same four runs. `rows`: every row of a record that names the seat
of a judge, as the program makes it: in a run of both models it is the reference's row, key for key. `calls`:
how many calls each place makes to the file system below the test's folder, by kind: a line of this part that
asked the file system for anything in a run of both models would show as one call more. The calls that name a
stamp.json are not in the print, because the reference makes none; here they must be the listed look (two calls
of a Path without the file), once for each run folder, and no other call. Among the places are three stages: a
plain one, and the cut of a film and the owner stage, whose functions take a receipt of their record: each is
run as lib.stage runs it, with the program's own lines at the receipt, and the owner stage with the program's
own statement that reads the start of its stage before them (the rest of the two functions is not run).
`starts`: the calls of those three places that name the file of a stage's start (RUN/stage/.NAME.start), by the
name of the call, a replace by its target too. Under the reference lib.stage asks once whether that file is
there and writes it (a temp file put in place by a replace), and the owner stage reads its own once
(checks/owner_stage.py, Owner.stage); the cut reads none. A line of this part that read it in a run of both
models (who judged since the stage began is asked there with the stage's name) would show as a call more. The
file shows that this count holds something: each of the three files was asked for once and put in place once,
and the owner stage's was read once and no other. `report`: report.py, started as an
operator starts it, on a run of both models with no stamp that holds a stage record, a closed ledger, the waiver
of a launch and a delivery record: its exit code, every line it prints and report.json are the reference's. The
file shows that this report says something: it ends with 0, and in the run of both families it prints the two
sentences about model families that such a run has (what was left, the waiver).

No session, no Blender.   python3 port_pm2_reference.py TREE A message of this file that names a commit by its id names the tree its expectation was measured on: the internal id of the tree the public v0.1.0 was made from, which does not resolve in this repository."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import _port_pm2_ref as R  # noqa: E402

tree = Path(sys.argv[1]).resolve()
want = json.loads((tree / 'tests' / 'data' / 'port_pm2_reference.json').read_text())
assert sorted(want) == sorted(R.CASES) and all(sorted(want[c]) == sorted(R.PLACES + R.MORE) for c in want), 'the file is not a print of these cases and places'
ALL = R.PLACES + R.MORE
# the two prints that are not places by family hold something: every row place gave rows under the reference (none refused), and the calls were counted
for c in want:
    refused = sorted(k for k, v in want[c]['rows'].items() if 'REFUSED' in json.dumps(v))
    assert not refused and len(want[c]['rows']) >= 30, 'the file holds no rows for: %s' % ', '.join(refused)
    assert all(want[c]['calls'].get(k) for k in ('looks', 'closure', 'rows', 'stage', 'cut', 'owner')), want[c]['calls']
    starts = want[c]['starts']
    assert sorted(starts) == ['.3-cut.start', '.4-owner.start', '.port_pm2_ref.start'] and all(starts.values()), 'the file does not count the calls on the start of the three stages: %s' % starts
    # lib.stage asks once and writes once (a replace onto the file); the owner stage reads its own once (checks/owner_stage.py); nothing else
    assert all(v.get('exists') == 1 and v.get('replace') == 1 for v in starts.values()), 'the file does not show lib.stage asking for the start of a stage once and putting it in place once: %s' % starts
    reads = {k: {n: x for n, x in v.items() if n not in ('exists', 'replace')} for k, v in starts.items()}
    assert reads == {'.3-cut.start': {}, '.4-owner.start': dict(read_text=1), '.port_pm2_ref.start': {}}, (
        'under the reference the owner stage reads the start of its stage once and no other stage here reads its own; the file shows: %s' % starts)
    assert want[c]['calls']['owner'].get('read') == 1 and not want[c]['calls']['cut'].get('read'), want[c]['calls']
    assert want[c]['report']['rc'] == 0 and want[c]['report']['last'] == 0 and isinstance(want[c]['report']['record'], dict) and len(want[c]['report']['lines']) > 8, want[c]['report']
    assert 'judged_by' not in want[c]['report']['record'] and not any('MODE NOT KNOWN' in x or 'ONE MODEL' in x for x in want[c]['report']['lines'])
said = [x for x in want['both']['report']['lines'] if 'the judges of every family still reject it' in x or 'the veto needs two judge families' in x]
assert len(said) == 2, 'the report of the run of both families in the file does not print the two sentences about model families: %s' % said

# the file tells the reading of `no_codex` from the reading of both families, at each place where they differ
both, alone = want['both'], want['no_codex']
apart = {
    'seat': both['seat'] != alone['seat'],
    'sat': both['sat']['sat'] != alone['sat']['sat'],
    'outcome': both['outcome']['apart 2 2']['level'] != alone['outcome']['apart 2 2']['level'] and alone['outcome']['apart 2 2']['one_family'] is not None,
    'looks': both['looks']['reject']['level'] != alone['looks']['reject']['level'] and both['looks']['reject']['text'] != alone['looks']['reject']['text'],
    'closure': both['closure']['items'] != alone['closure']['items'],
    'silent': both['silent']['claude_silent']['record'] != alone['silent']['claude_silent']['record'],
    'election': both['election']['claude_silent']['silent'] != alone['election']['claude_silent']['silent'],
    'versions': both['versions']['judges'] != alone['versions']['judges'] and len(both['versions']['asked']) != len(alone['versions']['asked']),
    'photo': both['photo']['groups'] != alone['photo']['groups'],
    'profiles': both['profiles']['revision with the gate']['scene_off'] != alone['profiles']['revision with the gate']['scene_off'],
}
blind = sorted(k for k, v in apart.items() if not v)
assert sorted(apart) == sorted(R.PLACES) and not blind, 'the file does not tell `no_codex` from both families at: %s' % ', '.join(blind)

bad, stamps = [], 0
for said in (None, 'both', 'none'):
    looks = {}
    got = R.all_cases(HERE / '_port_pm2_ref.py', tree, said, looks=looks)
    # the calls that name a stamp.json are not in the print (the reference makes none): in this tree, the listed look and no other,
    # once for each run folder (two calls of a Path, exists and is_symlink, for a run without the file)
    for c, calls in looks.items():
        by = {}
        for name, folder in calls:
            by.setdefault(folder, []).append(name)
        wrong = {f: v for f, v in by.items() if v != ['exists', 'is_symlink']}
        assert not wrong, 'a run folder was asked for its stamp.json otherwise than once (exists, is_symlink), in a run with %s: %s' % (json.dumps(R.CASES[c]), wrong)
        stamps += len(by)
    how = 'nothing said about the mode' if said is None else 'profiles.models(%s) said first' % ("'both'" if said == 'both' else 'None')
    for c in R.CASES:
        for place in ALL:
            if got[c][place] != want[c][place]:
                a, b = got[c][place], want[c][place]
                keys = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k)) if isinstance(a, dict) and isinstance(b, dict) else []
                bad.append('%s, %s (%s)' % (place, c, how))
                print('NOT AS ON THE REFERENCE: %s, in a run with %s; %s' % (place, json.dumps(R.CASES[c], sort_keys=True), how))
                for k in keys[:4] or [None]:
                    print('    %sthis tree:  %s' % ('%s: ' % k if k else '', json.dumps(a.get(k) if k else a, sort_keys=True)[:700]))
                    print('    %sreference:  %s' % ('%s: ' % k if k else '', json.dumps(b.get(k) if k else b, sort_keys=True)[:700]))
    print('%s: %d prints compared' % (how, len(R.CASES) * len(ALL)), flush=True)
assert not bad, '%d of %d prints are not what 84f8122 gives: %s' % (len(bad), 3 * len(R.CASES) * len(ALL), '; '.join(bad))
print('port_pm2_reference ok: %d places in %d runs of both models (both families, `no_codex`, `fable`: false, the two together) are as '
      'the print of 84f8122 has them, with no mode said and with `both` or no mode said by the maker of the run; the print tells '
      '`no_codex` from both families at each of the %d places; %d kinds of row that name a seat are the reference\'s rows; the calls to the '
      'file system of %d places are as many, kind by kind, as under 84f8122, among them the cut of a film and the owner stage with the program\'s '
      'own lines at the receipt; the file of a stage\'s start is named by %s at each of the three stages (asked for once, put in place once) '
      'and read once more by the owner stage alone (%s), as under 84f8122; a '
      'stamp.json was named at %d run folders, each in the listed '
      'look and no other call; report.py on such a run ends, prints (%d lines in the run of both families) and writes report.json as under 84f8122'
      % (len(R.PLACES), len(R.CASES), len(apart), len(want['both']['rows']), len(want['both']['calls']),
         ', '.join('%s x %d' % kv for kv in sorted(want['both']['starts']['.3-cut.start'].items())),
         ', '.join('%s x %d' % kv for kv in sorted(want['both']['starts']['.4-owner.start'].items())), stamps, len(want['both']['report']['lines'])))
