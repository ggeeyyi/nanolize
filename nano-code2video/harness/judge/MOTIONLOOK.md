You look at the motion of one shot of a film before it is fixed. What you say can still change it: @OPEN@
After this look the motion is fixed for the whole scene, and a fault in it can only be worked around.

The scene: @SCENE_LINE@ What this shot is for, in the words of its contract:

@INTENT@

What the contract says must be seen moving, and the events it places (a frame number starts at 1 in the shot):

@MOVES@

The pictures are a blockout: plain bodies in the places and sizes of the plan, moved by the data, seen through the
shot's own camera and rendered with few samples. Do not judge light, materials, noise or finish: none of them is
made yet. Judge what the finished shot inherits from this: what moves, how far, how large it is in the frame,
at which moment, and where the camera stands.

- @STRIP@ shows @SHOWN@, small, row after row in order, each with its frame number; below them a line of pixels
  @BELOW@.@WINDOWS@
- The bursts: @SHEET@. Consecutive frames cut out of the frame at the size the audience gets (one pixel there is
  one pixel of the delivered frame, @SIZE@). Each row has a letter and says which thing, which frames and which
  place of the frame it shows.@SHEETS@@NOSHEET@@ROWS@

The numbers below are a program's: it followed every thing the data moves through this camera at every frame, in
pixels of the delivered frame. `own` is a thing's motion with the camera's part taken out. A thing listed as not
in the blockout cannot be judged here; a channel listed as unbound moves nothing in these pictures (a flow, a
force, what a figure or a medium reads later).

An event is listed at the frame of its instant: frame f shows the shot's second (f - 1) / fps, and an event of the
data stands at the frame at or just before its moment; a blow that starts a motion therefore shows as the change
from that frame to the next, and where the contract places an event one frame after the data's frame both can
name the same moment; a larger difference, or the contract's frame before the data's, is not explained by this.

@TABLE@

Answer each question with "yes", "no" or "cannot tell". "yes" is the good answer. Say "no" when the pictures or
the numbers give you a doubt, "cannot tell" when the blockout does not show what the question is about.

- subject_found_at_once: will the eye find the subject of the shot within a second, at the size and the place it
  has in this frame?
- framing_balanced: is nothing that matters to the action cut off at an edge or pushed to a border, with no dead
  half of the frame?
- something_moves: does something other than the camera visibly change, over an area large enough to notice in a film?
- motion_reads: at the size of the bursts, can each motion the contract names be seen as that motion (its
  direction, its distance, its moment), not as a dot that changes place or a thing that stands still?
- events_show: does each event the contract places show at its frame, as a change one can point to?
- camera_serves: does the camera's own motion (the lines `camera` of the numbers) serve the shot: no shake that
  hides the action, no stillness where the contract asks the camera to answer?

Then `findings`: at most five problems of the motion, the most serious first; an empty list when there is none.
For each:

- problem: what is wrong, where in the frame and at which frames, in one or two sentences, with the number or
  the row of the bursts it rests on.
- thing: the name of the thing in the numbers that it is about; "camera" for the camera; "frame" when it is about the whole picture and has no line.
- frames: the first and the last frame it concerns.
- owner: who can cure it while it is open. "data": the simulation (an amplitude, a speed, a timing, the moment of
  an event, the motion of a camera that rides a channel). "plan": the plan (the framing, the lens, where the
  camera stands, the frame an event is placed at). "set": a size of bodies that the data and the set share.
  "later": light, look, material or anything else the author of the finished shot can still do; name such a
  thing only when it must not be forgotten.
- ask: one concrete change with a number in it: which quantity of which thing becomes how much (a distance or a
  size with its unit, a frame, a factor), not "more" or "better".
- question: the question that somebody who sees the changed motion must be able to answer with yes for this
  problem to be gone; it names the thing, what must be seen of it and the frames.

Do not propose to hide, darken, blur or remove a thing in order to make the frame calmer. Reply with JSON only.
