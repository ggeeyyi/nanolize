# The dependency record: what was made from what

`common/deps.py`, config key `deps` (off by default). With the key off nothing of this is read or written and a run
is as it was before the record existed.

## The question

A run locks results as it goes: the data of a simulation at stage 2, the set and its look at stages 3 and 4, the
version of each shot at stage 5. Everything later is built on them. When a locked result has to change after all
(a finding whose cure lies upstream), three things must be known:

1. which results were built on it, and which of them does the change make stale;
2. in which order those, and no others, are made again;
3. whether the film that is about to go out still contains anything built on the version that was replaced.

## What the tree records without the key

Twelve records, each made for one gate. Every one is a check at the moment of use ("are my inputs still what was
recorded?"); only the owner stage (which locks to make again after a set package) and `redo.py` (everything after a
stage, by the clock) decide what to make again.

| result | what is recorded of its inputs | where |
|---|---|---|
| every session and program task | `s/NAME/attachments.json` {path it was given under: sha256}; `.made`; the task's `question` | `common/lib.py` `question`, `task_question`, `new_session` |
| the data | `data/choice.json` `pin` {file: sha256}; the same in `stage/2-build.json` | `lanework/simlane.py` `pinmap`, `keep`, `pin`, `hold`, `eligible`, `gate` |
| a shot lock | `check/check.json`: `blend_sha256`, `data.pin`, the channels it is held to; the fingerprint of its proof pictures | `common/evidence.py` `lock`; `sched.py` `proof_id`, `locked` |
| locks after a set package | `owner.dependencies(files)` | `checks/owner.py`, `checks/owner_stage.py` `relock` |
| farm plan and frames | `farm/plan.json` (sid, file, version, sha256); every frame's `blend_sha256` and `sha256` | `sched.py` `check_plan`; `node/pworker.py`; `common/evidence.py` `farm` |
| the sound that follows the picture | `soundlane/in/inputs.json` {file: sha256} | `lanework/soundlane.py` `inputs`, `verify_inputs` |
| the masters | `stage/7-film.json` `master_inputs` (the sound only), `follow_outputs` | `filmwork/deliver.py` |
| the proof | `proof/state.json` `bytes` (the data files it read); the shots' files and the film by path | `drivers/proofrun.py`, `kit/proofs.py` |
| a variant | `variant.json` `inputs` (`bound()`), `changed()` | `drivers/variant.py` |
| a continued scene | `adopt/record.json`, `second.json` `inputs` | `drivers/adopt.py`, `drivers/second.py`, `filmwork/revise.py` |
| the programs | `release.sha256` | `pool/release.py` |
| carried folders | `set/carried.json` | `stages/carry.py` |

From these the dependence of a result on the locked data can be found again after the fact wherever a task was
GIVEN the data's files or a record names the pin. Four links cannot be found again:

1. **master -> frames.** Nothing says which pictures a master was encoded from.
2. **judgement -> the picture it judged.** A seat's `attachments.json` has the digests of the pictures it got; nothing
   maps a picture back to the lock that made it. The link is in the task's name only.
3. **what the scheduler puts together** (the set from its authors' modules, review texts, crops, sheets): by name in
   stage records, not by content.
4. **proof -> film.** By path only: a proof that ran before a new cut says nothing about the new cut.

And one thing no record can say: whether an author who was given a file used it. The record says "had it in view".

## The record

One line per version of a result in `RUN/deps/log.jsonl`, appended, never rewritten. The last line of a slot is its
current version.

```
{"v": 1, "id": "lock:S1fix", "kind": "lock", "class": "derived", "is": "<sha256>",
 "from": [{"id": "data", "is": "<sha256>", "parts": ["ch:arm", "data/channels.npz"], "basis": "hash"},
          {"id": "set", "is": "<sha256>", "parts": ["look.py", "region_run.py"], "basis": "hash"},
          {"id": "task:S1fix", "is": "<sha256>", "parts": ["out/shot_s1.py"], "basis": "hash"}],
 "by": "lock_S1fix", "stage": "5-fix", "at": 1700000000.0, "cost": {"minutes": 5.4, "gpu_min": 5.4, "task": true}}
```

| field | meaning |
|---|---|
| `id` | the slot: `data`, `data:first`, `data:<candidate>`, `plan` (the folder `hand/`), `set` (the folder `set/`; `set_r1/` is an earlier version), `task:<name>`, `lock:<version>`, `shot:<sid>` (the version that goes to the farm), `frames:<sid>`, `sound`, `proof`, `master:<file>`, `variant:<name>`, `stage:<name>`, `file:<path in the run>` (a file the scheduler put together) |
| `is` | the identity of this version: the SHA-256 of its file, or the fingerprint of the digests of its parts. Never computed from what it was made from |
| `parts`, `within`, `made` | {part: sha256} when a user may read a part only; which part lies inside which (a channel inside `data/channels.npz`); which part came from which result (a module of the set from its author) |
| `from` | the inputs: slot, the identity of the version that was read, the parts that were read, and `basis`: how the link is known |
| `basis` | `hash` (the same bytes), `record` (a record of the run names it), `path` (taken from that place), `name` (the task's name names it), `time` (assumed from the order of events), `said` |
| `class` | `derived` (a program makes it again), `judgement` (a seat must look again), `authored` (a model session wrote it with the inputs in view), `chosen` (a decision) |
| `saw` | on a judgement: per input, the files it was shown with their digests |
| `mixed` | frames of more than one file in one result |
| `carried` | this version of an author's work was kept after an input changed: by whom, why, on what `ground` (`statement`: the author was asked again and said nothing depends on the change, with `statement` = who said it, what was said, where the answer lies; `unverified`: nobody asked the author), what a program checked (`checked_by`, `check`: the check by name), and the versions it was made from and the decision was made for |
| `check` | on a lock: what its own check record says (`out/check/check.json`): where it lies, the version of the data it held the file to (`held`), the rules that held, the rules that failed |

A camera is not a result of its own: it lives in the module of the shot's author, and a camera that rides a channel
is reached through that channel of the data. The look is the part `look.py`, `finish.py` of the set.

## The answers

```
import deps
g = deps.graph(RUN)                                   # the log where there is one, the rest derived; reads only
rows = deps.invalid(g, 'data')                        # 'data#ch:arm', ['set#region_run.py'], {'data': {parts}}
rows = deps.invalid(g, {'data': deps.changed(g.current('data')['parts'], deps.data_parts(TRIAL)[0])})
deps.to_verify(RUN, g, rows)                          # the authors in view, and what a program can say of each one's PROGRAMS
deps.to_ask(g, roots=['shot:S1'], change={'data': parts})  # BEFORE a change is kept: the authors to ask, each with its `use` (film / gate / film? / origin)
deps.to_ask(g, roots=['shot:S1'])                     # after it (the record has the new version): the authors still to ask, with what each was shown
deps.to_ask(g, roots=['shot:S1'], descent=True)       # ... and every origin as a row of its own (use `origin`, `origin_of`)
deps.origins(g, roots=['shot:S1'])                    # {author: the author that goes on whose work descends from its work}
deps.ways(g, roots=['shot:S1'])                       # {author: [dict(kind: module | set | other, by, lock, shot)]}: through what its work goes on
deps.choices(g); deps.chosen_before(g)                # the seats that chose on pictures; those whose pictures stand on a replaced version
deps.price(g, rows)                                   # with the counts apart per use: made again, a choice on earlier pictures, only shown
deps.material(g)                                      # what the film is made of, and what is behind it only as a session's view
deps.checked(g, 'lock:S1fixre1', 'data')              # was this lock checked against the data in use, and by which check
deps.kept_check(g, 'task:S1a', 'data', ['lock:S1are1'])   # THE ONE CHECK of every decision to keep an author: (the check, None) or (None, why not)
bad = deps.film_stale(g); deps.ok(bad)                # the film and the proof's verdict, followed back: may it be made and go out?
deps.findings(bad); deps.verdict(bad)                 # ... and what it must then say: the authors kept unverified; stale / findings / holds? / holds
deps.assumed(bad); deps.verdict_says(bad)             # what the record cannot tell (n, stage, maker), and the verdict in a sentence with that count
deps.settled(bad)                                     # what a stage's list names and the record tells of: {replaced: {result: successor}, shown: {result: what goes on}}
bad = deps.film_stale(g, roots=['shot:S1'])           # before the farm there is no master: the versions that go on
deps.proof_result(g)                                  # the same as one test of a proof
deps.looked_at(g, 'task:ck_S1a')                      # which versions and which files a seat was shown
```

`invalid` returns rows in the order to make them again: `result`, `by` (the task), `class`, `state`, `sure`, `use`,
`because` (the changed parts it read), `via` (the stale results it was made from), `basis`, `action`, `parts` (of a
folder: the stale parts).

| state | sure | meaning | action |
|---|---|---|---|
| `stale` | true | a derived, judged or chosen result that read a changed part, or was made from a stale result, by recorded links | make again / look again / decide again |
| `stale` | false | the same, but reached only through a `time` link: it MAY be stale | look at the list; with the key on it is short |
| `in view` | - | an authored result written with the change in view. What was made from it is stale only if it is written again (`authors='again'`) | verify, or write again |

The sure rows are the smallest set the record can name. A change of a part reaches only the links that read that part:
a lock that names the channels it is held to is reached through those channels only, a shot that was given one module
of the set through that module only.

Stale is not the same as "must be made again". `use` says what each stale result is to the film (`material()` follows
the film back: by programs alone, through what sessions were given, through assumed links):

| use | meaning | after the change |
|---|---|---|
| `film` | the film is made of it, by programs alone and by recorded links (the elected lock, its frames, the sound, the masters; an author whose work a program took) | made again; the author's work is verified |
| `gate` | it looked at or checked a stale piece of the film: a seat or a check of the elected lock or of the frames, a picture cut from them for a seat, another cut of the film. (A folder that every task is given, the plan or the set, does not make a gate: the lock of a version that was not elected was given the set too) | made again, looks again |
| `film?` | it is behind the film only by a link assumed from the order of events (a file nobody is known to have made) | counted with the two above, and said |
| `choice` | a CHOICE MADE ON PICTURES OF THE EARLIER VERSION: a seat that is no piece of the film and no gate, and that was shown pictures a program made of which at least one was made from the work of an author that goes on (the two previews of the lighting, one of them of the look the film has; the candidates of a shot, one of them the one a fix was made from), together with those pictures (`choices()`) | not stale as a piece of the film and more than only shown: what the film is made of was CHOSEN there, on pictures of the data that was replaced. Counted apart, named in the film check's sentence and in the delivery's entry `stale` with its count. Whether such a choice is made again is the owner's decision; the record makes no failure of it |
| `shown` | none of these: a view a program made for a session, a version of a shot that was not elected and on which nothing was built and the seats that judged it, an author whose work was replaced | it was only shown: not made again unless the session it was shown to is asked again |

The class `choice` is told by structure, not by a name: a judgement at no tier of the film, shown derived results at
no tier, one of which a program made (a direct recorded link) from the current version of an authored result the
film is made of. `chosen_before(g)` lists, after a change, the choices whose pictures stand on a replaced version.

`price()` gives every count once more per use (`use`), the longest chain without what was only shown or chosen
(`chain_minutes`) and the one of the choices alone (`chain_minutes_choice`). A run read
without the key and without digests has many `film?` (its files are traced by name and by the clock); read with
`--hash`, or made with the key, the three other classes hold nearly everything.

`to_verify` says for every author in view what a program can know of its PROGRAMS: `by program` (it wrote programs
and none of them reads the data itself: what it feeds is made again on the new version and the rules of that result
decide), `compare` (its programs read the data themselves, the lines are listed: hold them to `data_diff()`), `by
eye` (it left no program). None of this is evidence about the SESSION: a number the author read off what it was
shown and typed in is in no line that reads the data. Every author the record is sure of is therefore to be asked
again before its work is kept (`ask`; `given`, `shown`: what it had of the changed version).

`film_stale` follows the masters and the proof back, link by link:

| state | fails the film | meaning |
|---|---|---|
| `superseded` | yes | made from a version that has been replaced, by recorded links, and neither made again nor carried |
| `mixed` | yes | pieces of more than one version in one result |
| `assumed` | no (yes with `ok(rows, strict=True)`), but the verdict is then `holds?`, not `holds` | as superseded, but reached only through a `time` link. `assumed_by` says which kind: `stage` (the way leads through the record of a stage, which names every task the stage had, also the ones a later version replaced: a list, no making) or `maker` (no stage record on the way: a file nobody is known to have made, so the film MAY be made of it). Listed, counted (`assumed()`), never silent. A `stage` row stays assumed only where the record cannot tell what goes on for the same thing (below: "Per thing") |
| `replaced` | no, and not counted | as assumed by a stage's list, but the record names the result that took its place: the same making on the version in use, among what the film is made of (`replaced_by`: the lock a round made again from the same work). Listed (`settled()`) |
| `shown` | no, and not counted | as assumed by a stage's list, but the record names what goes on FOR THE SAME THING (`thing`: the results that were judged against each other; `goes_on`): a candidate that was not elected, a pass that did not win, a preview that was not chosen, and their authors. Listed (`settled()`) |
| `unrecorded` | no | the record has no version of what a link names |
| `unverified` | no, but the check does not hold (`verdict` `findings`; yes with `strict`) | an author's work was kept after what its session was shown was replaced, and the author was not asked again. One finding each (`findings()`): the film goes out with it, never as ok |
| `carried` | no | an author's work was kept on the author's own statement, asked again on the version in use: who decided, whose statement, and the result that checked it with that result's identity (`check`: result, is, record, rules). A statement is no verification, and the row says so. Also a decision for a version that has been replaced since (`lapsed`: it keeps nothing now). A decision whose checking result was made again since, or is no longer among what goes on, is not `carried`: the row is `unverified` and says why (`check_lapsed`) until the check is asked again on what is in use |
| `made` | no | the session WROTE the version in use (the writer of a round's new data, shown the files of the earlier version and the pictures made from it by design). Nothing of it is kept from before and no statement stands for it: nobody asks it, it is no finding, and the row names what does verify its work: the check records of the results a program made from that version (`checked_by`, `check`; `unchecked` with the reason; "NONE IN THE RECORD" when there is none) |

**The verdict** (`verdict()`, `VERDICTS`) is one of four words, and only the last is a pass without a remark:

| verdict | meaning | `proof_result()['ok']` | reader's exit | delivery |
|---|---|---|---|---|
| `stale` | a result on a replaced version, or of mixed versions, is in the film | False | 1 | lack `stale`, in the last line |
| `findings` | nothing stale, but an author was kept without being asked again (or its decision lapsed) | False | 2 | lack `stale` (or the entry `stale`, told by the gate: "Said once") |
| `holds?` | no failure and no finding, but N results on a replaced version are reached only through an assumed link: WHAT CANNOT BE TOLD IS NO PASS. The sentence names the count and the kinds (`verdict_says()`: "holds for what the record tells; N result(s) on a replaced version are reached only through an assumed link (k named in the list of a stage's tasks and m behind a file nobody is known to have made ...)") | None | 0 | the entry `stale` beside `lacks` with the verdict, the sentence and `assumed` {n, stage, maker}; where the film MAY be made of one (kind `maker`) also the lack `stale_assumed`, in the last line |
| `holds` | every result the film is made of was made from the current version of what it read, and none is reached through an assumed link alone | True | 0 | nothing |

`deps.PASSES` is (`holds?`, `holds`): the film goes out on either; whoever compares the verdict to `holds` alone
refuses a film the record has no failure and no finding for. No new failure is made of what cannot be told: the
count is said, in `sched.log`, in `RUN/deps/film.json` (`verdict`, `verdict_says`, `assumed`, `settled`) and in the
delivery.

**The answer is for the roots it is asked for.** The verdict is a function of `roots`. A subset of the shots is
answered more strictly, never less: what goes on is what the roots reach by programs alone, so asked for one shot
of two a candidate of the other shot has nothing that goes on in its place and stays counted (`holds?`), and a
decision that the other shot's lock checked has lapsed (`findings`), for a film that holds when both are asked.
Whoever keeps a round on this answer (a gate) therefore asks for EVERY shot that goes on, or gives no roots (the
film), and passes every one of them; an answer for some shots says nothing for the others. `verdict([])` is
`holds` (a list with no row is a pass): only `proof_result()` says None when the record hands nothing out.

**Per thing: when a result that only a stage's list names is counted.** The record of a stage names every task the
stage had. After a change of an upstream result most of them stand on the replaced version and are no piece of the
film: the candidates that were not elected, the passes that did not win, the previews that were not chosen, the lock
a round made again under another name. If each of them made the verdict `holds?`, the word would be said after every
round that was kept and would say nothing. So a row of kind `stage` is counted only where the record cannot tell
what goes on in its place:

- The walk follows the ways behind a file nobody is known to have made (`maker`) BEFORE the ways through a stage's
  list. A result that is reached both ways is `maker`: the film may be made of it, and it is counted. A `stage` row
  is therefore one that is reached through a stage's list and in no other way.
- `replaced`: the same making exists on the version in use (the same kind of result, the same versions of everything
  else it read) and the film is made of it. The row names it (`replaced_by`).
- `shown`: the record names what goes on for the same THING. Results are one thing when one seat was shown both by
  links the record is sure of (the candidates of a shot before the judges of that shot, a pass and the picture
  without it), when a sheet was cut from both, or when one is the same making as the other on another version
  (`_things()`). What goes on for a thing is its member the film is made of; where none is, the member that was made
  from nothing but what the film is made of, with what tells it from the others (the author of the look behind the
  preview that was chosen). The row names the thing and `goes_on`. The rule is per thing, not per stage: in a stage
  with two shots of which one has a recorded election, the other candidates of that shot are `shown` and the
  candidates of the second shot stay `assumed`.
- Otherwise the row stays `assumed` and counts toward `holds?`, and `verdict_says()` names the stage and the thing
  ("2 named in the list of a stage's tasks, for which the record names nothing that goes on (stage:4-shots: lock:S2a |
  lock:S2b)"), or the result where the record cannot tell what it is a candidate for (a judgement on an earlier
  version of a result that was made again under its name is said as that).
- The list itself is no result that stands on its entries. Where it names an earlier version of a task that was made
  again under its name, the entry is followed to the version in use and is no row; what looked at the earlier
  version is found by its own links. The record of a stage also names the stage before it (by the order of events)
  with the record that stage had then. When that stage ended again ON what this one decided (a result it made
  since stands on this stage's record, link by recorded link: a round kept after the film was cut, and the film cut
  again from the shot the round decided), the link is the order of events: no row, followed to the record that
  stage has now (`_ended_on()`). When it ended again otherwise, the record cannot tell whether this stage's decision
  still holds: a row (`ended_again`), counted, and the words name both stages.

A round that was kept with a complete record, and a finished scene without a round, read `holds`.

**A file nobody is known to have made asks more authors.** A file of the set (or one a task was given) whose bytes
no task made is linked, by the order of events, to every task of its stage that ended before it. Behind such a file
the film MAY be made of those tasks' work (use `film?`), so their authors are asked about a change although they go
on in no film the record knows: a candidate that was not elected is asked for that reason and no other. The mend is
never in the reading: whoever writes the file says from what (`assembled()`, one line where it is written), and the
record then tells (`python3 common/deps.py RUN --unknown` lists such files). Known case: `set/LAYERS.md`, written by
the scheduler when a pass wins.

**Who made a file of a folder: by the bytes first, the clock only rules out.** A file of the plan or the set is the
work of the task that has exactly these bytes in what it made and was not given them itself. The clock then only
rules out and orders: the task had ended by the file's time (a second of grace for two clocks) and was born before
it; of several, the last. A file system may keep whole seconds (the project file system does: a file written at
12.7 s has the time 12), while a task's birth and end carry fractions. Such a time is the second the file was
written IN, so a task born within that second is not ruled out; where a match rests on that alone (no task that
made the bytes is before the file by the clock), the folder's record says it: `same_second`, the list of those
files (`--unknown` prints them; the reader's JSON has `same_second`). A time that is a whole second by chance on
a file system that keeps fractions (a copy that carried a cut time over: tar, `cp -p`) cannot be told from a cut one:
it goes the same way and is said the same way. Two tasks with equal bytes: one the clock is
sure of is taken before one born in the file's second; of two born in that second, the last that ended. What the
clock can rule out stays ruled out: a file of the second before the task's birth, a task that had not ended a
second after the file's second, and a time that carries its fraction and lies before the birth. The links by the
order of events of a file nobody is known to have made take the tasks born within the file's second too (leaving
them out was the uncareful side). Without this, a session that lives less than a second (a stand-in, a quick
program) lost its file whenever its birth and the copy fell into one clock second: the same scene then read
`holds?` on one run and `holds` on the next. `redo.py`'s `later()` reads a whole-second time the same way.

**An assumed way out of a session's view is read like a sure one.** A session that was given a file nobody is
known to have made (the text of a review, a route's note) is linked by the order of events to everything of its
stage that had ended by then. What lies behind such a link is what the session MAY have been shown; it is no piece
of the film, and it is never read worse than the same link when the record is sure of it. Where the session had
the version in use before it, wrote it, or is kept for it by a recorded decision, the result gets no row on that
way (the session's row names it: `maybe`). Every other assumed way to it is asked for when all ways are known,
wherever it joins the session's way (also at a result both ways lead over): behind a file a program took, with no
session between it and the film, or behind another session the sure rule would name, it is counted (`maker`: the
film may be made of it); reached besides only through the list of a stage's tasks it is judged by that list
(`replaced`, `shown`, or counted where the record cannot tell). Where the sure rule would name the session (no
file of the version in use, not its writer, no decision), the result stays counted. Before this, such a result was counted as `maker` and the delivery got the lack `stale_assumed`:
four scenes of the loop bench in which nothing upstream changed had that lack (the fix author's review text, the
owner's route), and a kept round counted a fix that was dropped (the writer of the new data was shown the lock of
an author whose review text nobody is known to have made). The rule is for ways through no stage's list; a result
named in a stage's list is judged per thing as before, whoever saw the list.

**A sure link counts at least what an assumed one counts.** What a session was sure to be shown (a file of a
replaced version among what it was given, by its bytes) is a statement about the SESSION: it is asked again, or
kept by a decision. It does not answer for another way to the film on which that session is not: a file nobody is
known to have made that a program took (a lock, a picture cut for a seat), or one that ANOTHER session was given,
is followed on to the same result, and the result is counted there (`maker`, verdict `holds?`, the proof's test
says None) exactly as it is when the first session's link is only assumed. Before this the walk stopped every
assumed way at whatever a session's sure view had followed, so the record that knew MORE (a digest instead of the
order of events) answered `holds` with no row where the record that knew less answered `holds?`: an under-count.
Only the LIST of a stage's tasks stops at what a session was sure to be shown: the list is no making, and there
the sure link tells what the list cannot (what the result was for), so a result named in the list and besides
only shown to a session is the session's matter and gets no row of its own. That remaining difference between a
sure and an assumed record is by design and for kind `stage` alone; with the order of events alone the same
result is counted as `stage` and judged per thing.

**What stays, and how far it reaches.** The cut is wider than "a result the list names and a session was shown".
The cases (the verifier's; data `d1` replaced by `d2`, `lock:old` on `d1`, a program's picture of it, a fix author
with `d2` before it, `lock:new` from `d2` and the author's work; the shot names the list of a stage by the order
of events):

| the list of the stage names ... | the session SURE of the picture | its link assumed | no session shown it |
|---|---|---|---|
| L1: the picture the session was shown | no row, `holds`, the proof's test ok | `lock:old` counted `stage`, `holds?` | counted `stage`, `holds?` |
| L2: the old lock BEHIND that picture | no row, `holds`, ok | counted `stage`, `holds?` | counted `stage`, `holds?` |
| L3: a second lock on the old data that no picture shows | counted `stage`, `holds?` | counted | counted |
| M: a PROGRAM's task that took a file nobody is known to have made, which leads to the picture (`lock:old` is not named in the list at all) | no row, `holds`, ok | `lock:old` counted `stage`, `holds?` | |

L2: everything BEHIND what a session was sure to be shown is cut with it. M is the shape of the rule above one
step further out (a file a program took, no session between it and the film); it is excused because the way to
that program is a stage's list: a way that enters a list stays a way through the list to its end (`guess()`: `how`
stays `stage`), also where it leaves the list through a program's task. L3 is not excused: what the session was
not shown, and what lies behind nothing it was shown, is counted either way. What the film is made of by programs
alone is never cut, and a session that is sure of the picture WITHOUT the version in use fails the check
(`stale`). So the difference can turn a `holds?` into a `holds`, never a `stale` or a `findings` into a pass. The
strict side (no cut at all) was measured and not taken: 5 checks of `deps_core` and 4 of `deps_run` say the
opposite, and on real records it lists more rows without moving a verdict.

**Who goes on.** Only an author whose work goes on with what is followed back is named, asked or listed as kept:

| the author | by the record | asked |
|---|---|---|
| the film is made of its work | reached from the roots by programs alone (`material()` 0). The maker of a file a lock took is its origin, so an author whose file went through another session unchanged is here too | yes: `use` `film` |
| it checked a piece of the film | no authored result is one in the record as it is (the checks of a run are seats and programs of the install; the author of the proof's tests is below the film through the proof) | `use` `gate` |
| the work of an author the film is made of descends from its work | a link from one authored result to another that the record is sure of (`hash`, `record`, `path`): the module a fix author was asked to change, the candidate a fix was made from; and so on back (`origins()`) | before the change: yes, `use` `origin` with `origin_of`. After it: through the author that goes on, whose row names it under `shown`; by its own row once a decision about it is in the record (kept, unverified, or `superseded` again when the decision is for a version replaced since) |
| none of these: a fix that was not kept, a candidate that was not elected and on which nothing was built, an author whose work was replaced | `invalid()` has it as `in view`, `use` `shown`; `origins()` does not name it | never: not in `to_ask()`, no finding, no reason against a change. A decision somebody recorded about it is no row (listed as `assumed` where the film is only assumed to hold its work) |
| the writer of the version in use | a later version of what it was shown was made from its work by programs alone (`_wrote()`) | never: state `made` |

**One question, one answer.** A decision keeps an author's work for the version it was made for and for no later
one. For the author the film is made of that followed from its own link (the decision moved it to that version;
a later version makes it differ again: a row `superseded` beside the row of the lapsed decision). An origin had no
link the film check read: its statement for the second version stayed a row `carried` (`lapsed`) after a third
version came, it was missing among the rows `superseded`, and only `to_ask(descent=True)` named it. Now an origin
that a decision kept against an input has a row of its own again when a later version of that input came:
`superseded`, `kept_for` the version the decision was made for, until it is decided anew through `carry()`
(`settle()` takes it like any author; the gate's own call with `about` does the same). `to_ask()` names it with
and without `descent`, once. Not where the author that descends from it was given the version in use or wrote
it: what it had of the origin is then what it worked on. An origin about which no decision was ever recorded is
as before (named in the row of the author that descends from it, and by `to_ask(descent=True)`).

`to_ask(g, roots, change=...)` puts the question BEFORE the change is kept (the record has no later version yet):
the rows of `invalid()` for that change that are sure, authored and go on with `roots`, each with `use`. Give it
the shots as they go on after the round that is being decided. `to_ask(g, roots)` puts it after. Both raise or
return rows, never "nobody" for roots the record does not know.

Every row of an author the film is made of also says THROUGH WHAT (`ways`, from `ways()`): a list of
`dict(kind, by, lock, shot)`, one entry for every result a program made that took the author's file itself.
`module`: a lock took the file itself (`by` and `lock`: that lock, `shot`: the shot that elects it). `set`: the
set took it (`lock`, `shot`: the lock that was given the set). `other`: anything else (`by`: what took it). An
author whose every way is `module` wrote a shot's module and nothing else that lock took: what depends on the
change is cured by writing that module again in the round. Any other way (the set, a helper, a region) is in what
several results are made of and needs a round of the set. An author reached both ways has both entries. `assumed:
True` marks a way with a link assumed from the order of events on it.

**An origin that gives no answer.** After the change, an origin (the candidate a fix was made from) is named in
the row of the author that descends from it (`shown`); `to_ask(g, roots, descent=True)` names it as a row of its
own as well (`use: origin`, `origin_of`, state `superseded`) for a gate that asks it itself. The record keeps what
the gate then decides through the same door as for any author: `carry(run, origin, by, why, about=['data'])`. No
program made anything from the origin's own work on the version in use; what stands for it is the lock made from
the work that descends from it (the decision's `check` names that lock and, under `through`, the author in
between). With a statement the origin is listed as `carried`; asked and silent (no statement) it is `unverified`:
a finding of the film check with the origin by name, in `to_ask()` until it answers. Where the gate records
nothing about an origin the film check has no row of its own for it (it is named under `shown` of its
descendant's row, and that row's state stands for both): the record does not make a finding of an origin nobody
decided about.

The walk stops at a replaced version (what lies behind it is old by construction). A session that rewrote a module
had the module before it in view: that is the succession of versions and not a stale input. The same holds for a
result further back from which the current version was made (recorded links only), as long as the film holds that
result in no other way than through the making of the current version: on no way that avoids both what the link
read and the results the later version was made from. The pictures of the first set that the author of a region was
shown are history, also when a lock holds that author's file itself; a lock whose picture the author of a new look
was shown is in the film by its frames as well, and is reported as standing on the old look.

**What a session was given is what it had in view, not a piece of the film.** The film is made of what programs
made: frames from a lock, a lock from the set, the data and an author's module. What an author or a judge was GIVEN
(the lock a fix author worked from, the views of the set, a preview) is evidence the session looked at. A result
that is reached only through what a session was given, and that stands on a replaced version, is therefore not
asked to be made again: making the old candidate lock again changes nothing in the film. The question it raises is
about the session, and the row says it of the session: `result` the session, `on` what was replaced, `shown` the
results it was shown that stand on the replaced version (`through`: the way to the first of them). The row is
`superseded` until a decision for the version now in use is recorded for that session (`carry`), exactly as for a
session that was given the replaced files themselves; then the session's row names who decided, on what ground,
what a program checked, and what it had been shown. A decision is for one version: when the input changes once
more, the session is asked again. Each session that was shown the same result is asked for itself. A result the film
stands on by programs alone is never excused this way, whoever else was shown it; a judge whose verdict the film
stands on by a recorded link is named like an author (no program decides for a judge).

A session that was given the version in use itself (its files) is not named for what else it was shown: the module
it was asked to write again and the picture with the finding are what it worked ON with the version in use before
it, like the set an author rewrote. An author who is asked again after a change and writes its work again is such
a session; its work goes the usual way (the lock, the rules, the seats). This holds for the version it was given
only: after one more change it is asked like any other.

**What a decision may keep.** Six rules, each with its tests (`tests/more/deps_core.py`: the checks about the
grounds and the checks that begin `(1)` to `(4)`; `deps_run.py` on a run folder):

0. *What programs say is about programs, not about the session.* A session that was shown a version of the data
   (its files, or a result made from it) stands on that version by what it was shown. That none of its programs
   reads the data, and that the lock made again from its work holds its rules on the new version, says nothing
   about a number the author read off what it saw and typed into its module: no line reads the data, and the lock
   holds its rules with the old number in it. After the data is replaced such an author is therefore never kept
   as if checked. A decision has one of two grounds, and no third (nothing can be recorded as verified):
   - `statement`: the author was asked again on the version in use, told what changed, and said that nothing in
     its work depends on it. The statement is the record (`statement`: who said it, what was said, where the
     answer lies). It is the author's word and no verification; the row (`carried`), the decision's reason and the
     sentence of the proof's test say so.
   - `unverified`: nobody asked the author (it has no home any more, it refused, the round does not ask). The film
     may be made, the row is `unverified`, and it is a **finding** the delivery must leave (`findings()`): the
     film check's verdict is `findings`, `proof_result()` is not ok, the reader exits with 2, and the stage-end
     hook writes the sentence into `RUN/film/delivery.json` by itself (key `stale`: "nothing stale in the film is
     NOT VERIFIED: N author(s) ...", with the authors by name), also in a tree whose gate reads neither
     `findings()` nor `verdict()`. Never silent, never ok on that ground alone. A statement that comes later
     replaces the decision for the same version, and the sentence is taken back.
     **Said once.** Where a gate asked (the run has `reopen/gate.json` with a verdict of this record for the
     version of the data in use) and left a finding in the ledger for the same author (the author's row in the
     gate's `listed` names the ledger item, `left`), the ledger's finding is the one of record: the film check's
     answer is then the entry `stale` of `delivery.json` BESIDE `lacks` (`told_by: gate`, `authors`, `of` {author:
     ledger item}, `ledger`: every item the gate left), no lack and not in the last line. Where the two do not
     name the same authors, the difference is the lack `stale` (`only_film_check`, `only_gate`): a fault of how
     the parts were put together, never swallowed. A result on a replaced version in the film is always the lack.
     The entry `stale` is complete: `ledger` has every item the gate left (also one it tied to no row), and the
     entry also carries what the record cannot tell (`assumed`: n, stage, maker) and the choices made on pictures
     of the earlier version (`choices`: n, seats, pictures, on, about), each with its count, with `verdict` and
     `says`. It is written whenever one of the three is there, with or without a gate.
   An author who is asked again and writes its work again is no case for a decision: the new session was given the
   version in use and its work goes the usual way.
1. *ONE DOOR, with one check for either ground.* Every line that keeps an author is written by `carry()`
   (`settle()` calls it; so does a gate), and `carry()` asks `kept_check()` for every input the decision keeps
   the work against: is there a result that a program made from this work (recorded links, through no other
   session; for an origin: from the work that descends from it) whose own check record holds for the version in
   use? Where there is none, or its rules do not hold, NOTHING is written and `carry()` returns None, on either
   ground: a statement never outweighs a rule that failed, and there is no public way to write the line without
   the check (the earlier `check=` argument is gone). `kept_check(g, author, input, checked_by)` says why not.
   The check itself: `checked()` reads the check
   record of that lock (`check`) and wants the version of the data it names to be the one in use, the three rules
   that hold the file to the data to have held (`data_match_ok`, `data_noise_ok`, `data_sampling_ok`,
   `kit/channels.py` `lock()`: every bound channel is the data at every step of the shot's frames; this is what
   the scheduler itself accepts a lock of a data-led scene on), and no rule to have failed that held for the same
   making on the earlier version (the lock of the same module and set on the earlier data; without one to compare
   with: no rule failed at all). The decision names the record, its rules and the seats that were given that lock
   since. A number of the earlier data that the author wrote into what the data drives fails `data_match_ok`; one
   written into the camera so that the subject is lost fails a rule of the picture that held before: in both cases
   the author is not kept, also not on its statement (a statement does not outweigh a failed rule), and the row
   says why (`open`). Without a statement, an author is kept (`unverified`) only when none of its programs reads
   the data itself; one whose programs read it and who was not asked is left to decide, with the lines.
   What follows from one door: only results with a check record open it, and today those are the locks, checked
   against the DATA. An author whose work reaches the film in another way (the sound's author: sound made by the
   sound lane from its design) and an author whose changed input is not the data (a lock's pictures made again,
   the set, a look) cannot be kept: no rule says anything about its work on what changed. It writes again. See
   "Impact" for what was not chosen.
2. *One decision per session and per version.* A decision names the version it was made for (`was[].now`). When the
   input changes once more the session is asked again.
3. *Only what an author wrote can be kept.* `carry()` writes nothing for a result a program made (it is made
   again), for a judgement (the seat looks again) or for a choice (it is decided again), and a line written past
   `carry()` that claims to keep one keeps nothing: `film_stale()` counts the inputs that line names as they were.
4. *A judge is never carried.* A judge the film stands on by a recorded link, who looked at a result on the earlier
   version, fails the film until the seat has looked at what was made again.
5. *A decision lapses when what checked it is made again.* The line ties the decision to the result that checked
   it, by that result's identity (`carried.check`: result, is). When that result has another version since (the
   lock was made again from the same work on the same data), or is no longer among what goes on (in the tree a
   lock made again in a later round is a new result: the old one stays in the record and leaves the film), the
   decision is for something that is not in use: the row is `unverified` and says why (`check_lapsed`), whatever
   ground the line has, until the check is asked again on what is in use (`settle()`, or `carry()` once more: it
   writes the line anew with the new tie, or writes nothing). A statement that arrives for a lapsed decision
   raises nothing by itself. For an author the film is only assumed to be made of, "among what goes on" is not
   asked of its lock (the lock is no more known to go on than the author is).

Who made a file is its origin: of the tasks that have the same bytes among what they made, one that was not given
those bytes itself (a task that passes a file on is not where the file comes from). Where every task that has the
bytes was given them, no task of the run made them: the scheduler did (a call of `assembled` says from what), or the
install.

A link assumed from the order of events (`time`) goes from a task that was given a file nobody is known to have made
to the tasks of the same stage that had ended by the time the file existed (a second of grace for two clocks) and
were born before it. A task born later is never taken for a source, however short both tasks are, so these links
cannot form a ring.

## The writers (config `deps`)

| call | where | what it adds |
|---|---|---|
| `deps.sources(d, files, RUN, cfg, install)` | `lib.new_session()` | `s/NAME/sources.json`: where each given file was taken from: a path in the run, `install:PATH` for a file of the install (no result of the run: the pin of the programs answers for it), the whole path for any other file. Closes gap 2 for every picture taken from a task's folder: the judgement is linked to that task's version, with the picture's path and digest |
| `deps.stage_end(RUN, name, cfg, log)` | `lib.stage()`, after the stage's record is written | the results the stage made go into the log with the digests of what each task made (files up to 32 MB): a file a task was given is traced to its maker by its bytes (gap 3 for the set), a master names the frames it was cut from and a proof the film and frames it tested, as they were at the end of the stage (gaps 1 and 4). A line stays as it was written. Where the run has a film (a master; without one, the frames the farm rendered: a partial film, a scene whose master is cut elsewhere), the film check is made and its answer goes to `RUN/deps/film.json`, to `sched.log` (one line: `deps: NOTHING STALE IN THE FILM (at the end of stage NAME): <verdict in a sentence>. ...`) and, when it is not `holds`, to the delivery itself: `RUN/film/delivery.json` gets a sentence under the key `stale` (the door of `filmwork/deliver.py`), which the scene's last line repeats; when the check holds again the sentence is taken back. No gate has to ask for the verdict for this to happen; where a gate did ask and left the same finding in the ledger, the answer is the entry `stale` beside `lacks` and the matter is said once (see "Said once"). **When the check itself was not made** (the record failed, or the delivery could not be told) the delivery says so in a sentence of its own, the lack `stale_unmade`: "the check of what the film is made of was not made: <why>", at whatever stage it happens; the next stage end that succeeds takes it back. Never silence |
| `deps.after_change(RUN, what, cfg, log)` | by whoever KEEPS a change of an upstream result after the last stage end that will see it (the gate of a round, at the moment the round is kept; not called anywhere in this branch: `sched.py` and the reopen lane are not edited here) | exactly what `stage_end` does, for the moment of the change: the record is made again and the film check with it (`film.json`: `after` names the change, `stage` is null), so that the last record of the film check is never older than the last change of data. Returns the lines written; None without the key or when the record failed (then the lack `stale_unmade` is written). **If the call is not made** and no stage end follows the change: `RUN/deps/log.jsonl`, `RUN/deps/film.json` and the delivery's sentences stay those of the last stage end; they answer for the run as it was BEFORE the change and no lack is written, because nothing ran that could write one. `deps.graph(RUN)` and the reader read the run folder as it is and do see the change; `deps.load(RUN)` (the log alone) and whoever reads `film.json` do not. The call is made once per kept change, after the keeper's own last lines (`settle()`, `carry()`) are written |
| `deps.assembled(RUN, path, [sources], cfg)` | to be called where the scheduler cuts, joins or writes a file (a crop, a sheet, a review text, a spec, a file of `hand/` or `set/`), when the file is written | the file is a result `file:<path>` made from those sources; a seat that is given it is linked through it to the lock (rest of gaps 2 and 3), and a file of the plan or the set is known to be made from them. A source outside the run (the install) adds no link: a file made from the install alone is recorded as made from nothing of the run |
| `deps.refresh(RUN, stage=...)` | after anything that makes results outside a stage (a reopened lock that was kept) | as `stage_end` |
| `deps.carry(RUN, id, by, why, checked_by=(), about=None, shown=(), ground=None, statement=None)` | by whoever decides to keep what an AUTHOR wrote although its input changed (for any other result nothing is written and None is returned) | the decision: a new line of the result that names the current version of the inputs the decision is about (`about`: their ids; default: every input with a later version that the result did not itself make) and says under `carried` who, why, on what ground, what a program checked, and per input the version it was made from and the version the decision was made for. `statement=dict(by, says, record)`: the author's answer when it was asked again (ground `statement`); without it the ground is `unverified` and the row is a finding. `shown`: rows of `film_stale` about this session: what it was shown is covered by the same decision, also when it was given no file of the replaced version itself. `checked_by`: the results the caller means as what checked the work (a lock by its id, `lock:S1are1`, or by its task's name, `lock_S1are1`; give the lock that goes on); without it the door looks for itself, the result made last first. THE ONE DOOR: for every input the decision is about `kept_check()` must hold, else nothing is written and None is returned (also with a statement). The line names the checking result and its identity (`checked_by`, `check`). Without the line the film check counts the result as superseded |
| `deps.settle(RUN, roots, by, cfg, read, statements=None)` | after a change of the data was kept, what it made stale was made again and the authors were asked (`roots`: the elected shots `shot:<sid>` before the farm, None for the film; `statements`: {result: dict(by, says, record)} for every author who was asked again and said that nothing depends on the change) | records the decision for every author from whose work a program made a result ON THE VERSION IN USE that was CHECKED against it (`checked()`: the nearest such result on the way from the roots, the new lock; its check record, its rules and the seats that have looked since are named in the decision): on the author's statement where there is one, else as `unverified`, and then only when none of its programs reads the data itself. What the author was shown of the earlier version is named too. Returns `carried`, `left` (what still fails, each row with the reason `open`: authors whose own programs read the data and who were not asked, authors whose work failed a rule on the new version, judges, results nobody made again), `listed`, `findings` (what the delivery must leave) |

The record never stops a run: every writer catches what goes wrong and says it in `sched.log`.

`python3 common/deps.py RUN --unknown` lists, per result, the files it was given (or, of a folder, holds) that nobody
is known to have made: each is one call of `assembled` away from a recorded link. A file of the set that is the
plan's file byte for byte is the plan's (the set starts as the plan) and needs none.

## Impact, and what was not chosen

- Cost with the key on: at the end of each stage the files of the stage's new tasks are read once (seconds to a
  minute), the run's records are read again (about a second), and the log grows by one line per result (a scene of
  120 tasks: under 1 MB). `sources.json` is one small file per session. Measured in the joined stand-in scene
  (`tests/more/deps_joined.py` prints it): 124 files more in a run of 4,991 (122 `sources.json`, 49 KB in all;
  `deps/log.jsonl` and `deps/film.json`, 289 KB), and 4.5 s for the nine stage ends together (the longest 0.9 s);
  every stage end logs its seconds (`deps: N result(s) recorded at the end of STAGE in S s`). The files tasks made
  there are small; in a real run reading them is the larger part. Measured on four delivered runs read afterwards
  on a compute node (the reader with `--hash`, all four side by side): 1,915 to 2,937 files of 0.8 to 1.8 GB are
  read for their digests in 8 to 14 s per run (in a live run spread over the stage ends), reading the run's records
  again takes about 1 s, the log would hold 126 to 227 lines of 0.4 to 0.9 MB (more where results are made again),
  and the key would add one `sources.json` per session plus the two files of `RUN/deps/`: 108 to 207 files in runs
  of 17,000 to 26,400 files (under 1%). The reader's `--hash DIR` keeps one small file per task in DIR, never in the
  run.
- **Not chosen: a hook at every place a result is made.** It would give exact links everywhere, at the price of
  edits in the scheduler's stage flow, the farm, the sound lane and the proof run. The record at the end of a stage
  needs two calls in `lib.py`, and derives the rest from records the run keeps anyway. What it cannot see (files
  the scheduler cuts) has one explicit call, `assembled`.
- **Not chosen: staleness by stage and clock** (`redo.py`). It needs no record but makes everything after a stage
  again, and it cannot say that one of two shots does not depend on the channel that changed.
- **Not chosen: counting an author in view as stale.** It is the safe reading and makes a reopen cost what the run
  after the lock cost (the authors are 40 to 60% of a run's session minutes). The record keeps them apart and
  demands a recorded decision for each (`carry`), which is where a round's verification goes.
- **Limit.** Without the key (every run delivered so far) 70 to 90% of the links are `time` links. They never enter
  the sure set and never fail the film; they widen the "may be stale" list. With the key, in the joined stand-in
  scene (`tests/more/deps_joined.py`: 122 tasks, 141 results), 51.5% of the links are still `time` links, but they sit
  in few results: 113 or 114 of the 130 results that are no stage record have every link recorded (one result a
  program made differs between two runs of the same tree: a link taken from the order of two tasks; the test prints
  the results by name; 72 of 73 judge seats name
  the version, the pictures and their digests). What stays assumed are the stage records (a stage names every task it
  had) and 16 or 17 results that hold or were given a file the scheduler wrote and nobody said from what (the plan's own
  files, the specs of the pilots, the frame check and the proof, the farm's plan, the sound lane's inputs, a review
  text): one call of `assembled` each, where the file is written.
- **Limit.** A run delivered without the key keeps only the first set and the last (`set_r1/`, `set/`): a state of
  the set between two rounds is no version of its own there, and a lock's copy of a module is traced to the task
  that wrote it instead of to the set. Read with digests, the film check holds on the four delivered runs measured
  (two of them with an owner round), with 1 to 18 results listed as assumed. With the key each stage end records
  the set as it then is. The succession rule takes what any maker of the later version had before it as history,
  whether that maker is a session or a program.
- **Limit.** `to_verify` and `settle` read the authors' programs as text. A number typed in by hand after looking at
  the data is not seen by that reading, and by no rule of the lock unless the rule measures what the number drives.
  The record does not pretend otherwise ("What a decision may keep", rule 0): the author is asked again, or kept
  with a finding. An author's statement can be wrong; it is recorded as a statement. `settle` answers for a change
  of the data only.
- **Limit, not covered.** A session that was given the version in use and, beside it, a picture or a module made
  from an earlier version is NOT named: no row, no question to the author, no finding, verdict `holds`. If that
  session copied a number off the older picture into its work, the record does not see it; the number is left to
  the rules of the lock and to the seats that look at the work, as any wrong number an author types is. The rule is
  what lets an author who is asked again after a change write its work again without being flagged itself. The
  test `deps_core.py` "LIMIT, NOT COVERED ..." pins that the case is not named, so that nobody reads it as covered.
- **Cost of asking.** One short session per author whose work goes on and whose session saw the replaced data: in
  the 19 delivered runs that is 7 authors per run (the shot authors and the set authors), in the stand-in scenes
  of a kept round 4. They can be asked side by side. How long such a session takes was not measured (no real
  session was started for this work); the authors' first sessions took 11 minutes each on average.
- **Not chosen: refusing the round when an author cannot be asked.** It is the strict reading; it would make a
  correct round fail wherever a session has no home left. The finding says what is not known instead, and
  `ok(rows, strict=True)` is there for whoever wants the strict reading.
- **Not chosen: asking for a seat's look before an author is kept.** A seat sees a picture, not a typed number
  that happens to give a plausible picture; the record says who has looked, and the delivery lists it.
- **Not chosen: a statement where no rule exists.** The door could keep, on its statement alone, an author for
  whose work no result with a check record exists (the sound's author, an author whose changed input is a lock's
  pictures). That is how the branch stood before (`carry(statement=...)` wrote the line whatever a rule said),
  and it is what the verification found: a line without the check. Now nothing is kept without the check, so
  such an author writes again: one more session in a round of a scene with sound. In the joined stand-in scene
  (`deps_joined.py` prints it) that is the sound's author, and the fix author where the pictures it was shown were
  made again. The cure that keeps the door closed is a check record for more results (the sound check of the
  sound lane already holds the sound to the events of the data in use; the record does not read it yet). Whether
  the lenient branch is wanted is the owner's decision; it is a few lines in `kept_check()` and would have to be a
  ground of its own (not `statement`).
- **Not chosen: a lapsed decision counts as stale.** When the result that checked a decision is made again and
  fails, the author's row is `unverified` with the reason (a finding; `settle()` attaches the rule that failed as
  `open`), not `superseded`: the film check says `findings`, not `stale`. The stricter reading (the work fails a
  rule on the data in use: the film is stale) would fail a film on a decision about an author, where everything a
  program made is current; the finding is never silent and is never a pass.
- **Not chosen: a lack for every assumed row.** With `holds?` the delivery carries the count in the entry `stale`;
  only where the film may be made of the result (kind `maker`) is it a lack in the last line. A result named only
  in the list of a stage's tasks (kind `stage`) of which the record cannot tell what goes on in its place is no way
  into the film by anything the record has; a lack for it would put a sentence in the last line of a delivery for
  something no link ties to the film. One line in `_tell()` flips it.
- **Not chosen: counting every result a stage's list names.** Until this version every result on a replaced version
  that only a stage's list names made the verdict `holds?`: every kept round and every finished scene with a
  candidate that was not elected read `holds?`, and the word said nothing. Now the record's own answer is taken
  where it has one, per thing ("Per thing" above); the rows stay listed (`replaced`, `shown`). The price: the
  answer rests on who was shown what. A stage that elects by a rule the record does not see (no seat was shown the
  candidates) leaves its candidates `assumed`, counted, which is the safe side.
- **Not chosen: reading a note as a note.** A file of the set nobody is known to have made makes the authors of that
  stage `film?`, also when the file is a text for people (`set/LAYERS.md`). A rule by the file's name or kind would
  be a special case, and a guess; the record is mended where the file is written (`assembled()`).
- **Not chosen: a finding for an origin nobody decided about.** The film check names an origin in the row of its
  descendant; it makes a row of its own (and a finding) only from a decision the gate recorded for it. Rows for
  undecided origins would change the verdict of every kept round whose gate does not ask origins.
- **Limit.** The class `choice` is told by the structure of the record (who was shown what, made from whose work).
  A seat that chose on pictures the scheduler cut without a recorded source is not seen as one (it is `shown`).
- **Limit.** A decision to keep a result (`carry`) can only be recorded with the key: after a reopened lock that was
  kept, the film check of a run without the log names every author who wrote with the old version in view.
