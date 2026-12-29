# Reopening the data of a scene after stage 2 (`reopen_rounds`)

Off by default. With the keys below absent, no stage, file, task or record of this page exists and a scene runs as
it did before; `tests/more/reopen_off.py` holds that.

## The problem it answers

In a scene whose motion comes from data (`"data": true`, [SCENE.md](../SCENE.md)), stage 2 chooses one version of
the data and nothing after it may move what the data moves: every lock is held to that version
(`data_match_ok`, the pin). A reviewer can still find a fault whose cure is in the data: the swing is too small,
two bodies pass through each other, the camera's carrier shakes. The fix author cannot cure it and says so with a
line `DATA FIXED: ...` in `FIXNOTES.md` ([roles/FIX.md](../roles/FIX.md)). Without this page the finding is
written into the ledger and left ("the data is fixed since stage 2"); the film is delivered with it.

## The keys

| key | default | meaning |
|---|---|---|
| `reopen_rounds` | 0 | how many rounds the stage `5-reopen` may try; it keeps at most one (step 8). Needs `"data": true`, the team mode and a ledger (`closure` `report` or `act`); refused beside `motion_review`, `owner_rounds` and `compose` in this version. In a tree that has the check of a fix author's label (`checks/closing.py`) it is refused unless `closure_label` is `"act"`: a round changes the data and is not ordered on an unchecked word |
| `reopen_min` | 2 x `judge_min` (the seats of the first question once; the seats that are not a round's once, after the round that is kept) + rounds x (`sim_min` + `sim_run_min` + `fix_min` for the authors asked again + the longest lock clock of the shots + 2 x `judge_min` (the seats of the order, then the seats of a finding that was not in the version that goes on), + `closure_wait_min` with closure `act`) | the clock of the whole stage, in minutes. What is not done by then is not kept |
| `reopen_ask` | true | inside a round: the authors whose work goes on are asked again on the new version before the locks are made again (step 4). `false`: nobody is asked; every kept round then leaves one finding per author |
| `reopen_report` | false | Report open upstream findings in the ledger, even when `reopen_rounds` is zero. This setting creates no findings. An empty ledger produces no report or warning. |

Issues that a fix author leaves for the data stage enter the ledger only when `closure` is `"report"`
or `"act"`. Enabling `intake` alone does not add them. With `closure` off, a data-driven scene
(`"data": true`) still reports these issues under `motion`, without an upstream record.

## One round

The stage `5-reopen` runs after `5-fix` and before the finishes (`5b-look`) and the farm. Program:
[lanework/reopen.py](../lanework/reopen.py).

1. **Order.** The open ledger items whose `reach` is `data`, taken once (`RUN/reopen/input.json`). The label of
   the fix author is put to a check first (`checks/closing.py`, `label_check`, where the tree has it; config
   `closure_label`): a round is ordered only for a label that was upheld and whose cure needs the data and nothing
   else that is locked. The level is read from the kinds the check names (`reach`: `data`, `plan`, `set`), not
   from the words of `needs`. A refused label (a cure is in the shot's reach) sends the item back to the shot
   level, open, with the reason; an unchecked one stays open as unverified, and so does an item the check gave no
   answer for while it is on: no round is ordered on an unchecked word. A cure that needs the plan, the set, the
   data and the set together, or no level the check could name, is left with the level and the names. Only where
   the tree has no such check, or the check is off, is the label taken as it is, and the record says so
   (`standin`, with which of the two). The decision is the item's `reopen_label`; `label` is the check's own.
   Whether that check is on is asked of its own module (`closing.wants`), which owns the key.
   An item that a check or a look raised with its reach has no author's label: the field `reach_by` says so
   (anything but the author; the source is not read). No label check is asked for it and it is never a stand-in.
   Open ones are taken as they are; one that a check left for the lane is taken as well (`reopen.raised`: `left`
   with the reason class `upstream_not_offered`; the findings of an early phase of the proof have this form).
   Where no rule shows its cure (a look raised it: `verify_by` is absent), it is ordered for its shot and the
   seats are asked of the new lock, as for a finding of a review; without a shot it is left, saying so.
   Where a rule shows its cure (`verify_by`: the rule, for the proof its phase and test), it may have no shot (a
   test of the data itself: it belongs to every shot that goes on), and its cure is shown by the same check made
   again, so it is ordered only where the tree can make that check on a trial version
   (`reopen.rechecks`: for the rule `proof`, `drivers/proofrun.py`
   `again(run, cfg, item, folder of the trial version, {shot: out folder of its new lock}, until=the stage's
   clock)` -> `{outcome: cured | still there | unverified, reason, by, record, newly_failed}`; the package of the
   early proof has it, this one alone has not). Where the tree cannot, no round is ordered for it and the item
   says so: a round kept without that answer would be kept unverified. `newly_failed` names the other tests of
   the same list that held on the version in use and do not on the trial: with one, the trial is worse than the
   lock before and the round is not kept. A level other than the data (`reach: set`, `plan`, or a list of two
   levels) is not taken.
   A finding that the verify seats found still there and whose author named no reach comes from the label seat
   of `checks/closing.py` with `reach_by: "label seat, author named none"`: it is taken like any item whose reach
   is not the author's word (ordered for its shot, the seats are asked of the new lock).
   **The door** (`Reopen.checkable`, `Reopen.door`): whatever its label says, an item goes into the order only
   where its cure can be checked on a trial version, before the keep. A rule shows its cure: the program that
   makes that check again (above). Seats are asked (a finding of a review, a look, the label seat): they are
   shown the same view of the lock before and of the new lock, so the finding must have a place in a view that
   the lock that goes on holds. A finding of a stage whose pictures are not a lock's (the quality check of a
   preview, a frame outside the samples of every view) has none. Such an item is NOT ordered: it is left by
   `reopen` with the reason "no check of it can be made on a trial version (...)" (`reopen_label.no_check`,
   `open_reason.class: upstream_not_offered`; the stage's record lists it under `not_ordered` and `no_check`),
   and the round goes on for the other items. Without the door one such item ends the whole round unverified and
   takes the cure of every other item with it. "Unverified = revert" stays for an item that was ordered and then
   could not be checked (the trial lock lost the view, a seat gave no answer).
   **Seen in the version that goes on** (`Reopen.sighting`, `Reopen.seen`). A round changes locked data. It is
   ordered only for a finding that was SEEN in the version of its shot that goes on to the film. The stage holds
   every item the door would order against that version: by `reach_of` where the item has it (the version a
   seat said the reach of), else by its `version` (the version the finding was raised on).
   What this means for the stage's main item: the note of a fix session (`DATA FIXED: ...`, recorded by
   `sched.motion_noted`) is a statement of REACH, not a sighting. The session wrote it knowing its own fix, but
   it is recorded when the session hands in, before its fix is locked or judged, of the ELECTED version, the one
   the review saw. Where the fix is NOT kept the elected version goes on, the review saw the finding there, and
   the item is ordered as it stands. Where the fix IS kept another version goes on, and nobody has looked at it
   for this finding.

   | the item | what the stage does |
   |---|---|
   | said of the version that goes on | ordered as it stands |
   | carries the answer of seats who were shown the version that goes on (the field `verify` of `checks/closing.py`: `version`, `outcome`, `votes`, `why`) | read by its `outcome`, and nothing more is asked: `still there`, `worse`: ordered; `cured`: no round, closed on that record, and only where every vote of it has a name of its own and says cured itself and its seats are as many as the first question takes (below: at least two; a whole `cured` of fewer seats is not enough and its names are not counted: the stage asks its own seats, the full number, and `seen.short` keeps the record beside) (the closing holds the answer rows, the record's votes restated; a `cured` that names nobody, or whose votes do not all say so, is no answer, and the seats are asked); `unverified`: not ordered, left with "unverified on <version>" and the record's `why`, UNLESS a vote of the record says `still there` or `worse`: the ordering reads the votes, and that seat's sighting orders the round (`seen.record_outcome` keeps what the record itself says). An answer about another version is no answer, and so is one about another file: where the record names the file its seats were asked of (`pin`) and the lock's own check states another one, the seats are asked, as the credit step reads such a record; that a record is there never says what it answered. **Two answers under one version name close nothing**: where the seats that are asked in spite of such a record answer `cured`, and the record under that version name (its outcome, or any vote of it) says `still there` or `worse`, the item is not closed and no round is ordered: it is left, class `still`, with both answers named (`reopen_label.seen`: the seats'; `seen.beside`: the record's, with which of the two cases it is; the stage's record names it under `not_seen`, never under `seen_cured`, and its row under `first.items` says `beside`). The ledger and the reading must not say two things about one item, and the ledger's standard reads `verify` by the version name |
   | said of another version, whose lock is there | **asked first**: the seats that raised it are shown the view of the version it was said of and the same view of the version that goes on, and answer the finding's own question ([judge/OWNER_CHECK.md](../judge/OWNER_CHECK.md), tasks `reopenseen0_<point>_<seat>`, pictures in `RUN/reopen/seen/`). `still there` or `worse` from ANY seat: ordered. `cured` from EVERY seat, and they are at least max(2, `closure_drop`): no round; the item becomes a `note` by `reopen` with `after: cured`, `after_version`, `closing` (the seats, how many of which models, the version they were asked of) and `was` (what it was left with). Anything else (a seat that cannot tell, no answer, fewer valid `cured` answers than that number) with no seat that saw it: not ordered, left with the reason |
   | names no version at all, or the lock of the version it was said of is gone | nobody can be asked: not ordered, left with the reason |
   | raised by a rule, without a shot, or by a rule that reads the data alone and names no version | it speaks of the data in use, which is what goes on: ordered as it stands |
   | raised by a rule on another version of the shot | not ordered, left with the reason: the program that makes the rule again (`drivers/proofrun.py again`) answers for a trial version of the data, not for the version in use (not built) |

   An item that is not ordered for this reason is left by `reopen` with "a round of the data is ordered only for
   a finding seen in the version that goes on, and this one was not: ..." (`reopen_label.not_seen`,
   `open_reason.class: unverified`); the stage's record has it under `not_seen`, and the film's delivery record
   under `lacks.closure`. `reopen_label.seen` on the item keeps the version it was said of (`of`), the version it
   was asked of (`on`), how the answer came (`how`), the answer and the seats. The stage's record counts what
   was done (`first`: `first` items not ordered as they stood; of them `asked` by the stage, `read` off a
   record; `still_there`, `worse`, `cured`, `cannot_tell`; `not_asked`: `no_lock`, `neither`, `rule`; `items`).
   **How many seats, and which answer decides.** The first question makes two decisions, and each reads the
   votes themselves (`reopen_label.seen.votes`: one row per seat with `seat`, `model`, `session`, `answer`):

   | decision | rule |
   |---|---|
   | ORDER a round | ANY valid answer `still there` or `worse`, from any seat. One seat that sees the finding and one that cannot tell: ordered (`seen.saw`: who saw it; `seen.cannot_tell`: who could not tell or gave no answer; `seen.outcome`: `worse` where a seat says so, else `still there`). The same holds for a record the item carries that does not say `cured` |
   | CLOSE without a round | EVERY answer says `cured`, and the seats that say so are at least **max(2, `closure_drop`)** (`reopen.first_number`; `seen.need`). Never one seat, whatever the key says |

   A finding whose own seats are fewer than that number is put to FURTHER seats up to it (`reopen.further`;
   `seen.added`: their names, `added1`, ...): new sessions under task names of their own
   (`reopenseen0_<point>_<seat>`, the next seat numbers), judges the stage starts for this question that wrote
   nothing of the run (never the writer of the finding, of the shot or of the data), shown the same pairs and
   asked the same question in the same batch. An added seat is of the family the finding has fewest seats of
   (of two alike, Codex): with two families in the run (`fable`) a finding with one seat is asked of both. An
   item of the review that names no seats is asked of the reviewers on record (`ck_<version>`, `ckf_<version>`),
   else of one seat `review` and one added. A whole `cured` record of fewer seats than the number (`verify`) is
   NOT ENOUGH, and its names are NOT COUNTED: the stage asks its own seats, the full number, and closes only on
   those; `seen.short` (and `evidence.short`) keeps the record beside, for the reader (its names, its rows, the
   number). A closing so names either the seats of a record, all of them, or the sessions this stage asked,
   never a mix: the ledger's other package reads a closing that names some seats of the record the item carries
   and others beside them as no closing (`checks/closing.py`: `note_not_followed`), and counting the record's
   names would give that form. It costs one session more in that case (it arises where that package's record
   has one name: `closure_drop` 1 with `closure_verify` acting). Where nobody can be asked (no lock of the
   version it was said of), the item is left and says so.
   **A record is read in place of the stage's own question only where it names seats of the run.** Whatever a
   `verify` record says (cured, still there, worse, unverified), the stage takes it as the answer only where it
   has at least one vote, every vote has a name of its own (none twice: one seat is one answer), and every name
   is a JUDGING SEAT OF THE RUN that was started and ended, read from the run's own records and never from the
   shape of the name (`reopen.record_lack`, `reopen.seats_lack`): `RUN/tasks/<name>.json` is a record of that
   name; it is a session that judges (`kind` a session's and not `cmd`, with `schema` and `answer`, and no
   stage record lists it among the sessions that made a version); and `RUN/q/done/<name>.json` says it ended
   (`rc` 0, not lost, no error, the task's own `question`). These are, field for field, the criteria by which
   the ledger's other package reads the seats of a closing (`checks/closing.py` `named_tasks`, in a tree that
   has it), and the two must stay alike. A record that names nobody of the run is NO ANSWER: it closes
   nothing, orders no round and leaves nothing unasked; the stage asks its own seats, the full number, as if
   the item carried none, and keeps the record beside for the reader (`reopen_label.seen.unseated`: `record`,
   `outcome`, `by`, `votes`, `why`: which name is no seat and by which record); it is named in no closing.
   Where the stage's own seats then say cured beside such a record that says the finding is there, two answers
   stand under one version name and nothing is closed (below). The same holds at the credit after a kept round
   (step 9: `reopen_credit.unseated`) and for the record of who saw a NOTE cured at the scene's end (step 10).
   Every answer row says its model, and `seen.seats_said` (the same words in `closing.seats_said`,
   `evidence.seats_said`, the item's reason and the delivery's sentence) says how many seats of which models
   answered. **Seats of one family are said as that** ("2 seats of one model (codex)"): they are several
   answers of one model, and nothing the stage writes reads as two models agreeing. The model in these words is
   the kind of session that answered: in a run that starts no Codex session (`no_codex`) a seat called `codex`
   is a Claude session (`common/lib.py seat`), an added seat is a Claude seat, and two such seats are said as
   one model (claude), whatever the rows call them.
   **Keep both tools enabled in v0.2.1.** Omit `models` and `models.mode`. The following describes the [experimental single-tool mode](ONEMODEL.md).
   **A run made of one tool by the models mode** (the config's own `models`: `"codex"` or `"claude"`, in a tree
   that has that mode; absent, null or `"both"`: a run of both, and every line here is as without the key) is
   read the same way (`one_tool`): every seat is a session of that tool, the words are "N seats of one model
   (<tool>)", and the delivery's entry lists that one model. The rule is the seam's own: `models` codex, a
   Codex session whatever the seat is named; `models` claude or `no_codex`, a Claude session; else the seat's
   name. THE CHOICE for the seats the stage ADDS: in a run of one tool they are named for that tool (ONE panel
   name: with `models` codex two added seats are `added1`, `added2` of `codex`), as under `no_codex` before,
   and not spread over the two panel names the rest of the tree keeps in such a run. Why: an added seat is a
   new session the stage names itself, its answer row then says the model that answered, and the two ways of
   making a run of one tool read alike here. A seat the finding itself carries keeps its panel name in the
   rows (`model`: the panel; no row of this stage has a field for the tool), so in such a run the ROWS can show
   `codex` and `claude` where one tool sat on both: the words (`seats_said`) are what says who answered.
   The stage reads `models` under a name the config reference does not parse (`configref.py` goes by the name
   of the holder), on purpose and said in `one_tool`: a tree without the models mode lists no such key, and in
   a tree with it the row of the line that owns the key stands, without this file in its reader column.
   Fewer valid `cured` answers than the number (a seat that does not answer or cannot tell, garbage, the
   clock): NOT closed. The item is left, class `unverified` (`bounds` for the clock), with the count in its
   reason ("1 of the 2 answers say cured (...), and the first question closes a finding only where every seat
   says so and they are at least 2; ..."). No setting of the stage puts the number below `closure_drop`.
   **Stricter than the tree's closing where `closure_drop` is 1.** In such a run the tree's closing takes one
   judge's margin; the first question still takes two seats, asks a second where the finding has one, and one
   `cured` alone closes nothing. The delivery's sentence says so (`reopen_first`, below). With the key above 2
   it asks up to that number.
   The base's list in `checks/owner_views.py` (`cured` < `still there` < `unverified` < `worse`: the worst
   answer is the record's outcome) is NOT changed and is not the first question's rule. It stays the rule of
   the owner round, and of two places of this stage that go to the owner by name as the base's trial rule
   carried along: (i) a round's own check (step 7) that comes out `unverified` ends the rounds (T20), also
   where another seat of it says `still there`; (ii) the credit's reason class (step 9) is the worst answer
   and can say less than the votes (`unverified` where one seat says `still there` and one cannot tell).
   **The same bytes.** Before a seat is started the tree puts the two views side by side itself
   (`owner_views.checks` reads the bytes of every picture of the finding's own views in both locks, then and
   there; no record of another stage is taken for it). Where they are ALL the same bytes, nobody is asked: what
   was seen in the version the item was said of is in the version that goes on, picture for picture, and the
   item is ordered on the sighting it has (`reopen_label.seen`: `how: same bytes`, `sighting: {version, field:
   reach_of | version, by, source}`, `frames`, `view`, `views`: each picture with the sha256 of its bytes in
   both locks, `compared`, `pin`; counted in `first` under `same_bytes`). A finding with one picture that
   differs is asked as above.
   The first question costs one seat session per seat that is asked (at least max(2, `closure_drop`) for every
   finding it is put to: two for a finding of the review, and one more than before for a finding with one
   seat), side by side, before any session of the lane, and the stage's clock has `judge_min` for it once. No
   key switches it off. An item closed on the first answer is closed for the version it was asked of. Where
   another item orders a round and that round locks the shot again, the new lock is another picture: before
   the round is kept the same seats (the added ones with the finding's own) are asked again, of the new lock
   (step 7), and the item's closing record then names the new lock.
   **A round that holds a second answer about the same pictures.** A round that another item ordered may lock
   the shot again WITHOUT changing what this finding shows: every picture of its views is the same bytes in the
   new lock as in the lock that goes on (the round's record says so by the digests: `watch.<item>.goes_on`,
   step 7). The seats the watch asks are then shown, beside the version the finding was found in, the very
   pictures the first question was answered about. Where one of them at least, by a valid answer, says `still
   there` or `worse`, the stage holds two answers about the same pictures and one says the finding is there:
   the first question's closing is NOT written (`Reopen.against`; read by the votes, any seat that saw it
   there, not by the worst answer of the row: it errs to open; a seat that cannot tell, `unverified`, saw
   nothing, and where no seat saw the finding there the closing stands). The round is not kept (step 8) and
   the film goes on as it was. The item is `left` by `reopen`, reason class `still`, with both answers on it
   (`reopen_label.seen`: the first question's seats; `reopen_label.seen.against`: `round`, `record`, `asked_of`
   (the new lock the seats were shown), `same_bytes_as` (the lock that goes on), `before` (the version shown
   beside), `views` with the sha256 of each picture in both locks, every vote of the watch, `by` and `saw`:
   who saw it there), and its sentence says both, that nothing is closed, that the round was not kept and that
   no round was ordered for this finding (the order of a stage is taken once, before its first round). The
   ledger's end names it and the scene's last line counts it; the entry `reopen_first` does not list it; the
   stage's record has it under `not_seen`, with that sentence, and not under `seen_cured` (`first.items.<id>`:
   `against`, the round's record). Where the new lock's pictures are NOT the same bytes as the lock that goes
   on, the watch's answer is about another picture: the round is not kept, and the closing stands as before.
   **The delivery says which findings the first question closed** (`Reopen.sentences`, at the scene's end): the
   entry `reopen_first` of `film/delivery.json`, BESIDE `lacks` (`told_by: reopen`; `what`: one sentence;
   `items`: `id`, `shot`, `said_of`, `asked_of`, `seats`, `by`, `models`, `seats_said`, `record`; `seats`: the
   number the question takes; `closure_drop`), and the same sentence in the scene's log at its end (`5-reopen`),
   where a person reads first: "N finding(s) were closed on the first question of the reopen stage, and no round
   of the data was ordered for them: <id> (said of <version>, asked of <version>: <how many seats of which
   models> said cured). That question closes a finding only where at least <number> seats all say cured (never
   fewer than two: stricter than the tree's closing in this run, whose `closure_drop` is 1). This entry is no
   lack". It is no lack and is not counted in the scene's last line: the finding is closed. With the stage's
   key absent no byte of it is written.
   **What the stage did, and what stands.** The stage's record (`stage/5-reopen.json`: `seen_cured`, `first`)
   says what the stage did and is never rewritten; the delivery says what stands when it is written. The two
   can differ, because the ledger's end comes AFTER the stage's sentences (`Reopen.end` is called before
   `closure.Closure.end`: it leaves notes and writes `upstream` for that end to count) and can leave open an
   item the first question closed: where the closing standard of the ledger's other package acts
   (`closure_standard: "act"`, `checks/closing.py`), a settlement it does not read as a closing on evidence
   becomes `left` by `closure`. So the sentences are read ONCE MORE after the ledger's end (`Reopen.counted`,
   called by the scheduler right after it), on the ledger alone, and an entry is written again only where it
   differs:
   - `items` are the findings that STAND as closed (a note by `reopen` with the first question's closing).
   - A finding the first question closed that did not stay so (its `history` holds the stage's note, it
     is another writer's now, and the ledger counts it as open: state `left` or `open`) is listed by value
     under `not_followed` (`id`, `shot`, `said_of`, `asked_of`,
     `state`, `by`, `reason`: the class of its `open_reason`, `why`, and `no_closing` where the item carries
     the closing that did not stand), and the sentence becomes: "N+M finding(s) were closed on the first
     question of the reopen stage, and no round of the data was ordered for them. M of them did not stay
     closed on that answer and the ledger counts each as open: <id> (now <state> by <who>: <class>). N
     stand as closed: <id> (...). That question closes ..." (with none standing: "None stands as closed").
     The scene's log says the first sentence where the stage spoke and, after the ledger's end, the second
     with the words "after the ledger's end:".
   - A finding the first question closed that ANOTHER WRITER SETTLED since (its `history` holds the stage's
     note, and its state now is `note`, `repair`, `dismissed` or `explained` by that writer) is in neither
     list: the ledger does not count it as open, and it does not stand on the first question's answer. It is
     listed by value under `closed_since` (`id`, `shot`, `said_of`, `asked_of`, `state`, `by`, `why`, and
     `closing`: the closing the item carries of that settlement, `null` where it carries none; the stage's
     own closing of the first question, which stays on the item where the later writer wrote none, is not
     that), and the sentence says: "K of them stand closed by a later settlement, not on that answer: <id>
     (now <state> by <who>; closing by <who>: <answer>)", or "(...; the item carries no closing of that
     settlement)"; what stands on the first question is then said as "N stand as closed on that answer: ..."
     ("None stands as closed on that answer"). The stage does not judge the later settlement: where the
     ledger's other package has a standard, that standard does, and what it leaves is `left`.
   - Where the standard only REPORTS (`closure_standard: "report"`), the item stays the stage's note and
     carries `no_closing`: it is among `items` with `reported` (`reason`, `detail`), and the sentence says
     that the standard only reports in this run and would not let it stand, and that here it stands as closed.
   - With neither (every tree without that standard, and every run in which it follows), the entry and the
     log are byte for byte what one reading writes: the second changes nothing and says nothing.
   The history row is the ledger's own (`closure._past`), so the reading holds in a tree without
   `checks/closing.py` and for any later writer, and a scene that is started again after its end writes the
   same entry (before this, the first start said "closed" beside the ledger's lack, and a second start took
   the entry out).
2. **Change.** One session of the lane that owns the result: the simulation (`sim_re<k>`,
   [roles/SIM_REOPEN.md](../roles/SIM_REOPEN.md)). It starts from the version in use and gets the findings
   (`ORDERS.md`, with what earlier rounds gave) and the pictures of the versions that go on. Nobody else writes.
3. **Admission.** The lane's own, unchanged: the scheduler runs the program again (`simrun_re<k>`, the command of
   stage 2) and takes that run's data only if it is what the session handed in (`Sim.verdict`). A version that
   changes nothing in the data is no version.
4. **Ask.** Work that goes on was written with the earlier version in view. What a program reads from the data
   follows the new version; a value its author read off the data and typed in does not, and no rule of a lock
   measures every such value. So, before any lock is made again, the authors are asked again, side by side, each
   in one session with the clock of a fix session (`Reopen.ask`, config `reopen_ask`):
   - the author of the module of every shot whose lock took what changed (`reask<k>_<shot>`,
     [roles/REOPEN_ASK.md](../roles/REOPEN_ASK.md)): it gets the module as it goes on, the set with the NEW
     version in it, `CHANGED.md` (what differs, file by file; for the channels in which rows and by how much; the
     earlier files themselves are not handed on, or the session would stand on the earlier version once more),
     the order and the notes of the session that changed the data;
   - with the dependency record (config `deps`): every other author below the shots that go on who wrote with
     the version in use in view (`Reopen.viewers`: `deps.invalid` for the change the trial makes, `deps.to_verify`),
     each in the form its KIND asks for. The kind is read off the record (`Reopen.origins`), never off a session's
     name:
     - **module**: the module of a shot that goes on descends from its work (the candidate a fix was made from;
       a fix that was fixed again). In the record: the lock of the version that goes on reaches its result
       through authors' results alone (the lock took files of an author's work, that author was given files of
       another author's work, ...), by links the record is sure of (`hash`, `record`, `path`). Text of that
       session can live on in the delivered module, so it is asked about the module AS IT GOES ON
       (`reask<k>_<session>`, [roles/REOPEN_ASK_ORIGIN.md](../roles/REOPEN_ASK_ORIGIN.md)): it gets what the
       author of the shot in this round gets (the module as it goes on, the set with the new version), its own
       files for reference (`own/`) and the same texts. It changes nothing;
     - **work**: anything else: its work goes on in its own right (in the stand-in scene the set's authors), also
       an author whose work lies behind the set or the plan AND in a module (`reask<k>_<session>`,
       [roles/REOPEN_ASK_WORK.md](../roles/REOPEN_ASK_WORK.md)): it gets its own work as it left it (`own/`), the
       new version (`now/`) and the same texts.

     No kind is guessed: an author the record names for whom it gives neither a way from a lock through
     authors' results (module) nor a use that says its work goes on (work: `film`, `gate`, `film?`) is not asked
     as "an author of other work". Nobody is asked then, and the round is refused with a sentence that names it
     (the round's `unexplained`: `{result: use}`; the item is left, class `unverified`).

     Only an author whose result **goes on** is asked: a result the film is made of or one that checked those
     (`use`: `film`, `gate`, `film?`), the author of the module of a shot that goes on, and an author from
     whose work such a module descends (kind module). An author whose result was only shown to a session
     (`use: shown`: a candidate that was not elected, a fix that was not kept, and what judged them) is not
     asked, is no finding and is never a reason not to keep a round; the round's record names them
     (`shown_only`).

     Who goes on, and as what, is the dependency record's to say, and the round's record says which reading
     was used (`reading`):
     - `record`: the dependency module says it itself: `deps.to_ask(roots, change=)` names the authors with
       `use` `film`, `gate`, `film?` or `origin` (with `origin_of`: the author that goes on and whose work
       descends from it). Only those are asked. An origin is asked about the module of the shot of the author it
       is the origin of. An author it is sure of, does not name and does not call `shown` is unexplained (the
       refusal above); where it cannot name anybody (it knows nothing of the shots that go on) the round is
       refused with its sentence;
     - `walk`: a dependency module without that field: the stage's own walk over the record's links
       (`Reopen.origins`) and the `use` of `deps.invalid`.

     Through what the film is made of an author's work is the record's to say as well: a row with `use`
     `film` or `film?` has `ways` (`deps.ways`: a list of `{kind: module | set | other, by, lock, shot}`). An
     author whose ways are all `module` wrote a shot's module and nothing else that lock took: it is asked about
     that module; with any other way (the set, a helper) about its own work (kind work). The asked author's row
     keeps the list. A row without that field (`use` `gate`; a module of an earlier form) is read by the stage's
     walk over the record's links (`Reopen.origins`), and the row says so (`kind_by: walk`).

     `film?` means that the record cannot tell: a file lies in the set (or was given to a lock) that nobody is
     known to have made, so every task of the stage that ended before it may be behind it, and their authors
     are asked although their work may go on in no film. The cure is never to ask fewer: whoever writes such a
     file says from what (`deps.assembled`, one call where the file is written, behind `deps`). The scheduler
     does so for the one file it puts into the set itself, the note `set/LAYERS.md` of a pass over the whole
     set that won its vote (`sched.layer_vote`: the winner's module and notes, said after each kind with
     everything the note holds by then). `tests/more/reopen_pass.py` holds, in scenes in which a pass wins,
     that a round then asks the authors of the scene without it and the author of the pass, and nobody else.

     Before the round is kept the record has no later version, so `deps.to_ask` names nobody yet; the gate before
     the farm records what `deps.to_ask` says once the version is in use, beside whom the round asked (`gate.json`
     `to_ask`).

   Each answers in `out/REASK.md` (`RUN/reopen/asked/<task>.json`, read once):

   | answer | what follows |
   |---|---|
   | `NOTHING DEPENDS: ...` | recorded as the author's **statement**. It verifies nothing and is never called a check. The work goes on as it is; the gate keeps the author on that statement, and `film/delivery.json` lists it (`lacks.reopen_statements`) |
   | `CHANGED: ...` with a module that compiles and differs (a shot's author only) | the lock is made from the module it handed in (`reopen.writer`). The lock's own rules and the gate of every fix apply; a held value that moved is recorded as the author's change (`moved`); the round is kept only where something looks at the whole new lock: the close look of closure `"act"`, held to "nothing came out worse". With closure `"report"` nothing can verify the change and the round is not kept: the item is left with what a cure needs in a form a program can read (`open_reason.needs: [data, close_look]`, `open_reason.config: {closure: act}`: the key with which the round could have been kept), and a run with `reopen_rounds`, `reopen_ask` and no closure `"act"` says so once at its start, in `sched.log` ("a round that needs a module written again cannot be kept in this run"; a line, no refusal: a round that changes the data alone can be kept). The session whose module was changed goes on only inside the changed one, on this author's word: the gate keeps it on that statement (answer `changed`) and the delivery record lists it so |
   | `DEPENDS: ...`, or `CHANGED` without a module that can be locked (a shot's author) | by its own word the module holds a value of the earlier data, and the round has no module to lock: **not kept**. Data known to be mixed is not delivered |
   | `DEPENDS: ...` (kind module: an author the delivered module of a shot descends from) | the consequence of a shot's module, never the set's: the round is kept only if the author of that shot in this round handed in a CHANGED module (the row above; what was said of the module before is answered by the one written in the round, and the record and the delivery say both, answer `rewritten`). Otherwise **not kept**, reason class `upstream_refused`, `needs: [data]` |
   | `DEPENDS: ...` (kind work: an author of the set, the look, the plan) | this version cannot make that work again inside a round: **not kept**; the finding is left with the reason "needs a round of the set" (`open_reason.class: upstream_not_offered`, `needs: [data, set]`) |
   | no answer (no session, no time, no line; `reopen_ask: false`) | the work goes on as it is, **unverified**: in a kept round one finding per author is left (`reopen:<shot or ->:carried_<session>`, class `unverified`), and with the dependency record the film check says NOT VERIFIED. Never silent, never counted as a pass |

5. **Rebuild.** On a trial copy of the set that holds the new version, every lock whose recorded inputs
   (`attachments.json`) hold a changed file is made again, from its unchanged shot modules or from the modules
   its author handed in at step 4, by the lock every version gets, under a new name: `lock_<version>re<k>`. The
   lock it replaces is not touched. In this version every lock of a data-led scene takes the whole data, so
   every shot is locked again.
6. **Gates.** The new lock is a candidate by the rules of every lock (the technical rules, the plan's rules, the
   three data rules, the pin: now the pin of the trial version); no rule that held before may fail now and not
   clearly fewer things may be in the frame (the gate of every fix, `sched.fix_refusal`); and nothing the shot
   holds may have changed with the data (next section).
   With the dependency record (`common/deps.py`, config `deps`; another package) the round also decides, before
   any seat, on what ground each author of step 4 may be kept (`Reopen.authors`; the record knows two grounds
   and no third, nothing is recorded as verified): `stated` (it said that nothing depends), `rewritten` (it
   changed its module: the new lock is made from the new session's work), and for an author without an answer:
   `by_program` (none of its programs reads the data: kept unverified), `carry` (its programs read the data,
   each was given to a new lock byte for byte, so it ran again on the new version, and it left no other file a
   new lock was given: kept unverified by the round's own decision), `left` (anything else: a file it made once
   with the data in view, a program that did not run again, no program at all): the round is not kept.
7. **Verification.** For every finding of the order, the seats that raised it see the same frames of the lock
   before and of the new lock and answer `cured`, `still there`, `worse` or `unverified`
   ([judge/OWNER_CHECK.md](../judge/OWNER_CHECK.md)). A finding the seats did not find in the version that goes
   on (step 1: closed on the first answer, or on a record it carries) has no part in the order; where the round
   locks its shot again, its seats are asked again once the findings of the order are seen cured
   (`Reopen.watch`, tasks `reopenwatch<round>_<point>_<seat>`): they see the view of the version the finding was
   found in (where that lock is gone: of the version in which they did not find it) beside the same view of the
   new lock, and answer whether the trial view shows it cured. Where they were asked and were shown the version
   the finding was found in, the round's record says beside their answer what the finding's views show in the
   new lock beside the lock THAT GOES ON, by the bytes (`Reopen.same_as`; `watch.<item>.goes_on`: `version`,
   `trial`, `same`, `views` with the sha256 of each picture in both; `why` and `same: null` where they could
   not be read of both): step 1 reads it when the stage settles. With closure `act` the close look every new
   version of a shot gets is made beside the lock before (`Closure.second`).

   **A finding a rule raised** is not put to seats: the program that raised it makes the rule again on the trial
   version and the new locks (`Reopen.recheck`). Its `cured` counts only as the program's own report
   with the same list and contract as the report that raised the finding, about what goes on. The credit says
   that much and no more: not "the same test" (a task's record names the kit program by its folder; no record
   holds its bytes, the numbers it has by itself, or how much it tested). The answer says it itself
   (`Reopen.ruled`, held before the round is kept): `rule` (the rule
   that raised the item), `by` (the program's task), `about` (`version`: the folder of the data it read, which
   must be the round's trial version; `locks`: `{shot: the out folder of the lock it read}`, which must be the
   new lock of every shot the item is about: its shot, or every lock of the round for a finding of the data
   itself, and those must be every lock in use: Limits), `limits` and `raised: {record, limits}` (the limits the rule was made again with and the limits read
   from the record that raised the item: both WRITTEN, not empty, and equal; where the item states limits
   itself, `verify_by.limits`, those too; whatever else the program says of that record, `phase`, `generation`,
   `list`, is kept whole in the closing; where limits differ the refusal says where, by the key). `raised` is
   read when the rule is made again, not at the raising: it is the report that stands NOW under the name of
   the one that raised the item. Where the item says which task raised it (`raised_by`) and the run's journal
   holds a task of that name handed out (`born`) after the ledger last changed the item (`at`, never earlier
   than its raising), the phase was made once more since: the report that stands did not raise the item, and
   nothing is credited on its limits (no redo of this tree leaves such an item standing: `redo.py` sets the
   ledger aside with the phase; held, not assumed). `born` is written once, when a task is first handed out: a
   run that is stopped and started again does not rewrite it. The hold is one-sided: it only refuses, and an
   item without a journal record of that task, or one the ledger changed again after the task was handed out
   again, is credited as before; the item does not state the limits it was raised with (Limits). A `cured` that says less, or of another version, is `unverified` for the round (`own:
   cured`, `refused`: the words): the round is not kept and the item is left "shown cured by the program of the
   round only, ...". No seat is asked for such a finding: it has no view to show.

   **The same bytes.** `owner_views.checks` reads the bytes of every picture of a finding's views in both locks
   before a seat is started. Where they are all the same, no seat is asked and the check marks the case by
   itself (`same: true`, `views`: each picture with the sha256 of its bytes in the lock before, `original`, and
   in the new lock, `trial`): the round did not change what that finding shows. That is neither a cure nor
   "could not be checked" (`reopen.outcome_of`: `unchanged`).
8. **Decision.** The round is kept only when every finding of the order is cured or unchanged and at least one is
   cured, every finding the seats did not find before is seen cured in the new lock too (anything else: the
   round's record says which under `back`, and the findings of the order are left with that reason), and nothing
   came out worse or unverified. A watched finding whose views are the same bytes as in the version in which the
   seats did not find it is no ground against the round; the same bytes as in the version it WAS found in is the
   finding back. A round whose every finding is unchanged cured nothing and is not kept. Kept: the new version
   becomes the version in use (commit, below), the new locks go on to the finishes and the farm, and the
   dependency record is told what is locked now (`reopen.recorded`: `deps.after_change(run, what, cfg, log)` of
   `common/deps.py`, where the tree has it and its key is on; a failure there is logged and stops nothing).
   **A stage keeps one round**: after a kept round no further round is tried in this stage. Not kept: nothing of
   the run was changed; the trial version, its locks and the answers stay under `RUN/reopen/r<k>/` and `RUN/s/`
   as evidence, and the next round (if one is left) is told what this one gave.
9. **Closing. A kept round closes nothing on the answer of its own seats.** What becomes of each finding of the
   order at the stage's end (`Reopen.settle`):

   | the round's check of it | the item at the stage's end |
   |---|---|
   | its seats saw it cured, the round was kept | it **waits**: `open` by `reopen`, `open_reason.class: unverified`, `reopen: {round, record, decision: kept, outcome: cured, credit: pending}`, and the round's own answer under `round_cure` (`question`, `asked_of: {version, proof, frames, pin}`, `by`: the round's seats, `author`, `answer`, `margin`, `evidence`). The stage's record lists it under `pending` |
   | the program of its rule says cured (step 7), the round was kept | closed on the program's own report with the same list and contract: `repair` by `reopen`, `reopen.credit: rule`, `closing` with `rule`, `limits`, `raised: {record, limits}`, `by` (the program's task) and `asked_of` (`version`: the new lock, `pin`: its saved file; for a finding of the data itself `version`: the list of the names of every new lock of the round, `pins: {name: file}`, `pin`: the SHA-256 of `json.dumps(pins, sort_keys=True, separators=(',', ':'))`); the same report under `round_cure`; `reopen_credit`. The lock is held to the file the program read once more (another file by then: left, credit `none`). Listed under `cured`, and in the delivery entry `reopen_rule` (no lack) |
   | every picture of its views is the same bytes in the new lock, the round was kept | **not settled**: state, writer, words and reason stay as they were. Beside them `reopen: {round, record, decision: kept, outcome: unchanged, credit: none, lock, replaced, views, says}`, `reopen_label`, `reopen_checks`. Listed under `unchanged`. Never closed on identical views |
   | anything else, or the round was not kept | `left` by `reopen` with the reason of the last round that tried and its class; it reaches `film/delivery.json` with the findings that stay open |

   **A kept round stays kept, whatever becomes of its finding afterwards.** The decision to keep a round is
   made once, at step 8, on the round's own checks; from the commit on, the new version is the data in use, the
   new locks go on, the dependency record is told and the authors' answers are about the new version. Nothing
   that is answered later takes a kept round back: a finding the credit leaves (still there, worse, unverified,
   no answer in time) is LEFT with its reason, and the film is made of the new lock.
   **The same answer `worse` puts a round back before the commit and leaves it kept after, by who gives it.**
   Given by the round's OWN seats in step 7 (or by a seat that watches a finding the first question closed), it
   is a ground against the trial: the round is not kept, nothing of the run was changed. Given AFTER the commit
   by seats that are not the round's (the credit, below), it changes nothing that is locked: the finding is
   left, class `worse`, with "the cure is not credited", and the delivery says in ONE SENTENCE OF ITS OWN that
   the film is made of the new lock although those seats call it worse than the lock before, naming both locks
   (`Reopen.sentences`: the entry `reopen_worse` of `film/delivery.json`, BESIDE `lacks`: `told_by: reopen`,
   `what`, `ledger`: the ids, `items`: `id`, `shot`, `lock`, `before`, `round`, `how`, `by`, `shown`,
   `data_version`; and the same sentence in the scene's log at its end). The entry is no lack of its own: the
   finding stays open in the ledger and the ledger's end counts it (`lacks.closure`, with "the cure is not
   credited"). Going back to the earlier lock, or holding the scene, is NOT BUILT and is the owner's to decide
   (Limits); the earlier data is whole under `RUN/data/versions/v<N>`.

   **The credit** (`Reopen.credit`, in the step after the stage, below). Each finding that waits is settled by
   this stage alone, on an answer about the new lock by seats that are NOT the round's:

   - the item carries `verify` about the new lock (`checks/closing.py`, where `closure_verify` asks): it is
     read by its `outcome` and nothing more is asked. `cured`, every vote with a name of its own and saying
     cured itself, none of them a seat of the round (`round_cure.by`), and of the lock's own file where the
     record names one (`pin`): closed, `reopen.credit: verify`, `closing.by` exactly those names,
     `evidence.votes` the answer rows (`[{session, answer}]`: the votes of that record restated, one for each
     and none more; `evidence.record: verify` says where they are from), `closing.asked_of.pin` the record's
     (left out where it has none). `still there`, `worse`, `unverified`: left, with that outcome and the
     record's reason. A `cured` record that names nobody, one name twice, or whose own votes do not all say
     cured is no answer: the stage asks its own question. So is a record, whatever it says, whose votes do
     not name judging seats of the run that were started and ended (step 1, `record_lack`): the stage asks
     its own outside seats, the full number, and `reopen_credit.unseated` keeps the record beside;
   - no such record: the stage's own question (tasks `reopenclose<round>_<point>_<seat>`, pictures in
     `RUN/reopen/credit`): NEW sessions of the finding's seats see the view of the version the finding was found
     in (where that lock is gone: of the lock the round replaced) beside the same view of the new lock, and a
     question that does not say a cure was tried. Every seat cured: closed, `reopen.credit: seats`,
     `closing.asked_of.pin` the file of the lock's own check. Anything else, or no answer before the stage's
     clock ends: left (`reopen.credit: none`; reason class `still`, `worse`, `unverified` or `bounds`). So is
     a `cured` of these seats beside a record of `verify` under the new lock's name that the stage did not read
     as the answer (it names another file, or its own votes do not all say cured) and whose outcome, or any
     vote, says `still there` or `worse`: two answers under one version name close nothing (class `still`;
     `reopen_credit.seats` and `reopen_credit.beside` name both);
   - settled by something else meanwhile: not written over (`reopen.credit: none`, `reopen_credit.how: stands`).

   **How many outside seats.** The number is the first question's (`reopen.first_number`: max(2, `closure_drop`),
   never one seat): a cure is credited only where at least that many seats that are not the round's all say
   cured of the new lock. A finding whose own seats are fewer is put to FURTHER outside seats up to the number
   (`reopen.further`: new sessions under names of their own, seat names `added<k>`, never a seat of the round and
   never a writer; the same pairs, the same question; `reopen_credit.added`). A whole `cured` record of `verify`
   that names fewer outside seats than the number is NOT ENOUGH, and its names are NOT COUNTED: the stage asks
   its own outside seats, the full number, and credits the cure only on those (`reopen.credit: seats`,
   `closing.by` the stage's sessions and no name of the record); the record stays beside for the reader
   (`reopen_credit.short`, `evidence.short`: its names, its rows, the number). As at the first question, a
   closing names either a record's seats, all of them, or the sessions the stage asked: never a mix. Where
   nothing is credited, the item's `why` says whose answer held it (`reopen_credit.saw`,
   `reopen_credit.cannot_tell`). Every answer row of a seat the stage asked says
   its seat and its model; `reopen_credit.seats_said`, `closing.seats_said`, `evidence.seats_said` and the
   item's `why` say in words how many seats of which models answered, and seats of ONE model are said as that.
   Fewer valid `cured` answers than the number (a seat that cannot tell, one that does not answer, the clock):
   nothing is credited; the finding is left and told as above, and the round stays kept. With `closure_verify`
   acting in a tree that has the ledger's other package, the outside seats of a finding that waits are THAT
   package's (`verify_<new lock>_<seat>`: it asks every finding that waits after a kept round, and writes
   `verify`); this stage then asks none of its own and reads that record, so a cure is credited where those
   seats say cured, as many as the number or more, and left where they cannot tell
   (`tests/more/reopen_order.py`, `lookround`). Only where that record says cured by fewer names than the
   number does the stage ask its own seats beside it, as said above.

   Closed is `repair` by `reopen` (`note` for an item the first question had closed, whose lock a round for
   another finding replaced), with `closing` built from the OUTSIDE answer; `round_cure` stays beside the item
   in every case, `reopen_credit` says who answered, of which two versions and what they were asked, and
   `RUN/reopen/restated.json` holds the same under `credit`. **A credit is about one version**: an item this
   stage credited on another version, in a shot that a later kept round has locked again, is left again
   (`Reopen.lapsed`: class `unverified`, `reopen.credit: none`, what it had under `reopen.credited`, no
   `closing`).

10. **The step after the stage** (`Reopen.again`, made once: `RUN/reopen/restated.json`), when the stage's record is
   written, for the shots a kept round locked again, in this order:

   1. the checks of the ledger's other package, where the tree has them (`Closure.checks_of([(shot, out folder
      of the version before the round, out folder of the new lock)])` of `checks/closure.py`: the verify seats
      of `closure_verify`); what they write on an item stands. Every mark of this stage (`pending`, `unchanged`)
      is on the items before that call;
   2. `Reopen.restate`: every other item of these shots that was settled on a version before without being
      closed (`left`, or a `note` for an author). An item of the close look or the target probe has the answer
      of the same look on the new lock (closure `act`). That look was made inside the round and its judges are
      the round's own, so `cured` closes nothing: the item WAITS as a finding of the round does (`reopen.look:
      true`, the look's judges under `round_cure.by`: its tasks, and an empty list where none can be named; a
      file path is no seat, the look's record is under `round_cure.evidence.look`. `round_cure.margin` is
      `null` for such an item: a margin counts seats, and the look's passes stay as they are under
      `round_cure.evidence.passes`) and is settled by the credit. Still raised or not judged:
      left, with that for a reason. Any other item keeps its state AT THE ROUND and its reason says on which
      version it was raised and that the new one was not checked for it (`restated`; the ledger's own `after:
      unverified`, `after_version`): what still comes after the round can take it first (the look, the farm's
      check; the seats of the other package have been asked by then, step 1). An item marked `unchanged` for
      this lock is not touched;
   3. `Reopen.credit` (step 9).

   A finding of the check of the preview (`qc_act`) gets, at the scene's end, what the check of the farm's frames
   found beside it (`Reopen.late`). That is ANOTHER check than the one that raised it (other pictures, no limits
   on record on either side), so it credits nothing: read whole and no fault of that kind in the shot, the item
   says what that check found (`restated.farm: {check, reports, faults: [], credits: false}`); a fault of that
   kind in the shot's frames, or a check that was not read whole: left, with that for a reason.
   **No note stays untold.** A restated item that is `left` is open, and the ledger's end names it
   (`lacks.closure`). A `note` (a finding that was sorted to an author's review before the round) is not open:
   the ledger's end does not name it, and it would go out unverified on the version that goes on with nothing
   saying so. So at the scene's end (`Reopen.late`) every NOTE of a shot that a kept round locked again, of
   whatever source, which nobody has asked of the version that goes on (`restated.verified: false` for that
   version; for an item of the preview's check: the farm's check found nothing, and credits nothing) is settled
   `left` by `reopen`, `open_reason.class: unverified`, with the words that say what looked and why that closes
   nothing, and what it was before under `was` (`state`, `by`, `why`). The ledger's end then names it and the
   scene's last line counts it. It is done at the end and not at the round, so that whoever asks after the
   round is not cut off. An item that is `left` already keeps its state, its writer and its reason.
   **One kind of note is not moved**: a note that carries ANOTHER CHECK'S record of who saw it cured
   (`cure_on_record`: a `closing` that says cured, a rule's or seats'; or the answer `cured` of the other
   package's seats, `verify`, where its votes name judging seats of the run that were started and ended, step
   1: an answer that names nobody of the run is nobody's, and a note that carries nothing else is left like
   every note nobody asked). This stage does not write over another check's closing. Where that record is
   about the version BEFORE the round and nobody asked the finding of the version that goes on, the stage
   names the note in an entry of its own BESIDE `lacks` (`Reopen.sentences`: `reopen_restated`: `told_by:
   reopen`, `what`: one sentence, `items`: `id`, `shot`, `by`, `raised_on`, `version`, `round`, `why`, `cure`
   (`record`, `kind`: rule or seats, `version`, `on`, `by`), `seen_on`, and `farm` where the farm's check was
   read) and in the scene's log at its end. The sentence names BOTH versions: "N note(s) of a shot that a kept
   round locked again stay closed by an answer about the version BEFORE the round, and NOBODY HAS ASKED them
   of the version that goes on: <id> (a note by <who>: the cure was seen on <version before> by <a rule
   (rule:...) | the names of the seats>; nobody asked it of <version>, the version that goes on). ...". It is
   no lack of its own and is not counted in the scene's last line (Limits). A note whose record of a cure is
   about the version that goes on WAS asked of it (the seats of `closure_verify` after the round, step 1): it
   is not restated, not moved, and in no entry. In a tree whose ledger standard acts (`closure_standard: act`,
   `checks/closing.py`), a note that nobody followed is left by that standard and counted by the ledger's end.
   That end comes after the stage's sentences: the entry is read once more after it (`Reopen.counted`), and a
   note the ledger's end left open is then no note and is not told as "stays closed" (the entry names the
   notes that are notes still; with none, it is taken out, and the log says so).

## What a lock means with the key on

Without the key: the data that stage 2 chose is the data of the film; a lock is valid for ever against that one
pin. With `reopen_rounds`:

- The data has **versions**. `RUN/data/choice.json` names the one in use (`version`, `pin`) and every earlier one
  (`history`, each with its folder `RUN/data/versions/v<n>/`, whole). No version is ever removed or overwritten,
  neither during a round nor after it. `stage/2-build.json` and `stage/5-fix.json` are not rewritten.
- A lock is **bound to the version it was built on**. A lock of an earlier version stays a valid record of the
  election and of the fix stage (it is evidence), but only a lock on the version in use may go to the finishes and
  the farm (`Sim.gate`, `Reopen.gate`: the recorded inputs of the lock, file by file).
- The version in use changes **only by a kept round**: `Sim.adopt` first copies the version in use to
  `data/versions/v<n>` and checks the copy, then writes the choice, then puts the files into `data/chosen`, `hand/`
  and `set/`. A stop anywhere in between is finished at the next start (`Reopen.recover`).
- The folder a round staged (`RUN/reopen/r<k>/version`) is **held to the round's record before the lane takes it
  over** (`Reopen.commit`: its files, each by its SHA-256, against `to.pin` of `round.json`), at the first commit
  and at every commit made again after a stop. A folder that is not, file for file, what the round recorded stops
  the scene ("the version a reopen round made changed") and nothing of the data has moved: the choice names the
  version it named, `data/chosen` holds it, and the changed files are in no version. The same sentence stops a
  choice that does not end as the version number the round recorded; that second hold comes after the adoption.
- The sound that follows the motion, the proof and the film read the choice, so they take the version in use; the
  proof is run on it and is never taken over from an earlier version.

## The gate before the farm

`Reopen.gate` (in `sched.farm_inputs`), in a scene whose data has a second version:

1. Always, the scheduler's own check: the recorded inputs (`attachments.json`) of the lock of every version that
   goes on hold the version in use, file by file. A lock of another version stops the scene.
2. With config `deps` (the dependency record): the answers of the round are handed to the record
   (`deps.settle(run, roots, by, cfg, statements={result: {by, says, record}})`), which keeps each author who
   wrote with the earlier version in view on one of two grounds: `statement` (asked again, said that nothing
   depends: listed as `carried`) or `unverified` (no answer: listed as `unverified`, a finding). The round's own
   list (`carry` of step 6) is recorded the same way. Then the shots that go on are followed back
   (`deps.film_stale(g, roots=['shot:<id>', ...])`: before the farm there is no master to follow back). A result
   on a replaced version, frames of two versions, or a shot the record does not know stop the scene (`ok`
   false, verdict `stale`). Else the farm runs, and the verdict is a pass of the record (`deps.PASSES`: `holds`,
   or `holds?` where results on a replaced version are reached only through a link the record assumes: the
   gate then says the count and the names, `assumed`, and never `holds`) or, when an author was kept
   unverified, `findings`: never the same as a pass. For every finding the gate writes the ledger item
   (`reopen:<shot or ->:carried_<session>`, left, class `unverified`, with the record's own sentence in
   `reopen_carried.record_says`); this is the one writer of that item.
   An author from whose work a module that goes on descends (kind module) has no row of its own in the record
   until a decision about it is recorded. The gate records what the round has through the record's one door
   (`deps.carry(origin, ..., about=['data'])`, checked by the lock that goes on): its statement, or "asked, no
   answer". From then on the record names it itself: kept on its statement, or unverified, a finding like any
   other. Where that door writes nothing the record has no row of it, and the finding is written all the same:
   whoever the round asked and got no answer from is a finding whether or not the record names that author
   (`left_by_round`), and the verdict is then `findings`.
   Two kinds of session are no finding of a round even where the record names them, and are never read as "no
   answer": a session a round itself started (its writer first of all: it was given the version it replaced,
   and what it made is the new version, which the round's own checks answer for: `to_ask.made_in_round`), and
   an author whose result does not go on (`to_ask.not_going_on`, the round's `shown_only`). `gate.json` lists
   them under `set_aside` with the reason and the record's own sentence, and keeps the record's own verdict
   under `record` beside the gate's.
   The decisions the gate records are new lines of the dependency record, and the gate also runs where no
   stage end follows them: in a scene that is held before its farm (`farm_hold`) and at a start after the farm.
   So the gate tells the record itself, once for what a gate run WROTE (`reopen.recorded`, the guarded call of
   step 8: `deps.after_change(run, what, cfg, log)`; nothing in a tree without the module, with `deps` off, or
   with a module that has no such call). `gate.json` says what this run wrote (`written`) beside every decision
   the record holds, read back (`carried`), and when the record was told (`recorded`: `what`, `lines`, or
   `failed`: a call that fails is logged and stops no gate). A gate that is made again and writes nothing tells
   nothing and keeps the earlier `recorded`.
   What a program made on the earlier version and a session was only **shown** (the lock a fix author worked from,
   the views of the set an author of a region saw, the lock before that the round's writer was given) is not a
   piece of the film and is not asked to be made again. The record says it of the session (`shown`, `given`). A
   result the shots stand on by programs alone is never excused this way: it is made again or the scene stops.
   An author's statement does not outweigh a rule that failed on the new data (the record's own rule).
   `film/delivery.json` lists every piece of work that goes on on an author's statement
   (`lacks.reopen_statements`: the session, its shot where it is a shot's module, who answered and with which
   answer (`nothing depends`; `changed` for the session whose module the author of the shot in the round
   changed; `rewritten` for an author who said that the module depends, where it was then written again in the
   round), the words, the two versions of the data), in the words "the author's statement, not a verification";
   also without the record (then the authors of the shots' modules, the only ones asked).
   Beside each statement, never in its place, `checks` is a pointer (`Reopen.pointer`: `record`, the round's
   record by path; `key`, `result.checked`; `shots`, the shot of the module the statement is about, or every
   shot the round locked again for a statement about other work) to what the round itself checked on the
   version it kept. That list is written once, into the round's record (`Reopen.checked`: `locks`, the new
   lock of each shot with its proof and what its data rules placed; `items`, the findings whose cure was seen
   on it, with the shot and by whom; `look`, the record of the close look at the whole new lock where there
   was one, closure `"act"`). It is not under `lacks`: what a round checked is nothing the film lacks, and no
   finding that was cured is named there. For a module that was written again in the round (answers
   `changed`, `rewritten`) that look is what the round was kept on: the statement says what the author said,
   the check says what was looked at, and neither stands for the other. The row of the same author in
   `gate.json` has the same pointer, and says what the record called the author's work when the round asked
   (`use`: `film`, `gate`, `film?`, `origin`; `shown` for one whose result does not go on).
   A reader of `film/delivery.json` finds every finding a kept round left for work that goes on without its
   author's answer in exactly one place, and that place is no lack of its own: an entry BESIDE `lacks`. It is
   the dependency record's entry `stale` (`stale.ledger`; `common/deps.py` writes it where the gate checked the
   record and left findings) where that entry holds the id, and otherwise the stage's entry `reopen_carried`
   (`told_by: reopen`, `ledger`: the ids, `items`: the ledger's id, the session, the shot, why there is no
   answer, the two versions of the data; written at the scene's end for every such finding `stale` does not
   hold: no record, `deps` off, a dependency module that writes no such entry, a finding of an earlier kept
   round). What stays open is said once, by the ledger's end (`lacks.closure`; its sentence is cut at 900
   characters and may not hold every id), and the scene's last line counts it once.
3. Without the module, with one that cannot say on what ground an author is kept (no `deps.findings`,
   `deps.verdict`), or with `deps` off no decision can be recorded, so the record is **not checked**: the scene
   goes on on check 1 alone and says so in `sched.log`, in `RUN/reopen/gate.json` (`checked: false`) and in
   `film/delivery.json` (`lacks.reopen_gate`). It is never reported as passed.

## What follows the data and what is held

A lock made again from the same modules on other data cannot be asked to equal the lock before in everything:
some values are the data's. Asking for equality there refuses every honest change (the guard of a data variant
does, see the report of this change). The rule, read from the two locks' own reports (`reopen.held`):

| value | in a round | verified by |
|---|---|---|
| the place of what a channel is bound to, and of what rides one and was found in its place (`data.channels[*].to`, `data.rides[*]` with `ok`: a camera that rides included) | follows the data | the new lock's `data_match_ok` with its rides, against the NEW data |
| the motion steps of what hangs on a channel (`data.channels[*].steps`, `shutter.notes.steps_max`) | follows the data | the new lock's `data_sampling_ok` |
| the length of the shot, its size | held | equal to the lock before |
| the shutter as it is set (`shutter.now`), the aperture (`dof.use`, `dof.fstop`) | held | equal |
| the kind of the camera with its lens and readout (`camera_kind`: `want`, `kind`, `lens`, `roll`) | held | equal |
| the optics at every frame the lock reports (`camera_path[*]`: `lens`, `projection`, `readout`) | held | equal |
| the place of a camera that neither rides nor is bound (`camera_path[*].location`) | held | equal |
| what the kit derives from the picture at every lock (focus distance, exposure, timing) | derived again | the new lock's own rules |

A held value that changed refuses the new lock with the value in the sentence, and the round is not kept. No
tolerance is involved: the same code wrote both reports. The comparison is as fine as the reports are (five
frames of the camera, rounded values); the frame-by-frame reading of `kit/samecam.py` is finer and is not used
here, because it asks the values of the first two rows to be equal too.

## Records

- `RUN/reopen/input.json`, `points.json`; per round `r<k>/ORDERS.md`, `r<k>/version/`, `r<k>/check<k>/`,
  `r<k>/round.json`: `{input, result, receipt}` with, in `result`: `round`, `of`, `level`, `lane`, `station`,
  `writer`, `order`, `seen` (`{item: {of, on, how, outcome}}`: the version each finding of the order was said of,
  the version that goes on, and how it is known to be in that one: `said of it`, `asked` with the answer, `record`,
  `same bytes` with `sighting`, `frames`, `view`), `unchanged` (the findings whose views are the same bytes in the
  new lock; their rows under `checks` and `watch` carry `same: true` and `views`),
  `from` and `to` (`version`, `pin`), `admission`, `changed`, `invalid` (what took a changed
  file: locks, finishes, other tasks, sessions), `locks` (per shot: `name`, `of`, `replaces`, `dependency`,
  `proof`, `followed`, `moved`, or `why` and `held`), `relocked` (a kept round only: `[{shot, replaced, by}]`,
  every lock the round made again, the lock it replaced and the one that replaces it, by their ids in the
  dependency record, `lock:<name>`), `asked` (per shot: `task`, `of`, `answer`, `statement`,
  `modules`, `why`), `others` (per author the record names: `task`, `of`, `result`, `how`, `kind` (`module` with `shots`, or
  `work`), `ways` (the record's: through what the film is made of the work) or `kind_by: walk`, `answer`,
  `statement`, `why`), `depends` (`shots`, `others`: who said that its work depends), `deps` (the authors:
  `checked`, `stated`, `rewritten`, `by_program`, `carry`, `left`), `reading` (`record` or `walk`: what named
  the authors to ask), `use` (`{result: film | gate | film? | origin | shown}` for every author the record has
  in view below the shots: why one was asked or not; the rows of `others` have it too), `checked` (a kept
  round: what it checked on the version it kept, the list a statement's pointer leads to),
  `shown_only` (authors the record names
  below the shots whose result does not go on: not asked), `unexplained` (authors the record names without
  saying what their work is to the film: the round was refused), `checks` (an item a rule shows: `by`,
  `record`, `rule`, `limits`, `raised`, `about` (`version`, `pin`, `pins`, `read`), and `newly_failed`, `own`,
  `refused` when its `cured` is not credited or another test of the list newly failed), `watch` (`{item: the seats'
  record}` for every finding the seats did not find in the version that goes on and whose shot the round locks
  again: `outcome`, `votes`, `question`, `before`, `found_in`, `frames`, `view`, and `goes_on` where the seats were
  asked and shown the version it was found in: the new lock beside the lock that goes on, by the bytes) and `back` (`{item: outcome}` of those not
  seen cured in the new lock: the round is not kept), `worse` and `unseen` (the
  shots whose changed module nothing looked at as a whole), `kept`, `why`.
  `RUN/reopen/asked/<task>.json`: one answer. `r<k>/CHANGED.md`: what the authors were told.
  `RUN/reopen/gate.json`: the gate before the farm (`checked`, `ok`, `verdict`, `why`, `roots`, `failing`,
  `listed` (per kept author: `state`, `ground`, `statement`, `given`, `shown`, `check`, `checked_by`, and
  `asked` with `checks`, or `left`: the id of its finding, or `set_aside`), `carried`, `written`, `recorded`
  (`what`, `lines` or `failed`), `findings`, `left`,
  `left_by_round`, `assumed` (with the verdict `holds?`: `n`, `stage`, `maker`), `set_aside` (`result`, `why`,
  `says`), `record` (the record's own `verdict` and number of
  `findings`), `to_ask` (`names`, `no_answer`, `asked_more`, `made_in_round`, `not_going_on`), `version`).
  `RUN/reopen/restated.json`: `{input, result, receipt}`
  with `result`: `shots` (`{shot: [version before, new lock]}`), `checks` (the hook that was called, or null),
  `items` (the other items that were put to the new version), `credit` (`{item: its reopen_credit}` for every
  finding that waited). `RUN/reopen/credit/`: the pictures of the stage's own question.
- `stage/5-reopen.json` (written before any check of another package is called): `shots` (those a kept round
  locked again: `{shot: {name, of, proof, dependency, round}}`), `final` (**what goes on**: the rows of the fix
  stage's `shots`, `{shot: row}`, where a shot that was locked again has `version`, `blend`, `dir`, `timing`,
  `rules_failed`, `visible`, `moving` of the new lock and `reopen: {round, of, proof}`; it is there whether a
  round was kept or not, and it is what the finishes, the farm, `kit/proofs.py locate`, and the closing standard
  read), `trials`, `items`, `ordered`, `cured` (closed in the stage: on a rule made again), `pending` (what a
  kept round's own seats saw cured: it waits for the credit), `unchanged` (the same bytes in the new lock: not
  settled), `returned`, `not_ordered`, `no_check` (`{item: why no check of it
  can be made on a trial version}`), `first` (what the first question did, counted), `not_seen` (`{item: why it
  was not seen in the version that goes on}`; and, with its sentence, an item whose first answer a round's
  answer about the same pictures stands against), `seen_cured` (the items closed on the first answer),
  `standin_labels`, `unasked` (the ids
  of the findings left for modules whose author gave no answer), `data`. The record of
  the fix stage is not rewritten; a variant holds its locks to the version `data/choice.json` names once that
  choice has a `history`.
- The ledger item: `reach`, `reach_by`, `label`, `reopen` (`round`, `record`, `decision`, `outcome`: cured, still
  there, worse, unverified or unchanged; after a kept round `credit`: `pending`, then `verify`, `seats`, `rule` or
  `none`; `watch`, `look` for an item that was not of the order; `lock`, `replaced`, `views`, `says` for an
  unchanged one; `credited` for a credit that lapsed), `reopen_checks`, `round_cure` (the round's own answer, on
  every item a kept round's seats, look or program saw cured), `reopen_credit` (the answer the credit was given
  or refused on), `was` (what the item was before it waited); closed: `evidence`, `closing` (who looked, at which
  version and file, the answer, the margin; for a rule: `rule`, `limits`, `raised`, and `margin: null`, since no
  seat was asked and the closing rests on the rule, its limits and the file); not closed: `open_reason`
  (`class`, `detail`, `needs`). Another item of a shot that was locked again: `restated`
  (`version`, `raised_on`, `data_version`, `round`, `record`, `verified`, and `farm` for a finding of the preview's
  check at the scene's end).
- `reopen_report`: the item gets `upstream`: `reach`, `class`, `reason`, `needs` (what a repair would take),
  `names`, `stale` (the locks that go on, how many locks, finishes, tasks and sessions took the data; after the
  farm also frames, sound, proof and film), `cost` (minutes measured in this run where they were, else the clocks
  of the config; sessions) and `tried` (the round and what it gave).

  In `film/delivery.json`, the top-level `upstream` object sits beside `lacks`. It stores `told_by`,
  `what`, the full records in `items` and the mapping from each finding ID to its count in `counted`.
  Read `lacks.closure` for findings already counted when the ledger closed. The optional
  `lacks.upstream` entry contains only `what`, `why` and `ids` for findings missed there, including
  scenes that never finalized the ledger. Each finding counts once.

  The report uses the final ledger. Closed findings receive no record. If a writer had already left
  a finding open, `reason` comes from that writer's `why`. For findings still open at finalization,
  the stage uses `open_reason.detail` or, for unchanged views in a kept round, `reopen.says`. Without
  either, it uses the reason left by finalization.

  **Restart caveat.** Restarting a completed scene preserves these records. A stop between ledger
  finalization and `Reopen.counted` can change `reason` in the item and in the delivery record. On
  restart, the finalization reason replaces any stage-specific explanation and persists across later
  restarts. A test scene with stand-in sessions reproduced this with unchanged states, missing items
  and counts. The automated suite does not cover this interruption. Code review indicates the same
  risk during finalization after it has processed a finding. These records do not write film data.

  For each finding that needs a change to the data, `cost.sessions` uses the number of listed seats.
  A missing, empty or malformed `seats` list counts as two seats and does not block other records. An item
  that the owner stage (`owner_rounds`) routed for good to the simulation, a shared
  module, the plan or a package and that stays open is taken with that route as its reach (`reopen.reach_of`;
  this part has a unit test and was not run in a whole scene).

## Stopping, starting again, going back

Every step is taken once (`once` files with a receipt, tasks by name): a scene that is stopped inside a round and
started again makes no session, run, lock or seat twice. `redo.py --from 7-film` keeps the current version.
Read the caveat below before using `--from 6-farm` after a kept round. A scene whose data was reopened
rejects `redo.py --from` for earlier stages because
the fix stage's locks would be made again on the new version, which this version does not do. So the stage is
made once in a scene and keeps one round: no second kept round follows a credit with the tree's own tools. A
stop inside the step after the stage (between the other package's checks and the credit, or inside either) is
finished at the next start: the checks are per version and are not asked twice, and the credit reads what the
ledger holds.

**After a kept round, `redo.py --from 6-farm` can move the review tasks out of the run.**
With the default `look_pass: false`, `stage/5-reopen.json` is usually the last stage record before
the farm. The new-lock checks and `reopenclose<round>_*` review tasks start after that record.
A farm redo moves them into `redo-<stamp>/` along with the farm tasks. The command exits successfully
without a warning. The receipt in `reopen/restated.json` prevents the review from running again.

The ledger still credits the original reviewers. Readers looking for their tasks can report
“the run has no task of those names” (`reopen.seats_lack`), leaving the closing unsupported.
With `look_pass: true` an intervening stage record keeps the tasks in place. If you only need
to rebuild the film, `--from 7-film` preserves them too.

**The key taken out of a scene whose data was reopened: two holds, one behind the other.** The stage's own hold
comes first (a scene that has a reopen stage and `reopen_rounds` off is refused at its start: "the scene has a
reopen stage but reopen_rounds is off"). Behind it stands the data lane's (`lanework/simlane.py` `Sim.reopened`,
read wherever the chosen data is used): a choice that has a history, or a version, in a scene without the key stops
the scene with "reopen_rounds was switched off after the data of this scene was reopened". With the key on, the
same function holds the history itself: one that is not whole, or a version that no kept round made, stops the
scene with the lane's own sentence. `tests/more/reopen_off.py` (section 5) holds the function alone, both ways out
by their sentence; `tests/more/reopen_rules.py` holds the two holds in whole scenes (`offmid`, `offkept`: the
stage's; `offgone`: the lane's, in a state made by hand, since no program of this tree takes the stage's record
away once the data was reopened).

## Limits of this version

- The loop is whole only with both keys of the ledger's other package. With `closure_label: "act"` and without
  `closure_verify: "act"` the reach of a finding is said by the check of the label alone: nobody asks whether
  the finding is still there in the version that goes on, and in a tree whose label check takes a reach said
  of another version off the item (`checks/closing.py`), such a finding gets no round and stays open. The
  stage says so in `sched.log` at its start (`reopen.limits`, one line) and refuses nothing.
- The credit `rule` is the program's own report with the same list and contract, never "the same test": a
  task's record names the kit program by its folder; no record holds the bytes of the program that ran, the
  numbers it has by itself, or how much it tested. A changed kit under the same list and contract reads equal.
- A finding of the data itself (it names no shot) is credited to a rule's report only where every lock in use
  is a lock the round made again, and the closing names them all. Today that is always so: every lock is given
  the whole data, so a round of the data makes every lock again, and a round with one of them missing is not
  kept. `Reopen.ruled` holds the fact and does not rest on it: where a lock goes on as it is, the report did not
  read it, and the credit is refused ("<name> goes on too, and the report is not about it", the words of the
  ledger's standard). The day a lane gives a shot only part of the data, such a scene could not close a finding
  of the data itself this way. The rule for that day is written and NOT BUILT: the list would name the lock
  that goes on as it is too, held by the hash of its saved file made in the round and compared with the lock's
  own record, and never among what the program read.
- The limits a finding was raised with are read when its rule is made again, not at its raising: the item
  states none (only where it does, `verify_by.limits`, are they held). The hold for a phase that was made once
  more since (step 7) reads `born` of `RUN/tasks/<raised_by>.json` against the item's `at`, and only refuses:
  a run without that journal record (a stand-in may have none; a real run always has it) is credited as
  before, and so is an item the ledger changed again after the task was handed out again (`at` is the item's
  last change, not its raising). The cure is the raising program's: the item states the digest of its list
  and limits when it is raised. Not built here.
- Two answers under one version name close nothing, and the stage goes by the NAME: a record of `verify`
  about another saved file than the lock's own check states holds the seats' `cured` back (left, class
  `still`), although an answer about another file is no answer to the first question. The other reading (such
  a record holds nothing back, the seats close) needs a ledger standard that compares by file; this one goes
  with the standard as it reads today, by the version name.
- **What the rule on a record's seats does not hold** (step 1: a record is read in place of the stage's question
  only where it names judging seats of the run that started and ended): that the task's question was the
  finding's (the journal's `question` is a digest of the session's files, not the finding), and that the
  answer in the session's folder is the answer the vote states. A record that names two real seats of the run
  and was written to say `cured` in place of what they answered is read as their answer: the ledger trusts
  its own records. The same two things are not held by the other package's standard (it says so on every
  closing: `not_checked`). And a `closing` on a note (a rule's, or seats') is read as it is at the scene's
  end: what another package's closing is worth is that package's standard to say.
- **A watch's answer about pictures the round did not change still puts the round back** (step 1, "A round
  that holds a second answer about the same pictures"; steps 7 and 8). By the bytes the round changed nothing
  that this finding shows, and the answer is about the lock that goes on; the round is not kept all the same,
  and the cure of the finding that ordered it goes with the round. In the bench's scene of two shots (both
  seats of the first question say `cured` of S1's finding against the picture, S2's finding orders round 1,
  the round's lock of S1 holds the same bytes as S1fix, the two seats of the watch say `still there`): the
  round's own two seats saw S2's finding cured in the trial, the round is put back, the film goes on as S1fix
  and S2fix, and BOTH findings stay open: S1's left with two answers `cured` and two `still there` about the
  same pictures, S2's left with the round. Before this rule S1's was closed there, on the two erring answers.
  Keeping such a round (the answer then stands against the first question alone, and S2's cure is kept) is a
  change of when a round is kept: NOT BUILT, for the owner to rule.
- **The comparison with the lock that goes on is made only where the watch's seats were asked and were shown
  the version the finding was found in.** Where they were shown the lock that goes on itself (the lock of the
  version it was found in is gone), the base's check compares those two locks before any seat is started: the
  same bytes ask nobody, differing bytes are another picture. And where the new lock's pictures differ from
  the lock that goes on, the watch's `still there` is no answer about what goes on: the first question's
  closing stands, on the answer of its seats alone.
- **A kept round that seats outside it call worse** is kept and told (step 9): the film is made of the new
  lock, the finding is left, and the delivery says so in a sentence of its own. The two other answers to that
  case are NOT BUILT and nobody has ruled on them: going back to the earlier lock (the data, both locks under
  their receipts, the dependency record, the closings of the round's other findings and the authors' answers
  would all have to be taken back together; `redo.py` refuses a start before the reopen stage once a version
  was chosen), and holding the scene before the farm until a person decides.
- **The three sentences of the delivery are entries beside `lacks`, not lacks** (`reopen_first`, `reopen_worse`,
  `reopen_restated`): the scene's last line does not count them; the scene's log says each at its end. The
  other form, a lack of its own for each (`deliver.told`), would raise the count of the last line by one where
  one is written: for `reopen_worse` the same finding would then be counted twice (it is in `lacks.closure`
  already), for `reopen_first` a closed finding would be counted as something the film lacks, and for
  `reopen_restated` the count would rise by one for notes that no other part of the tree counts today (the one
  of the three where counting adds a fact the last line does not have). Not built; the owner's to choose.
- **After a kept round a note whose cure was seen on the replaced version and that nobody asked again stays
  closed by that earlier answer where `closure_verify` and `closure_standard` do not act; the delivery names
  it; it is not counted as a lack.** (`reopen_restated`.) The stage leaves every other note that nobody asked
  of the version that goes on, and does not move this one, because the closing is another check's (a rule's,
  or the other package's seats') and a stage that writes over another check's closing would be a second
  writer of that check's verdict. By this stage's rule for its OWN credits such a note should be left too: a
  credit is about one version, and an item this stage closed on a credit is left again when a later round
  locks the shot again (`lapsed`). Whether a closing of another check about the version before a round is to
  be left by this stage, by the check that wrote it, or kept and told as now, is the owner's question.
- **Previously closed items stay tied to the earlier version.** `restate` carries forward open
  findings and notes (`left` and `note`). If the round locks a shot again, earlier dismissals,
  explanations and repairs by other writers retain the original `version` and closing. They get
  no `restated` field or delivery entry. If a check finds the issue on the new lock, `closure.add`
  reopens it and moves the earlier settlement into `history`.
- **The base's trial rule, carried along in two places** (the worst answer of `checks/owner_views.py`, where
  `unverified` ranks above `still there`): (i) a round's own check that comes out `unverified` ends the rounds,
  also where another seat of it says `still there`; (ii) the reason class of a credit that is refused is the
  worst answer, and can say `unverified` where one outside seat says `still there` and one cannot tell. The
  first question's two decisions read the votes instead (step 1).
- The credit's CLASS says less than its votes in one case (the base's worst-answer rule, carried along): of
  two outside seats, one that says still there and one that cannot tell give `unverified` by the base's list;
  the finding is left either way, and `reopen_credit.seats` holds each answer.
- A start after the farm in which the gate writes a new decision is not shown by a scene: what the gate
  records is fixed by the kept round's record, and a gate made again writes nothing (shown); if it wrote
  something, it would tell the record as at any other run.
- A credit is not asked again. Should the stage be made a second time by hand and its kept round lock a shot
  again, what was credited on the version before is left (step 9, `Reopen.lapsed`) and nobody is asked of the new
  version: such a finding ends left, never closed. Not built: the round's seats watching a credited finding in
  the trial, as they watch one the first question closed.
- An ordered finding whose views a kept round did not change is not tried again in that stage, and a finding
  whose shot the round did not lock again keeps the earlier rule ("no new lock shows ...": not kept). Two
  holds stand behind each other there: that rule line (`Reopen.trial`: the round is not kept, the data stays as it
  was), and behind it the data lane's gate before the farm (`Sim.gate`: a shot that goes on was locked with another
  version of the data than the chosen one), which stops the scene where a round were kept without a new lock of
  every shot. The second is why the rule's own outcome cannot be shown at the scene's end with the line taken
  out; `tests/more/reopen_rules.py` (`nolock`, a state made by hand) reads the round's record first and asks for
  the scene's end only after it.
- The check of the farm's frames is read from `stage/6b-qc.json` only, and credits nothing for a finding of the
  preview's check (step 10).
- What the ledger's other package does with these records is that package's: with its closing standard acting
  (`closure_standard: act`), a repair by `reopen` that it does not read as a closing is left by `closure` at the
  scene's end, its `reopen` field as written.
- Level `data` only. A finding whose cure needs the set, the plan (a lens outside the plan's band), or the data
  and the set together (the size of a body) is not reopened: it is left with the level and the names.
- One station: after the fix stage. A finding that is raised after the farm (the checks on frames, the motion
  measure, the proof, the film) is not carried back by this stage: by then the frames, the sound, the proof and
  the film stand on the data, and making them again is the price of a second version.
- An item that seats raised and that is not the round's order (a review finding that entered the ledger by
  another package) is not put to its seats again by this version; it says so (`restated`, `verified: false`),
  and where it is a note it is left at the scene's end (`late`), unless it carries another check's closing.
- The fix sessions of the scene worked on the earlier version. Their modules are locked again on the new version,
  as they are or as their author changed them at step 4; the vote that accepted a fix is not repeated (the gates
  of step 6, the seats of step 7 and the close look stand in its place).
- **An author's statement can be false.** An author who says "nothing depends" while its module holds a value
  of the earlier data is kept, and the film carries that value: recorded as a statement, listed at delivery, not
  found by any check of the statement itself. Only a look at the whole new lock can find it. With closure
  `"act"` that look is made for EVERY shot the round locked again that has a chosen look, its module changed or
  not (`Reopen.look`: the close look every new version of a shot gets, beside the look at the lock before), and
  it ends the round where an element came out worse, where the look was not made, or where it could not judge
  an element the look before had judged (step 7). With closure `"report"` no look at the whole new lock is
  made: a module its author CHANGED is then not kept (`Reopen.unseen`), and a module that was not changed is
  kept on the gates and the seats alone. A shot that has no chosen look gets no close look with either: its
  changed module is not kept, its unchanged module is kept on the gates and the seats alone.
- An author of the set, the look or the plan who says that its work depends on the change stops the round: no
  round of the set exists in this version.
- Without the dependency record only the authors of the shots' modules are asked; nothing names the others.
- A finding whose cure no check can show on a trial version is never ordered (the door of step 1): a finding of
  the check of a preview stays left with that reason, even when a round for another finding changes the very
  motion it is about. After a kept round it is restated for the new lock like every other item, and a finding of
  the preview's check is put to the check of the farm's frames at the scene's end. Not built: making the check
  of the preview again on the trial lock inside the round.
- An author is asked in the name of a session, by a NEW session: no session of the harness is taken up again.
  For a module with a long history (a candidate, a fix, a second fix) each earlier session the record names gets
  one, all about the same delivered module: one short session each, side by side.
- A module that the author of the shot changed in the round answers for an earlier author who said that the
  module depends: nothing checks that the change is the one that author meant. The close look of closure `"act"`
  decides on the changed module as a whole.
- A finding that a check raised (a test of the proof) is ordered only where that check can be made again inside
  the trial. The other way (order it, keep the round on the gates and the looks alone, and let the proof's phase
  be made again on the version in use) would keep a round without knowing that it cured its finding: not done
  here.
- Not together with `motion_look: "act"` (the look at the motion before the lock, where the tree has it): both
  make new versions of the chosen data and no scene was tested with both; the start is refused with a sentence
  that names both keys. `motion_look: "report"` makes no version and is allowed.
- Not for scenes with `motion_review`, `owner_rounds` or `compose`; second versions and revisions of a scene
  whose data was reopened are untested (a variant is made in the joined scene of the tests).
