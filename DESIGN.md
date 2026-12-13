# WRAIPPED / Afterglow

Use the soft, grainy light from SIGNAL. A scan of the active year, number or symbol draws a colored trail behind it. Keep prose and actual measurements sharp. Reveal a meme image first, with its caption in normal flow directly below. Put source links in the sources menu. See the [synthetic example](examples/demo.json) and [offline preview instructions](README.md#try-the-demo).

## Card playbook

Choose the composition from the evidence before writing. Each scene has one question, one main visual and one reading path. In the viewer chrome, keep the compact WRAIPPED wordmark at the top left opposite the controls, unchanged between scenes. Put the mint section rubric inside the content block, directly above its headline with a compact gap; align it to the same reading edge. The cover keeps its own large lockup. The final picker has one “Share cards” heading by its controls, not in the chrome. Keep the same reading order on phones, without JavaScript and in print. Aim for 1–3 words, preferably under 22 characters. Omit a project suffix if it pushes the label beyond two lines on a phone. Keep navigation labels safe for quiz reveals.

| Scene and input | Reading order and content budget | Motion and compact behavior |
|---|---|---|
| Cover · cover | Year, wordmark, short portrait and one observation | One entrance for the lockup. Stack above the portrait on narrow screens. |
| Activity · rank / timeline / insights activity | Total, peak, monthly series. One short sentence about coverage. | Total settles, chart switches units in place. Keep controls and legend reachable. |
| Project eras · rank / eras | Month, session count and project above the rail. One short caption below. | Stagger markers in time order. Stack vertically below 1000 px. |
| Quiz · rank with three lettered integer options | Question, one hint, equally sized options. Follow with the measured answer. | Show options simultaneously. No ordinal or correct-answer emphasis. |
| Tokenomics, streak, short prompts, quiz answer · metric | One bound value, unit, scope and one comparison or line. Group long integers. | Count or light trail where legible. Keep the final numeral stable above mobile copy. |
| Tracks · rank / tracks | Three to five literal lines. Pair each with a short invented track name directly below. | Stagger pairs together. Keep natural word wrapping. |
| Awards · rank / awards | One title, three equal nominations with one reason each. No summary of the rules. | Stagger rows. Trophy beside the list, small beside the mobile title. |
| Obsessions, glossary or iceberg · rank / obsessions | Three short labels with one example each. Order by depth for an iceberg. Use weights only for justified magnitudes. | Reveal examples in order. Weighted items use meters. Label-only items use the typographic layout. |
| Rankings and duels · rank / default or duel | Reserve default podium for a real first place. Use duel for short comparable pairs. | Cascade rows. Move long anecdotes to prose. |
| Incident, win, contradiction, roast · text | One column, short headline, one or two short paragraphs. Put a second discovery behind a disclosure. | Headline then body. Keep details closed initially. |
| Standalone or inline meme · text / meme or text with meme | Setup, image, caption. One short exchange at most. Keep any follow-up optional. | Reveal image before captions. Put image below the setup on phones. |
| Archetype, forecast, finale · text / persona, forecast or poster | Short role or prediction and one grounded callback. Mark invention in the copy. | Art comes into focus beside the copy and moves above it on mobile. |
| Quote or motto · quote | One short quote with attribution or an explicitly invented motto. | Preserve the illustration and one readable text block. |
| Share · share | Single heading, controls, poster. Keep all private story data out of exports. | Preview above actions on mobile. No timed exit. |

Use the existing directional slide transition. Keep the header stationary. Stagger related rows as units within the first second. With reduced motion or scripts disabled, show complete text and final values without waiting for animation. Verify the actual rendered deck at 320×680, 390×844, 1024×700 and a wide desktop. Shorten wording and remove repeated facts before shrinking type. Allow natural scrolling for long disclosures and dense data. Never clip a quote, legend or control to pass a height check.

### Afterglow metric accent
Use the original large, warm italic number and soft colored light trail on one or two measured highlights. The numeral is the data, not a second navigation index. Reserve compact, unnumbered rubrics for distinct editorial beats; the story headline carries the joke. Preserve normal desktop and mobile layouts, static readability and reduced motion. No screenshot is included as an asset.

### Project timeline

Use the [session leaders](references/EDITORIAL.md#project-timeline) from the reviewed monthly inventory. Keep up to five stops on one shared rail. Align project names above the markers and captions on a common baseline below. Keep the road illustration subdued. No connecting story, exhaustive directory list or paragraph of context. On phones show period, count, name and caption per stop. Legacy calendar-only records remain readable.

### Share cards
One small left-aligned heading names the final screen near the controls; on phones it immediately precedes the preview. On desktop keep the picker and actions together on the left and the poster preview to the right; on narrow screens put the preview below the heading and the actions below the preview. The global navigation remains. Keep branding *inside* the preview/export: no second WRAIPPED / year headline outside it. The short GitHub credit is a muted line in the bottom-right corner of the PNG, below the last content row, in every variant and aspect ratio. All existing variants, ratios and actions stay available.

### Current cover
Keep the SIGNAL year above WRAIPPED. with a mint AI and the final period. Set both lines in upright Arial 950, rotate the group −5°, and size the lower line at 43.75% of the year. At 390×844 the original and restored groups measure 228×116 CSS pixels before rotation.

## Artwork and acceptance

The three SIGNAL fields come from [the optional generator](scripts/generate_signal_art.py). Four more pieces define the archive: a terminal landscape and three four-panel illustration sheets. The player crops individual scenes in CSS. The cover and posters share a stacked wordmark. Keep numbers, titles and quotes as real text.

Check the first five scenes at both wide and compact sizes. Ask readers which incident they remember, how they would find its source, and whether the timing lets them finish the joke. Test plain HTML with scripts disabled as well as manual and automatic playback. Preserve readable story text and native disclosures when browser features are unavailable.

Design references include [reflow](https://www.w3.org/WAI/WCAG22/Understanding/reflow.html) and [target size](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html). Spot checks do not establish accessibility conformance.
