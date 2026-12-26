# Experimental options

The [production example](README.md) uses the default scene settings. To try an option, copy
`production.json` and add the relevant keys. Check the [configuration reference](../../docs/CONFIG.md)
for defaults and dependencies. Options that create more candidates can increase token usage even when
the sessions run in parallel.

| Setting | Purpose | When to use it |
|---|---|---|
| `hard_versions` | Make 2–6 independent versions of each challenging package and choose by blind comparison. | Try `3` when a package is central to a shot and you can budget for more authors and judges. |
| `lock_queue` | Let idle farm workers help with lock renders and render selected frames during fixes. | Try when workers are available and locks delay the scene. |
| `owner_rounds` | Return review findings to the package author. | Leave off if you need to keep individual verified fixes. An unverifiable finding can invalidate a round. |
| `compose` | Check declared relationships between parts of the assembled scene. | Allow CPU capacity for measurements and review the findings yourself. |
| `frame_tiles` | Inspect the delivery frame tile by tile. | Enable for small details that may disappear in previews. |
| `outcome_notes` | Ask what the viewer must see. | Leave off to keep the standard checklist. This option replaces it. |
| `asset_scout` | Suggest items from the local library by keyword. | Check that suggestions match the brief before relying on them. |
| `asset_supply` | Answer one library request per builder. | Requires `assets` and a populated library. |
| `texture_check`, `texel_check` | Check repeated patterns and texture scale in set views. | Review at a resolution that reveals surface detail. |
| `sim_cands: 2` with `motion_review` | Compare two simulations using drafts. | Use for data-driven scenes when the extra simulation fits the budget. |
| `time_preview_min` | Review shot previews for flicker and timing. | Allow time for review and follow-up before delivery. |
| `figure_kit` | Plan figures according to their size on screen. | Use `operator_kit` for seated poses, grasp and contact checks. |
| `medium`, `medium_repairs` | Bake media such as smoke or liquid and revise rejected simulations. | Allow extra time for baking. Keep `medium_repairs` at its default of 2 when using `medium`. |

Use `RUN/stage/` and `RUN/findings.json` to check which steps ran and how findings were handled.
The same settings can produce different films. For a quality comparison, repeat each configuration and
compare results across runs. See the [known limitations](../../docs/LIMITATIONS.md) for coverage and caveats.
