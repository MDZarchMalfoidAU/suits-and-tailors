# suits-and-tailors
Suits &amp; Tailors | An unofficial Harry Potter Malfoid AU fan comic. A seven-book reimagining of rivalry, romance, family loyalty and redemption, exploring the untold story of Dracaena Malfoy and the Boy Who Lived.


## Automated uploads

GitHub Pages uses GitHub Actions. Main-branch pushes validate and publish automatically; development pushes validate and create a preview artifact only.

- Comic pages: `comics/book-04/09-tempting-fate/001.webp` (Books 04–07).
- Character sheets: `gallery/characters/02-harry-potter/001.png`.
- Creature sheets: `gallery/creatures/04-basilisk/001.jpg`.
- Use the registered numbered lowercase folder names. Comic pages must still have numbered filenames (001.webp, 002.webp, etc.). Character and creature artwork may retain its original filename, including spaces, punctuation and Unicode. Gallery images are naturally sorted by filename (case-insensitive; e.g. Design 2 before Design 10). Non-image files inside gallery entry folders are ignored. PNG, JPEG, WebP, AVIF and GIF may be mixed; extensions are case-insensitive. No conversion or cropping.
- Use exact registered folder names below. New numbered folders are discovered automatically, with titles inferred from slugs; add metadata for custom titles. Duplicate numeric positions are rejected. Do not rename registered folders without updating metadata.
- Commit only publication-ready complete batches. Deleting files removes pages; registered entries remain as empty placeholders. Git does not store empty directories unless they contain a hidden placeholder.
- Local preview: `python scripts/generate_catalogue.py` then `python -m http.server 8000`. Never edit catalogue.json manually.

### Registered chapter folders

- `comics/book-04/01-before-the-yule-ball/` — Before the Yule Ball
- `comics/book-04/02-yule-ball/` — Yule Ball Dance and Moments in Between
- `comics/book-04/03-mirror-of-erised/` — Mirror of Erised (After the Dance)
- `comics/book-04/04-girl-talk/` — Girl Talk
- `comics/book-04/05-like-father-like-son/` — Like Father, Like Son
- `comics/book-04/06-task-2-prologue/` — Task 2 (Part 1/3 - Prologue)
- `comics/book-04/07-task-2-the-rescue/` — Task 2 (Part 2/3 - The Rescue)
- `comics/book-04/08-task-2-mission-accomplished/` — Task 2 (Part 3/3 - Mission Accomplished)
- `comics/book-04/09-tempting-fate/` — Tempting Fate
- `comics/book-05/01-conflicting-loyalties-his-trust/` — Conflicting Loyalties (Part 1/2 - His Trust)
- `comics/book-05/02-conflicting-loyalties-her-truth/` — Conflicting Loyalties (Part 2/2 - Her Truth)
- `comics/book-05/03-separate-ways/` — Separate Ways (Timelapse)
- `comics/book-05/04-girl-talk-ii-a-professional-courtesy/` — Girl Talk II: A Professional Courtesy
- `comics/book-05/05-meanwhile-with-the-boys/` — Meanwhile, With the Boys

### Registered gallery folders

- `gallery/characters/01-dracaena-malfoy/` — Dracaena Malfoy
- `gallery/characters/02-harry-potter/` — Harry Potter
- `gallery/characters/03-ron-weasley/` — Ron Weasley
- `gallery/characters/04-hermione-granger/` — Hermione Granger
- `gallery/characters/05-vincent-crabbe/` — Vincent Crabbe
- `gallery/characters/06-gregory-goyle/` — Gregory Goyle
- `gallery/characters/07-ginny-weasley/` — Ginny Weasley
- `gallery/characters/08-cho-chang/` — Cho Chang
- `gallery/characters/09-cedric-diggory/` — Cedric Diggory
- `gallery/characters/10-viktor-krum/` — Viktor Krum
- `gallery/characters/11-gabrielle-delacour/` — Gabrielle Delacour
- `gallery/characters/12-tom-riddle-voldemort/` — Tom Riddle / Voldemort
- `gallery/characters/13-dolores-umbridge/` — Dolores Umbridge
- `gallery/characters/14-filius-flitwick/` — Filius Flitwick
- `gallery/characters/15-aberforth-dumbledore/` — Aberforth Dumbledore
- `gallery/characters/16-poppy-pomfrey/` — Poppy Pomfrey
- `gallery/characters/17-rita-skeeter/` — Rita Skeeter
- `gallery/characters/18-lucius-malfoy/` — Lucius Malfoy
- `gallery/characters/19-narcissa-malfoy/` — Narcissa Malfoy
- `gallery/characters/20-sirius-black/` — Sirius Black
- `gallery/characters/21-dobby/` — Dobby
- `gallery/characters/22-neville-longbottom/` — Neville Longbottom
- `gallery/characters/23-arthur-weasley/` — Arthur Weasley
- `gallery/characters/24-molly-weasley/` — Molly Weasley
- `gallery/characters/25-luna-lovegood/` — Luna Lovegood
- `gallery/characters/26-argus-filch/` — Argus Filch
- `gallery/creatures/01-hippogriff/` — Hippogriff
- `gallery/creatures/02-merpeople/` — Merpeople
- `gallery/creatures/03-grindylow/` — Grindylow
- `gallery/creatures/04-basilisk/` — Basilisk
