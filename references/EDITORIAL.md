# Writing a recognizable year

## Fresh generation: from evidence to cards

1. **Collect fresh evidence, not old copy.** Use current, locally screened raw-dialogue leads and verified statistics. For a fresh run exclude prior recaps and recap-derived tasks from narrative evidence; never read earlier editions or their story JSON to imitate them. This document and its synthetic examples are the style contract. Keep evidence, identifiers and checks in the private work area.
2. **Choose scenes before themes.** For each candidate note one concrete object or line, the user's choice, what happened next, and why that turn is funny, surprising, or worth remembering. Check where the episode actually ended. Pick across projects and periods; don't make six cards from one frustration. Include a real win and make the assistant the target of one earned joke when supported. Repair generic scenes by looking for the missing detail in the evidence, not by adding punchlines to a vague summary.
3. **Build the [project timeline](#project-timeline) independently.** Freeze the session leaders before drafting their captions.
4. **Draft the visible side first, at the right density.** Short human headline; give a fast beat 1–3 sentences, and a substantial card a scene with a second turn or several concrete items. A metric gets its unit and a real observation or joke. Move archive caveats and counting mechanics to Sources and limitations or a disclosure, not the good parts of the story. Retain the unit or joke label needed to read the claim. Then write details that earn their click and run the gate below.

## Reader test

Before drafting a scene, answer two questions privately in the existing evidence map. What should the reader understand in one glance? Which specific moment could make them think “that is painfully familiar”, “did I really do that?” or “I still can’t believe we pulled that off”? Name the moment, not just “funny” or “surprising”. Never print the intended reaction or tell the reader how to feel.

Start where the reader was standing. What did they want to click, ship or stop seeing? What did they end up doing instead? Use their vocabulary and let the most ridiculous true detail land last. A short reversal often does more than a clever headline. Avoid stock memes in prose, forced slang and a second explanation of the joke. Leave a sincere win room to breathe.

Read the entire rendered card aloud, including every expanded section. A detail earns its place only if it changes the picture, makes the cost tangible or lands a second joke. Start with one or two sentences. If the meme already delivers the punchline, stop there. Cut a detail that only lists implementation steps, reports before/after counters or summarizes how the chat ended. Keep a technical term when it makes the joke sharper. For a narrative aside, pick the one number that makes the absurdity obvious. Keep necessary units, scope and comparisons on measured cards.

Keep verification status in the private evidence map. If the fix is unconfirmed, end on the last supported discovery or decision. Avoid implying success in the headline too. Never append boilerplate like “the chat contains no confirmation”. If the uncertainty itself matters, state it plainly in the speaker's voice. Preserve attribution for assistant-only observations and material limitations for statistics.

Synthetic example for rhythm only. “The change reduced the request count. A speedup has not been confirmed.” leaves the reader doing the work. If the trace supports it, try “You opened the menu in English. I loaded 42 more languages, just in case you changed your mind.” The unnecessary work is the joke. The speed after the change remains unknown.

### Headline test

Read the rubric and headline separately, then say the headline aloud. Would you use those words in a chat with a colleague without needing to unpack them? Prefer a concrete object, actual choice or consequence. If the meaning relies on decorative imagery, an unusual verb–noun pairing, or the rubric doing the explaining, rewrite in plain words. A plain, accurate label beats a forced hook. Humor can live in the scene, not in every title. On a list of selected quotes, never say “most frequent”, “top” or “on repeat” unless you counted it.

For a quote playlist, “Five lines you can hear a day in” fails: the metaphor obscures what the list contains and implies one day. “Five lines from your work chats” is clear when there are exactly five selected lines; use another title if the evidence calls for it. If the track names are invented, separate them visibly from the verbatim quotes. No fake rankings or quotations. Apply the test to every title and short subtitle during the final HTML read, not only to the tracks card.

## Project scene test

Before ranking funny quotes, map each sustained project to what the user wanted to build, the snag or choice, and the last verified result. Search the actual follow-up for a failed check, a rollback, an unexpected feature or a working shortcut. Give these scenes first pick across the deck, including awards and memes. If a candidate is just a booking, calendar field or wording preference, drop it unless it explains a concrete product decision. A project name pasted over a chat anecdote does not qualify. With sparse evidence, shorten the deck.

Write like a teammate who saw the diff. Start with the smallest recognizable detail. Try saying the line in a team chat. Cut meeting minutes, decorative dates in the setup, generic dev slang and the explanation after the joke. Keep the rubric short, e.g. “The roast” or “The roast · WRAIPPED” when that is the actual project. Keep one incident per roast, even in expanded desktop details. Connect the promise, the actual outcome and the user's comeback. If another incident is needed to explain the punchline, pick a stronger first scene.

Synthetic rhythm check, never reuse as evidence. “You discovered duplication during testing.” hides the joke. “I fixed double posting. You clicked once. The chat got three messages.” works only with proof of all three beats. A meme could carry the last beat instead of repeating it.

## Project timeline

Choose projects by distinct sessions before writing a single joke. The question is “Which projects had the most sessions that month?” The private inventory can be exhaustive. The slide is a short timeline of leaders.

1. With evidence enabled, reconcile all private `project-months.json` rows against `monthly_user_turns`. Months use UTC. Check identities from screened exchanges using the first and last turn references and project timelines. Record verified folder aliases in `<work>/evidence-map.json` under `calendar.groups` as a mapping from opaque project ID to a short reviewed name. Merge confirmed subfolders. Leave ambiguous roots and unrelated chats out. Record gaps privately. Never copy identifiers, paths or private session sets to stories or exports.
2. Run `python scripts/project_eras.py <work>`. It counts each source/session once per project and month across folders. The highest session count wins. Keep up to three joint leaders on a tie, ordered by prompts then name. Only combine adjacent months with the same sole leader, counting the union of sessions. Preserve gaps. Never substitute message counts, keyword frequency, inferred hours or editorial favorites. Without verified coverage omit the card.
3. Use rank with layout `eras`. Copy the result chronologically. Each item has `period` (localized month or range and exact session count), `label` (verified project name), and `value` (one short, playful line about that project's work in that period). Give tied projects their own markers. Keep at most five markers per slide, splitting longer timelines at period boundaries. A neutral title states the metric. No body, extra detail, overall storyline or implied progress. Check that the selected names, counts and dates match the script, and that every caption has evidence.
4. Keep names and periods above the shared line and descriptions below it. On phones use the same order down a vertical rail. Never make a caption span projects. Check matching Markdown and the smallest viewport.

## Full-period check

1. Map active months from the unchanged collector statistics before choosing material. Review screened leads month by month, including quieter early months. If the shortlist misses an active stretch, go back to dated primary exchanges there before deciding it has no usable story. Record gaps and exclusions privately.
2. Reconcile all active months against the [project timeline](#project-timeline), including quiet months. Only verified session leaders go on the timeline.
3. Use the same time range for cover research, recurring habits, quotes, highlights, awards, callbacks and statistics. Compare candidates from across the period for each category. Spread multi-example selections across periods where supported. Keep single scenes specific and explicitly scope shorter comparisons. Never extrapolate a recent pattern to the whole year.
4. Before export, compare the dated evidence behind the visible choices with the active months. If a supported half-year or quarter vanished, revise the selection. Check the timeline separately from the rest of the story. A full activity chart alone does not satisfy this check. For a short or patchy archive, use only documented periods. Never stretch dates or invent filler for missing months.

## Breadth and depth before layout

- **Look past the loudest cluster.** In a rich archive, look for at least three distinct projects or distinct features within one project, a small but telling fix, a reversal or contradiction, and a quiet win. Use these as search lanes, not mandatory titles. If you have four cards about the same bug or line, keep the strongest and use those slots for new material. A broad web-chat recap had broader inputs than a coding archive; outside conversations, memory, money, health and private life are not evidence unless the user supplied or authorized relevant sources. Don't fill gaps with guesses.
- **Plan 3–5 anchor cards when the archive supports them.** Give the viewer something real to read on the card itself: for example, 3–5 distinct specific items with a twist or context each, or two short beats that make a scene and its reversal work. A portrait needs more than an archetype: link two or more unrelated observations, the trade-off, and one honest exception. A timeline earns its space with concrete projects and decisions. A highlight does not need a second panel if the punchline lands quickly. Use a chart only where it beats telling the story plainly.
- **Steal the move, not the line.** Consider a phrase playlist with invented track subtitles (exact quotes, never fake play counts); a tiny visible change cut against a huge plan; two real choices that pull in opposite directions; a satirical forecast or award that calls back to an earlier scene; and a genuine win after the roast. A supplied old draft helps identify these patterns when revising the rules, never authenticates its dates, figures, quotes or inferred motives. Don't hand the old draft to the fresh writer. Search raw evidence for different material.
- **Roast choices, not diagnoses or vulnerabilities.** Sound like a sharp friend, not an HR report and not a pile of insults. Match the user's requested bite and language; profanity can land on a reversal but is never required. Build the joke from the scale mismatch, timing or the actual line. Give the assistant its share of the blame. Make the ending worth reading even without the jokes.


## Find the joke in the archive

For recurring habits, write a one-sentence observation supported by two independent scenes. Look for an honest exception, too. For a single incident stay with that exchange. Prefer a tiny decision, a repeated turn of phrase or an absurd change of scale over a personality label. Keep the person's own vocabulary. Narrow the claim to the period actually observed.

Start a running joke, complicate it midway, then let something the user really did change its meaning at the end. Use the user's preferred intensity. Swearing should land on a reversal. Cut routine insults, generic praise and explanations after the laugh.

### Cover as a year portrait

Before drafting the cover, bring together two or three choices from different projects, features or development stages in the screened evidence. What did this person keep doing even when the subject changed? Look for an unexpected connection or a contradiction a friend would tease them about. Check it against a counterexample. With sparse history, narrow the claim to the visible stretch or one project and use distinct decisions within it. Never invent life details or duration for scale.

Address the reader directly. Give the year a short, conversational headline. In the body, let a few quick, concrete details build to an affectionate punchline. Use everyday language someone outside the projects can follow. A verified number can set the rhythm if it helps. Save the funniest single bug, quote or technical incident for its own chapter.

## Build a varied issue

- Alternate exchanges, lists, measured graphics and short scenes. Each scene needs an object the reader can picture, a choice, and a consequence or open question. Move extra chronology and proof into the optional detail. Do not hide the main joke there.
- When supported, cover five editorial themes, a playlist of real lines with original track subtitles, obsessions, moments, contradictions between the brief and the build, playful awards, visual memes, an interpretation, the agent's own embarrassing mistake, an earned win, a comic forecast and a motto. Combine beats that share evidence. Do not force a financial or personal disclosure to fill a slot.
- A rank by frequency needs a defined count and corpus. Mark a curated chart as editorial. For a counted playlist distinguish whole turns, recurring substrings and normalized variants. Exclude pasted templates and prior recaps from personal voice. Label fictional numbers on the same screen. Keep them out of measured fields.
- Use a supplied example for rhythm and ambition. Material in a previous generated recap is secondhand. If used as a callback with permission, attribute it on the card. Do not present it as a verified event, exact user quote, financial balance or current condition.
- An interpretation needs a cost, a plausible alternative explanation and evidence that could change the reading. No diagnosis or invented motive. Give the assistant a specific failure with a consequence. Let the achievement survive the joke.
- End with a line the reader would send to a friend. Label invented mottos as editorial. Write an independent, share-safe punchline for the export, meaningful even without paths, identities, quotes or backstory.

## Name the scene, then surprise

Use a short section name to orient the reader and a headline only this person’s year could earn. Follow the [card playbook](../DESIGN.md#card-playbook). Give each story scene a short rubric directly above its headline in the content. The fixed player header carries only WRAIPPED branding; that is separate from editorial text. Keep the hook in the headline; do not restate the rubric. A private edit should not recopy the original issue's events or personal wording.

- **Your eras** — follow the [project timeline](#project-timeline). Use session leaders with one playful caption per project.
- For a personal portrait stick to observable habits and avoid clinical labels. Label invented statistics as jokes on the same screen and keep them off measured charts and share posters.

### Recurring sections

Keep these three visible rubrics in every personal story, translated for the reader. Give each a separate, personalized headline and a distinct job.

- **Worth celebrating** — show a choice the user made, a concrete change and why it matters. Credit only verified results. Catching a mistake or improving a brief counts even without a launch.
- **The roast** — let the assistant own a specific blunder in the first person. Use the user's response as the turn. If no error is documented, use affectionate satire about a real exchange.
- **Awards** — use rank with layout `awards`. Give playful titles with one concrete reason per award. Make the joke apparent. Prefer three different moments to seven generic titles.

Look for these three sections during the next fresh run. Include each when supported.

- **Obsessions** — use rank with layout `obsessions` and unweighted label/value pairs. Find the same request resurfacing in unrelated projects. Pair each habit with a telling example. Treat the list as editorial unless frequencies are measured.
- **Contradictions** — put the initial brief beside what the user later asked to add. Or compare two choices across projects. Keep both sides fair and avoid invented motives.
- **Tokenomics** — choose one surprising question. How much context came from cache? How long was the average response among records with usage? Pair a source-specific metric_id with its period, units and a comparison using compatible counters from the same snapshot. Verify the denominator and distinguish steps from replies. Never infer spend or treat cached reads as new text. Without token data use a documented quota story clearly marked as anecdotal or omit the section.

Optional angles for personal cards include the tiny request that grew into a project, a recurring problem finally retired, a decision the user reversed for good reason, or a quiet shortcut they kept using months later. Use these as search prompts, never as assumed events. Alternate a quick laugh, a richer story and a measured surprise. Give each anecdote one home, allowing a brief callback only when it changes the meaning.

Check all six before export. Keep the required labels in rubric and the personal hook in title. If privacy or missing evidence makes a required section impossible, record the gap privately and skip unsupported claims. Personal wildcard scenes must earn their place with a new payoff.

Use only the section name and optionally the actual project name in the rubric and matching menu label. Skip generic descriptors like “bot” or “landing page”. Verify dates privately. Mention timing in the story only if it changes the meaning. For a montage anchor each example by project or period. For aggregate cards show the relevant scope instead of a random date. Avoid private identifiers.

Aim for one setup and one turn in 2–3 short sentences, or a list of 2–4 short pairs. A supporting detail must add a different fact or consequence. For prose and memes, keep one short headline and one or two short paragraphs in a single reading column. Put the payoff on the face. Omit secondary stories and audit notes. Only offer a disclosure for a worthwhile follow-up. Check the card both closed and open. Remove repeated summaries and defensive commentary. Keep essential attribution next to the claim. Cut, merge or rewrite any card whose only appeal is that it happened.

Keep general archive and methodology caveats in Sources and limitations, not in the body of an editorial slide. Keep an on-card caveat only when it changes how the reader should interpret that particular figure or joke.

## Personal formats

Test these three ideas against the fresh shortlist. They are ways to tell stronger stories within the existing deck, not extra requirements. Give each selected format its own evidence and payoff. Prefer one strong treatment when two would reuse the same material. Localize rubrics. Use only supported card kinds and layouts.

- **Your archetype** — use a text card with `layout: "persona"` for the portrait. Invent a short, affectionate role name from choices in at least two unrelated contexts. Show a strength and the funny cost of that same strength. Keep it understandable outside the projects. Avoid clinical labels, canned personality types, invented percentiles and repetition of the cover. Keep the private portrait out of automatic share exports.
- **The iceberg** — use a rank card with three or four ordered items as an alternative to an obsessions list. Start with the visible goal, descend through increasingly specific decisions and end on the surprising detail only this user would recognize. Use depth labels and one concrete line per level. Depth is editorial, never a frequency ranking. Keep unrelated trivia out and never invent a chain of events.
- **Take a guess** — once at most, before the answer has appeared anywhere. Ask one answerable question about a surprising measured count. Use a rank card without layout and exactly three items labeled A, B, C or the first three uppercase Russian letters for a Russian edition. Give each a distinct plausible integer value in the same units. This triggers equal-width quiz choices. Put units in the question and a short invitation to guess and advance in body. Use neutral navigation labels. Follow immediately with a metric card bound to the exact `metric_id`, a clear unit, scope and one personal observation. Count both cards in the budget. Verify exactly one choice matches the original snapshot, keep guesses out of factual claims and exports, and check that title, menu and desktop details do not spoil the answer. Some desktop layouts expand details automatically. Do not promise clickable choices or scoring. If the answer already has a chapter, use it as the reveal. If the pair drags, keep only the metric.

For the other personal slots, consider a day told through three timestamped turns, a glossary of characteristic phrases, a project unexpectedly revived, or a tiny request that grew into a system. Verify continuity and never infer abandonment from silence. Space personal surprises between recurring sections. Keep the strongest closing callback.

## The front of the card is not an audit

Write the visible version first: a recognizable scene, something the reader can picture, then the turn that earns the laugh. Concision means cutting filler, not cutting the second beat that makes a story work. A metric gets its plain-language unit and one funny or surprising line, not an explanation of the collector. Keep dates on the project timeline. Move secondary definitions and evidence notes to sources or detail unless needed to understand the claim. Comedy is not mandatory on a sincere achievement, but every card needs a reason to exist. Put the hook on the front, not behind a click. Read every visible card aloud and cut any sentence whose only job is to explain how the report was made.

## Front-of-card gate before render

Apply the [project scene test](#project-scene-test) again. Count three separate meme setups with different images and payoffs, optionally four, subject to evidence and user preferences. Check the [recurring sections](#recurring-sections) and [personal formats](#personal-formats) first. Read just the visible headlines and copy in order, as a viewer who does not know the tools. Apply these tests to narrative cards. For the project timeline check monthly coverage instead.

- **Read the cover alone.** Can a stranger describe this person's recurring habit and get the joke? Would the portrait still hold if you removed the loudest episode? Rewrite if it depends on one incident, reads like a project inventory or fits anyone.
- **Read the last line alone.** Does it deliver the [intended reaction](#reader-test) or sound like a ticket update? Try deleting it. If the card lands better, keep it out. Repeat for the last visible detail and caption.
- **Would the reader recognize themselves, laugh at a forgotten moment, learn something surprising, feel proud or want to share it?** If none applies, rewrite, merge or cut. Judge a quiz and its answer together.
- **Understand it in one reading.** No methodology, progress-report language, or mini-disclaimer unless needed to interpret the number or the joke. Keep the labels of measured units plain. Do not remove the sources.
- **Would this look empty or feel familiar for the wrong reason?** On an anchor card the visible face contains a proper scene or several non-redundant details, not just a slogan plus a hidden disclosure. If it is thin, find another line, consequence or contrasting scene in the evidence; if there isn’t one, merge it or make it a deliberate quick beat. If the preceding card already made this point, cut or replace it.
- **Recognize this person.** If the line could go in anyone's recap, replace it with a real object, decision, exact short quote, project or counterexample. Don't invent the specific detail just to get a laugh.
- **Feel something before clicking.** Give the setup and turn on the front. For an explicit reveal, the front needs a specific intriguing question and the click earns the answer. A real win can be sincere. Cut repetition and do not pad to a target card count.
- **Tell the truth.** Match the speaker, number, outcome and scope to evidence. Keep satire labeled and an assistant's unverified outcome unverified. Correct, merge or drop failures before render, then check the rendered fronts again.

Synthetic calibration only; don't reuse these lines: an otherwise correct on-card text like “27 consecutive observation days across retained sessions, deduplicated and converted to UTC” fails. For a fictional archive in which a bot delivered a digest every day and was repeatedly asked to shorten it, “The digest arrived 27 days in a row. Even on weekends, you asked it to be shorter.” passes the front test; the exact reporting basis goes in Sources. A timeline called “Planning → Building → Shipping” fails even if the labels sound good. A fictional “March–April · Practice scheduler: you taught it to move a canceled practice instead of sending a second reminder.” passes if those months and that change have evidence.

## Read it twice

Read only the headlines in sequence. Cut generic names and duplicate punchlines. Then read every quote and outcome beside its source, including the end of the session. Check dates, speakers, intervening tasks and conflicting evidence. Apply the same scrutiny to the cover, details, captions and final callbacks. Never upgrade an assistant report into a confirmed result.

For a rich archive aim for five concrete scenes, three distinct project arcs, five original lines and three observations grounded in independent episodes. Prefer one surprising moment with a direct punchline. Do not pair distant events into a progress narrative. These targets do not justify padding. Only the owner can judge recognition, surprise and willingness to share.
