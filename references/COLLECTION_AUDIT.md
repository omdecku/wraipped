# Native collection audit · 2026-12-13

Scope: every input and aggregate in [wrapped-for-claude's scanner](https://github.com/DogukanK/wrapped-for-claude/blob/0d3fe2214b5e1ab0b264d9e39517c3d75887d5c3/scan.go), its browser analysis, and WRAIPPED's Claude Code / Codex / Antigravity adapters. Reference commit: `0d3fe2214b5e1ab0b264d9e39517c3d75887d5c3`. Source was downloaded as text and never executed. No dependency or service was installed.

## Input coverage

| Reference input / practice | WRAIPPED implementation | Other agents / limits |
|---|---|---|
| Claude `projects/**/*.jsonl` | Foreground dialogue, tools and usage; bounded multi-profile discovery | Codex `sessions` and `archived_sessions`; Antigravity native `brain/*/.system_generated/logs` |
| Prompt `history.jsonl` survives transcript loss | New `supplementary_coverage` records history row counts, distinct session IDs and UTC dates | Same for Codex's different `ts`/`session_id` schema. No supported Antigravity equivalent. History is not silently added to transcript prompt totals. |
| Daily `stats-cache.json` | New separate application daily messages/session/tool cache with cache date | Message totals can include more than human prompts. Never sum with canonical user turns. No corresponding supported native cache for the other agents. |
| Claude Desktop session index | New bounded desktop index inventory; distinct session starts, lifetime completed turns, missing turn-count coverage | Does not fabricate timestamps for individual turns. Codex has a separate session index plus SQLite history. |
| Cowork transcripts and index | New native transcript discovery in the known account/org/local-task layout; separate index summary | Uses the same Claude parser and deduplication. No scan of unrelated application storage. |
| Lifetime application counters | New allowlisted numeric Claude startup/queue/skill/plugin counters | Kept outside annual usage. Unknown or absent counters stay absent. No invented provider equivalents. |
| Configured schedules | Claude task folders and desktop task lists; Codex automation file counts | Configuration presence is not execution or annual creation. Existing verified tool-result schedule creations remain separate. |
| Source status and coverage | Canonical file inventory, source ranges, issues, plus new supplementary surface statuses | All three sources distinguish missing/error/unsupported. Codex store errors and unsupported/partial supplementary surfaces produce CLI notices. |
| New storage layouts | New Codex `thread_history_1.sqlite` with paired `state_*.sqlite` metadata | Covers projected histories whose former rollout path no longer exists. SQLite-only profiles are discoverable. |
| WAL / concurrent writers | New private copy of DB + WAL, stability checks, read-only queries, two bounded attempts | No `immutable=1` on live databases: that would silently miss WAL commits. Never write/checkpoint/migrate the original. |
| Overlapping evidence | Existing message/tool dedup plus new three-way event/response/projected message matching and one-to-one JSONL/SQLite matching | Partial overlaps retain unmatched prompts. Exact-time mirrors consume their match; genuine repeated prompts survive. Tool call IDs remain stable across stores. |
| Native Antigravity index / binary data | New summary DB last-user-input dates and missing-log-directory counts; binary `.pb` inventory status | Index step counts are not user prompts. Unsupported binary conversations are reported, not speculatively decoded. Full native JSONL remains preferred over compact logs. |
| Automatic Downloads ZIP detection / claude.ai exports | Deliberately not adopted | Coding-agent collection does not inspect arbitrary Downloads or import personal web chats automatically. Explicit normalized exports remain supported. |

## Reference statistic mapping

The columns describe parser capability, not a promise that every local file contains that field. Per-agent omission means not observed/unsupported, not zero. Source adapters retain foreground user cohorts; Antigravity's explicit model-step counters can include child work and are labeled accordingly.

| Reference field(s) | Claude Code | Codex | Antigravity |
|---|---|---|---|
| Session start, prompts, date range, first date, projects | Native foreground records; reviewed project hints | JSONL + new SQLite typed messages; metadata directory hints | Explicit user records; directory hints only when supplied in supported data |
| Calendar, active dates, streaks, gaps | Actual prompt timestamps in explicit local zone | Same, including recovered SQLite dates | Same. No interpolating between index start/end timestamps. |
| Daily session/tool counts | Distinct matched sessions and calls per date | Same | Same |
| Session source provenance (`src`) and application surface (`app`) | Transcript provenance; known entrypoint allowlist; supplementary index provenance | Metadata plus JSONL/SQLite source provenance | Explicit known surface when present; not inferred from arbitrary labels |
| Tools / tool ranking | Stable IDs; coarse safe categories | Stable IDs across raw and projected command/edit/MCP/search/image/collaboration items | Explicit step/index call arrays; known categories and both MCP naming conventions |
| Models / model ranking | Explicit allowed observed model IDs | Per-turn JSONL labels; current metadata model is not backdated onto old SQLite turns | Explicit IDs; added actually observed Gemini 4 tags. Unknown models create diagnostic counts, never disappear silently. |
| Input/output/cache token buckets | Deduped message usage; separate cache write/read fields | Conservative monotonic deltas, no first-baseline or year-crossing guess | Explicit input/output/cache-read step counters; no character estimates |
| API list-price equivalent / usage per model | Verified scoped rates with explicit cache TTL; not a bill | No invented price/bill from SQLite thread totals or incomplete deltas | No invented price/bill from model labels or partial counters |
| Autopilot chain | Calls bounded by canonical prompts | Same, including projected history | Same |
| Active minutes, longest turn/session | Positive observed gaps up to ten minutes, stops and prompt boundaries | Same | Same |
| Cross-session activity | Interval union and separately measured overlap; stronger than a simple sum | Same | Same |
| Thinking timer | Explicit scalar duration only | Unavailable in supported schemas | Unavailable in supported schemas. Hidden reasoning is never decoded to estimate duration. |
| Subagents | Explicit launch tools | Launch tools / child metadata / projected started-child cues, conservative dedup | Explicit subagent tools |
| Plan sessions, interruptions, compactions | Explicit mode/event records | Explicit JSONL mode/events; SQLite interrupted turns and compaction items where available | No corresponding supported structured events; remain unavailable |
| Commands | Fixed program/subcommand allowlist, no arguments | Same; projected terminal commands supported. Arbitrary JavaScript orchestration is not executed or guessed into nested shell commands. | Same |
| Added/removed lines, created files | Successful structured results; Atlas separately requires source-file effect evidence | Successful complete patch envelopes or supported conventional projected diffs; display-oriented/unknown diffs excluded | Explicit successful deltas only; tool names alone do not prove an edit |
| Pull requests (`PRs`) | New deduped explicit `pr-link` records | No unsupported inference from a `gh` command attempt | No unsupported inference from a tool attempt |
| Pasted images | Canonical prompt-linked image blocks | Raw/projected image blocks, near-mirror dedup | Explicit user image blocks / attachments |
| Search count | Search tool categories, plus new deduped server `web_search_requests` counter | Explicit web-search tool items | Explicit search tool calls |
| Effort | Per-response recorded labels | Per-turn recorded JSONL labels; not guessed for old SQLite turns | Unavailable unless a supported structured format is added |
| Skills / skill runs | Native calls; Atlas verifies activation receipts separately | Explicit calls and supported skill-file reads | Explicit calls and supported skill-file reads |
| Plugins | Observed qualified skill namespaces; separate lifetime config counters | No claim that MCP calls prove an installed plugin | No claim that MCP calls prove an installed plugin |
| Configured routines versus created schedules | Separate current config counts and verified creation results | Separate configured automation counts | No supported equivalent; absent |
| Desktop sessions, completed turns, side sessions, Cowork | Index summaries and real Cowork logs; index counts not merged with prompts | Typed history and foreground/child store coverage | Conversation index stays separate from typed logs |
| Startup / queued prompts | Separate application lifetime counters | No reliable corresponding counter in supported source | No reliable corresponding counter in supported source |
| Companion name / hatch day (`buddy`) | Deliberately omitted | Not a coding activity metric | Not a coding activity metric |
| Source coverage rows | File counts, parsed records, ranges, issues, auxiliary-source status | Also SQLite foreground/child/unknown counts and projected item types | Also native index and unsupported binary inventory |

## Integration and remaining limits

### Follow-up origin audit · 2026-12-14

The earlier storage-coverage checks did not establish personal origin. The bounded corrected edition contained 238 Codex threads / 1,680 accepted prompts, all with `source=vscode`; independent metadata inspection found 202 `thread_source=user` and 36 `thread_source=automation`. Those 36 automatic threads account for 51 accepted prompts and must leave the personal denominator. Of 199 threads whose accepted prompts were only in SQLite, 163 are explicitly user-origin and 36 automatic; another 39 user threads are shared with JSONL and counted once. The previously reported “187 recovered personal sessions” was only the net difference 238−51 from an older headline, not an identified cohort, and is superseded.

Independent checks matched all 1,680 frozen prompt fingerprints to source records. Available client IDs, exact content/time across thread IDs and complete ordered dialog sequences did not establish duplicate threads. Repeated local item IDs with different content/time are not a basis for global deduplication. Optional `thread_source`/`originator` now reach both source adapters, including interrupted records and JSONL mirrors; synthetic tests cover these boundaries. This does not certify every historical snapshot or full application history. Private receipts: `_local/experiments/codex-cohort-audit-20261214/`. The owner requested a separate next-session audit of all saved collections against current Codex, Claude Code and Antigravity sources.

- `collect.py` still creates one new sealed snapshot. Evidence on/off must produce identical statistics. Existing publications are never resealed or silently rewritten.
- Native SQLite feeds the same human-prompt, tool, calendar and Atlas gates as native JSONL. It is not a second independently summed dataset. Reasoning and hooks are excluded by typed SQL selection; tool output bodies and search result payloads are removed before entering the telemetry adapter.
- Source metadata classifies child threads before user prompts are counted. Missing metadata is reported, not assumed foreground.
- Human role prompts beginning with `You are` / `You have` are no longer blanket-filtered as system instructions. Structured injected contexts and known automation prefixes remain excluded.
- Calendar gaps are now labeled as gaps **in records**. A zero in a supported observation array remains an observed zero, not proof of complete history or personal inactivity.
- SQLite projections do not contain all original token events, historical per-turn models/effort, or complete edit results. Available JSONL telemetry is retained. Missing operands are not reconstructed from cumulative thread totals, rendered diffs, wall-clock session spans or text length.
- Unknown SQLite schema, unavailable metadata, unstable snapshots and unsupported binary formats are explicit coverage limitations. Linked/reparse-point histories are still skipped; no credential reads, account login, arbitrary path following or dependency installs.
- Full-file Antigravity logs can themselves be incomplete. Their presence does not establish lifetime completeness. Index-only activity is a lead for an explicitly reviewed adapter/export, not permission to invent prompt counts.

Private reproduction, fresh snapshots, independent verification and complete test logs are under `experiments/calendar-audit-20261213/`; they are not public distribution inputs.
