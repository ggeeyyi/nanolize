# One model on every seat

> **Experimental in v0.2.0.** Keep both model tools enabled. Leave `models` out of the run configuration
> and `models.mode` out of the site file. Single-tool mode is still under review.
> See the [known limitations](LIMITATIONS.md#features-under-review) and [changelog](../CHANGELOG.md).

This page describes how the experimental mode assigns work and records the model that performed it.

A run may use one model tool only: the config key `models` is `"codex"` or `"claude"` ([CONFIG.md](CONFIG.md)),
or the site has only one (`models.mode`, [SITE.md](SITE.md)). The choice is made once, when the run is made, and
kept in the run (`RUN/stamp.json`). From then on the mode is a fact of the run: every program reads it there and
none asks the site again, so a finished run says the same on any machine. This page says what such a run counts,
what its records say, and what it cannot claim. A run of both models (no `stamp.json`, or one that says `both`)
is not touched by any of it: its tasks, texts, votes, rules and records are what they were. The one program that
knows the difference is `common/onemodel.py`.

How it is built: no line of an older program was changed. The line that makes a row, a record or a sentence
stays as it is, and a line after it hands the thing to a function of `onemodel.py`, which does nothing in a run
of both models. Where a rule goes by family, a branch for the one-model run stands before the older line.

The stamp of a run has one keeper, `siteconf.made`: it looks at the file once per process and run folder (two
calls without the file) and keeps the answer. `onemodel.py` keeps none and asks it at every question. A scheduler
asks first when it starts (`lib.init`, before anything is written into the run), and two things stop the run
there with one sentence, exit code 78 and no task started: a `stamp.json` that is not a stamp, and a one-model
stamp in a tree that has no seat seam ("this tree has no seam for one model"). The photograph check started on
its own (`python3 checks/realcheck.py RUN`) asks at its start too. A program that did not start that way and
meets a file that is no stamp ends with the same sentence at its first question; no `try` of an advisory step
passes it over.

## 1. The limit, first

Equal seats and thresholds are not an equal jury. The two models were measured on the same pictures, in runs of
both (the close look, three seats of each model per element):

| what | Claude seats | Codex seats |
|---|---|---|
| answers rejected, 168 looks of 21 delivered runs (504 answers each) | 119 (23.6 %), effort high | 13 (2.6 %), effort medium |
| looks in which a majority of the three seats rejected | 39 | 4 |
| looks rejected by these seats only | 54 | 5 |
| looks rejected by both | 3 | 3 |
| looks in which a majority of both rejected ("address") | 1 | 1 |
| asked again about unchanged pictures: the count moved on 6 of 12 elements | every change | none |
| another project, Codex at effort high (other scenes, an earlier tree: not a controlled comparison) | 30 of 53 (56.6 %) | 12 of 48 (25.0 %) |
| the same, one run, Codex at effort ultra, Claude at xhigh (not a controlled comparison) | 5 of 46 | 0 of 48 |

What follows:

- A run judged by Codex alone is, by this record, a much milder jury than a run of both. It will raise far fewer
  rejections, findings and fix rounds. A low count there is not a clean film. In the mode `codex` the review seats
  run at effort high, not at the medium of the measured runs (section 3). The one figure for Codex at high, 12 of
  48 (25 %), is from another project: other scenes and an earlier tree, not a controlled comparison. It does not
  show that high makes the two juries equal.
- A run judged by Claude alone rejects far more than the Codex half of a run of both, and its two panels will
  reject the same element more often than two families did. Expect more rejections, more fix rounds and more
  items left.
- No count of a one-model run is agreement between models, and none is the count a run of both would have given.
- Two panels of one model are six like seats split by name. The rule of the two families was measured with two
  different models on its two sides. Where it operates with one model on both sides, at equal prompt, pictures
  and effort, was measured in no run.
- `judged_by.effort` is what the review seats were asked to work at. What a session ran at is in its own record.
- Which of the two models is right was not measured. A test on pictures of known truth is planned on the motion
  line, with three arms: Claude at high, Codex at medium, Codex at high. Its result belongs here when it exists.

Every record and report of a one-model run says which model judged and at which effort (section 3), so a reader
never takes its counts for those of two models.

## 2. What the rules do

The seat names `codex` and `claude` stay in the lists of seats, in the names of the tasks and in the records. In
a one-model run they are two **panels** of the one model: the same seats, as many of them, the same thresholds,
the same arithmetic. No rule passes because a family is missing, and no check is dropped.

There are four kinds of run. Column 2 is the reference and is not changed by anything here: the older key
`no_codex: true` in a run of both models puts a Claude session on every seat and reads the two names as ONE
family. Columns 3 and 4 are the one-model modes, with or without `no_codex` beside them. For the question which
tool sits on a seat, `models: "claude"` is the path of `no_codex`. For the rules it is two panels, as `codex` is.

| place | both models | `no_codex: true` in a run of both (the reference, unchanged) | `models: "claude"` | `models: "codex"` |
|---|---|---|---|---|
| close look, level `address` (`pilots.sat`, `pilots.outcome`) | a majority of the judges of every family rejects | cannot be reached: the six seats are one family, the record says `one_family` | a majority of each of the two panels rejects: the same seats and count as with both models; the record says `one_model`, `panels` | as `claude` |
| close look, level `advise` | a majority of one family, or one item failed by two judges | a majority of the six, or one item failed by two judges | a majority of one panel, or one item failed by two judges | as `claude` |
| what reads `address`: the fix that must address it, the note of closure before the fix, one more round, what is left as still rejected, the gate of a revision (`revise_close`) | can fire | never fire | can fire, on the same answers as with both models | as `claude` |
| a fix or a finish that makes an element worse (`closure_drop`) | counts judges, not families | the same | the same | the same |
| pooled votes: cameras, lighting, shot pairs, the hero, the fix, the finishes, layers, graphics, the keep rule of a revision, the continuity of a film | every seat counts | the same | the same | the same |
| independent versions (`hard_versions`, `versions.judges`) | both orders and one control in each family | one family: half the seats, one control | both orders and one control in each panel: the seats of a run of both | as `claude` |
| photo controls (`photo_floor`) | every family is calibrated, and only agreement of every calibrated family answers | one group is asked | each panel is calibrated on its own seats, and only agreement of both answers | as `claude` |
| what the launch says about the gate (`profiles.preflight`) | nothing | "the veto needs two judge families" (also with `fable: false`) | nothing, unless `fable: false`: then "the veto needs two panels of judges" and the lines of the one-panel case below | as `claude` |
| a contest that did not hear a whole group (`sched.silent`) | the family is named | one kind of session: named only when nobody answered | the panel is named, as a panel; the record says `tool` | as `claude` |
| the second wave (`judge_waves`) | goes by the seat's name | the same | the same | the same |
| single seats: triage, the critic, the plan reader, the frame tiles, the owner's checks | one seat | the same seat, a Claude session | the same seat, a Claude session | the same seat, a Codex session |

Where `models: "claude"` differs from `no_codex: true` alone, and why. Both put a Claude session on every seat.
`no_codex` then counts one family: the close look cannot reach `address`, so no fix is told what it must
address, closure opens no further round, the gate of a revision cannot fire, and the versions vote and the
photo controls ask half the seats. That is easier to pass than a run of both models, and it stays exactly so
for a run that asks for it without the key `models`. `models: "claude"` keeps every check of a run of both
models: it is the dearer and the stricter of the two. It was built so because the owner's condition for a
one-model run is that no check is skipped to get through. Its limit is section 1: two panels of one model are
not two families.

The record of a close look says `one_model` and `panels` beside its level, and `tool` in the votes of each panel.

### A run that removes its second panel

`fable: false` keeps its meaning in every mode: it removes the seats named `claude`. In a one-model run that
leaves ONE panel. The run says so before it starts: `pool/mkrun.py` prints the lines below and keeps them in
`RUN/preflight.json` (key `one_panel`), the last line of the run and `report.py` repeat them. `pool/profiles.py`
asks no site for this: the maker of the run says the mode once, `profiles.models(mode)`, before it calls
`profiles.preflight`. Where no mode was said, every function of `profiles.py` does what it did.

- close look: `address` needs both panels and cannot be reached. No fix is told what it must address, closure
  opens no round for a rejected element and leaves none as still rejected, and the close-look veto of a revision
  cannot fire;
- votes: no third seat on cameras, lighting, shot pairs, the hero, the fix, the finishes, graphics and
  photographs; no motion seats unless `motion_judges` names some;
- round two: no critic reads the shots;
- versions and photo controls: one group of seats, half the seats and half the controls.

Leave `fable` out to keep both panels.

## 3. What the records say

Only in the modes `codex` and `claude`. A run of both models has none of these fields.

- `judged_by`: `{"mode", "tool", "model", "effort", "effort_from", "seats": {seat name: tool}, "note"}`.
  `model` is the model the run asked the tool for: for Codex the model line of the settings the run's review
  homes are made of (`mkrun.py --model`), for Claude the site's `models.claude` as the scheduler holds it.
  `effort` is the reasoning effort the seats that judge and review were started with, and `effort_from` says
  where it came from. Both are what `lib.review_effort` returns, the one function that starts those seats:

  | mode | the config names `review_effort` | it does not |
  |---|---|---|
  | `codex` | that effort, `effort_from: "review_effort"` | `high`, `effort_from: "models: codex"` |
  | `claude` | that effort, `effort_from: "review_effort"` | `effort` is null, `effort_from: "cli default"`: no effort is passed |

  The tree's default for `review_effort` is none; `examples/minimal/minimal.json` names `"high"`. A program that
  reads a run and starts no session (`report.py`) repeats the `judged_by` a record of the run holds; where no
  record holds one yet, `effort_from` is `"not recorded"`. `seats` holds the panels the run has. `note` is the
  limit of section 1 in words.
  It is on: every stage record (`RUN/stage/*.json`), `RUN/pilots.json`, the ledger `RUN/findings.json` and the
  summary it keeps when the scene ends (`scene`), `RUN/revise.json`, the record of the photo controls
  (`RUN/photofloor/report.json`), `RUN/report.json`, `RUN/film/delivery.json`.
- In most judge records, `model` or `family` identifies the seat and `tool` identifies the CLI that ran the
  session. For the following optional checks, read the run's `judged_by` to identify the tool. Their rows
  contain panel names in `model` or `family` and omit `tool`.
  - `checks/closing.py` records second panels for `closure_repeat` and `closure_refuse_repeat` and the label
    reviewer for `closure_label`.
  - `lanework/motionlook.py` records the reviewers for `motion_look`.
  - `lanework/reopen.py` records seats and votes for `reopen_rounds`.

  The rows that include `tool` cover the camera, lighting, layer, hero and pair votes, the judges and
  the votes of a close look, the optical pairs, the versions vote, the plan readers, the triage seat, the owner's
  checks and the seats of an owner's point, the seats of a finding in the ledger, the tiles of the full-size
  reading, the questions of the photograph check (index, sort, line-up, tells, controls), the director's question
  and the sound seats of the lanes (the record and each seat's own file), the rows of a film revision and of the
  continuity of a film, the rows of the experiment drivers (`drivers/hero.py`, `dnexp.py`, `compare.py`).
  Three kinds of row keep in `model` what `lib.seat` answered, which is the tool already: a tile of the full-size
  reading, a line of `RUN/reports/controls.jsonl`, an answer in `RUN/reports/identical.json` (a seat whose two
  pictures are one picture: nobody is asked, and the row says which tool the seat is). There `tool` repeats it.
  The row of an AUTHOR's session is not a judge's row: it is marked by the seat seam (`lib.sat_by`), not here.
- `controls_dropped`: `{"n", "why"}`, only when a control twin of a judge seat was not asked. A twin is the same
  question with one picture on both sides; it decides nothing and shows whether a judge sees two like pictures
  as alike. It needs a session of its own. In the mode `codex` every twin needs a prepared home of the pool the
  seats that count use, so a run that is short of homes leaves twins out. The reference does that with one log
  line, or with none; a one-model run writes it down: the seats in `RUN/controls_dropped.json`, the count and
  the reason in the stage record of the stage in which it happened, in `RUN/film/delivery.json` and in
  `RUN/report.json`, and a last line `CONTROLS NOT ASKED: ...`.
- `backend`, `models` (the stamp of the run, `siteconf.made`): on `RUN/findings.json` and
  `RUN/film/delivery.json` of every run that has a `stamp.json`, which is every run not made by `slurm` and `both`.
- The last line of the run and the first lines of `report.py` say `JUDGED BY ONE MODEL: ...` with the model, the
  effort and the limit.
- Receipts. A receipt is a digest of its record (`lib.fingerprint`), and the rows inside it now hold `tool`. So
  the receipt of a one-model record never equals the receipt of a record of both models, even for the same
  answers. Compare such records field by field, not by receipt.
  Nothing is added to a record after its receipt was taken. Two stage records carry a receipt of themselves
  that their program checks after the stage: `3-cut` of a film (`drivers/film.py`: `changed cut record`) and
  `4-owner` of a scene (`checks/owner_stage.py`: `changed owner record`). There the stage's own function puts
  `judged_by` and `controls_dropped` in on a line BEFORE the receipt (`onemodel.stage`), so the receipt guards
  who judged as it guards the rest; `lib.stage`, which adds the two fields to every other stage record after
  its function has returned, adds nothing to a record that has a receipt. The other digests over a record were
  read against every line of this part, and each is taken after the marks or of a part that has none:

  | digest | where | when the rows it covers are marked |
  |---|---|---|
  | `receipt` of an election | `sched.py` (`r['receipt'] = lib.fingerprint(r)`), checked at the fix stage and by the owner stage | in `pair_result`, before the row is made part of the election |
  | `receipt` of the owner stage's `input.json`, `routes.json` | `checks/owner_stage.py` `once` | inside the function whose result is frozen (`owner_review.collect`, `route`) |
  | `decision` of an early close look | `checks/pilots.py` | `onemodel.looks` stands before it; the file is read back with the marks |
  | `request` of a cut | `drivers/film.py` (`lib.fingerprint([current, ed])`) | `ed` is the edit's stage record as written, marks included, on a first pass and on a restart |
  | the farm key of a scene | `filmwork/editsafe.py` | takes `_start` and `_end` of the farm's record only |
  | the digests of a variant | `drivers/variant.py` | of named fields, and of stage files as they stand on disk |

Not marked at the level of the record (their rows have `tool` where they name a seat, and the stage record that
takes them up is marked): the working states of closure (`RUN/closure/`), of the owner's rounds, of the
photograph check, of the lanes, and the records of the experiment drivers (`drivers/compare.py`, `dnexp.py`,
`hero.py`).

### A revision

A revision runs in the models mode of the run it adopts: one run tree never holds the votes of two modes. The
stamp goes with the run, and `RUN/revise.json` names the mode the revision ran in (`judged_by`). `adopt.seed`
compares the mode of the new run (its stamp) with the mode the delivered scene was judged in (the `judged_by` of
its final stage record, which it has read anyway: a run of both models has none) and refuses before it writes
anything where they differ, with one sentence that names the two modes and the key to make the run with. A run
of both models that adopts a run of both is asked nothing. The refusal comes when the scheduler of the revision
starts, so its run folder exists by then; a refusal before the folder is made belongs to the launch
(`pool/mkrun.py`, another part). A film-level revision is stopped the same way at the first scene it adopts;
the delivered film itself keeps no record of its mode that could be read at no cost.

### A run that waits for its stamp

The mode of a living run is the seat seam's word. The keeper of the stamp (`siteconf.made`) tells what the file
says now: "no stamp" once the file is gone. The seam (`lib.models_mode()` with no argument) holds the mode the
process STARTED its run in for as long as it lives; where a session would start it compares the keeper's answer
with that mode, and where they differ (no stamp, a file that is no stamp, another mode) it starts no session and
the run waits until the stamp is back with the same mode. `onemodel` keeps nothing: for the run the process
works on it asks the seam at every question (`onemodel.mode`, `onemodel.stamp`). So while a run waits:

- nothing is written in another mode: every row, record and sentence the scheduler still writes says the mode
  it started in, with the same `judged_by` as before, and a record that was being written when the stamp went
  is whole in that one mode;
- a record written before keeps its mark; nothing is taken out of it;
- `onemodel.stamp` gives `{"models": the started mode}` without `backend` (only the file knew it): a ledger or a
  delivery record that was first written before the wait keeps the `backend` it has, one that is first written
  during the wait has `models` and `judged_by` and no `backend`;
- a run that started with both models gets no mark from a stamp that appears or changes;
- a file that is no stamp ends no living scheduler through a line of `onemodel`. A process that was bound to a
  run by hand and never started still ends at its first question, with the sentence of the start.

This rests on the seam holding the started mode. A tree whose seam asks the keeper at every question follows the
keeper instead: there the marks stop when the stamp goes.

### A report on a run whose mode it cannot know

`report.py` is a reader: it starts no session and it does not end on what it finds. The mode of its run is not
known to it where `RUN/stamp.json` is no stamp, and where the stamp and the records do not say the same: a
record the report reads anyway (the stage records `0-ref`, `2-build`, `3-look`, the record of the fix, `6-farm`,
`7-film`, the delivery record) carries the `judged_by` of a one-model run and the stamp names another mode or
there is none. The second case is a run that waits for its stamp, seen by a report. Then:

- the report ends with 0 and prints what it prints for the run;
- ONE line, after what the delivery record says and before the numbers: `MODE NOT KNOWN: <why>. This report goes
  on and says nothing that depends on the mode: ... The records of the run: <what their judged_by says, or that
  none says who judged>.`;
- `report.json` has `judged_by`: `{"mode": "not known", "why", "recorded", "note"}` at its top. `recorded` is the
  `judged_by` a scheduler wrote into a record of the run, or null: read, not derived. There is no `tool`, no
  `seats`, no `effort`, no `controls_dropped`, and no line `JUDGED BY ONE MODEL`;
- no sentence of the harness that speaks of model families is printed: from that line on every text the report
  prints passes `onemodel.Unsaid`, which puts each of the six sentences of section 4 into words that claim
  neither two models nor one (third column there). The copies of the run's records inside `report.json` stay as
  the records are, and a sentence in which a record of a one-model run names its model is printed as it stands.

Not seen by the report: a run of both models whose stamp was changed to a one-model mode (its records say
nothing about who judged, as the records of a one-model run that has recorded nothing yet), and a contradiction
in a record the report does not read (`pilots.json`, the ledger, the other stage records). The start of a
scheduler is not a reader: it refuses a file that is no stamp in one line, with 78. `checks/closure.py` and
`checks/pilots.py` started by hand on such a run end with the sentence as before; only the report goes on.

### What a run with a stamp writes or prints that a run of both models on slurm does not

A run of both models on slurm has no `stamp.json`, and nothing below applies to it.

| where | the difference | which runs |
|---|---|---|
| `RUN/film/delivery.json` | the file always exists after the last line of the run, also when the run lacks nothing: it holds the stamp | every run with a stamp |
| `RUN/findings.json`, `RUN/film/delivery.json` | the fields `backend` and `models` | every run with a stamp |
| the records listed above | `judged_by`; `tool` on rows; `one_model` and `panels` on a close look | the modes `codex` and `claude` |
| the same records, `RUN/controls_dropped.json` | `controls_dropped`, when a control twin was not asked | the modes `codex` and `claude` |
| the last lines of the run, the first lines of `report.py` | `JUDGED BY ONE MODEL: ...`; `CONTROLS NOT ASKED: ...` when there is one | the modes `codex` and `claude` |
| the sentences of section 4 | they name the one model and its panels | the modes `codex` and `claude` |
| `RUN/preflight.json`, the lines `mkrun.py` prints | the key `one_panel` and its lines | the modes `codex` and `claude` with `fable: false` |
| the receipts of records | differ, because the rows hold `tool` | the modes `codex` and `claude` |

## 4. What the words say

Where a sentence of the harness speaks of model families, a one-model run names its one model and speaks of its
panels. The table is `onemodel.WORDS`; it is applied to sentences of the harness only, never to what a judge or an
author wrote. NAME is `Codex` or `Claude`.

| a run of both models | a one-model run | a report that does not know the mode (`onemodel.UNSAID`) |
|---|---|---|
| by judges of both model families | by two panels of judges of one model, NAME (with `fable: false`: by one panel of judges of one model, NAME) | by judges of both seat groups (mode not known) |
| the judges of every family | the NAME judges of both panels | the judges of every seat group (mode not known) |
| one family rejected it | one panel of NAME judges rejected it | one seat group rejected it (mode not known) |
| no family passed the controls | no panel of NAME judges passed the controls | no seat group passed the controls (mode not known) |
| no family with answers in both orders | no panel of NAME judges with answers in both orders | no seat group with answers in both orders (mode not known) |
| a majority of one family rejects it (the reason `intake` gives for an outvoted judge of a close look) | a majority of one panel of NAME judges rejects it | a majority of one seat group rejects it (mode not known) |
| the veto needs two judge families | the veto needs two panels of judges | the veto needs two seat groups of judges (mode not known) |

The seven are all the sentences of the programs that speak of model families: `tests/more/port_pm2_report.py`
reads every string constant of every program of the tree for the words "family", "families", "both models",
"cross-model" and the like, and fails on one that is not in the table (an eighth sentence must be added to
`WORDS` and `UNSAID`). A sentence that matches those words only inside one of the two wordings "a run of both
tools" and "a site with both tools", and has no word of judging in it (judge, vote, ballot, agree, reject, veto,
verdict, panel), is passed as what it is: it says what a mode is, of no run in particular. It finds literals of
`*.py` files only: a sentence built from pieces at run time, another wording, a text that is no Python and what
a judge or an author wrote are not found.

These reach a session in the review of a fix (the close look's items: the sentence over them and the two heads),
in the review of a closure round, and in the ledger's reasons. A kit is one folder for every run, so its text is
not changed: the note that points an author to a kit adds one sentence when the kit's text speaks of both model
families (`kit/closeup/README.md`). A session that opens that file without having got the note reads the old
sentence, "by judges of both model families": this is known and left.

## 5. For the owner: the reading that was built, and the others

Built (b): **two panels of the one model**, section 2. It is the reading that makes no rule easier to pass than
a run of both models has it on the same answers, and drops no check. It is not the same strength (section 1).

| | reading | what it changes against (b) |
|---|---|---|
| (a) | one family, as `no_codex` counts today: the six seats of a close look are pooled | `address` cannot be reached at all; `advise` needs four of six. The fix is never told what it must address, closure opens no further round and leaves nothing as still rejected, the gate of a revision cannot fire, versions and photo controls ask half the seats. Easier to pass than a run of both models: not built |
| (c) | one pooled majority of six for `address` | fires on every case of (b) and also on 3 + 1: harder to pass than (b), and no longer the arithmetic of a run of both |
| (d) | a majority of either panel is enough for `address` | every `advise` by majority becomes `address`: by the record a Claude-only run would reach it in about a quarter of its looks (39 of 168 for one panel) where a run of both reached it once. Many more fix rounds and items left |
| (e) | more seats per panel | already a config key: `pilot_close_judges` (default 3 per panel). It lowers the chance that one panel's count is an accident. It cannot add a second view: every seat is the same model. Cost per seat in the measured runs: about 0.12 USD (Claude) or about 23,000 input tokens (Codex) |
| (f) | the effort of the Codex review seats | built for the mode `codex`: they run at `review_effort` when the config names it, else at high. The other way is to leave them at the effort of the review homes (`mkrun.py --med-effort`, default medium), as Codex seats have it in a run of both: it costs less and is what a Codex seat always was. The record: 2.6 % rejected at medium (504 answers); 25 % at high (12 of 48) and 0 of 48 at ultra (one run), both from another project and not a controlled comparison |
| (g) | `fable: false` in a one-model run | built: the key keeps its meaning, the second panel is removed, and the run says so before it starts (section 2). The other ways: refuse the combination, or ignore the key in a one-model mode |

| (h) | a control twin that finds no home | built: in a one-model run it is written down (`controls_dropped`, section 3). The reference leaves a twin out without a word when the homes are short (common/lib.py:773-774), and with one log line when its session cannot be made (:776-777); a run of both models still does exactly that. The other ways: more review homes for a run in the mode `codex`, or a reserve of homes for the twins |

What `no_codex` and `fable: false` do to these rules in a run WITHOUT the key `models` is unchanged; it is reading
(a) and the one-panel case of section 2.

## 6. How it is held

- `tests/more/port_pm2_rules.py`: every rule of section 2 in the modes both, codex and claude, on the same
  answers.
- `tests/more/port_pm2_records.py`: every record and line of section 3, in the modes codex and claude. A stage
  that asks by its name (the cut of a film, the owner stage) counts the control twins since it began, not those
  of the whole run.
- `tests/more/port_pm2_absent.py`: a run of both models, with no stamp and with the stamp of another backend,
  gets nothing added to any record, row, line or sentence; after the first look the file is not looked for and
  not read again.
- `tests/more/port_pm2_start.py`: the look is made once, in `lib.init`; a file that is no stamp and a one-model
  stamp without the seat seam stop the run at its start; `animatic.start`, `animatic.begin` and `sched.aside`
  do not pass an unreadable stamp over. EVERY call to the file system is counted, whichever file it names: the
  start of a run without a stamp makes the two calls of the look (stat and lstat of `RUN/stamp.json`) and no
  other, and a later question makes none: nor does the question of the cut and of the owner stage, which name
  their stage (in a run of both the question does not read the file `RUN/stage/.NAME.start`; the owner stage
  itself reads the start of its stage once in every run, `checks/owner_stage.py`, as on the reference: that
  line is not this part's). A file that is no stamp, met at a
  question of a process that never started, ends it as the start does (`release.Mismatch`, 78; not a bare exit
  with 1). The seat seam is all three names: with none, one or two of them the
  start refuses and names the others. After a writer's fresh read every function of this part says the new
  stamp (nothing here keeps an answer). `checks/realcheck.py` started on its own looks once at its start, with
  `real_check` off and on. The names a run is asked under are a `Path`, a `str`, a slash or `/.` at the end and
  a name relative to the folder above; a name with `..` in it is a name of its own for the keeper (it does not
  fold `..`), with one look of its own, and no program builds one for a run.
- `tests/more/port_pm2_receipt.py`: a film of each mode gets past its cut, and the receipts of the cut and of the
  owner record are the digest of the stored record with `judged_by` under them; a whole stand-in scene with the
  owner stage, stamped `codex` before its scheduler starts (`tests/more/_port_pm2_plug.py`), ends, and its
  owner record and its elections hold their receipts. The same scene stamped `claude` is NOT MADE: the stand-in
  sessions of a scene leave no record that the pictures reached a Claude judge, without which no ballot of a
  Claude seat counts (`lib.ballot`), so it stops at its first vote; the test holds that it stops there.
- `tests/more/port_pm2_reference.py`: a run of both models, with and without `no_codex` and `fable: false`, does
  at every place of the table of section 2 what the reference does, makes every row that names a seat as the
  reference makes it, and makes as many calls to the file system at each place, by kind. The expected values are
  a print made under the reference itself (`tests/more/_port_pm2_ref.py`, kept in
  `tests/data/port_pm2_reference.json`). The print also holds what `report.py` prints and writes for such a run
  (a run of both models with no stamp: its exit code, every line, `report.json`).
- `tests/more/port_pm2_rows.py`: every kind of row that names a seat carries `tool` in the modes codex and
  claude and is otherwise the row of a run of both.
- `tests/more/port_pm2_pairs.py`: the three places where a branch for the one-model run repeats a line of the
  reference (the question of the versions vote, the record and the line of a contest that did not hear a whole
  group) give, in the modes codex and claude, what the reference's line gives, apart from the kind of session,
  `tool` and the word for the group.
- `tests/more/port_pm2_launch.py`: the lines of a run without its second panel at the launch; a one-model run
  beside `no_codex` is not asked to waive the veto of a revision, which stays on.
- `tests/more/port_pm2_adopt.py`: a revision in the mode of the run it adopts is seeded; in another mode it is
  refused and nothing is written.
- `tests/more/port_pm2_report.py`: `report.py` on a file that is no stamp (7 shapes) and on a stamp that is not
  what the records say (gone, the other mode, both): 0, the one line, `mode`: "not known", nothing derived, no
  sentence about model families printed; the stamp back, the report is what it was. What the report must say
  in place of each sentence is written out in the test, pair by pair, and is not taken from the filter: each
  sentence, every two kinds in one text, all six, and a line of the report that holds two kinds. And the scan of
  the tree that holds the table of section 4.
- `tests/more/port_pm2_wait.py`: a run whose stamp goes, is no stamp or names another mode while its process
  lives: every question, every record written meanwhile and a record written across the moment say the mode
  the process started in; a run of both gets no mark. On the test's stand-in of the seat seam, which holds the
  started mode, and then on the tree's own seam where the tree has one: the same cases must pass there, so a
  tree whose seam does not hold the started mode fails this test.
- `tests/more/port_pm2_load.py`: what loading `common/onemodel.py` does, because most programs load it on the
  path of a run of both models. Its module level holds the three imports (`sys`, `pathlib`, `siteconf`),
  constants and definitions and nothing that runs; where `lib` is loaded, loading it opens no file but its own
  and loads no other module. A reader that has not loaded `lib` (`report.py`) has not loaded `siteconf`
  either: there the load of `onemodel` is the load of `siteconf` (with the standard module `shlex`, which
  `siteconf` imports) and its own file.

All of them use stand-in sessions. No real session of either model was started for them, and nothing on this
page is the result of a real one-model run. The numbers of section 1 are from runs of both models.

What is not behind this page:

- A whole scene in the mode `codex` beyond one configuration with stand-in sessions (the scene with the owner
  stage, `port_pm2_receipt.py`; on a tree without the seat seam it runs with the test's stand-in of the seam,
  which seats what asks `lib.seat` and is not the seam). A whole scene in the mode `claude` at all: a stand-in
  scene cannot be one (no ballot of a stand-in Claude judge counts), so it is known place by place only. The
  rules, the records and the rows are held place by place. Most kinds of row are shown at the statement that
  makes the row, not through a whole run.
- A tree without the seat seam (`lib.models_mode`, `lib.review_effort`, `lib.sat_by`: another part of the work)
  cannot run one model: it refuses a one-model stamp at its start.
- A real run in the mode `claude`. The one real start that was tried did not get a sandbox: the sandbox script
  bound the Codex package in every mode. That is the sandbox's to mend, not these rules'. So the Claude-only
  path is known from the code and from stand-in sessions only.
- Two calls that other programs make. The launch lines of section 2 exist only where the maker of the run says
  the mode (`profiles.models`, one line of `pool/mkrun.py`). A control twin is written down only where
  `lib._control` hands it over (`onemodel.dropped`, two lines of `common/lib.py`). A tree without them says and
  writes what the reference does at these two places, in every mode.
