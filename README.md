<h1 align="center">WRAIPPED</h1>
<p align="center"><strong>Your year coding with AI, including the part where the agent was wrong.</strong></p>
<p align="center"><a href="#quick-start">Make yours</a> · <a href="#try-the-demo">Try the demo</a> · <a href="#privacy-and-coverage">Privacy</a></p>

https://github.com/user-attachments/assets/7de758e3-8e94-401b-b08b-48e64da84481

WRAIPPED turns local **Codex, Claude Code and Antigravity** sessions into a private
year in review. A Python collector counts what happened. Your coding agent reads
the exchanges behind those numbers and writes the story.

## What you get

- **WRAIPPED.html** plays offline. Move at your own pace, open the supporting exchanges or take the quiz. The story is readable without JavaScript.
- **WRAIPPED.md** keeps the same chapters, quotes, measurements and source notes in plain text.
- **Share Studio** makes separate PNGs in 4:5, 16:9 and 9:16. You choose what to export. Nothing posts automatically.

## Quick start

### 1. Run once with an AI coding agent

No permanent installation needed. Paste this into Codex, Claude Code, or
Antigravity (Python 3.11+ required), and optionally add a year, language,
`offline`, or `stats only`:

```text
Clone https://github.com/omdecku/wraipped into a temporary folder and follow
SKILL.md to make my WRAIPPED for this year. Read my local coding sessions
read-only, save WRAIPPED.html and WRAIPPED.md to a durable folder, and delete
the temporary folder when done.
```

### 2. Run through OpenAI Dots (ChatGPT subscription)

If your ChatGPT plan includes **Dots** with local file access enabled, you can
run WRAIPPED through your Dot instead of spending your direct Codex quota:

```text
Delegate this to a GPT-6.3 Astra subagent at maximum reasoning effort:
Clone https://github.com/omdecku/wraipped into a temporary folder and follow
SKILL.md to make my WRAIPPED for this year. Read my local coding sessions
read-only, save WRAIPPED.html and WRAIPPED.md to a durable folder, and delete
the temporary folder when done.
```

Local file access must be enabled on your Dot; otherwise upload a normalized
JSONL export or use Option 1.

### Install as a reusable skill

If you want WRAIPPED permanently available across agents:

```bash
npx skills add omdecku/wraipped -g
```

Manual fallback (no Node required):

```bash
git clone https://github.com/omdecku/wraipped.git ~/.agents/skills/wraipped
```

### Try the demo

From a local copy, run this single command. It uses only bundled synthetic data,
needs no third-party packages, and never opens a personal session.

```bash
python scripts/render.py examples/demo.json build/WRAIPPED.html --stats examples/demo-stats.json
```

Open `build/WRAIPPED.html` in your browser. The matching Markdown is in the
same folder. Use a fresh output folder if those filenames already exist.
The [example guide](examples/_template.md) explains the 17 scenes and how to
recompute the figures.

### The night the roof camera discovered an eclipse

![The agent calls a dark camera frame an eclipse. The developer identifies a pigeon. An expanded reply reveals that the pigeon moved.](docs/images/roast.webp)

### Switch between monthly totals and daily averages

![Fictional January through March activity: 1,650 messages across 135 sessions and 68 active days.](docs/images/activity.webp)

### Share a poster without sharing the whole story

![Share Studio with a synthetic summary, highlights, three aspect ratios and PNG download controls.](docs/images/studio.webp)

## Privacy and coverage

> [!IMPORTANT]
> The personal prompt lets a potentially cloud-hosted agent read screened
> excerpts. Redaction can miss details. Add **stats only** to keep dialogue
> out of the model. Add **offline** to skip web searches for memes. Offline
> image discovery does not make a cloud model local.

By default, the collector looks for supported profiles, which can include work
and personal sessions on the same machine. Specify the profiles to include or
exclude **before** running. History from web chats isn't inferred from a local
profile. Some Antigravity sessions require a normalized export. Missing records
stay missing; observed tokens are not a bill or a productivity score.

The finished HTML embeds its runtime assets. Meme discovery during a personal
run may send generic descriptions or template IDs to external services. No
third-party meme images are bundled. Review captions, numbers and image rights
before sharing. **Post on X** opens a composer; you still need to attach the PNG
and decide whether to post.

## Folder structure

```text
SKILL.md      One-time agent workflow
DESIGN.md     Scene layouts and reading order
assets/       Offline player, illustration sheets, fonts and licenses
examples/     Fictional projects, story and measured demo statistics
references/   Source definitions, dialogue checks and editorial rules
scripts/      Collector, renderer and optional developer utilities
tests/        Synthetic regression tests
docs/images/  Scripted screenshots of the fictional issue
```

## Contributing

Use invented records in anything you share, including bug reports. Run
`python -B -m unittest discover -s tests -q` and
`python -B examples/make_demo_stats.py --check` from the repository root.
For the optional browser checks, see [Reproducing the screenshots](docs/SCREENSHOTS.md).

## License

[MIT](LICENSE) for the original project. The bundled fonts retain their
[separate licenses](NOTICE.md). No rights to external meme templates or
third-party marks are granted.
