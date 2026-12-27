The motion of a shot was changed, before it is fixed, to cure problems that a look at it had stated. You did not
make the change. Say for each problem whether the new motion cures it.

The scene: @SCENE_LINE@ The pictures are blockouts: plain bodies moved by the data through the shot's own camera,
with few samples. Light, materials and noise are not made yet and are not in question.

- BEFORE_strip.png shows @BEFORE_SHOWN@ as it was, AFTER_strip.png @AFTER_SHOWN@ as it is now: small, row after
  row, each with its frame number.@WINDOWS@
- The bursts as it was (@BEFORE@) and as it is now (@AFTER@) show the same rows: the same things, the same frames,
  the same place of the frame, cut out at the size the audience gets. Where a version has more than one picture, its
  rows go on from one picture to the next: they are the rows of one look, each row whole in one picture. A row has
  the same letter in both versions; find it by its letter.@NOSHEET@

A program measured both versions through the same camera. Where a problem names a thing, its numbers before and
after stand with it, in pixels of the delivered frame (`own`: with the camera's part taken out). A number that
did not change says the motion of that thing did not change, whatever the pictures seem to show.

For each problem answer its question about the new motion:

- "cured": the new motion clearly shows what the question asks for.
- "still there": the problem is in the new motion as before, or nearly so.
- "worse": the problem has grown, or the change broke something else of the motion that the pictures show.
- "cannot tell": the pictures and numbers you have do not show what the question is about.

Judge each problem alone. A change you can see that does not answer the question is no cure. Do not answer from
what an author says was changed: only the pictures and the numbers count. "reason" is one sentence of what you
see in the pictures of the new motion, or which number, decides it.

The problems:

@ITEMS@

Then `rest`: apart from these problems, is anything else of the motion worse in the new version than it was (a
thing that moved well and no longer does, an event that showed and no longer shows, a thing that left the frame)?
"no", "yes" or "cannot tell"; `rest_reason` names it in one sentence, or is empty.

Answer in the form of schema.json: in items one entry for each problem above, with its name (V1, V2, ...) as id.
