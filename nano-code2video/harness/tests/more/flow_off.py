# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The absent and the false switch give the same texts, lock and journal. No Blender or session."""
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]).resolve() / 'tests/core'))
from fixture import deliver, lib, module, run, write

s = module()
con = dict(shots=[dict(id='S1', frames=24, size='wide')], fps=24, resolution=s.CFG['res'], take={'from': 24})
for d in (s.SET, s.HAND):
    write(d / 'contracts.json', con)
mod = deliver(s)


def request():
    prompt = s.scene() + s.role('FIX.md', SID='S1', LSID='s1', FIX_MIN=10, MIDF=12, HANDLE=0, FIX_KEEP=.9)
    s.lock('S1a', 'S1', [mod], 'wide')
    j = lib.read_json(run / 'tasks/lock_S1a.json')
    assert j['excl'] and j['clock'] == 'start' and j['ngpu'] == 1 and 'proof' not in j
    assert (run / 'q/todo/g_lock_S1a.json').is_file() and not (run / 'q/proofs').exists()
    return prompt, j


text, first = request()
s.CFG['lock_queue'] = False
assert request() == (text, first)
assert sorted(p.stem for p in (run / 'tasks').glob('*.json')) == ['S1a', 'lock_S1a']
print('off', hashlib.sha256(text.encode()).hexdigest(), first['question'], hashlib.sha256(first['cmd'].encode()).hexdigest())
# Check the short-shot prompt and the lock request, including its ordered input attachments.
assert hashlib.sha256(text.encode()).hexdigest() == '1931185fc88eec254e884e53310e49645da96c88b9a919b5e07e7b14c687810b'
assert first['question'] == '97617c3fad751bb997332162a8e2c6a7fc96419a0ddaa017679f80bb8fa45478'
