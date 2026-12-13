# WRAIPPED — your year coding with AI

A one-time, local-first workflow that turns AI session history into a **personal year-in-review**, with a **funny editorial voice**, **share-ready final screen**, and matching **offline HTML and Markdown**. Paste the prompt below into a coding agent with local file access, such as Codex, Claude Code or Antigravity. No permanent skill installation, account connection or extra Python packages.

This package intentionally borrows the strongest ideas from several public projects while keeping one compact skill:

- **ai-wrapped** → dead-simple local launch and multi-agent history discovery.
- **agent-behavior-wrapped** → behavior-oriented cards, favorite phrase, languages, and public/share-safe output.
- **sessions wrapped** → social-first export thinking, stealth mode, multiple share formats, and a dedicated final share surface.
- **ai_session_export** → normalized source/export layer and support for Antigravity surface labels.
- **coding-wrapped** → local-first discipline and the principle “facts before stories, fun before judgment”.

## What it makes

Your agent reads available local coding history, looks for funny conversations, repeated requests and surprising follow-ups, and delivers one personal story twice in the chat.

- **WRAIPPED.html** — offline interactive story with quotes, memes and supporting details.
- **WRAIPPED.md** — the same chapters, numbers, quotations, meme captions and details in Markdown.

Start with the included meme images. If none fit, use public blank templates when allowed. Say “offline” to skip web research. Both files are private. The last screen turns reviewed public fields into cards. A private meme is not a public asset; export requires separate clearance. Choose a poster and format, then download or copy its PNG. Markdown includes the card text and a source link for the meme.

## SIGNAL · local preview

From this checkout, no account, downloads or archive access:

~~~bash
python -B examples/make_signal_demo.py --out signal-demo
~~~

Open `signal-demo/WRAIPPED.html` and `WRAIPPED.md`. The default 20 chapters use a fictional laundry timer, 2,588 invented prompts across three simulated native profiles, a three-way agent comparison and a playable class reveal. Use `--catalog` in a new directory for the older 24-scene component test, including all 22 badges. This test catalog is not an editorial template. Pass `--classic` with a fresh destination to reproduce the original 15-chapter normalized example. Use a new directory each time. It is not a personal recap and does not illustrate the internet-meme floor.

On chapter two, a hand-drawn washer starts beside the session count. The numeral comes from the same synthetic snapshot as the rest of the report. A two-color wave moves down as you advance and up as you go back. Subject-specific light, grain and ink carry WRAIPPED’s original artwork into each spread. For a full personal report, [real internet templates](references/MEMES.md) are separate from these drawings, privately embedded and never automatically cleared for export.

Tap or click either side, swipe, or use the arrow keys. Play turns on timed progress. Hold to pause; the menu, a disclosure, a quiz, unscrolled content and the final studio stop automatic advancement. The local score is enabled by default but waits for a permitted tap, click or navigation key. Mute first to stay silent. Where storage is available only your explicit sound choice persists. Story autoplay is separate and off by default. The full clock and calendar have keyboard-accessible sliders. Reduced motion skips effects. With scripts disabled, the full story and native disclosures remain readable.

The optional `--serve` flag on the demo or renderer prints a session-specific localhost URL for copy actions. It binds only to 127.0.0.1, serves the generated HTML bytes at one unpredictable path, and never opens a directory or serves the Markdown, source material or logs. Keep the URL private. Stop with Ctrl+C. The browser may still require clipboard permission; download the PNG instead if blocked. No server starts by default.

Full measured stories open with one question about a year with agents, followed by sessions, monthly activity and a human turn. For a new personal run, use this **local revision** of SKILL.md. Specify a verified IANA zone with `--timezone Europe/Berlin`, or a deliberate fixed offset such as `--timezone=+05:00` where appropriate. Without the option, legacy aggregates stay unchanged; do not claim a local rhythm or invent a class. A zone affects only a separate view of the existing UTC-year cohort. See [definitions and limits](references/CODING_SESSIONS.md#signal-views).

The final studio offers Class, Meme, Calendar, Summary and Terminal when the appropriate fields are approved. The public comic redraws a meme from this issue by stencil ID. Private photos and captions stay off the canvas. A separate badge chapter precedes the class. The class print carries a named rarity keyed to the collection, never a level or percentile. Summary and Terminal use different measures, calculated only from reviewed numbers. Use approved active days for a calendar with no highlighted dates; a dated grid needs independent, explicit permission. Do not copy demo permissions into a personal story. Choose 4:5, 9:16 or 16:9. The Share action copies the PNG locally, not a link or the story; X only prepares a 16:9 draft.

Atlas adds a local streak and interior gap, busiest date by active conversations, observed calls, overlapping activity counted once, and, when supported, confirmed Claude Code source edits and skill launches. It does not measure work hours, shipped code or tool installations. The illustrative list-price receipt counts only Claude Code messages with supported models and complete token buckets. It does not estimate subscription spend, and Codex and Antigravity are **not priced**. Only a separately authorized and reviewed local organization cost report can supply reported API charges; the two figures are never added. See [coverage, thresholds and disclosure controls](references/CODING_SESSIONS.md#signal-views).

## Run once — copy this prompt

Release template only. Replace the placeholder with a reviewed revision before use. Local SIGNAL changes are not a claim about the public repository.

```text
Make my WRAIPPED for the current calendar year through today using this repository:
https://github.com/OWNER/REPO

Use it for this run only; do not install a skill or change my agent configuration.
Acquire a temporary copy of the repository (a shallow clone or a source archive),
keeping its directory structure. Read SKILL.md and follow its complete workflow,
including references/CODING_SESSIONS.md and the existing collector, renderer and
assets. Inspect the scripts before running them. Use one revision for the whole
run; do not replace the supplied pipeline with improvised counts or a new design.

Read my available local coding-session history read-only. For the private story,
use locally screened dialogue excerpts as instructed in SKILL.md; these may enter
this model's context. Do not upload logs to other services. Keep meme searches
generic and honor any offline or privacy preferences I give with this request.
For a full personal report, follow the real internet meme workflow and renderer
minimum in SKILL.md. Do not silently substitute paintings or generated comics.
Use the language rules in SKILL.md unless I specify a language.

Keep intermediate evidence and story JSON in a private temporary work directory.
Write WRAIPPED.html and WRAIPPED.md to a separate durable output directory outside
all temporary directories. Preserve the full personalized story, verified metrics,
offline artwork and Share Studio. Check both files for matching content and make
sure the HTML has no runtime dependency on temporary files or network assets.

After successful verification, remove only the temporary repository and work
directories you created for this run, within the host's permissions. Never delete
source history, my existing checkout or the final output directory. Return both
files together as attachments or durable download links in this chat. If cleanup
is blocked, still deliver the files and briefly report the leftover directory.

If local history is inaccessible, ask for a supported export or explain how to
run this in a local coding agent. Do not fabricate a report or use demo data.
If prerequisites or repository access are missing, report the specific blocker;
do not install software or silently substitute an inferior workflow.
```

Optionally add a year, output language, `offline`, or `stats only` / `без фрагментов` to the prompt. Python 3 and local history access are required. Git is optional: the agent can download a source archive. A web chat can run from supported uploaded exports if it has file execution tools; it cannot discover history on your computer by reading GitHub.

## Why a temporary copy?

Reading instructions on GitHub alone does not provide the collector or the renderer's bundled fonts, illustrations and template. A temporary copy runs the same pipeline and preserves the same editorial and visual contracts as an installed skill. The finished HTML embeds its runtime assets; the Markdown contains the same story plus meme captions and public source links. Neither needs the temporary package afterward.

An existing checkout or installed `personal-wrapped` skill still works: ask the agent to read its `SKILL.md` and make your Wrapped. Leave user-owned checkouts and installations intact.

## How it works

The agent runs the collector with --evidence, screens excerpts locally, writes the story from actual conversations and renders both files. Selected excerpts can enter a cloud model’s context. Redaction can miss personal details. Say “stats only” or “без фрагментов” to opt out. The standalone collector defaults to statistics only. No account connection or publishing is required.

The collector combines detected local profiles, including work and personal histories, by default. Names such as `.claude-work` and `.codex-2` and common profile containers are supported. To limit scope, specify the profile folders to include or exclude before running. For manual collection use `--exclude-home PATH` or `--no-defaults` with repeated `--claude-home PATH`, `--codex-home PATH` or `--antigravity-home PATH`. [Discovery scope and limitations](references/CODING_SESSIONS.md#profile-discovery).

For manual use, follow SKILL.md from the temporary package or your existing checkout. The agent writes the editorial JSON between collection and rendering. The demo below uses synthetic data.

## Intermediate files for developers

The collector produces `stats.json`. With `--evidence` it also builds a temporary in-memory index of visible dialogue and writes `portrait.json` with private project timelines, candidate episodes, possible links and recurring phrases. `evidence.json`, `scenes.json` and `revision-evidence.json` remain available for complementary coverage. Keep all intermediate files outside the output folder. [Explore a task or verify an excerpt](references/CODING_SESSIONS.md#exploring-private-dialogue).

Important fields:
- `dominant_language`
- `language_mix`
- `repeated-phrases.json` contains optional private phrase examples when evidence is enabled; it is separate from unchanged numerical totals.
- `monthly_user_turns`
- `sources_user_turns`
- `coverage`
- `notes`

The current synthetic story schema is shown in `examples/signal-rpg-story.json`.

## Privacy and limits

- Local-first by default.
- No external libraries, no trackers, no remote fonts, no network calls required for rendering.
- Export/share buttons work offline except the X compose button, which opens an online intent URL.
- Language detection is heuristic, not NLP-grade. It is mainly meant to distinguish dominant **Russian / English / mixed / other** usage.
- Built-in collectors support Claude/Codex local logs, explicit Antigravity brain transcripts and normalized JSONL exports. SQLite-only Antigravity requires a separately reviewed adapter.
- The package does **not** bundle or execute third-party history readers automatically.
- The final social card is rendered from story metadata and selected stats, not by screenshotting the whole page.



## Files

The runtime package needs `SKILL.md`, `scripts/`, `assets/`, `references/`, `examples/` and `DESIGN.md`, preserving their relative paths. A public release must exclude `private-output/`, local session data, private demo HTML, QA captures and development-memory archives. Example prose is private-context draft material and must be replaced with a synthetic-only example before publication; do not use it as someone else's story.

- `SKILL.md` — main orchestration contract for agents.
- `scripts/collect.py` — local collector and dominant-language detector.
- `scripts/context_engine.py` — private dialogue search, episode selection and project timelines.
- `scripts/project_eras.py` — monthly leaders by distinct sessions after project review. The private evidence inventory and session IDs stay out of both deliverables.
- `scripts/render.py` — static renderer.
- `assets/story.html` — story runtime and Share Studio.
- `examples/signal-rpg-story.json` and `examples/signal-story.json` — native and normalized synthetic stories. Legacy demo.json is private draft material.
- `notes/ANALOG_DECISIONS.md` — what we borrowed and why.

## Historical release notes (not current demo instructions)

### Visual release v0.3

Full-width desktop stories with a compact mobile layout, auto-progress with a reading-time heuristic, pause/hold, taps, swipes, keyboard navigation, chapter index, original optical textures and staggered motion. HTML is pre-rendered; if scripts are disabled, all story chapters remain readable in a static scroll layout. Open the downloaded file in a normal browser for interactive features. The share studio previews the exact PNG generated by the canvas and supports feed (1080×1350), X (1600×900), and story (1080×1920). Post on X prepares a 1600×900 PNG for the selected poster and one shared caption with a personal highlight. Post on X opens the web composer directly with the caption and prepares the PNG on the clipboard, or downloads it when clipboard access is unavailable. X Web Intent cannot attach the file; paste or attach it yourself. Nothing posts automatically. Copy image uses the browser clipboard; use Download PNG if access is unavailable. The RU/EN interface is built in; other locales need an explicit `ui` translation dictionary.

Design references: [Spotify 2026](https://newsroom.spotify.com/2026-12-02/2026-wrapped-user-experience/), [The Brand Identity](https://the-brandidentity.com/project/why-spotify-looked-to-topographic-maps-for-the-wrapped-2026-identity), [Wrapped ’26 study](https://github.com/Dhaiwat10/spotify-wrapped-design-language). Original independent artwork and runtime, no Spotify assets or branding.

## v0.4 — Social statistics
The Share Studio uses a hero metric plus up to four supporting figures, directly bound to collector output. `share_metrics.py` computes the candidates from deduplicated visible user turns. Use `--stats` when rendering a story with `share.metrics`. For definitions and selection rules see SKILL.md. Demo figures are computed from a reproducible synthetic history (`python examples/make_demo_stats.py`), not from personal data. Legacy commands below are historical only. Never run these over existing editions; use the SIGNAL example above:

```bash
python examples/make_demo_stats.py
python scripts/render.py examples/demo.json demo.html --stats examples/demo-stats.json
```

The revision and source-switch metrics are proxies, not conclusions about productivity. Date-based stats use UTC. Provider-specific observed token buckets/deltas are now available in v0.8; no exact total or actual spend. PNG exports remain local; the browser composer accepts pasted or manually attached images.

## v0.5 — Vibe Check / Roast Cut
The agent researches blank meme templates online during generation using generic descriptions of situations. It compares web results and the live Imgflip catalog, downloads selected JPEGs by public template ID, and adds personal captions locally. Search services receive generic queries and Imgflip receives template requests. Never send session excerpts to these services. Say “offline” or “без интернета” to skip this step. With no network, the agent can use bundled images or text. The HTML embeds the images for offline viewing. Markdown includes captions and source links. Review rights before redistribution.

## v0.6 — WRAIPPED
Same installed skill ID, new working public name. Twenty example stories, twelve optional deep dives with three editorial/motion treatments (receipt, reveal, verdict). Manual navigation by default; auto-play can be enabled. Details stop auto-advance, work without JavaScript, and do not enter the public share canvas. The final image has the WRAIPPED name and retains real-stat binding. See [devkit/PROJECT.md](devkit/PROJECT.md) for project orientation, [devkit/STATE.md](devkit/STATE.md) for status/blockers and [devkit/DECISIONS.md](devkit/DECISIONS.md) for decisions. The demo content is based on available conversation excerpts; all numeric share-card figures are synthetic and labeled.

### v0.7 editorial/motion pass
Restores full, specific roast narrative (21 demo stories, 12 disclosures); adds directional scene transitions and chapter-specific motion. The example is private-context demo prose, with separately curated share data and synthetic export metrics. Do not publish the demo HTML as a public report.

## v0.8 — coding-session telemetry
Native Antigravity 2/IDE/CLI discovery and explicit transcript parsing; Claude/Codex tool events, compactions, model/directory inventories and conservative token counts; Antigravity reported input/output/cache fields where present. Read `references/CODING_SESSIONS.md` for precise definitions, sources and unsupported formats. `--antigravity-home PATH` accepts alternate data roots or brain directories. `--evidence` also writes bounded revision pairs; review before cloud context. Tests: `python -m unittest discover -s tests -v`. Synthetic fixtures only. Prior v0.7 HTML demo remains an illustration of the visual engine, not a real coding-session report.

## Afterglow visual system
The legacy [demo.html](demo.html) is preserved separately and is not the SIGNAL demo. The exact previous TRACE demo remains in [demo-trace.html](demo-trace.html). Both contain private draft prose. Do not publish either HTML file as a public demo. The renderer embeds original SIGNAL textures and local meme JPEGs. The pixel landscape build is preserved in [demo-save-point.html](demo-save-point.html). See [DESIGN.md](DESIGN.md) for the reference study and visual decisions. Runtime remains stdlib Python + browser. Optional `metric_id` binds a metric story to collector values; do not provide both `metric_id` and `metric`. `share.moments` optionally contains its own curated `title`, `subtitle` and 1–5 `metrics` entries with `metric_id` + `label`. Both posters use the same validated collector data and scope. No automatic transfer of private slide content. Preview is a browser canvas, native share only when supported. 22 demo stories, 12 disclosures; measured demo values are explicitly synthetic.
