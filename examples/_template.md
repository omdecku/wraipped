# A small, fictional issue

The [three observatory projects](projects.json) provide invented lines and replies.
[make_demo_stats.py](make_demo_stats.py) expands them into a temporary normalized
export and runs the real collector with `--no-defaults`. [demo-stats.json](demo-stats.json)
holds only the synthetic result. [demo.json](demo.json) is a hand-written story
using those same numbers. The [quick start](../README.md#try-the-demo) renders it.

## Start a private story

Work outside this repository. Do not copy dialogue, source names, measurements or
the synthetic flag into a real issue. Follow the [skill](../SKILL.md) and
[editorial checklist](../references/EDITORIAL.md#recurring-sections) first.

| Field | What to supply |
|---|---|
| `year` | Numeric year matching the collector output. |
| `language` | Requested language or the detected one. The built-in interface supports English and Russian. |
| `coverage` | Date range, time basis, sources, gaps and what was actually counted. No local paths. |
| `cards` | Ordered scenes. Use an opening `cover`, a short rubric on each story card, and one final `share` scene. |
| `share` | Separate, approved English text and metric IDs. Do not paste private quotations here. |

A writing outline for one scene, not a renderable story:

- **Project:** <!-- verified name, or leave out -->
- **Setup:** <!-- what the person was trying to do -->
- **Turn:** <!-- the line or result that changed the scene -->
- **Outcome:** <!-- observed result; do not assume success -->
- **Rubric / title:** <!-- orient the reader, then land the joke -->
- **Evidence:** <!-- internal references stay in the private work directory -->

For measured cards supply `metric_id`, not a literal value. An activity chart uses
`kind: rank`, `layout: timeline` and `insights: activity`. Poster metrics use
`metric_id` and `label` only. Hand the original private `stats.json` to the renderer
unchanged. Only the deliberately synthetic fixture strips temporary machine paths
and its original checksum.
