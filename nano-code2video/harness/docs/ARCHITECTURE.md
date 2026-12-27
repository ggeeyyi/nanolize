# Architecture

This page explains how the parts of **nano code2video harness** work together. Each part links to its own guide. [docs/MAP.md](MAP.md) lists every program in one line.

Three ideas carry the design.

1. **The scheduler is a program, not an agent.** It owns the task graph of one run, hands files from one stage
   to the next, keeps the clocks and counts the votes. It decides nothing about the picture.
2. **The run folder is the whole state.** Everything a run knows is files in one folder on the shared file
   system: the journal of tasks, the queue, the hand-overs, the ballots, the frames. Any process may die and be
   started again on any node.
3. **Sessions are isolated and short.** A model session sees one work folder inside a sandbox, does one task
   against a clock and hands in files. Sessions never talk to each other. Where several versions compete, fresh
   sessions that see only the pictures choose between them.

## The parts

```mermaid
flowchart TB
  subgraph login["Login node: light processes only"]
    L["tools/launch.sh POOL ..."]
    M["pool/mkrun.py: validate the config,<br/>pin the run to the install, register it"]
    S["pool/supply.py: one process;<br/>orders and releases Slurm jobs from demand"]
    L --> M
    L --> S
  end

  subgraph pool["Pool folder on the shared file system"]
    I["install: frozen copy of one commit<br/>(install.json: commit and digests)"]
    R["RUN/: config.json, tasks/ (journal), lease/,<br/>q/ (task queue), hand/, stage/, reports/,<br/>farm/ (frame queue), film/, events.jsonl"]
    N["nodes/ (heartbeats), holds/, alarm.log,<br/>supply.out, runs.txt"]
  end

  subgraph node["Compute node: one Slurm job = one node agent"]
    A["node/head.sh -> node/agent.py"]
    D["sched.py (a scene) or drivers/film.py (a film):<br/>hosted by whichever node finds the run without one"]
    B["node/box.sh: the sandbox around every session<br/>and every Blender task"]
    X["sessions: Codex CLI or Claude Code<br/>(authors, reviewers, judges)"]
    C["code tasks: build, preview, lock, proof"]
    W["node/pworker.py: farm workers,<br/>one per free GPU"]
    A --> D
    A --> B
    B --> X
    B --> C
    A --> W
  end

  M --> R
  S -- "sbatch node/head.sh" --> A
  D -- "writes tasks" --> R
  A -- "claims tasks, returns results" --> R
  W -- "claims chunks, publishes frames" --> R
  A -- "heartbeat" --> N
  S -- "reads demand" --> N
  S -- "reads queues and forecasts" --> R
```

### Pool and install

A **pool** is a folder that holds runs, the nodes that work on them and one supply. `tools/launch.sh POOL init`
freezes the committed install into a copy for the pool (`git archive HEAD`) and writes `POOL/install.json` with
the commit and a digest of every program. A run is pinned to those digests ([pool/release.py](../pool/release.py)); a node
whose code differs refuses the run and leaves with exit code 78. This is why the install must be a clean Git
checkout, and why work on the tree can go on while a pool runs.

What belongs to one cluster and one account (the Slurm account and partitions, what a node of each kind asks
of Slurm, where Blender, `ffmpeg`, bubblewrap and the model CLIs are, the logins, the default models) is not in
the programs but in the **site file**, read by `siteconf.py` ([docs/SITE.md](SITE.md)). `init` copies the site
file into the pool's install and records its digest, so a pool keeps the site settings it was made with.

### Supply

[pool/supply.py](../pool/supply.py) is one light process on the login node. Every 30 seconds it reads files only (node
heartbeats, the runs' queues, farm forecasts) and decides which Slurm jobs to ask for: nodes for sessions (few
GPUs, several sessions per GPU), nodes for frames (any shape the cluster has free, may be preempted), and nodes
without a GPU for judges, reviewers, sound and schedulers. Its limits (`--max-sess`, `--max-farm`, `--farm-gpus`,
`--max-gpus`) are hard. Nodes that are no longer needed leave by themselves. The options are in
[docs/CONFIG.md](CONFIG.md); when frames-only nodes are ordered ahead of a farm is in [docs/FARM.md](FARM.md).

### Node agent

Every Slurm job runs the same program, [node/agent.py](../node/agent.py), started by [node/head.sh](../node/head.sh). It pulls work
from all runs of the pool: it claims a task by an atomic rename in `RUN/q/`, starts it in the sandbox, supervises
it against its clock and writes the result record. Several sessions share one GPU; a task that times renders gets
a GPU to itself. GPUs without sessions run farm workers once a farm is open. When a node is told to stop, its
tasks go back to the queue; tasks held by a node whose heartbeat has stopped are taken back by any other node.

### Scheduler

[sched.py](../sched.py) runs one scene; [drivers/film.py](../drivers/film.py) runs a film of several scenes and starts one
`sched.py` per scene. Both are built on [common/lib.py](../common/lib.py): every task is written to the journal
(`RUN/tasks/NAME.json`) before it is handed out, and exactly one scheduler holds the lease (`RUN/lease/`) and
writes a heartbeat. A node that finds the heartbeat stale starts the next term; a restarted scheduler walks
through the same stage code and does not hand out a journalled task twice. In a run of Codex sessions only
(`models`: `codex`) a task that its caller wrote for a Claude session says in `dropped` which of its options the
Codex session does not take (`tools`, `effort`, `model`, `max_px`, each with its value). Not ready in this release: a run of one model tool (`models`: `codex` or `claude`; the site's `models.mode`). Leave both keys absent; see "Known issues" in CHANGELOG.md.

The models mode of a run is a fact of the run: `pool/mkrun.py` writes it into `RUN/stamp.json` (no file for a run
of both tools on Slurm), and a program reads that file once when it takes the run as its own: a scheduler at its
start, and the commands that work on a run without a scheduler (`checks/pilots.py`, `checks/realcheck.py`,
`drivers/proofrun.py`, `drivers/second.py`, `redo.py --from 5-fix`). A scheduler that finds a config that names
another mode than the stamp, or a `stamp.json` that is no stamp, writes one line and leaves with exit code 78
before it writes anything into the run, for a film as for a scene. (These two are what the node agent's loop
starts. Another driver that takes such a run ends with the same line and exit code 1, as it ends on a run of
another install.) The start opens no `config.json` of its own: it holds the stamp against the config the check
of the install has just read. A stamp belongs to one name for good:
`pool/mkrun.py` refuses, before it makes anything, a folder that already holds a `stamp.json` and is no run. And
a run that gets a stamp takes no name `POOL/runs.txt` already holds, removed since or not: `pool/mkrun.py` refuses
the run, `drivers/second.py` the second version, and a film that has a stamp does not start when the list holds
the name of one of its scene runs (choose another name, or another film name). A run of both tools on Slurm has
no stamp and reads no `POOL/runs.txt` for this. The file `stamp.json` itself is still looked for in every run
folder, also with every key absent, in two places. `pool/mkrun.py` refuses to make a run in a folder that holds
a `stamp.json` and no `sched.json`. And the start of every run looks for `RUN/stamp.json`: with no file the run
starts as it always did; a file that is no stamp, or a stamp that says `local` or one model tool beside a config
that does not name it, stops the start with the one line and the exit codes named above. With every key absent
no program of this tree writes that file: it is in such a folder only when a person or another tool laid it
there, or when the folder is left from a run that was made with one of the two choices.

A process keeps the stamp it started its run with, for as long as it lives: the mode and the backend. A
scheduler of a run that has a stamp asks for the stamp again before every session it makes and before a film
hands its stamp to a scene. When `stamp.json` is gone, is no stamp, or names another mode or another backend,
the session is not started and nothing of it is made (no folder, no task, no home taken). The scheduler stops
and waits as at a gate (below): `RUN/blocked.json` of the kind `StampChanged` names the run, what it was started
as, what the file says now and the way on; one line goes to `POOL/alarm.log`; the exit code is 2. Nothing changes
in the living process. This is the one place that judges a changed stamp (`lib.still_made`); a part that keeps a
fact of the stamp for itself takes it from `lib.started_stamp()`. Put the file back as it was and resume
(`python3 gate.py RUN --resume`): the run goes on. The marker carries the stamp of the start as a field
(`stamp`), and `gate.py RUN --resume` looks before it moves a marker of this kind (`lib.stamp_door`): while the
folder does not hold that stamp again, it says in one sentence what the file says now and the way on, ends with
exit code 1 and leaves the marker as it is, byte for byte. A marker of this kind without the field is not
resumed either. A marker of any other kind is resumed as before; nothing is read or loaded for it.
A run of one tool that is started without the file, or with
another mode in it, refuses with exit code 78. For that, every door that makes a run of one tool writes the mode
into the run's `config.json` beside the stamp: `pool/mkrun.py` (also when the mode came from the site file), a
film for each of its scenes, `drivers/second.py`, a continued scene, `drivers/variant.py`. The stamp stays the
one truth; the config is only held against it at a start. A run of both tools gets the config it was given, byte
for byte. A config whose `models` is null names no mode, as one without the key: that is the reader's rule
(`siteconf.models_mode`), and every door asks in that one way, so the mode is written where the null stood.
The other half of the rule: a stamp that names one tool beside a config that names no mode refuses
with 78 as well. No door makes such a run, so the stamp was laid into the folder later, and a file laid into the
folder of a run of both tools does not turn it into a run of one tool.

The backend has the same witness. Every door that makes a run on another backend than Slurm writes that backend
into the run's `config.json` as `backend`, beside the stamp: `pool/mkrun.py` (it also makes a second version and
a continued scene), a film for each of its scenes, `drivers/variant.py`. A start holds the two against each
other in one place (`siteconf.backend_held`). A config that names a backend its stamp does not have (the stamp
is gone, or is another one) refuses with 78 in one sentence, and so does a stamp of another backend beside a
config that names none. So a `local` run whose stamp is gone does not start as a run on Slurm, and a stamp laid
into the folder of a run on Slurm does not turn it into a `local` run. The key is a witness, not a choice:
`pool/mkrun.py` refuses, before it makes anything, a config that names another backend than its site's, also in
`scene_cfg` and `graphic_cfg`. A run on Slurm gets the config it was given, byte for byte, and its start reads
nothing more for this: the check is two lookups in what the start already holds.

Limits. A process that started a run without a stamp asks nothing after its start, so a stamp that appears in
a living run of both tools on Slurm is not seen until a process starts (that start refuses a stamp of one
tool or of another backend, as above). The witnesses stand in the config: a run whose `stamp.json` and whose
config keys `models` and `backend` are all taken away is a run of both tools on Slurm. (On a `local` site the
worker refuses a run whose stamp does not say `local`.) A `local` run made before the key `backend` existed has
no witness in its config; it has the pin of other program bytes, and ends on the check of the install before its
stamp is looked at. A film or scene that is refused with
78 is started again by the node agent up to 12 times before the alarm, as for every scheduler that ends.

The commands that work on a run without a scheduler (above) hold the stamp against the config too, at the place
where they take the run as their own (`lib.stamp_bound`). It asks the one comparison a start asks
(`lib.stamp_held`), so such a command takes no run a start would refuse for its stamp: it ends with the one line
and exit code 1. `checks/pilots.py` asks as the first statements of `finish()`, before it writes anything;
`checks/realcheck.py` right after it read the config; `redo.py --from 5-fix` in the check of the election, before
it moves anything; `drivers/second.py` when it binds the copy it works on, with the config of the scene it copies
from. A run of both tools on Slurm has no stamp, and the check is then two lookups in what the command already
holds: no file is opened for it, and the command gives the bytes it gave before.

Limits of that check. `drivers/proofrun.py RUN --collect` has no config in hand where it binds, and opens one
only for a run that has a stamp. So a run whose stamp is gone is NOT SEEN there (a `local` run, or a run of one
tool, with the witness in its config and no `stamp.json`): it goes on as a run of both tools on Slurm. That
command copies a report and starts nothing. The check is not before every read: `redo.py` has read the run's
config and stages before it, and `drivers/second.py` has made its copy and copied the scene's inputs into it
(the copy is removed, as at every other end of that command; `pool/mkrun.py` and `lib.same_stamp` end a copy
whose stamp is not its scene's before this line is reached). A stamp beside a config that names nothing is
refused in words that are true of both ways it can come about: the stamp was laid in later, or the run was made
by a tree from before the witness. Only a development tree of this line makes the second kind (for the mode: one
from before every door wrote `models`; for the backend: one from before the key `backend`); the reference makes
no stamp at all. `redo.py` and `drivers/second.py` check the install first, so such a run ends there on its pin;
`checks/pilots.py` and `checks/realcheck.py` read no pin, and `drivers/proofrun.py` goes past it with
`--other-release`, so there the sentence of this check is what such a run gets. A start's sentence is unchanged.

The connector switch. A Claude session reaches, through its login, the claude.ai connectors of the account. With
the switch on, every Claude task of the run starts with `ENABLE_CLAUDEAI_MCP_SERVERS=false`; the command line and
the session's home do not change.
That a session started with that name gets no connector was checked once by hand, with Claude Code 2.1.358; the
tests do not cover a real session.
The box (`node/box.sh`, `node/box2.sh`) hands that name in, as the fixed value
`false`, only by a mark of the harness's own: `C2V_NO_CONNECTORS`, set by the node agent to the session home it
gives the box. The box resolves the mark as it resolves that argument and hands the name in only when the two are
the same folder. It never reads a variable named `ENABLE_CLAUDEAI_MCP_SERVERS` from the environment of whoever
started its caller, and a mark that names no session (inherited from a shell, or another session's) does nothing:
so a caller that sets no mark (a proof run; the probe of a hold on a site of `slurm` and both that names nothing)
starts the box as before the switch whatever its own environment holds. One function decides whether
it is on for a run, and words the reason: `siteconf.connectors(cfg, made)` gives `(on, why)` from the run's config
and its stamp and reads nothing. The order: the config names `no_connectors` (its value, both ways; in a made run
only the JSON value `false` turns it off); else a stamp of the backend `local` or of one model tool: on; else off.
A key whose value is null is a key not named: `no_connectors` in the config, as `models` there, and
`models.no_connectors` in the site file.
A run of `slurm` and both tools that names nothing is off, and is the run of before the switch: no task gets a
field, no name is in any environment, nothing is said and no file is written or looked for.
`siteconf.connectors_new(cfg)` answers the same for a run that is not made yet (`pool/mkrun.py`, `check`): the site
file may name `models.no_connectors`, and `mkrun.py` writes that into a config that does not name the key, so a
later change of the site file does not reach a run that exists. The scheduler decides once, at its start, from
the config the check of the install has just read (`lib.connectors`). A Claude task of a run whose switch is on
gets one field, `no_connectors`: true, in its record; the node agent takes the mark out of what it inherited and
sets it only for a task that carries the field, so the node reads no config, stamp or site key for it and the
environment of whoever started the agent decides nothing. A film writes its state into the config of each scene
it makes.
Where a key or the stamp chose the film's switch, that state is written over a `no_connectors` that the film's
`scene_cfg` or `graphic_cfg` names, without a word: the key there decides only in a film whose switch nothing
chose.
A variant gets the state of its scene in the same way: where a key or the stamp chose the scene's
switch, `drivers/variant.py` writes that state into the variant's config, so the variant's `connectors.json` says
what its scene's says (a variant starts no session). A second version (`drivers/second.py`) and a continued scene
are new runs that `pool/mkrun.py` makes, and each decides its own switch as a run made now does: a second version
with the config of the scene it copies (a key named there is named in the copy), a continued scene without the
old key (`adopt.CREW`). Every program that starts through `lib.init` (a scene's scheduler, a film, a variant, the experiment
drivers) says the state and the reason in one line of its log and writes them into `RUN/connectors.json`
(`{"on", "why"}`), but only where the switch is on or the config names the key.

Limits of the switch. A caller that writes another string into the mark than the session home it hands the box
gets the connectors back without a word; the mark has two writers, the node agent and the probe of a hold. The
reports do not carry it: the fact stands in `RUN/connectors.json` and in the line of
the start.
The field is put on a task where the task is handed out, and the node looks at the field only: a Claude task
that was handed out before the key was written into the config of a run that exists keeps the state it was
handed out with, on or off, also when it starts after a later start of the run has said the other state. So the
key is set before the run starts.
In a run of Codex sessions only the switch is on and has nothing to act on. A program that binds a run by hand and never starts through `lib.init` decides
at its first question after `lib` holds the config of the run: the program gave it to `lib` where it bound the
run, or `lib.cfg()` has read it for a reason of the program's own, or a film driver hands its own config in where
it makes a scene. For a run without a stamp the switch itself never opens the config, so such a program makes no
file call more than before the switch. The corner this leaves: in a program that never starts through `lib.init`
and holds no config, a run of `slurm` and both tools whose config names `no_connectors`: true is taken as off
until that program's `lib` has read the config. The corner is empty today. Five programs bind a run by hand.
`redo.py` and `drivers/second.py` give `lib` a config where they bind (`second.py` the one of the scene it copies
from) and hand out nothing. `drivers/proofrun.py`, `checks/pilots.py` and `checks/realcheck.py` give none, and
the commands that bind there only collect: they hand out no task. On a run that a scheduler has started once,
`lib.submit` ends a process that did not take the lease through `lib.init`. A session made with the kit's agents
file makes `lib.new_session` read the config, and a Claude task that answers by a schema (every judge) makes
`lib.submit` read it, before the switch is asked. A run with a stamp of a new mode is not in the corner: with no
config held, the switch reads it through `lib.cfg()`, once.

The probe of a hold (`node/hold.py`) is one Claude request of a pool, not a task of a run, so no run's switch
reaches it. It follows the site in force, by the same function: it sets the mark, to the session home it gives the
sandbox, where the site file names a new mode (a backend other than `slurm`, or one model tool) or names
`models.no_connectors` true; it sets nothing where the site is `slurm` and both tools and names nothing, or names
the key false. It takes a mark it inherited out. Nothing is read for the decision.

A **gate** is a check after which the scheduler declines to go on (too few successful authors for a shot,
evidence that no longer matches its receipt, a contest with no valid ballot). The scene has not failed: it
writes `RUN/blocked.json` with the reason and the ways to go on, raises one line in `POOL/alarm.log`, and waits
for `launch.sh POOL resume RUN`. The exit codes and the list of gates are in [SCENE.md](../SCENE.md), section
"Gates, holds and protected values".

### The box

Every session and every Blender task runs inside [node/box.sh](../node/box.sh), a bubblewrap sandbox. The real home is
hidden wherever it is (all of `/home`, and a home that lies elsewhere gets an empty folder in its place). The
shared file systems are hidden when the site file lists them under `box.hide`; with an empty list a session
can read on them whatever the account can read. Visible are the task's work folder (read-write), a home folder made for this
one session, Blender, the two model CLIs, `ffmpeg`, the kit (`~/kit`: helpers, craft cards, facts about the
machine; read-only) and, when the run's config says `assets`, the asset library (read-only). Inside the box
the session's home is always `/home/c2v`; the optional site key `box.aliases` shows it under earlier names as
well, for continuing scenes that an install with another name for that home delivered. The GPU and the
network to the model API pass through. Each session home holds a copy of the login whose refresh token is
blanked, so a session can never rotate the real login ([pool/mkrun.py](../pool/mkrun.py)). Only a task marked `web` (a
research session) may search and read the open web.

### Holds

When a model account refuses work (a spend cap, a login that ended, sessions that end without a step of work),
[node/hold.py](../node/hold.py) opens a **hold** on that kind of session for the whole pool: none starts, none is written
off, the clocks of waiting tasks stand still, and the supply orders nothing for them. A probe asks the account
again and lifts the hold when it answers. A hold is never worked around with another account or key.

## Stages of a scene

```mermaid
flowchart LR
  ref["0-ref<br/>research<br/>(optional)"] --> lead["1-lead<br/>story, shot contracts,<br/>blockout, packages"]
  lead --> build["2-build<br/>one builder per package;<br/>lighting, cameras,<br/>sound, simulation"]
  build --> look["3-look<br/>integrator;<br/>vote: lighting"]
  look --> shots["4-shots<br/>round 2 per package;<br/>candidates per shot;<br/>lock; vote: shot"]
  shots --> owner["4-owner<br/>package repair<br/>(optional)"]
  owner --> fix["5-fix<br/>fix per chosen shot;<br/>lock; vote: keep the fix?"]
  fix --> farm["6-farm<br/>every frame<br/>on the farm"]
  farm --> qc["6b-qc<br/>quality check<br/>of the frames"]
  qc --> film["7-film<br/>sound joined;<br/>masters encoded<br/>and read back"]
```

A stage ends when all its tasks are in or when its clock runs out. What each session is told about the stages
is the table in [SCENE.md](../SCENE.md), section "The team and the clock"; the stage names are those of
`RUN/stage/*.json` and of the event log. With `mode: solo` one session makes the scene alone and the lock, farm
and encode stay the same.

A **film** adds four stages around the scenes ([drivers/film.py](../drivers/film.py), [docs/FILM.md](FILM.md)): research for
the whole film (`0-ref`), a showrunner who writes what must agree across scenes and one text per scene
(`1-show`), the scenes side by side, each with its own scheduler (`2-scenes`), an editor (`3-edit`), and the cut
with judges who say whether the frames on both sides of each cut belong to the same film (`3-cut`). A delivered
film can be revised from viewing notes ([docs/FILM.md](FILM.md), "revising a delivered film").

### Lanes

A **lane** is work that runs beside the main stages and joins them at a fixed point: the simulation that
computes motion from data, the sound that follows the finished picture, baked media (gas, smoke, liquid), the
plan of a human figure. Their runner and modules are in `lanework/`. The optional film lanes (graphics on the
picture, 2D design sequences, archive material, people driven by motion capture) are described in
[docs/LANES.md](LANES.md). Every lane is off unless its config key is set.

## Judges and blind votes

Wherever versions compete (lighting, cameras, hard packages, shot candidates, a fix against the version before
it, finishes) the scheduler renders the same views of each version and asks fresh sessions, the **judges**, to
choose. A judge sees the pictures and a question with a fixed answer schema, never the code and never who made
which side. Seats come from two model families (Codex CLI and Claude Code) unless the config turns one off.
[common/ask.py](../common/ask.py) holds the rules:

- **Receipts.** A Claude judge gets its pictures inside its one message and has no tool; the node keeps a
  receipt of what was sent, and a ballot counts only if the receipt names exactly the pictures of its question.
- **The same picture twice.** A pair whose pictures do not differ is not sent to anybody; the seat is recorded
  as a tie, marked `identical`.
- **Control pairs.** A share of seats (`control_share`) gets a twin whose two sides are one and the same
  picture. The twin's answer goes to `RUN/reports/controls.jsonl` and to no decision; it measures how often a
  judge names a side when there is none.

Besides votes there are **close looks** (seats that answer yes or no about one named detail, at 1:1), reviewers
and checklists (they write notes for the next author), and report-only checks whose findings can be followed to
a fix or closed (`closure`, [SCENE.md](../SCENE.md)). How versions of a hard package are compared is in
[SCENE.md](../SCENE.md), "Versions of hard packages"; the round in which a finding goes back to the author of
the package that caused it is in [docs/OWNER.md](OWNER.md).

## Locks

A **lock** is the step that turns an author's code into the file the farm will render. It is a code task with
a GPU to itself ([kit/shotcheck.py](../kit/shotcheck.py)): it builds the shot, forces the contract's values
(frame range, rate, resolution), decides the motion blur, times a frame, sets the sample and time limits, saves
the file again, renders the proof pictures that reviewers and judges will see, and checks the rules of the
contract (`not_black`, `resolution_ok`, `time_ok`, `must_see_ok` and others). Its report and digests are the
evidence behind every later decision about that version ([common/evidence.py](../common/evidence.py)): a
version whose evidence is gone or no longer matches is a gate, not a guess. A long take is also looked at over
its whole length, on a reel.

With `lock_queue` the independent pictures of a lock are shared with idle farm workers and the chosen shots are
rendered while the fixes run ([docs/FLOW.md](FLOW.md)). `drivers/take.py --locks --only` repeats one lock that ran out
of time ([docs/RELOCK.md](RELOCK.md)).

## Farm

When the shots are chosen and locked, the scheduler cuts their frames into chunks in `RUN/farm/todo/` and opens
the farm. Workers ([node/pworker.py](../node/pworker.py), one per free GPU on any node of the pool) claim a chunk by an
atomic rename, load the locked file, render with Cycles and publish frame by frame; a chunk that comes back
costs only the frames that were not finished ([common/fq.py](../common/fq.py)). The price of a frame is re-estimated from the
frames that have come back, and the supply follows the remaining need ([common/farmprice.py](../common/farmprice.py),
[docs/FARM.md](FARM.md)). Each frame is published with a small record of its own, written last: a frame without
it does not count as done.

After the farm, `6b-qc` reads the frames (flicker, steps, soft frames) and `7-film` joins the sound and encodes
`film_4k.mp4` and `film_1080.mp4`. Every encoded file is read back and must be what was meant: its pictures,
its sound, its colour tags. `RUN/film/delivery.json` says what was delivered and what it lacks.

## Proof

For a scene whose motion comes from data (a program integrates something and the picture is keyed from its
numbers), a **proof** run answers three questions with evidence: is the program a simulation, does the picture
move as the data says, and can a viewer see it. It is one CPU job without a model ([drivers/proofrun.py](../drivers/proofrun.py),
[docs/PROOF.md](PROOF.md)). Other views of a finished scene (a mesh view, one setting changed) are in
[docs/VARIANT.md](VARIANT.md).

## Records

| Record | Where | What |
|---|---|---|
| journal | `RUN/tasks/` | every task that was handed out, with its deadline |
| event log | `events.jsonl` in the film's run (a scene without a film keeps its own) | one appended line per event: task out, start, hand-in, retry, stage start and end, farm chunks, holds, blocks, anything done by hand |
| scheduler log | `RUN/sched.log` | the scene stage by stage, in words |
| stage records | `RUN/stage/*.json` | what each stage decided and why |
| ballots | `RUN/reports/` | every vote, the seats behind it, identical pairs, controls |
| delivery | `RUN/film/delivery.json` | what was delivered and what it lacks |
| reports | `RUN/report.json`, `POOL/pool_report.json` | tasks and time per stage; nodes, GPU hours and model use of a pool |
| usage | `python3 usage.py RUN` | model tokens and cost by session and attempt, kept work and void work apart |
| alarms | `POOL/alarm.log`, `POOL/supply.out` | what needs a person; every order and why |

`redo.py`, `restart.sh`, `node/hold.py open|close` and `pool/supply.py cancel` write a `hand` event themselves; for
anything else done by hand, `python3 records.py RUN note "what and why"` keeps the record honest
([SCENE.md](../SCENE.md), "The film's record"). [report.py](../report.py), [poolreport.py](../poolreport.py),
[usage.py](../usage.py) and [records.py](../records.py) read these files; reading the usage of a run opens
gigabytes of session logs and belongs in a job on a compute node.

## Where to read on

| Question | Page |
|---|---|
| Which program does what, and who imports it | [docs/MAP.md](MAP.md) |
| Every setting, environment variable and supply option | [docs/CONFIG.md](CONFIG.md) |
| What belongs to your cluster | [docs/SITE.md](SITE.md) |
| How to start, and what it costs | [docs/QUICKSTART.md](QUICKSTART.md), [examples/README.md](../examples/README.md) |
| What a session is told | [SCENE.md](../SCENE.md), `roles/`, `judge/`, `kit/` |
| What does not work yet | [docs/LIMITATIONS.md](LIMITATIONS.md) |
