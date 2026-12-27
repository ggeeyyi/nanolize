#!/bin/bash
# Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

#SBATCH -c 32
#SBATCH --mem=96G
#SBATCH -t 120
#SBATCH -J c2v-truth
#SBATCH -o tools/log/%x-%j.out
# (The account is this site's: submit with tools/job.sh, which reads it from the site file, and name the partition
# with cards and how many of them, which the site file does not hold for a job of this kind:
#   tools/job.sh -p GPU_PARTITION --gres=gpu:8 tools/truthrun_job.sh RUN [--shot S1] [--out DIR] [--keep] [...]
# By hand: the line that `tools/job.sh --print -p GPU_PARTITION --gres=gpu:8 tools/truthrun_job.sh ...` shows.)
# The render against the data (drivers/truthrun.py, docs/PROOF.md): cheap passes of the saved shot files of a
# finished or locked run, one Blender per card, and their record for the proof in RUN/truth/. No model session.
# The run is only read; the proof takes the records up only when the run's config sets `proof_truth`.
# Submit from the root of the install.
TREE=${C2V_TREE:-${SLURM_SUBMIT_DIR:-$PWD}}
SITE=$(python3 "$TREE/siteconf.py" sh) || exit 78; eval "$SITE"; PY=$SITE_PY      # the nodes' Python, from the site file (docs/SITE.md)
# Nothing of this job goes to the real home: Blender's own files and the cards' compiled kernels are kept in a folder
# of the job, the kernels from a copy of the site's warm cache (a cold card compiles for minutes).
T=${TMPDIR:-/tmp}/c2v-truth-${SLURM_JOB_ID:-$$}
mkdir -p "$T/home" "$T/nv" || exit 1
[ -d "$SITE_GPU_CACHE/ComputeCache" ] && cp -r "$SITE_GPU_CACHE/ComputeCache" "$T/nv/"
export HOME=$T/home XDG_CONFIG_HOME=$T/home/.config XDG_CACHE_HOME=$T/home/.cache CUDA_CACHE_PATH=$T/nv/ComputeCache TMPDIR=$T
date '+%F %T start'
"$PY" -u "$TREE/drivers/truthrun.py" "$@"
rc=$?
echo "truth run exit code $rc"
"$PY" -c 'import shutil, sys; shutil.rmtree(sys.argv[1], ignore_errors=True)' "$T"
date '+%F %T end'
exit "$rc"
