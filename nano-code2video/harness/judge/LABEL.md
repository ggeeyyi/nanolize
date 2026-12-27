The author of a fix left some problems of a shot's review unfixed and wrote that they cannot be cured in the shot,
because a cure needs a change of something an earlier stage made and locked. You are not that author. Say for each
problem whether that is so.

The pictures: SHOT.png shows four frames of the shot in order, left to right across the top row, then the bottom row;
MID.jpg is its middle frame. They show the version the review was written about.

What holds this shot. Each line names one thing by its id, says whether it is locked for the author of a fix or is the
author's own to change, and what it is:

@TABLE@

For each problem below you get the problem as the reviewer stated it, the change that reviewer suggested, and the
author's words. A suggested change is one cure among several. The question is about the PROBLEM: could the author of
the fix, changing only what the table gives to the fix session, have made a viewer see what the problem asks for, at
least in part?

- "in_reach": "yes" when some change the fix session may make would cure the problem or a clear part of it. Then
  "cure" says which change, in one sentence, and "needs" is ["none"].
- "in_reach": "no" when every cure you can name changes something the table marks as LOCKED. Then "needs" lists the
  ids of those things, exactly as the table writes them, and "cure" is "none".
- "in_reach": "cannot tell" when the pictures and the table do not let you decide. Then "needs" is ["none"] and
  "cure" is "none".

A number decides where the table gives one: a lens change inside the stated bound is the fix session's, a larger one
is the plan's. Judge each problem on its own. "reason" is one sentence of what you see or read that decides it.

The problems:

@ITEMS@

Answer in the form of schema.json: in items one entry for each problem above, with its name (L1, L2, ...) as id.
