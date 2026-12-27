# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Helpers of the tests of the look at the motion before it is fixed (config `motion_look`): look_report.py,
look_data.py, look_plan.py. A scene is the stand-in scene of _scene.py with the stand-ins of _look_plug.py: the
programs of the simulation, the scheduler's runs of them and the views of the look are real (numpy and Blender on the
CPU); the sessions and the seats are stand-ins that do what the test says."""
import hashlib
import json
import os
import signal
import subprocess
import sys

from _revise import tree, here, root, rj  # noqa: F401

import c2vtree  # noqa: E402,F401  (the modules in the group folders of the install are found from here on)
import simlane  # noqa: E402

BASE = dict(data=True, pilots='off', plan_review='off', closure='report')
TARGETS = dict(pilot_targets='report')                 # the hand-over keeps a shot's `targets` only where a pilot reads them
ON = dict(BASE, motion_look='act', motion_look_at=['data'])
SMALL = 'The swing of the weight is small: it crosses little of the frame.'
DATA_FINDING = dict(problem=SMALL, thing='RIG_bob', frames=[1, 12], owner='data', ask='Let the weight go from further out: 0.8 rad.',
                    question='Does the weight cross more of the frame than before?')
PLAN_FINDING = dict(problem='The weight is small in the frame.', thing='BASE_bob', frames=[1, 12], owner='plan', ask='A longer lens: 90 mm.',
                    question='Is the weight clearly larger in the frame than before?')


def scene(run, config, plug=None, kill=None, timeout=800):
    """One start of the stand-in scheduler on `run` (a second call is a restart). Returns (exit code, output)."""
    env = dict(os.environ, CASE='healthy', PLUG=str(here / '_look_plug.py'), CONFIG=json.dumps(config), LOOK_PLUG=json.dumps(plug or {}))
    env.pop('KILL', None)
    if kill:
        env['KILL'] = kill
    p = subprocess.run([sys.executable, '-Bu', str(here / '_scene.py'), str(tree), str(run)], env=env, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True, timeout=timeout)
    return p.returncode, p.stdout


def killed(run, config, plug, at):
    """The scene is started and killed at `at` (a task, or before_<stage>)."""
    rc, out = scene(run, config, plug, kill=at)
    assert rc == -signal.SIGKILL and ('KILL ' + at.replace('before_', 'before ')) in out, (at, rc, out[-4000:])
    return out


def ended(run, config, plug):
    rc, out = scene(run, config, plug)
    assert rc == 0 and (run / 'stop.flag').exists() and not (run / 'failed.flag').exists() and not (run / 'blocked.json').exists(), out[-4000:]
    return out


def tasks(run):
    return {p.stem: rj(p) for p in (run / 'tasks').glob('*.json')}


def mine(name):
    """Is this a task that only the look makes?"""
    return name.startswith(('look_', 'mlook_', 'mlookv', 'sim_look', 'simrun_look', 'lead_look', 'previs_lead_look'))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def folder(d):
    return {str(p.relative_to(d)): sha(p) for p in sorted(d.rglob('*')) if p.is_file()}


def texts(run):
    """{task: the text it was given}, for every task of the run."""
    return {d.name: (d / 'PROMPT.md').read_text() for d in sorted((run / 's').iterdir()) if (d / 'PROMPT.md').exists()}


def given(run):
    """{session or code task: the version of the data among the files it was given}, for those that were given data."""
    return {d.name: simlane.pinmap(d / 'inputs/out') for d in sorted((run / 's').iterdir()) if (d / 'inputs/out/data/channels.npz').exists()}


def record(run, station):
    return rj(run / 'motionlook' / station / 'record.json')


def items(run):
    return {it['id']: it for it in rj(run / 'findings.json')['items'] if it['source'] == 'look'}


def made(pin):
    """The version of the data in use, less the notes that Sim.keep puts beside it: what a program's run made."""
    return {k: v for k, v in pin.items() if k != 'data/NOTES.md'}
