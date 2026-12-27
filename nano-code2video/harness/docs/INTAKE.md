# Intake: every stated problem is a record, the proof speaks before delivery, late advice reaches the sessions at work

Three keys, each off when absent. With none of them a scene is what it was: no file, no task, no word in a prompt.

| key | what it does | code |
|---|---|---|
| `intake: true` | every problem a party of the scene states becomes an item of `RUN/findings.json`, or is recorded as dismissed with who dismissed it and why | `checks/intake.py` |
| `proof_at: ["data", "lock", "farm"]` (with `proof`) | the tests of the proof earlier, as CPU tasks that do not wait for the film; what they find is in the ledger; `film/delivery.json` gets the verdict of the `farm` phase before the scene ends, and names what `data` and `lock` found only with `intake` or `closure` on | `drivers/proofrun.py` |
| `advice: true` | what becomes known after a lane's sessions have started is put where they can read it | `checks/advice.py` |

Beside them: `proof_summary: "three"` (the summary of a proof report in three states, [PROOF.md](PROOF.md)),
`proof_wait_min` (how long the delivery waits for the farm phase; 0), `proof_burst` (48), `proof_resolve` (a viewer's
limit for the sizes; no default).

## 1. The rule

A party that states a problem gets exactly one of two outcomes, never silence:

- **an item** of the ledger, with what makes it usable later: `source`, `shot`, `text`, `question` (what was asked:
  the checklist question, the rule's name, the element, the test's title; the same question can be put to a later
  version), `evidence` (paths inside the run), `rank` and `rank_of` (the source's own order; 0 for a rule or a test),
  `raised_by`, `station` (stage and minute of the scene), `kind` (`problem`, `rule`, `not checked`, `test failed`,
  `size`, `pending`, `advice`), `about` (the names of the plan its words use: see section 4);
- **dismissed**, only with who dismissed it and on what evidence: `closing` with the question, the version it was asked
  of, who answered and the margin. `intake.put` takes it; no source of intake uses it. Who dismissed is a seat by its
  name, or a rule by its words after `rule:`; `intake.put` refuses (`ValueError`, before anything is written) a
  dismissal under a name one of the tree's own programs signs its settlements with (`rule`, `qcact`, `qcsort`,
  `closure`, `lock`) or under `intake`: no caller of that door is one of those programs, and intake dismisses
  nothing. A judge whom the rule of a vote
  did not follow is an item that stands (`left`, class `bounds`) with the rule and the margin of the vote
  (`open_reason.margin`: `asked`, `for`, `against`, `flip`: how many more votes would have turned it). Intake closes
  nothing but by a rule that is read again.

Rank and bounds decide what is acted on, never what is recorded. Intake starts no session, asks no seat and changes
no text an author gets. The state of an item says what was done with it, and no more:

| state | when | what it carries |
|---|---|---|
| `note` | the statement was in the text an author session was given | `handed: {to, in}` |
| `left` | it stands | `open_reason: {class, detail, needs}`, class one of `bounds`, `upstream_not_offered`, `upstream_refused`, `unverified`, `worse`, `unexamined`, `still` |
| `note` + `after: cured` + `closing` | a rule (a check made again, never a session's word) put the item's question to a later version and it holds there | `closing: {question, asked_of: {version, proof[, pin][, report][, data][, pins][, read][, also_read][, no_data]}, by: "rule:<task>", rule_words: "<the rule's words>", answer: "cured", evidence}`, or `by: "rule:<name>"` and no `rule_words` where the caller names no task |
| `dismissed` | somebody examined it and took it for no fault (no source of intake) | `closing`: who, the question, the version, the margin |

`asked_of.proof` is the SHA-256 of the saved file of the version that was asked; `asked_of.pin` (only where a caller of
`intake.cure(..., pin=)` gives it) is the SHA-256 of the thing that was measured where that is not one saved file of
a version, for example the assembly of several. A closing is asked of ONE thing: a version of a shot (or a list of
them), a report of this run (`asked_of.report`), or the chosen data (`asked_of.data`), and `asked_of.pin` is the
digest of that one. `cure()` refuses two of the three, and a report or the data without its pin, before anything is
written (section 3, "What a closing of the proof was asked of", says which closing takes which form). An item that a rule cured is intake's from then on (`by: "intake"`),
whoever had settled it before and in whatever state it was: the rule that asked is named in the closing. Of what
the item was:
- **stays on the item**: its `why` (the cure writes no words of its own: they are the words of whoever settled it
  last, now under intake's name) and every field the cure is not handed (`handed`, `version`, `note`, `reopen`,
  `verify`, `judged`, `seen_again`, and whatever another writer had put on it);
- **is written over**: `state`, `by`, `after`, `after_version`, `after_why`, `open_reason` (empty from then on) and
  `closing` (and `put_to`, where the proof asks);
- **the history keeps** of the settlement the item had its `state`, `by`, `why`, `version` and `at`, as its last
  entry (the ledger's door, `checks/closure.py`), and nothing else: a closing that another writer had put on the
  item is not on the item and in no history after the cure.

`cure()` is a door: it writes whenever it is called and does not ask what the item was. When a rule is put to an
item is its caller's to say; neither caller of this tree puts one to an item that another writer closed (the rules
of a lock, section 2; the proof, section 3): both write `seen_again` beside it. That write goes through the
ledger's door as well (`closure.settle()` with the closer's own state, name and words), and the door notes it as it
notes every write: the item's `at` moves to the time of the write, and ONE entry is added to its `history` that
repeats the closer's settlement (the same `state`, `by`, `why` and `version`, with the `at` the item had). So on
such an item `at` does not say when the item was closed: it says when the item was last written, by this write or
by a later one. The `at` that the first entry of the repeat carries is the time of the last write to the item
before `seen_again`: the closing itself where nothing wrote to the item in between, a later time otherwise (a
finding stated again on the version it has, with anything about it changed, is brought up to date by
`closure.add()`, which moves `at` and adds no entry). So once anything was written beside a closing, the time of
the closing is on record for certain nowhere. A reader that counts history entries counts a repeat, not a second
settlement. An answer equal to the one already beside the item writes nothing: no entry, and `at` as it was.

**The fix stage's last word and a cured note.** Where the closure acts, the fix stage ends by saying what became of
every note of a shot (`Closure.settle_fix`, `checks/closure.py`): a note whose shot delivers the version it was
raised on "reached the author and no fix was kept", and is left by `closure`. A note that a rule cured waited for
no fix. That loop passes it over, by one condition (`by: "intake"` and `after: "cured"`), and it stays intake's
note with its closing. Every other note is left as before: intake's own note that nobody cured, and a seat's note
that a later look found cured. Not asked there: whether the closing was asked of the version that goes on. That is
for whoever reads closings (`asked_of.version` against the delivered version).

**Who answers in a rule's closing.** `closing.by` names, after `rule:`, the task of this run whose report the rule
read, and `closing.rule_words` keeps the rule's own words (`intake.cure(..., task=)`). `closing.rule` is another
field and not intake's: it is the name of the program that raised a finding, written by reopen (the stage of a
round, in a tree that has it) where it closes one, and intake does not write it. The four places of this tree that
cure name the task they read: a rule of the lock that holds on the version that goes on names the lock of that
version (`rule:lock_<version>`, `rule_words: "<the rule's name>"`), and only where the `check.json` that was read lies in
that task's folder of this run (`s/lock_<version>/`); the proof names the task of the phase whose report was read
(`rule:proof_data`, `rule:proof_lock`, `rule:proof_verdict`; `rule:proof_data_r2` where the phase was made again;
`rule:proof_scene` for the late report of the scene's proof). So a reader can ask the run's own records about the
name (`tasks/<task>.json`, `q/done/<task>.json`). A caller of `cure()` that gives no `task=` writes the closing as
it was before a task could be named: `closing.by` is the word it passed, and there is no `closing.rule_words`; so does
the rule of a lock for a version that this run did not lock (one taken over from another scene has no lock task
here). Not held by the name: that the task's report says what the closing says (the evidence names the report),
and, for the proof, which saved file the report was about (`asked_of.proof` is empty there).
`closing.rule_words` is for a person and for the record: one place writes it (`intake.cure`), no program reads it,
and no program decides anything on it. A ledger that an earlier tree wrote (a run that goes on) has those words as
`closing.rule` on its closings by intake. On this branch alone no program reads that field either, so the old one
passes nothing. That is not so on a tree joined with the closing standard: its `checks/closing.py` reads
`closing.rule` (`rule_credit()`, asked where a lane's closing is credited to a rule), and what an old field passes
there is for that tree to show. The old field stays as written until the item is closed again, and a closing is
always written whole.

An item that entered and was not acted on is `left`. A `note` that nobody verified on the delivered version is
`left` when the scene ends: `still` when the delivered version is the one it was stated on, else `unverified`.
Where another part of the tree put the item's question to the delivered version (a look, a seat that asks again:
the ledger's own fields `after`, `after_version`, `after_why`), the item stands with that answer: `still`, `worse`,
or `unverified` with the words "could not be told"; an answer about a version that is not delivered counts as no
answer. Neither is counted as closed. The delivery record says what stands (the row `closure` with `closure` on, the row
`intake` without it): how many items under which reason and in which tier, how many statements are counted on the
items of one cause, then the items, each with its reason while the row has room (900 letters), then how many more
there are (`intake.grouped`); the row also carries the numbers (`reasons`, `tiers`, `causes`, `statements`) and the
ids of all the items in the order of display (`ids`, the first 400).

**The order of display** (`intake.tier`). Intake takes in many statements nobody asked again (in the delivered runs
20 to 65 a scene, most of them the plan's readers', the set critic's and the reviewers'). None is dropped, capped
or hidden; they are shown last, so that the few that are about the delivered film stay where a reader looks:

1. *fails on what is delivered*: a rule or a test that fails on the delivered version (the rule read again in the
   delivered lock, the proof on the farm's frames);
2. *a check not made*: every item of kind `not checked` (but one that a later phase of the proof has answered:
   an item of an earlier phase whose test a later phase made and found failing is shown in tier 3, and the later
   phase's own item says the failure in tier 1: one failure is not shown twice at the head of the row);
3. *on what is delivered*: the findings of the checks that the ledger's own process left open (what the row showed
   before this key), then the statements made on the version that is delivered or put to it again (a seat of the
   vote on the delivered fix, the walk of the delivered lock, a review of a version whose fix was not kept);
4. *said earlier and not asked again*: a statement on an earlier version or on the plan that went to an author and
   that nobody put to the delivered version.

Inside a tier: the findings of the checks before intake's statements, then by reason (`still`, `worse`,
`undelivered`, `upstream_refused`, `upstream_not_offered`, `bounds`, no reason, `unexamined`, `unverified`), then by the source's own
rank. Whether a statement of tier 4 is still true of the film cannot be read from the records: it needs a seat that
asks it again of the delivered version (the verifying look of `closure`), and then it is closed or `still`.

**A hold of the settlement, handed on.** Where a tree has a closing standard that acts and the settlement at the
end of the scene raises, the scheduler is handed a hold in place of the summary: `held` (the error, its place, its
record) and, as `left`, EVERY finding of the ledger, each a row with its `id`, `state`, `by` and `why`: those that
are left with their own reason, then the open ones, then those carried as settled, in the hold's words. This tree
has no program that makes one. `Intake.told()` hands it on: the row `closure` that it says again carries `held`
as it came and `count`, and the count, the `ids` (with `ids_more`), `reasons`, `tiers` and the reason are of the
same findings, all that the hold named (`intake.of_hold`). A finding that is left is counted as in every other
row: the ledger's item, its own reason and tier. A finding that is open or carried as settled is counted under
the state the hold says it is in (`open`, `note`, `repair`, `dismissed`, `explained`) in place of a reason, is
listed with the hold's words about it, and is shown after everything that is left, in one of two tiers of its
own: *open: the settlement did not run* and *carried as settled: the settlement did not read it*. None of the four
tiers above is said of it, because nothing read it at this end. A row of the hold whose item the ledger does not
have is counted as the hold handed it. The sentence is the scheduler's ("N findings of the checks stay open at the
end of the scene"), with N every finding of the hold, and where intake's own are among them it says how many, in
every state. For the hold nothing is written into the ledger. A summary that carries no `held` is said as it
always was, key for key.

## 2. The sources

| source | where the statement is written | item id | state at entry |
|---|---|---|---|
| readers of the plan | `plan/answers/<reader>.json`: untold, causes not clear, unprepared, unpaid, static, changes | `plan:-:<model>_<kind><i>` | `note` when a stage handed the reading to its sessions (`plan/state.json`), else `left: unexamined` |
| set critic | answer of `crit_<shot>`, problems per package | `critic:<shot>:<i>_<j>` | `note` (the authors of round two) |
| rules of a lock | `check/check.json` `rules_failed` | `rule:<shot>:<rule>` | `note` (the review) or `left: bounds` (no fix session) |
| rules a lock could not measure | `check/check.json` `unmeasured` | `rule:<shot>:<rule>` kind `not checked` | `left: unverified` |
| the walk of a lock through every frame | `check/check.json` `take.walk.found` | `walk:<shot>:<part>_<kind>`: one per part of the contract and kind of place (the objects of one part that pop at one frame are one place; an object whose name begins with no part of the contract is a row of its own, with its own name in the place of the part), with `places`, `objects`, `examples` | `left: unexamined` (no stage reads it) |
| reviewers' listed problems | checklists of the elected version, in their order | `election:<shot>:ck_<i>`, `ckf_<i>` | `note` or `left: bounds` |
| questions answered no, "a render" | the same checklists | `election:<shot>:ck_<question>` | the same |
| a judge who preferred the other version | the election record | `election:<shot>:<judge>` | the same |
| a judge of a close look the vote did not follow | `pilots.json` `looks` | `judge:<shot>:<version>_<element>_<family>` | `left: bounds`, with the rule and the margin |
| a judge of the fix who found "before" better | `stage/5-fix.json` | `fixvote:<shot>:<seat>` | `left: bounds`, with the rule and the margin |
| a test of the proof that failed | a phase's `proof.json` | `proof:<shot>:<test>@<phase>` kind `test failed` | `left: bounds` |
| a test of the proof that could not be made | the same | kind `not checked`, with `needs` | `left: unverified` |
| a verdict of the proof that is not there | the phase's state | kind `pending` | `left: unverified` |
| a led motion too small in this framing | the phase's size table | `proof:<shot>:size_<part>...@<phase>` kind `size` | `left: bounds`, `addressed` to who can still act |
| a note no session names | `advice/log.json` | `advice:-:<n>_<source>` | `left: unexamined` |
| a record of the notes that could not be read | `advice/log.json.unreadable-<n>`, the file as it was found | `advice:-:record_<n>` | `left: unexamined` |
| a check that was not made (its task failed, an input was not there, the machine lacked what it needs) | the caller's record of the task (`q/done/<task>.json`, the log's "rejecting evidence") | `<the check's source>:<shot>:not_made_<check>` kind `not checked`, with `because`, `needs`, `task`, `covers`, `cause` | `left: unverified` |
| what follows from a check that was not made (the same source, the same `cause`) | the caller's own record | no item: counted on the item above (`count`, `examples`, `symptoms`) | - |

**A check that was not made** has one call, for every program of the tree that finds one of its checks missing:

```python
intake.not_made(run, source, shot, check, why, needs, task=None, because=None, cause=None, covers=(), evidence=(),
                version=None, station=None, known=None, names=None, **more)
#   source   the check's own source in the ledger ("compose", "qc", "proof", ...); shot: the shot, or None
#   check    the name of the check, in words (the item's `question`); why: what happened, in words
#   needs    [what would be needed to make it]; because: "environment" | "input" | "time" | "program"
#   task     the task that failed, when one did; cause: default "task:<task>", else "check:<source>:<check>"
#   covers   what the check would have looked at (the first twelve are kept, and their number)
intake.put(run, source, shot, key, text, cause="task:<task>", left=("unverified", words), ...)
#   a statement of the same source with that cause: no new item, counted on the one above
intake.symptoms(run, item, [{"shot", "key", "text", "evidence"}, ...])      # many of them with one write of the ledger
```

The caller decides when to call (`intake.on(cfg)` or a key of its own); the functions write whenever they are called.

With `owner_rounds` the owner's review has made the items of the election and of the set critic already: intake
leaves those two sources to it. Sources that had a door before (`close`, `targets`, `qc`, `finish`, `review`,
`motion`, `real`, the owner stage) keep it.

The rules of a lock are followed without a judge: when the fix stage has chosen its versions and again when the
scene ends, each failed rule is read in `check/check.json` of the version that goes on. True there: `cured`, with the
check's file and the digest of the saved file as evidence. Still false: `left: still`. A rule that fails only in the
version that goes on is a new item, `left: bounds`.

**A rule that another writer closed** (`repair`, `dismissed`, `explained`) is its closer's, as an item of the proof
that a lane closed is the lane's (section 3): the lock that goes on takes nothing from it. Its state, writer, words
and closing stay as they are, and what the rule shows in the version that goes on is written beside it, where the
lock evaluated the rule: `seen_again: {"version", "answer": "cured" | "still", "evidence"}` (the check's file),
written once for an answer and replaced by another answer of a later reading. The ledger's door notes the write as
it notes every write (`at`, and one entry of `history` that repeats the closer's settlement). Whether the closing
still stands with `still` beside it is for whoever judges closings; intake does not say it, and the delivery's
sentence does not count such an item (it counts what is `left`). One case is not left to the closer: the rule fails in
ANOTHER version than the item's, the one that goes on. The finding is found again there: the ledger's door opens
the item (the closer's settlement goes to its `history`; what belonged to the earlier version is cleared, the
closer's `closing` with it, which is then not on the item and in no history) and intake leaves it `still`, so it
is one of the items the delivery's sentence counts.

## 3. The proof before delivery (`proof_at`)

The late report (`proof_scene`, read once after the film stage, never waited for) stays the default and stays as it
is. `proof_at` adds phases, each a CPU task of its own, in `RUN/proof_at/<phase>/`:

| phase | starts | reads | task |
|---|---|---|---|
| `data` | when stage 2 has chosen the data | the data and its program (bytes, the program twice, its tests, the stated ranges); the size of each led motion through the planned camera | `proof_data` |
| `lock` | when the shots are elected, beside the fix stage | the picture of each elected lock (a burst of `proof_burst` frames, or the lock's reel where it holds every frame); the sizes through the lock's camera | `proof_lock` |
| `farm` | when the farm's frames are admitted, beside the film stage | every test but the telemetry film, on the farm's frames; the sizes through the delivered camera | `proof_verdict` |

A phase is read when it has ended (between the stages; with `advice` also while the scheduler waits for sessions).
What it finds becomes items of source `proof`, each naming the frames it saw and, from its birth, the report it is
stated from (`report`: the path under the run, `proof_at/<phase>/proof.json`, or `proof/proof.json` for the late
report).

**A failed test of the data or its program names where its cure lies.** Such an item stands with the reason
`upstream_not_offered` (a cure needs what an earlier stage locked, and no stage of this run was offered it), `reach:
"data"`, `reach_by: "proof"` (the reach is the test's own subject, not an author's word) and `verify_by: {"rule":
"proof", "phase", "test"}`: a cure is shown by the same test made again, not by a look at a picture. It is never
`open`: no triage and no prompt of the fix stage sees it. A stage that can reopen the data takes such items from
the ledger by these fields. The same holds for every failed row that names its reach: a row of the report may say
`reach` itself (`data`, `set`, `plan`: upstream, the reason is `upstream_not_offered`; `shot`: in the reach of the
shot's session, the reason is `bounds`), and a failed test of a shot's render (kind `truth`, where a tree has that
row) has `reach: "shot"` unless its row says otherwise (`"set"` with `reach_why` and `beside`, which the item
keeps). A row may also say what it would need to give its verdict (`needs`) and that it judges nothing (`judges:
false`: a report for a reader, not a test that could not be made). The row of a shot's render is listed by the
`farm` phase only: no step makes the passes of an elected lock and the row cannot pass without delivered pictures,
so the `lock` phase takes it out of its list (there it would only owe a verdict); the `data` phase has no render.

**An earlier item is asked again by the same test.** When a later phase's report holds the test of an item that an
earlier phase left (`test failed` or `not checked`), the item gets that answer, once per phase and version (`put_to`):
as expected there is `cured` by the rule (`closing.by: "rule:<the task of that phase>"`, `closing.rule_words: "the same test of
the proof on ..."`, evidence: that report), not as expected is `left: still`, could not be made is `left: unverified`. So the farm phase answers the
items of the `data` and `lock` phases for what is delivered. The later phase's own finding is an item of its own.

**What a closing of the proof was asked of.** One thing, and `asked_of.pin`, where there is one, is the digest of
that one. `asked_of.version` names a version of a shot or a list of versions and nothing else: never a path, never
the word `planned`, never the proof's short name of the data (`data:<12 hex>`). Those two stay where the proof
counts what it has asked (`put_to`, `after_version`, `seen_again.version`), with the values they had.

- **A shot's item at the `lock` or `farm` phase**: `asked_of.version`, the version of the shot that the phase read
  (the elected lock; the version that went to the farm). No pin.
- **The test "What the lock said about the data" at the `lock` or `farm` phase.** It names no shot and reads more
  than the data: the lock record of every shot. `asked_of.version` is the sorted list of the versions;
  `asked_of.pins` gives, for each, the `blend_sha256` that the version's own lock states in its `check/check.json`;
  `asked_of.pin` is `lib.fingerprint(pins)`; `asked_of.read` says in plain words what was read of each version
  ("check/check.json of the lock of each version"). `pins` is the file the test READ and not the file that was
  rendered: the farm phase takes the lock's hash too, and nothing here compares it with the file the farm rendered.
  Where one version has no such record (its lock left no `check.json`, or the lock that is found for the shot is
  not that version's own folder, `closure.tag_of`), the list stands without `pins` and without `pin`: a reader
  does not follow such a closing.
- **Every other item of no shot, at every phase, and a shot's item at the `data` phase** (the size through the
  planned camera): `asked_of.data`, the record under the run that names the chosen data (`data/choice.json`, else
  `stage/2-build.json`, else `stage/1-solo.json`), and `asked_of.pin`, the SHA-256 of the pin as the kit of the run
  states it. `asked_of.version` is empty. The size closing of the data phase also says `asked_of.also_read`: the
  scene file that holds the planned camera was read, and it is NOT pinned. There is no second pin: who holds the
  data's pin holds nothing of that file. The farm phase's repeat of the size writes a closing of the version that
  went to the farm over it.
- **A verdict that came**: the report (`asked_of.report`; "Before the scene ends" below).

`proofrun.data_pin(run, cfg=None)` gives `(record, pin)` and is the one place that makes this digest: who writes
such a closing and who reads one call it, and neither makes a digest beside it. With no config given it reads
`RUN/config.json` itself, so a reader that has only the run gets the pin the scheduler's config gave (the row
holds it with `kit` absent and with `kit` set). `proofrun.data_tag()` is `data:` and the first 12 hex of the same
digest, as it was. What the pin does not say:

- The config is read as it stands at the reading, not as it stood at the write. A `kit` that was changed by hand
  between the two gives another pin, and the reader errs to the open side.
- The pin is what the kit OF THE RUN says is pinned (`kit/proofs.py pinned()`). A kit with another `pinned()` makes
  another pin of the same records. The row that shows it is MADE UP: its other kit is a stand-in written in the
  test, which reads the record the way an earlier form of the kit did.
- It names which bytes the records NAME. That the files still are those bytes is another test (the proof's first,
  "The bytes this proof read") and is not held by this.
- GUESS: that the data, the versions and the lock records are, when the closing is written, what the curing report
  was made on. They are read at the write (`data_pin()`, `version_at()`, the kit's `locate()`, inside
  `proofrun._items`), not from the list that report was planned with (`spec.pinned`). No row shows that the two
  are the same in every flow, and the stricter form (the pin taken from the curing report's list) is not built.

**A closing that names none of the three** is written in two cases, and the door does not refuse it (a refusal
inside a phase's reading would lose every other item of that phase). Such a closing names nothing a reader can
follow.

- The run pins no data. `data_pin()` raises `proofrun.NoDataPin` (a `ValueError`) in three cases: the kit of the
  run cannot be loaded; no record of the run names chosen data; the record names no file of it (a choice that
  cannot be read pins nothing). The closing then has no `data` and no `pin`, and `asked_of.no_data` keeps the
  refusal's words. `data_tag()` keeps the values it had in all three (the name of nothing pinned is a name too).
- A shot's item after the data phase whose shot has no version when the same phase is read again, where it had one
  at an earlier reading of that phase: `asked_of.version` is empty and there is no word. The row that shows it is
  MADE UP (the state is laid by hand); whether a flow of this tree gets there was not looked at. At the FIRST
  asking of a phase, a shot with no version is not asked at all: its item stands as it was.

Not settled here: an item is of a shot when its test's title ends in ": <one word>"
(`shot_of()` inside `proofrun._items`), so a test titled "x: y" makes an item of a shot `y` that no record lists.
Such an item takes the forms of a shot's item (the data form at the data phase; not asked at a later phase, since
it has no version).

**A phase is made again when the data it read was replaced** (`proofrun.replaced`: the chosen data as it was pinned
when the phase was planned is not the chosen data now; asked of `data` and `lock` whenever the phases are read
between the stages). The phase's folder is set aside as `RUN/proof_at/<phase>-replaced-<n>/` with `REPLACED.json`
(what was replaced, the pins before and now, the task before and the new one); every item the phase had made, also
one that a rule of the proof had cured on those bytes, stands as `unverified` with `replaced: {...}` and "the same
test on what replaced it" as what is needed; the phase gets a task of a new name (`proof_data_r2`, ...) of the data
chosen now, and its items carry `@data.r2` and `generation: 2`. Its report then answers the marked items as said
above. No stage of this tree replaces the chosen data after stage 2: the mechanism is for a stage that does.

**The same test on a trial version, before anything is kept** (`proofrun.again(run, cfg, item, version, locks)`).
A lane that changes the data and may keep the change only where the cure is shown asks the proof to make the test
of an item again on its trial: `version` is a folder laid out as the chosen data is (`data/...`, the program beside
it), `locks` is `{shot: the out folder of the lock made from it}`. It is the list of the phase that raised the item
(`phase_plan` with the trial's folders: the same tests, limits, kit and configuration; the pin is the trial
folder's own), one CPU task `proof_again_<phase>_<a name of the bytes>`, waited for (`until`: the latest moment).
The answer is `{"outcome", "reason", "by", "record", "phase", "test", "newly_failed"}` with the outcome `cured`
(the item's test is in the new report and is as expected), `still there` (it is there and is not), or
`unverified` (no report in time; a task that ended and left no report, or an incomplete one: nothing admitted,
`PROOF.md` or `proof.json` missing, a report that disagrees with its own summary, whatever the task's exit code;
a report of other bytes; a list without that test; a test without a verdict; an item of the `farm` phase or of the
late report: a trial has no frames of the farm). A missing or incomplete report is `unverified`, never `cured`
(`tests/more/intake_unit.py`, the part "the same test made again on a trial version": every refusal of the
report's reader, one by one; `intake_scene.py` scene F: a list without the test). Could not be told is never
cured. `newly_failed` names the other tests of that list that are not as expected on the trial and were on the
version in use; the caller decides. Nothing of the run's own proof is changed: not `RUN/proof_at/<phase>/`, not
`RUN/proof`, not the ledger. The record is `RUN/proof_at/again/<task>/` (`SPEC.json`, `PROOF.md`, `proof.json`,
`answers.json`), so the trial can be thrown away. Where the test was made again and its report was admitted and
read, and only there, the answer also says with what, for a caller that closes an item only on the same rule with
the same limits made again on the version that goes on: `rule` (`proof`, the name an item of the proof carries in
`verify_by.rule`), `limits`, `raised: {"record", "phase", "generation", "list", "limits"}` and
`about: {"version", "locks"}` (the folders it read, as they were given). `limits` (`proofrun.limits`) is every
key of the task's list (`SPEC.json`) that does not only name the bytes read, `contract`: the SHA-256 of
`contracts.json` as the task was handed it (`RUN/s/<task>/attachments.json`), because the bounds a test of the
data is held to are in the contract and not in the list, and `pin`: whether the list names a pin at all (without
one the test of the data holds every file beside the channels against it, with one the files the pin names).
Left out as names of bytes: `run`, `contract` (the file's name), `data`, `program`, `program_ref`, `reference`,
`film`, `film_ready`, `film_wait_s`, `film_note`, `pinned`, `mounts`, `trial`, `task`, `generation`, and in a
shot's row `blend`, `check`, `pictures`, `farm_source`, `camera_of`, `note`, `film_start`. The limits a list has
today: `phase`, `fps`, `burst`, `picture`, `telemetry`, `program_tests`, `lock_rows`, `sizes`, `frame_digests`,
`resolve`, `summary`, and of a shot `id`, `frames`, `frames_before`, `led` and `kind` (which pictures of the
shot were read: a burst, a reel, the farm's frames; a picture test on a reel and one on a burst are not as much
tested); a key that is not among the names counts as a limit, so a key a later change adds makes two makings
differ until it is put on one side. `raised.record` is the folder of the list that raised the item: `proof_at/<phase>`, or
`proof_at/<phase>-replaced-<n>` for an item of a making that was set aside (found by the `generation` the item
carries). It is a NAME as it is when the test is made again: when the phase is made once more, that folder is set
aside under another name and the name then points at the later making. So `raised` also says which making it is:
`phase`, `generation` (1 for the first making of the phase, n for the n-th) and `list`, the SHA-256 of that
making's `SPEC.json`, which is never written again. `proofrun.making(run, raised)` gives the folder the list lies
in NOW: the folder of the phase whose `SPEC.json` has that digest, whether it stands, was set aside because its
data was replaced (`-replaced-<n>`) or was set aside at a redo (`-before-<time>`). The generation alone finds it
only among the makings that stand or were replaced: a redo counts again from 1, so a `raised` without `list` is
not looked for before a redo, where the same number would name another making. Two makings whose lists are the
same byte for byte cannot be told apart by the digest; they are the same list. A caller that keeps `raised` in a
closing keeps `phase`, `generation` and `list` with it. Made again unchanged, `limits == raised.limits` (two
records read from their files, compared by `==`).

What equal limits mean: the same list and the same contract. They do not mean the same program, and they do not
mean as much tested in every respect. Not covered, each to the side of reading EQUAL where two makings differ:

- the kit folder. A task handed another kit folder (config `kit`; a `proofs.py` of other bytes) reads equal: no
  record of a task names the bytes of the kit that ran (the library records the kit by its path). The numbers
  that set how a test is made are defaults inside the kit program and are in no list (`width`, `most_frames`,
  `block`, `track_s`, `burst_width`, `burst_samples`, `burst_s`, `program_s`, `character`); written into a list
  they would count.
- WHICH files a pin names (they are in `pinned`, a name of bytes): only whether there is a pin is compared. Both
  pins are made by the same function (`simlane.pinmap`: the chosen version's at the choice, the trial's when the
  list is made), so their names have the same form; they are not compared because a trial version need not hold
  every file the chosen one holds (its notes are copied in at the choice), and that is no limit of the rule.
- which frames a picture test read: in the report only (`pictures.spans`), compared by nobody. The row's `kind`
  is compared; two bursts of other frames read equal.

And to the strict side, reading UNEQUAL where the making is the same (a caller that keeps a round only on equal
limits does not keep it then): any change of the contract between the raising and the trial, also one that
touches no bound or only its bytes; a row of ANOTHER shot than the item's that changed, because the limits are
compared whole and not for the item's shot; config `proof_summary` at one of the two makings only; a shot whose
lock left another kind of pictures at the trial than at the raising. One of the four that cannot be
said (a task without its record of files, no making of the item's generation) is not in the answer, and the
outcome is what the test says either way. The four are not written to `answers.json`. When the lane keeps the
version, the phase is made again as said above. An item the lane closed on the trial's answer (state `repair`) is the lane's: it is not marked `replaced`
and keeps its state, and the report of the phase made again writes beside it what the same test shows on the
version in use (`seen_again: {"phase", "version", "answer": "cured" | "still", "evidence"}`); where the test is not
as expected there, the phase made again has its own row for it, which stands, and the closed item names that row
(`seen_again.item`, with `why`). An item the lane did not close is answered in the ledger as every earlier item is.

**A verdict speaks of the frames it saw.** The `data` and `lock` phases are never carried over to the film. The
`farm` phase is carried over only with a mechanical statement (`RUN/proof_at/farm/carry.json`, `proofrun.carry`):
for every shot, the bytes of each frame the test read (the report's own SHA-256 of them) are the bytes of the
picture at that place of the film's sequence (`film/seq`, the encoder's input); every master holds as many pictures
as the sequence; and each step between the sequence and the master is one the test accounts for: the encode (no
frame moves in time, nothing moves inside a frame), one scale for the whole frame (the test measures motion relative
to the frame), the fade (it dims the ends and moves nothing). A frame that was exchanged after the test read it, a
farm of chosen frames, a master of another length or any other step is "not carried": the film is then **not
verified**, with an item that names the evidence that would settle it (the same test on the pictures of the
delivered master).

**Before the scene ends** (`proofrun.verdict`, after the film stage): the farm phase is read, waited for at most
`proof_wait_min` minutes; its items enter the ledger; the row `proof` of `film/delivery.json` says `state`
(`verified`, `failed`, `not verified`), the tests that failed, the tests that could not be made with their reasons,
and for every motion the contract names whether its picture was verified, failed or could not be told, and whether
that is carried over to the film. A verdict that is not there is said as pending, which is not verified. When it
has come, that item is cured by a closing that is asked of no version: what was asked is the report itself, named as
`asked_of.report` (the string the item carries as `report`) with `asked_of.pin`, the SHA-256 of the report's bytes
at the reading that cured; `asked_of.version` is empty there (it names a version of a shot, never a path). Its
question says what was asked and no more: "is the report of the proof there". What the report says of a shot's
motion is the report's own items, and the cure is written last, after them: a reading of the report that fails
on the way leaves the item standing. A report
whose bytes cannot be read cures nothing. The pin is of the bytes found at the cure and says no more than that:
the note that says `done` was read before, by another reading, and nothing holds the two readings to one content.
So bytes that can be read and are no report (an empty file, bytes that are no JSON, a link to a file outside the
run) are pinned and cure where the note says `done`; that is reached only where the file changed between the two
readings. The closing is written once and is of the bytes that were read: a phase
made again leaves another report at the path (the first making's folder is set aside, and its items stand as
unverified), and a redo sets the late report aside, so the pin of an earlier closing is then not the digest of
what lies at its path. That a reader holds the two together is not this program's part. The same
row is kept in `RUN/proof_at/verdict.json`; a later reading of the late report does not replace a `failed` or `not
verified` verdict by silence.

**Where the farm phase and the late report disagree.** On every start the late report is read first and writes its
own row `proof` (a test that failed, a test that was owed a verdict and got none, a test it could not verify), then
the verdict before delivery is read. The two read one proof and can differ. A farm phase that reads verified takes
the row out only where the late report is there and ITSELF says nothing against the film (`proofrun.said`). Where
it says a lack, the row stays the late report's, with its sentence, its reason and, where it has three states, its
state and motions, and gains one field: `disagree: {farm: {state: "verified", tests, verified}, late: {state, tests,
what, why}}`. `RUN/proof_at/verdict.json` then reads `state: "disagree"` with the same field and the late report's
sentence; it never reads `verified` there. Such a record keeps no sentence of its own: a late report that is made
again and says nothing against takes the row out by its own reading. With `intake` the late report's lack is an
item of the ledger on that road too (its failed tests and those it could not verify, each `left`, as the late
report states them where no farm phase is asked for); it is written before the record says `disagree`, and the
tests that passed in the late report are not put to earlier items there, so that reading closes nothing. An error
while those items are written ends the reading on its error road: the delivery then says "the verdict of the proof
that was asked for could not be read" (not verified), and the record of the verdict is not written. Until this was
written the row was taken out wherever the late report was `done`, whatever it said. Not built: a late report made
again that agrees leaves the items of the first one standing (the ledger then errs to open); and an open test that
the late report's note names and its `proof.json` has no row for is no item (a failed one is).

**The size of the led motion** (`kit/proofs.py sizes`). In each phase, for every part the contract names in a shot:
the motion the data gives it in the picture of the camera the phase has, in pixels of the delivered frame (step from
frame to frame, travel, RMS about its mean, the box it fills). It is held against limits this package does not set:
the floor of the picture comparison (`compare`'s `floor`: under it the picture test has nothing to compare), the
smallest region the tracker measures (`kit/prooftrack.py SMALL`: a part that fills less has its region widened, and
what is measured there is mostly not the part), and, with `proof_resolve`, what a viewer resolves. A motion under
one of them is an item of kind `size`, with the numbers, `addressed` to who can still change it at that moment:
the author of the shot (lens and framing), the plan (the framing the contract gives), the simulation (the
amplitude). The next phase puts the same question to its camera, once (`put_to: {phase: version}` on the item says
which camera was asked; at the data phase the word `planned`): no longer small is `cured` with the phase's report
as evidence (what the closing was asked of: "What a closing of the proof was asked of" above); still small is
`left: still`.

## 4. What two sources say of one thing (`about`, `cause`)

**One cause, one item.** A source that knows the cause of what it states names it (`cause`: a short name such as
`task:<the task that failed>`). The first statement of a source with a cause is its item; every later statement of
that source with that cause is counted on it (`count`), the first twelve are shown on it (`examples`), all of them
are written to a list beside the ledger (`symptoms`: `RUN/intake/<item>.jsonl`, one line each with its shot, words
and evidence), and none becomes an item of its own. A check that could not be made and the statements that only
say "nothing to compare with" because of it are then one item that says so, with their number; the fix stage and the
delivery see one entry. Items of several sources with one cause keep their own records and are listed together
(`RUN/reports/intake.json` `causes`). This folds only what a source itself states as following from a cause it
names. It does not by itself make a long ledger short: findings a check makes of its own have no cause in common
that anybody named, and each stays an item of its check (the one check whose findings are the same thing found again
is the next paragraph's). The sources of section 2 are folded by their nature: the walk
states one item per part of the contract and kind of place with the number of places and of objects (the walk lists
every object whose name begins with a part: twenty rivets of one beam that pop at the same two frames are one item),
the proof one per test, the sizes one per part.

**One crossing, one item** (`intake.one`, `intake.placed`, `intake.go_on`; the source `compose`). The composition
check measures every version of a shot against the one before it, and a crossing that is known in the chain stays
reported: without the key the same two parts that cross are one item for each version that measured them (the
set's stages, each candidate, the fix, the finish), under ids that carry the version. With the key a finding that
names its things (two parts that cross, come too near, slide or lose contact; one part that was moved outside its
permission), of the same kind, shot and declared relation, is ONE item whatever version measured it: its id is
`compose:<shot>:<kind>:<digest of the things and the relation>`, and `measured_on` holds what each version
measured (`{version: the finding as measured there, nth: its place in the order of the measurements, assembly: the
SHA-256 of the file that was measured}`; `checks/compose.py` hands the hash to `compose_report.publish` with the
findings, and the item carries the hash of the version it stands on as `assembly` too). A finding that names no
thing (a gap in one version's measurement) keeps its version's id. The kind is part of the key: a crossing of two
parts and the same two parts that could not be observed are two items.

A fold never shows the smaller fault for the larger. A measurement states one row for each kind and pair; where
it states several (a placement measured now and carried from an earlier merge), they are one item that shows the
LARGEST row (the amount it states, then the frames it covers), says how many rows it holds (`rows`), and whose
text, which is what a seat reads, carries every row with its frames; the other rows are kept whole in
`measured_on.<version>.also`. The delivery's sentence says when such items stand ("N of them hold M rows of one
measurement: the largest is shown, the text has all").

A seat that is asked about such an item is shown every row. Where the lock kept a reel of the shot, each row gets
the picture it would get as an item of its own (the reel's frame nearest to the row's frames; `intake.shown`,
called by `closure.evidence_of` for an item that carries `measured_on` and `rows`), and the item's text says
which picture is of which row.

**What a seat was not shown is not closed by its "no fault".** A question carries at most twelve pictures of
single findings, in the order of the findings; the rows of one item can take all of them, and a question of
hundreds of findings has twelve. When a question is put (`intake.asked`, in the state of the question,
`RUN/closure/<shot>/pre.json` and `RUN/closure/end/<shot>.json`), it records for every item of the composition
in a lock that kept a reel how it stands to the picture of each of its rows. A picture is HELD by the question
when a file with the same bytes is among its pictures (the SHA-256 of both files is read; never the name or the
place of a file: a file of the same name with other bytes, such as the same frame of another lock, is not held,
and the same bytes under another name are). Whether a held picture is the finding's OWN is told by the name
`closure.evidence_of` gave it in the question (`F<n>.jpg`, `F<n>a.jpg`, ... for the n-th finding): that is this
program's own naming, and it decides only `own` against `other_name`, never whether a picture is held. Three
kinds, counted apart and never added together:

- `own`: every row's picture is in the question under the finding's own name. A "no fault" (or "the plan accounts
  for it") closes the item, and the closing says so (`closed_on`: "closed on a picture of its own in the question
  (F3.jpg)").
- `other_name`: every row's picture is in the question, and that of some row only as the picture of ANOTHER
  finding (the limit was reached, and a finding of the same frames had already got the very file). The seat
  held the picture. Its answer closes the item, and the closing names the picture and says how it was held
  (`closed_on`: "closed on a picture of its frames that the question held under another finding's name (F1.jpg;
  the same file, by its bytes); none was sent as its own").
- `unseen`: the question holds no picture of some row (the limit was reached, or the reel's file is gone); for an
  item of one row, no picture of it at all. The seat is told so in the reference's words ("could not be sent
  with this question"), and its "no fault" closes nothing: the item is `left` by that seat with the class
  `unexamined`, and its words and `rows_unseen` name the rows no picture showed. A fault or a "cannot tell" is
  what it is with every row shown.

The delivery's row `closure` says the three in its sentence, each with its number ("Of the findings of the
composition a seat closed: with a picture of their own in the question N; on a picture the question held under
another finding's name M. unexamined: K items were in a question without a picture of their own ..."), and holds
them as `pictures: {own, other_name, unexamined}` and `unseen: {items, no_picture}`; `RUN/reports/intake.json`
holds `pictures` too, also when nothing stands (the delivery record holds losses only, so a scene in which every
item was closed has no row to say it in). The count goes by the item as it is: a closing that a later measurement
or a lane undid is not counted.

What the seat READS of such a finding says the same as the record. Where the question holds a picture of a
finding's frames that was not sent as the finding's own (a file with the same bytes: the picture of another
finding or, where two frames of the reel are one picture, one of its own), the finding's text names it: "A
picture of this finding's frames is in this question as F1.jpg." (`closure.evidence_of` asks
`intake.held_as`). The reference's sentence, that N pictures of the finding "could not be sent with this
question", stays with its number for the pictures the question does not hold at all, and for every finding that
is not of the composition. So a finding of the composition reads "could not be sent" exactly where the
question's record calls a row of it unseen. Without the key the text is the reference's, byte for byte.

Why: the reference's text says "could not be sent" of every finding beyond the limit, also where the question
holds that very file under another finding's name; a seat so asked held the picture and was told that it did
not. (Measured read only on the questions the delivered runs put, with a stand-in and no model: on
`real4/arm_x` S1, 829 findings of the composition in one question with twelve pictures of single findings, the
picture of 693 of them is the same frame, because their crossings last almost the whole shot; the text of 739
findings changes there, of 485 of 497 on `relc2/rel_kettle` S1, of none in the other sixteen questions that
hold findings.) The sentence costs no picture and no question. It changes what a seat reads, and no real seat
has read it: whether a seat then looks at the named picture for this finding is not shown by anything here.
A question that was put before the tree had this sentence and is answered after it has a closing that names
the picture (`closed_on`) of a seat that read "could not be sent".

Where the lock kept NO reel (a short take), the case is another one and is not treated as unseen: the tree has no
picture of a single finding there at all, with the key or without, so nothing was withheld from the seat; it
judges every finding on the strip and the middle frame, and a row of several is judged as an item of its own
would be. Where the lock kept a reel the tree HAS a picture of the finding, and a question that does not hold it
has not shown the seat what the tree could show: that, and only that, is unexamined. A closing of an item of
several rows in a lock without a reel says so in words on the item (`closed_on`: "closed on the strip and the
middle frame; the lock kept no reel; no row had a picture of its own"), so that a reader can count the closings
of that kind apart; the question's state names the items (`no_reel`).

**A settlement belongs to the file that was judged, not to the name of a version.** The hash of the measured file
is on the item from the measurement on, so it is in the item's record when a verdict is written, and no decision
reads it later from a record by name. When the version an item was settled on is measured again (a restart that
assembles the name again, a name of the set, a round that builds a version anew) and the file is another one, or
no record says that it is the same (no hash then, or none now), the name stands for another thing, and the item
no longer stands on the name: it is open beside it (its version reads `<name> (another file)`) with what was
measured now, the settlement is in its `history`, and the next question for that name takes it, as a finding
nobody has seen (`intake.placed`, where `compose_report.current` or `.delivered` reads the ledger for the name).
The same holds for an item nobody had settled yet: a question may have been put about the file of before, and
its answer must not land on what is measured now. That is what the tree does without the key (there the changed
measurement is a new item, which no earlier verdict and no earlier question touches); with the key it is the
one item, and what the earlier file measured is kept (`measured_on.<version>.earlier`).

**A question is about one assembly.** The name alone cannot keep a late answer away: the next question for the
name puts the item on the name again, and from then on the first question's version name agrees with the
item's. So a question says, beside the version names, which ASSEMBLY each of its findings was measured on when
it was put (`files` in the state of the question, `RUN/closure/<shot>/pre.json` and `RUN/closure/end/<shot>.json`:
`{id: the SHA-256 the item carried}`; `intake.asked`, written by `closure.triage_begin`), and the ledger's door
for an answer compares it in full before it compares the name (`closure._settle`, `intake.answered`). An answer
to a question about another assembly of the name than the one the item is measured on now, or to a question
with no record of its assembly, settles nothing. It is not dropped either: it is kept as what it is, an answer
about the assembly that seat was shown, in the entry of that assembly (`measured_on.<name>.earlier[].said`:
state, by, why, `of: "another assembly of this name"`, `assembly`: the hash asked about, `against`: the hash
the item has now). The record says what is known, that the file is another one; it does not say that the scene
differs. Two assemblies of the same inputs are never the same file (measured on `real4/arm_x`, S1: three
assemblies of the same 25 input files, in one job and on another node, and the run's own are four hashes; the
differing bytes are memory addresses, identifiers drawn for each process and a render time limit taken from
the clock, none in the data), so the hash is a strict identity: it never calls two things one, and it calls
one thing two whenever a name is assembled again.

**A question is about one measurement of that assembly.** The same file can be measured again while a question
about it is unanswered, and say something else (more frames, another amount, more rows; `intake.one` then puts
the item beside the name, as for another file). The hash of the first question and of the next one is then the
same, and the hash alone would let the first seat's late answer land on what the file says now. So a question
also keeps what its measurement SAID of each finding (`measured` in the state of the question:
`{id: {text, frames, amount, unit, rows}}`, the five things of `intake.SAYS`, which are the five the reason
`another_assembly` compares), and an answer lands only where the item still says all five. An answer to a
question about what the file said before settles nothing and is kept like an answer about another assembly: in
the entry of the measurement it was about where that is on record (`measured_on.<name>.earlier[].said`, else
`said_of_another_assembly` on the item), as said `of: "another measurement of this file"`, with `asked` (the five
things the question showed), `now` (the five the item says) and both hashes, which are equal. The item stays ONE
item, as open or as left as it was, and the delivery counts it once; the seat that is shown the measurement
that is there settles it. The same measurement asked about twice (the file measured again with the same result)
takes its answer as before. The five things are compared as a statement and not as the objects a program holds:
a tuple and a list of the same frames, 1 and 1.0, and an amount that is no number on both sides (NaN, which is
not equal to itself) are the same statement (`intake._same`: as Python compares them, or as both read in the
ledger's own writing, JSON); the ledger and the question's state are both written and read that way, so a good
answer is not dropped for the form of a value. Every question this tree puts with the key holds the record for
each finding it names an assembly of (a row of the tests looks at every question they put, in the state and in
the file). A question that kept no record of what its measurement said (one put by a tree before this record
existed) is compared by the hash alone, and an item that a seat's answer lands on in that way says so
(`compared_by`): for such a question the hole is as it was, and that is said on the item. The version of an item that stands beside its name reads `<name> (another file)` in
this case too, although the file is the same one: the string is a version name that other records read, so it
is left as it is, and the item's entries say exactly what differs (`assembly` equal, the five things not).

What that costs, and how it is said. Where the version goes on and a question follows (the end of the scene
asks about what is delivered), the item is among what that seat is asked, and its answer settles it: one more
question, never a wrong closing. Where NO question follows, the last sweep leaves the item, and a finding that
a seat had taken for no fault on the earlier assembly would read like a finding nobody ever dismissed. It does
not: after the sweep (`Intake.told`) an item that a seat judged (`dismissed`, `explained`), whose name was
assembled again with the SAME measurement of it (text, frames, amount, unit and rows, in every assembly of the
name on record), and that stands beside the name (no question took it) is left with a reason of its own, the
class `another_assembly`: who judged it on which assembly, which assembly is there now, and that this one was
put to no seat (`judged` holds both hashes and the verdict). It is one item and is counted once, and the row
`closure` of the delivery counts the class apart in its sentence ("N of them (another_assembly) are no
findings that nobody dismissed: ...") and in `reasons`. An item whose measurement changed in any assembly of
the name keeps the sweep's reason: nobody judged that. An item the end's seat was asked about and did not
answer in time keeps that reason, and the seat's late answer still settles it.

**The owner stage's question says no assembly.** The owner's verdicts go through the same door with a question
that names the version the owner read and nothing else (`checks/owner_stage.py`:
`dict(versions={id: version})`), so an owner's verdict on an item of the composition would be compared by the
name alone. No such verdict is given: `owner_review.collect` takes the open items whose version is the lock's own
name (`S1a`) or none, and an item of the composition stands on `lock_S1a` or beside it, so it is never among the
owner's points. That filter is what closes the path, and `tests/more/intake_unit.py` pins it (an item of the
composition on the lock's composition name, one that stands beside the name, and the same with the key off:
none is taken, the stage's own finding is). For the door to hold by itself the points would have to carry the
hash and what the measurement says, and the stage's call would have to pass them (`owner_review.point` and the
call of `closure._settle` in `owner_stage.py`): two lines of the reference changed in another package's stage,
so it is not done here. Whoever lets the owner judge findings of the composition must add both.

For every other rule an item beside a name is an item of
that name (`intake._stands`): its measurements stay under the names they were made under, a version measured
later and not chosen is only recorded on it once it is settled, and `go_on` finds it again on the version that
goes on. The same file read again with the same result changes nothing; the same
file whose measurement says something else than the one that was judged (more frames, another amount, more
rows) is open again like another file, because the seat was shown less than what is there now.

Which version the item speaks of:

- While nobody has settled it, the version that measured it last (the ledger's own rule: the same id on another
  version is the finding found again). The candidates of a shot are measured one after the other, so that may be
  a candidate that lost: where the ledger is read for the elected version (`compose_report.current`) or for what
  is delivered (`compose_report.delivered`) and that version measured the finding too, an open item is put on it
  with what was measured there, so that a seat's verdict on the pictures of that version is a verdict on this
  item. An item that is not open is only read so (the delivery's row names it, its record is not written).
- Once somebody has settled it (a note for the fix's author, a seat's verdict), it stays on the version that was
  judged, with that verdict whole, and a later measurement is only recorded on it. The version that goes on is
  often not the one measured last: a fix or an owner's trial is measured and then not chosen, a finish is refused
  (in three of three delivered scenes with such findings the delivered version was measured before another one).
  A finding a seat dismissed on the elected version, measured again on a fix that is not chosen, is that dismissed
  finding when the scene ends; nothing is written and nobody is asked again.
- When the version that goes on has it again, it is found again there: open once more on that version, with what
  was measured there, and the earlier settlement in its `history` (`intake.go_on`: after the fix stage has chosen,
  and before the scene ends for what is delivered, the finish included; all such items in one writing of the
  ledger). A verdict given on another version is history and no answer for this one: the end triage gets the item
  with the pictures of what is delivered, as it gets the base's item of that version. One exception, by content: a
  seat judged it (`dismissed`, `explained`) and the file measured as the version that goes on is the very file
  that was judged (`intake.same_file`: the hash the item carries from the measurement the verdict was given on,
  or the `pin` of the item's closing where the seat's record names the file, equal in full to the hash of the
  measurement of the version that goes on, and the two measurements equal in amount, unit, frames, intervals and
  number of rows): the verdict stands, nobody is asked again, and the measurement says so
  (`measured_on.<version>.same_as`). A file of which no hash is on the item is never the same file. A note is no
  verdict: handed to an author and found again on the chosen version, it is open there whatever the file. An item
  the version that goes on did not measure stays where it is, in the state it has.
- A reader never shows a seat's "no fault" beside the measurement of another file: where `compose_report.current`
  or `.delivered` reads a dismissed or explained item for a version that was not measured on the judged file, the
  item is read as open there, with `judged_on` (`intake.placed`). The ledger itself is brought to that state by
  `go_on`. When `go_on` cannot be made or recorded, that is not a line of the log alone: `RUN/intake/go_on.json`
  keeps when it failed (`fix`, `end`), the error and the items that were to be opened; a failure when the fix
  stage chose is made good by the reading before the scene ends; when that fails too, the delivery record says so
  in a row of its own, `found_again` ("the findings of the composition were not read again for what is
  delivered: N of them were judged on another file than the delivered one, and no seat was asked about the
  delivered one", with the ids), which is taken back by a later start that makes the reading.
- An earlier version that is read again (a stage that starts again) moves nothing.

Both numbers are said wherever such items are counted, so that nobody reads 2 where 12 measurements were made:
the row `closure` of the delivery record (`film/delivery.json`: its sentence, "N of them are findings of the
composition, measured M times on the versions of their shots", and its field `one: {items, measurements}`; the
row `intake`, written where no closure ends the scene, holds intake's own items, among which no finding of the
composition is)
and `RUN/reports/intake.json` (`one`, for the whole ledger). Nothing is closed by this and nothing is hidden: the
count of items is the count of different findings, and every measurement is on its item. What changes for a reader of the ledger: the items of earlier versions that the base leaves standing as "no
seat settled it" beside the judged item of the delivered version are no items of their own any more, and a note
whose finding the chosen fix still has is not a standing note beside a new item but the one item, open on the fix.

`intake.names_of` takes the names the plan itself uses (the parts the contract's targets name and what follows
their package, the channels of the data, the packages of the set; four letters or more), and every item lists the
names its words use, as whole words in the plan's spelling. `RUN/reports/intake.json` (`together`) lists each name
that items of two or more sources use, with the items. It proposes which statements may speak of one cause; it
decides nothing and merges nothing.

## 5. Advice that arrives after a lane has started (`advice`)

`RUN/advice/pub/NNN_<source>.md`: one note per statement, in the order of arrival; the folder is shown read-only to
every production session at `~/work/advice`, and the session's text ends with a paragraph that says to look there
in the middle of its work and before it hands in, and to list what it read in `out/ADVICE.md`. Two kinds of
statement are posted today: the plan review with a reading that came after the running stage got its version, and
an early phase of the proof (what failed, what could not be checked, the motions that are too small in the
framing). `RUN/advice/log.json` keeps, for each note, the sessions that were at work when it arrived and which of
them named it; for a note of the proof, which no stage hands to anybody, also the sessions that started after it.
A reading of the plan that came late is for the sessions at work at that moment: a session that starts later is
not held to it, and what it writes of the note is not read. Nothing waits for advice, no session is stopped or
started for it, and a session that names no note has not failed; a note that reached sessions and that none of
them names is an item (`left: unexamined`). The item is in `RUN/findings.json`. With `advice` alone nothing at the
end of the scene reads the ledger: the delivery record and the last line of the scene name the item only with
`intake` or `closure` on.

A `log.json` that is there and cannot be read as that record (a file cut in half, an empty one, bytes that are no
text, JSON that is no object, `notes` that are no list, `sessions` that are no object) is never written over.
Whoever reads it first (where a session is handed out, where a statement arrives, at the end of the scene; at a
later start of the scene too) keeps it beside as `RUN/advice/log.json.unreadable-<n>`, under a number no kept file
has, and begins a new record that names it (`unreadable`: the kept file, why it could not be read, the notes that
lay in the folder at that moment); the scheduler says so in one line of its log. The end of the scene makes each
kept file one item (`advice:-:record_<n>`, `left: unexamined`, with the kept file and those notes as its evidence):
which notes the record held, which sessions were at work and which of them named a note is not known, and no item
is made of a single note the new record does not hold. A note written after that takes the number after the highest
in the folder, so that no file of a note is replaced. Since the new record knows no session that was handed out
before it began, a statement for the sessions at work alone (a reading of the plan that came late) that arrives
while only such sessions are at work is posted to nobody: no note is written, and no line of the log says so.
Only a missing `log.json` means that nothing was recorded yet.

## 6. What it costs

Intake and the report add no task. Each phase of `proof_at` is one CPU task (no GPU); the `lock` phase renders its
burst on the CPU. Nothing waits for a phase unless `proof_wait_min` is set, and then only the end of the scene, for
the farm phase, for at most that many minutes.
