# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""_compose_plug.py, and beside what every save task of the composition check saved a file out/save_note.json with
the text of SAVE_NOTE (tests/more/compose_save_switch.py)."""
import os
import runpy
from pathlib import Path

stand_in = runpy.run_path(str(Path(__file__).with_name('_compose_plug.py')))['task_done']


def task_done(name, task, work, role):
    stand_in(name, task, work, role)
    if name.startswith('compose_save_'):
        (work / 'out' / 'save_note.json').write_text(os.environ['SAVE_NOTE'])
