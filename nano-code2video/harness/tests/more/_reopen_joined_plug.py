# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Stand-ins for reopen_joined.py in a tree that has the check of a fix author's label (checks/closing.py): the
joined scene's own stand-ins (_all_plug.py), and the label check answered as the environment LABEL says
(_reopen_label.py). The joined scene has no stand-in for the seat of that check, and a round is not ordered on an
unchecked label."""
import os
import runpy
from pathlib import Path

HERE = Path(__file__).resolve().parent
if os.environ.get('LABEL'):
    runpy.run_path(str(HERE / '_reopen_label.py'))['install']()
task_done = runpy.run_path(str(HERE / '_all_plug.py'))['task_done']
