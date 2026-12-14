# Writing a recognizable year

## Fresh generation: from evidence to cards

1. **Collect fresh evidence, not old copy.** Use current, locally screened raw-dialogue leads and verified statistics. For a fresh run exclude prior recaps and recap-derived tasks from narrative evidence; never read earlier editions or their story JSON to imitate them. This document and its synthetic examples are the style contract. Keep evidence, identifiers and checks in the private work area.
2. **Choose scenes before themes.** For each candidate note one concrete object or line, the user's choice, what happened next, and why that turn is funny, surprising, or worth remembering. Check where the episode actually ended. Pick across projects and periods; don't make six cards from one frustration. Include a real win and make the assistant the target of one earned joke when supported. Repair generic scenes by looking for the missing detail in the evidence, not by adding punchlines to a vague summary.
3. **Build the [project timeline](#project-timeline) independently.** Freeze the session leaders before drafting their captions.
4. **Draft the visible side first, at the right density.** Short human headline; give a fast beat 1–3 sentences, and a substantial card a scene with a second turn or several concrete items. A metric gets its unit and a real observation or joke. Move archive caveats and counting mechanics to Sources and limitations or a disclosure, not the good parts of the story. Retain the unit or joke label needed to read the claim. Then write details that earn their click and run the gate below.

## Reader test

Before drafting a scene, answer two questions privately in the existing evidence map. What should the reader understand in one glance? Which specific moment could make them think “ох, жиза”, “я реально так сделал?” or “вот это мы тогда вытащили”? Name the moment, not just “funny” or “surprising”. Never print the intended reaction or tell the reader how to feel.

Start where the reader was standing. What did they want to click, ship or stop seeing? What did they end up doing instead? Use their vocabulary and let the most ridiculous true detail land last. A short reversal often does more than a clever headline. Avoid stock memes in prose, forced slang and a second explanation of the joke. Leave a sincere win room to breathe.

Read the entire rendered card aloud, including every expanded section. A detail earns its place only if it changes the picture, makes the cost tangible or lands a second joke. Start with one or two sentences. If the meme already delivers the punchline, stop there. Cut a detail that only lists implementation steps, reports before/after counters or summarizes how the chat ended. Keep a technical term when it makes the joke sharper. For a narrative aside, pick the one number that makes the absurdity obvious. Keep necessary units, scope and comparisons on measured cards.

Keep verification status in the private evidence map. If the fix is unconfirmed, end on the last supported discovery or decision. Avoid implying success in the headline too. Never append boilerplate like “подтверждения в переписке нет”. If the uncertainty itself matters, state it plainly in the speaker's voice. Preserve attribution for assistant-only observations and material limitations for statistics.

Synthetic example for rhythm only. “После оптимизации число запросов сократилось. Подтверждения ускорения нет” leaves the reader doing the work. If the trace supports it, try “Ты открыл меню на английском. Я заодно загрузил переводы ещё на 42 языка. Вдруг передумаешь.” The unnecessary work is the joke. The speed after the change remains unknown.

### Current language, not a slang quota

Use current slang and turns of phrase where they sharpen the joke, make an idea clearer or let the reader hear their own voice. Start with the person's recent, screened, self-written messages and the language their community actually uses now. Exclude pasted prompts, generated text and quotations from that voice sample. Match the audience and language of this issue. If there is no trustworthy signal, choose ordinary conversational wording rather than guessing what is trending.

Keep the expression in the narrator's own sentence. Never modernize a verbatim quote, change a number, imply a speaker used a word they didn't, or treat a joke as evidence. Use slang sparingly. Cut stale meme lines, office jargon, performative English and attempts to sound like a teenager. There is no required word list. If the line improves when the slang is removed, remove it. Private expressions are not examples for public fixtures, captions or posters.

A few natural Russian moves: «на репите» when counting repeats, «прокачал» in a playful question, «что в топе?» to open a ranking. If the term adds no rhythm, use the literal verb. No stacked slang, no trendy insult assigned to the reader, and no made-up quote. A measured page can have a voice without inventing a scene.

### Headline test

Read the rubric and headline separately, then say the headline aloud. Would you use those words in a chat with a colleague without needing to unpack them? Prefer a concrete object, actual choice or consequence. If the meaning relies on decorative imagery, an unusual verb–noun pairing, or the rubric doing the explaining, rewrite in plain words. A plain, accurate label beats a forced hook. Humor can live in the scene, not in every title. On a list of selected quotes, never say “most frequent”, “top” or “on repeat” unless you counted it.

For a Russian quote playlist, «Пять реплик, по которым слышно день» fails: the metaphor obscures what the list contains and implies one day. «Пять фраз из рабочих чатов» is clear when there are exactly five selected lines; use another title if the evidence calls for it. If the track names are invented, separate them visibly from the verbatim quotes. No fake rankings or quotations. Apply the test to every title and short subtitle during the final HTML read, not only to the tracks card.

## Project scene test

Before ranking funny quotes, map each sustained project to what the user wanted to build, the snag or choice, and the last verified result. Search the actual follow-up for a failed check, a rollback, an unexpected feature or a working shortcut. Give these scenes first pick across the deck, including the earned win and memes. If a candidate is just a booking, calendar field or wording preference, drop it unless it explains a concrete product decision. A project name pasted over a chat anecdote does not qualify. With sparse evidence, shorten the deck.

Write like a teammate who saw the diff. Start with the smallest recognizable detail. Try saying the line in a team chat. Cut meeting minutes, decorative dates in the setup, generic dev slang and the explanation after the joke. Keep the rubric short, e.g. “Прожарка” or “Прожарка · WRAIPPED” when that is the actual project. Keep one incident per roast, even in expanded desktop details. Connect the promise, the actual outcome and the user's comeback. If another incident is needed to explain the punchline, pick a stronger first scene.

Synthetic rhythm check, never reuse as evidence. “В ходе тестирования ты обнаружил дублирование” hides the joke. “Я починил двойную отправку. Ты нажал один раз. В чат пришло три сообщения.” works only with proof of all three beats. A meme could carry the last beat instead of repeating it.

## Project timeline

Choose projects by distinct sessions before writing a single joke. The question is “Which projects had the most sessions that month?” The private inventory can be exhaustive. The slide is a short timeline of leaders.

1. With evidence enabled, reconcile all private `project-months.json` rows against `monthly_user_turns`. Months use UTC. Check identities from screened exchanges using the first and last turn references and project timelines. Record verified folder aliases in `<work>/evidence-map.json` under `calendar.groups` as a mapping from opaque project ID to a short reviewed name. Merge confirmed subfolders. Leave ambiguous roots and unrelated chats out. Record gaps privately. Never copy identifiers, paths or private session sets to stories or exports.
2. Run `python scripts/project_eras.py <work>`. It counts each source/session once per project and month across folders. The highest session count wins. Keep up to three joint leaders on a tie, ordered by prompts then name. Only combine adjacent months with the same sole leader, counting the union of sessions. Preserve gaps. Never substitute message counts, keyword frequency, inferred hours or editorial favorites. Without verified coverage omit the card.
3. Use rank with layout `eras`. Copy the result chronologically. Each item has `period` (localized month or range and exact session count), `label` (verified project name), and `value` (one short, playful line about that project's work in that period). Give tied projects their own markers. Keep period and project together, then explain the project below its marker. Chronological shapes and colours distinguish neighbours; they do not imply ranking or session volume. Keep at most five markers per slide, splitting longer timelines at period boundaries. A neutral title states the metric. No body, extra detail, overall storyline or implied progress. Check that the selected names, counts and dates match the script, and that every caption has evidence.
4. Keep names and periods above the shared line and descriptions below it. On phones use the same order down a vertical rail. Never make a caption span projects. Check matching Markdown and the smallest viewport.

## Full-period check

1. Map active months from the unchanged collector statistics before choosing material. Review screened leads month by month, including quieter early months. If the shortlist misses an active stretch, go back to dated primary exchanges there before deciding it has no usable story. Record gaps and exclusions privately.
2. Reconcile all active months against the [project timeline](#project-timeline), including quiet months. Only verified session leaders go on the timeline.
3. Use the same time range for cover research, recurring habits, quotes, highlights, badge eligibility, callbacks and statistics. Compare candidates from across the period for each category. Spread multi-example selections across periods where supported. Keep single scenes specific and explicitly scope shorter comparisons. Never extrapolate a recent pattern to the whole year.
4. Before export, compare the dated evidence behind the visible choices with the active months. If a supported half-year or quarter vanished, revise the selection. Check the timeline separately from the rest of the story. A full activity chart alone does not satisfy this check. For a short or patchy archive, use only documented periods. Never stretch dates or invent filler for missing months.

## Breadth and depth before layout

- **Look past the loudest cluster.** In a rich archive, look for at least three distinct projects or distinct features within one project, a small but telling fix, a reversal or contradiction, and a quiet win. Use these as search lanes, not mandatory titles. If you have four cards about the same bug or line, keep the strongest and use those slots for new material. A broad web-chat recap had broader inputs than a coding archive; outside conversations, memory, money, health and private life are not evidence unless the user supplied or authorized relevant sources. Don't fill gaps with guesses.
- **Plan 3–5 anchor cards when the archive supports them.** Give the viewer something real to read on the card itself: for example, 3–5 distinct specific items with a twist or context each, or two short beats that make a scene and its reversal work. A portrait needs more than an archetype: link two or more unrelated observations, the trade-off, and one honest exception. A timeline earns its space with concrete projects and decisions. A highlight does not need a second panel if the punchline lands quickly. Use a chart only where it beats telling the story plainly.
- **Steal the move, not the line.** The launch brief favored a phrase playlist with invented track subtitles (exact quotes, never fake play counts); a tiny visible change cut against a huge plan; two real choices that pull in opposite directions; a satirical forecast that calls back to an earlier scene; and a genuine win after the roast. A supplied old draft helps identify these patterns when revising the rules, never authenticates its dates, figures, quotes or inferred motives. Don't hand the old draft to the fresh writer. Search raw evidence for different material.
- **Roast choices, not diagnoses or vulnerabilities.** Sound like a sharp friend, not an HR report and not a pile of insults. Match the user's requested bite and language; profanity can land on a reversal but is never required. Build the joke from the scale mismatch, timing or the actual line. Give the assistant its share of the blame. Make the ending worth reading even without the jokes.


## Find the joke in the archive

For recurring habits, write a one-sentence observation supported by two independent scenes. Look for an honest exception, too. For a single incident stay with that exchange. Prefer a tiny decision, a repeated turn of phrase or an absurd change of scale over a personality label. Keep the person's own vocabulary. Narrow the claim to the period actually observed.

Start a running joke, complicate it midway, then let something the user really did change its meaning at the end. Use the user's preferred intensity. Swearing should land on a reversal. Cut routine insults, generic praise and explanations after the laugh.

### Cover as a year portrait

Start the issue with a single question an outsider can understand: what happened over a year spent talking to agents? The full Russian lockup uses «Кто кого прокачал за год: ты агентов или они тебя?». This is a hook, not a population statistic, a testimonial or a claim of learning by the model. Never stack a list of unrelated findings under it.

Keep the evidence exercise for the *story*: compare choices the person made in two projects, look for a contradiction and check a counterexample. Save the funniest bug and the strangest quote for their own chapter. When the evidence is sparse, narrow the later claims; do not inflate duration.

## Build a varied issue

- Alternate exchanges, lists, measured graphics and short scenes. Each scene needs an object the reader can picture, a choice, and a consequence or open question. Move extra chronology and proof into the optional detail. Do not hide the main joke there.
- When supported, cover five editorial themes, a playlist of real lines with original track subtitles, a verified phrase selection, moments, a verified skills ranking, a measured badge collection, visual memes, an interpretation, the agent's own embarrassing mistake, an earned win, a comic forecast and a motto. Combine beats that share evidence. Do not force a financial or personal disclosure to fill a slot.
- A rank by frequency needs a defined count and corpus. Mark a curated chart as editorial. For a counted playlist distinguish whole turns, recurring substrings and normalized variants. Exclude pasted templates and prior recaps from personal voice. Label fictional numbers on the same screen. Keep them out of measured fields.
- Use a supplied example for rhythm and ambition. Material in a previous generated recap is secondhand. If used as a callback with permission, attribute it on the card. Do not present it as a verified event, exact user quote, financial balance or current condition.
- An interpretation needs a cost, a plausible alternative explanation and evidence that could change the reading. No diagnosis or invented motive. Give the assistant a specific failure with a consequence. Let the achievement survive the joke.
- End with a line the reader would send to a friend. Label invented mottos as editorial. Write an independent, share-safe punchline for the export, meaningful even without paths, identities, quotes or backstory.

## Name the scene, then surprise

The first issue used a short, recognizable section name to orient the reader and a headline only this user's year could earn. Follow the [card playbook](../DESIGN.md#card-playbook). Give each story scene a short rubric directly above its headline in the content. The fixed player header carries only WRAIPPED branding; that is separate from editorial text. Keep the hook in the headline; do not restate the rubric. A private edit should not recopy the original issue's events or personal wording.

- **Твои эры** — follow the [project timeline](#project-timeline). Use session leaders with one playful caption per project.
- For a personal portrait stick to observable habits and avoid clinical labels. Label invented statistics as jokes on the same screen and keep them off measured charts and share posters.

### Recurring sections

Keep the first two human beats in every supported personal story. One can live in a clearly named disclosure under its project. In a full native issue give the earned collection its own page.

- **Чем стоит гордиться** — show a choice the user made, a concrete change and why it matters. Credit only verified results. Catching a mistake or improving a brief counts even without a launch.
- **Прожарка** — let the assistant own a specific blunder in the first person. Use the user's response as the turn. If no error is documented, use affectionate satire about a real exchange.
- **Твои бейджи** — a single measured gallery before the personal role. Do not supplement it with “Награды”, nominations or a second trophy board.

Look for these two sections during the next fresh run. Include each when supported.

- **Коронные фразы** — replace the retired obsessions chapter. A playlist is not a frequency ranking. Review up to six safe, distinct whole user turns from this snapshot’s private phrase-candidates.json. Set top-level phrase_picks to their 1-based row numbers only, never to invented labels or counts. Skip service commands, boilerplate, pasted text, secrets and near-duplicates. Pick one version of a catchphrase; its count never includes other variants. No prior issue as evidence for a new run. Omit an unsupported ranking. Never add its text to share or captions.
- **Твои скиллы** — reserve the former contradictions slot for a verified private `toolkit` only. Keep distinct skills, sources, calls/reads and top names together. Do not copy the ranking to public cards.

Do not add a separate “Токеномика” section or technical cache/methodology `detail` disclosures onto `price` or other measured `insights` slides; the `price` slide already shows the API receipt cleanly, and token/cache accounting caveats belong in Sources.

Optional angles for personal cards include the tiny request that grew into a project, a recurring problem finally retired, a decision the user reversed for good reason, or a quiet shortcut they kept using months later. Use these as search prompts, never as assumed events. Alternate a quick laugh, a richer story and a measured surprise. Give each anecdote one home, allowing a brief callback only when it changes the meaning.

Check all six before export. Keep the required labels in rubric and the personal hook in title. If privacy or missing evidence makes a required section impossible, record the gap privately and skip unsupported claims. Personal wildcard scenes must earn their place with a new payoff.

Use only the section name and optionally the actual project name in the rubric and matching menu label. Skip generic descriptors like “бот” or “лендинг”. Verify dates privately. Mention timing in the story only if it changes the meaning. For a montage anchor each example by project or period. For aggregate cards show the relevant scope instead of a random date. Avoid private identifiers.

Aim for one setup and one turn in 2–3 short sentences, or a list of 2–4 short pairs. A supporting detail must add a different fact or consequence. For prose and memes, keep one short headline and one or two short paragraphs in a single reading column. Put the payoff on the face. Omit secondary stories and audit notes. Only offer a disclosure for a worthwhile follow-up. Check the card both closed and open. Remove repeated summaries and defensive commentary. Keep essential attribution next to the claim. Cut, merge or rewrite any card whose only appeal is that it happened.

Keep general archive and methodology caveats in Sources and limitations, not in the body of an editorial slide. Keep an on-card caveat only when it changes how the reader should interpret that particular figure or joke.

## Personal formats

Test these three ideas against the fresh shortlist. They are ways to tell stronger stories within the existing deck, not extra requirements. Give each selected format its own evidence and payoff. Prefer one strong treatment when two would reuse the same material. Localize rubrics. Use only supported card kinds and layouts.

- **Твой архетип**: use the measured `insights: "class"` chapter when eligible. Select one [curated portrait](ARCHETYPES.md) by a repeated choice in unrelated contexts. Personalise the private body with a strength and the funny cost of that same strength. Never invent a separate persona, clinical diagnosis or percentile. Do not repeat the cover or export the private body.
- **Айсберг года** — use a rank card with three or four ordered items as an alternative to an obsessions list. Start with the visible goal, descend through increasingly specific decisions and end on the surprising detail only this user would recognize. Use depth labels and one concrete line per level. Depth is editorial, never a frequency ranking. Keep unrelated trivia out and never invent a chain of events.
- **Угадай себя** — once at most, before the answer has appeared anywhere. Ask one answerable question about a surprising measured count. Use a rank card with layout quiz and exactly three items labeled А, Б, В in Russian or A, B, C otherwise. Give each a distinct plausible integer value in the same units. This triggers equal-width quiz choices. Put units in the question and a short invitation to guess and advance in body. Use neutral navigation labels. Follow immediately with a metric card bound to the exact `metric_id`, a clear unit, scope and one supported comparison. Count both cards in the budget. Verify exactly one choice matches the original snapshot, keep guesses out of factual claims and exports, and check that title, menu and desktop details do not spoil the answer. All details start collapsed. Clicking a choice reveals the verified count locally; no score is persisted. Without JavaScript the following metric still gives the answer. If the answer already has a chapter, use it as the reveal. If the pair drags, keep only the metric.

For the other personal slots, consider a day told through three timestamped turns, a glossary of characteristic phrases, a project unexpectedly revived, or a tiny request that grew into a system. Verify continuity and never infer abandonment from silence. Space personal surprises between recurring sections. Keep the strongest closing callback.

## The front of the card is not an audit

Write the visible version first: a recognizable scene, something the reader can picture, then the turn that earns the laugh. Concision means cutting filler, not cutting the second beat that makes a story work. A metric gets its plain-language unit and one funny or surprising line, not an explanation of the collector. Keep dates on the project timeline. Move secondary definitions and evidence notes to sources or detail unless needed to understand the claim. Comedy is not mandatory on a sincere achievement, but every card needs a reason to exist. Put the hook on the front, not behind a click. Read every visible card aloud and cut any sentence whose only job is to explain how the report was made.

## Front-of-card gate before render

Apply the [project scene test](#project-scene-test) again. Count three separate meme setups with different images and payoffs, optionally four, subject to evidence and user preferences. Check the [recurring sections](#recurring-sections) and [personal formats](#personal-formats) first. Read just the visible headlines and copy in order, as a viewer who does not know the tools. Apply these tests to narrative cards. For the project timeline check monthly coverage instead.

- **Read the cover alone.** Can a stranger answer the opening question in their own way? Keep it broad and about the year with agents. Cut the second line of explanation, numbers, private incidents and claims about what everyone does.
- **Read the cut, not only the chapters.** In a full issue use `composition: rhythm`. At most 20 screens, including cover, questions, answer and studio. Start with one opening question, session meadow, activity, then a human turn in that exact order. Save an admission by the narrator, a surprise and an earned callback for the story. Leave room for Твой ритм and Календарь from the verified series. Give the busiest date its own beat. Compare sessions to prompts, mention the other peak when they differ. Include observed calls, named commands, the deduplicated activity clock and a qualified API figure when supported. Give verified skills their own ranking, not a reveal or a narrative attachment; show verified Claude Code additions and removals side by side under the prompt rate when there is no artifacts page. State the edit count, including repeat edits. No terminal disclosure, net delta or guessed totals. With two or three agents use one share-of-messages comparison. Pair a surprising contrast with it if supported; never declare a winner in performance, spending or intelligence.
- **Test the rhythm aloud.** A character scene can set up a number; two numbers can contradict each other; a private meme can pay off both. Vary the gap and weight. No third consecutive measured chapter or fixed story/metric alternation. Move the extra playlist or a secondary technical receipt into a related disclosure before removing a distinct moment. Reserve the badge gallery for its own scene. Do not "complete" unsupported chapters from a fixture. A reprint must identify the retained period and the actual granularity, including missing series and thresholds, in both outputs.
- **Read chapter two without the animation.** Is the count exact, its unit clear, and the short comparison true of these measurements? Put the verified session count in `metric_id` via `layout: cycle` and keep any personal turn on a story slide. The computer meadow is art, not a topic or evidence. Never lift a punchline from the fixture or an old episode.
- **Read the last line alone.** Does it deliver the [intended reaction](#reader-test) or sound like a ticket update? Try deleting it. If the card lands better, keep it out. Repeat for the last visible detail and caption.
- **Would the reader recognize themselves, laugh at a forgotten moment, learn something surprising, feel proud or want to share it?** If none applies, rewrite, merge or cut. Judge a quiz and its answer together.
- **Understand it in one reading.** No methodology, progress-report language, or mini-disclaimer unless needed to interpret the number or the joke. Keep the labels of measured units plain. Do not remove the sources.
- **Would this look empty or feel familiar for the wrong reason?** On an anchor card the visible face contains a proper scene or several non-redundant details, not just a slogan plus a hidden disclosure. If it is thin, find another line, consequence or contrasting scene in the evidence; if there isn’t one, merge it or make it a deliberate quick beat. If the preceding card already made this point, cut or replace it.
- **Recognize this person.** If the line could go in anyone's recap, replace it with a real object, decision, exact short quote, project or counterexample. Don't invent the specific detail just to get a laugh.
- **Feel something before clicking.** Give the setup and turn on the front. For an explicit reveal, the front needs a specific intriguing question and the click earns the answer. A real win can be sincere. Cut repetition and do not pad to a target card count.
- **Tell the truth.** Match the speaker, number, outcome and scope to evidence. Keep satire labeled and an assistant's unverified outcome unverified. Correct, merge or drop failures before render, then check the rendered fronts again.

Synthetic calibration only; don't reuse these lines: an otherwise correct on-card text like “27 consecutive observation days across retained sessions, deduplicated and converted to UTC” fails. For a fictional archive in which a bot delivered a digest every day and was repeatedly asked to shorten it, “27 дней подряд приходил дайджест. Даже в выходные ему просили покороче” passes the front test; the exact reporting basis goes in Sources. A timeline called “Planning → Building → Shipping” fails even if the labels sound good. A fictional “Март–апрель · Бот для расписания: научил его переносить отменённую тренировку, а не слать второе напоминание” passes if those months and that change have evidence.

## Read it twice

Read only the headlines in sequence. Cut generic names and duplicate punchlines. Then verify every quote and every outcome **separately** against its source: a real opening quote never verifies what happened at the end of the episode. For final candidate stories, batch-fetch opening and closing turns via `collect.py --evidence --explore edges --refs <id1,id2,...>` instead of dumping full transcripts, and confirm the actual resolution independently. Check dates, speakers, intervening tasks and conflicting evidence. Apply the same scrutiny to the cover, details, captions and final callbacks. Never upgrade an assistant report into a confirmed result.

For a rich archive aim for five concrete scenes, three distinct project arcs, five original lines and three observations grounded in independent episodes. Prefer one surprising moment with a direct punchline. Do not pair distant events into a progress narrative. These targets do not justify padding. Only the owner can judge recognition, surprise and willingness to share.

## Visual meme review

Follow [the private template checklist](MEMES.md) for blank sources, local captions and the offline preflight. For each of three candidate scenes, name what happens, what the picture adds that words alone cannot, and the reaction it earns. Verify the actual embedded photo; neither the meadow nor the archival prints count. Keep source credit in both files. The private story and public PNG have independent clearance.

Choose the observed scene before searching for its matching real internet meme. The image should carry the joke even with a short caption; try reading it without the picture. If the photo can be swapped with a completely different photo and the joke stays the same, pick a sharper scene or template. Don't replace failed image picks with paintings, generated art or home-made comics. Check the distinct embedded real pictures and captions offline, with the floor from SKILL.md, before marking a new report ready.

### Two writing modes
- **Measured pages** answer a single question. Sessions: how much fits into a conversation? Activity: did the busiest month also have the highest daily rate? Rhythm: what part of the day stands out? Calendar: how many days carried messages, and where was the strongest stretch? Agents: did the most-used agent also have the longest chain? Use the best supported contrast. Never assert a streak, leader, tie-break or gap you cannot verify. Keep scope, exact units, inequality signs and denominators where they matter.
- **Secondary facts.** Prefer one measured contrast beside the headline figure to a prose recap of a graph. Keep value, unit, date and denominator together. Use verified fields, never digits extracted from a paragraph. A different prompt peak needs a full date, not just a month. Do not duplicate the main number, add a badge or invent a second record.
- **Read the denominator.** Peak-hour and midnight–04:59 totals are local hourly bins across the entire retained period, not one calendar date, averages or a sleep pattern. Name both agents in a gap; a tie does not need a value. Keep the tool rate tied to covered native prompts, not sessions. Describe overlap as time that a naïve sum would add, never as a personal wait or savings.
- **No private punchline on a chart.** A generic line may change with the clock: «Кофе ещё думает.» at dawn or «Ещё пять минут.» late at night. No neighbours, invented sleep schedules, domestic scenes attributed to the reader or borrowed dialogue. Save that voice for personal stories and private memes. Put the clock before the calendar; a real story or reaction can sit between them. Place the matched comparison before the chain record when both exist. Keep the ending personal.
- **Cold read the front with details closed.** Remove explanations of local time, arcs, points, data sources and calculation methods from all on-stage text. Move essential methodology to Sources or Markdown instead. Keep information that changes the meaning (e.g. estimate, partial scope, measured unit). If only a period survived, name that period rather than faking a peak. A private PNG or a previous demo is not evidence for new numbers.

### The collection, the role, the callback
The earned badge collection is a separate, navigable chapter, never a drawer in the class. A badge lock is missing evidence, not a judgment. In a full native issue include one board before the role. If necessary, let a secondary receipt live under a related number. Do not break the fixed opening or the cap of twenty.

Follow [ARCHETYPES.md](ARCHETYPES.md) for all new personal issues. A class needs verified eligibility; the agent chooses a recurring habit, its exact label and matching family, not a new nickname. The 12 `scripts/archetypes.py:ROLES` are stats-only and legacy fallbacks. Select `share.echo` independently by the story's reversal, never by the role. No private captions, personal justifications or secondary art paths in public fields. The same plate backs the slide and print. Rarity changes only the finish and surrounding flares, never the silhouette; do not add XP or a population ranking.

For the final meme trace the original action back to an exact cue in the issue. Two incompatible buttons must remain two competing buttons; a side-eye must remain a side-eye. Change the art and wording before export, never the setup. A graphic connected to a different joke is not an acceptable fallback. Verify the approved English redraw against the selected chapter and withhold the photo unless clearance was independent and explicit.
