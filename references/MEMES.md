# Internet memes: private scene review

Read this when selecting or validating memes. The design illustrations, including
the washer, are not internet memes. The synthetic demo uses its project-owned
comic. Do not copy the demo dialogue, invented metrics, or sharing switches into a
personal run.

1. Find the scene first in screened raw evidence. A cold reader should get the
   setup in one glance. Try reading it without the picture: the reaction or
   juxtaposition should lose something. One setup, one payoff; don't use the
   caption to explain an unrelated photo. Spread three different images across
   a rich deck, or fewer if only fewer fit. Never recycle jokes from old decks.
2. Start offline with the four inspected blanks below. The key goes in
   `meme.template`; keep the original image, write the caption locally. Drake
   and Two Buttons each take two captions. The other keys take one.

   | Key | Use only if this reaction fits | Source |
   | --- | --- | --- |
   | `buttons` | Two genuinely competing choices | [Two Buttons](https://imgflip.com/memetemplate/Two-Buttons) |
   | `charlie` | Actually got lost connecting too many pieces | [Pepe Silvia](https://imgflip.com/memetemplate/90258762/conspiracy-theory) |
   | `drake` | A real reject/accept contrast | [Drake Hotline Bling](https://imgflip.com/memetemplate/Drake-Hotline-Bling) |
   | `puppet` | An awkward reaction or a fact someone tried to ignore | [Monkey Puppet](https://imgflip.com/memetemplate/Monkey-Puppet) |

3. If none fit and network is allowed, search for generic visual reactions, not
   private details. Verify the blank template page and ID; then
   `python scripts/fetch_memes.py --ids <ID> --out <work>/memes`. This gets only
   the public JPEG and saves its matching `<key>.source.json` receipt. View the actual file and
   match it to the template, then use `meme.template: imgflip_<ID>` and the
   actual public template `meme.name`. Do not invent a receipt, re-encode or crop
   its downloaded file on disk. A matching original already supplied by the
   user can use the offline key if its bytes match a catalog pin. For another
   user-supplied image, confirm its source and find its canonical template; do
   not relabel an unverified source to force the minimum.
4. The standard private render uses `--min-internet-memes 2`. It counts actual
   embeds of pinned or fetched JPEGs with matching local provenance. A reused
   ID or byte hash cannot contribute again. Placeholders, remote images,
   original drawings and unrelated JPEGs renamed as known files do not meet
   the check. It cannot recognize a joke or spot re-encoded copies under new
   provider IDs. Check that the *pictures* are different; do not lower the
   floor until you've tried another evidence-backed scene or source. When
   evidence or offline access genuinely cannot support the floor, explain
   the reduced count; honor an explicit no-memes request. Inspect every final
   image and caption at desktop and 320 px offline.
5. The generated pair credits the source; that's not a license. Imgflip's
   [API docs](https://imgflip.com/api) describe a user-uploaded catalog, not a
   rights registry. Keep the report and these template files private. No
   uploads, caption API, telemetry, repository inclusion or external sharing.
   The renderer's existing `share.meme.cleared` path requires **separate
   approval and permission to redistribute that exact asset and caption**.
   Leave it unset for normal private reports. Source receipts are hash/URL
   integrity records, not signatures or legal clearance.

### Edition-linked English redraw
Choose an exact `share.echo` ID from [the 12 public comics](ARCHETYPES.md#the-12-public-comics) after considering the whole issue. Match an observed setup and reversal, independent of the portrait or private meme template. A stencil is two fixed English lines and a Canvas 2D redraw, never a photo, URL, filename or copied private caption. Without an explicit choice the old `pick_echo` lookup uses a supported chapter or nothing. Markdown credits a matching chapter only when it exists. A separately cleared `share.meme` keeps its own public captions and the flip control. These comics are not private internet-meme photos and never count towards that requirement.
