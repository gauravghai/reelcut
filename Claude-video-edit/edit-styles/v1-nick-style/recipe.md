# v1 · Nick style

**One line:** every visual is custom motion on blueprint drafting paper: rebuilt app screens on white cards, you in a
50/50 bottom panel, word-by-word captions with blue pills. Almost no stock B-roll.

- **Starter tools:** `tools/` here (`template.html` = blueprint kit + GSAP timeline, `build.py` = SCENES, PILLS,
  SHOTS, SFX tables → `edit/index.html`). They come from a finished 45 s reel, so the tables show real working values:
  replace every row with this reel's beats; keep the mechanics.
- **Style card:** `style-card.md` (palette, type, motion measured from the reference).
- **Speaker media the tools expect:** `edit/assets/cam-panel.mp4` (1080 x 960), `cam-full.mp4`, `voice.wav`, fonts. `KIT panel` makes all of them.

## Layouts

| Layout | When | What's on screen |
| --- | --- | --- |
| Split, 50/50 | Hook, section intros, personal lines | Top half: title, screen card, captions. Bottom half: you, full width (1080 x 960), 80–110 px of head room above your hair |
| Card ("big") | Walkthroughs and demos, most of the reel | One big animated card on paper, no speaker |
| Full frame | Hook moment or closing ask | You full screen |

Speaker on screen 30–40 % of the runtime at most, in and out a few times; the hook always starts on you.

## The look

- Drafting paper #EEEEED with a grid, ruler numbers down both edges, thin compass arcs.
- White square cards with a soft shadow. Each card and the speaker panel wear a blue (#2F99EF) design-tool selection
  box with 8 white handles. A cursor drags cards open from the bottom-left (0.42 s, ease-out).
- Rebuilt app UIs (chat windows, settings, typed prompts, file icons) instead of screen recordings where possible;
  real screenshots sit inside the cards when the script names a real product.
- Outfit lower case in ink #141318. Blue is the only accent; no emoji, no gradients.

## Captions

Word-by-word build captions from `study/raw/words.json`: 1–3 heavy dark words at a time, centred between the card and
the panel. The one word that matters per scene drops into a blue pill that grows from the centre (`PILLS` in build.py).

## Motion and rhythm

- Words fade in from a slight blur with a tiny rise; titles type on word by word.
- Hard cuts; nothing animates out. A new shot every 3–7 s, screens swapping inside the same card.
- Jump cuts on every sentence pause (`KIT jumpcut`), alternate 1.0 / 1.08 punch-in on speaker returns.

## Audio

Voice at −16 LUFS, music bed ~0.15, light SFX: a click on each card drop, a soft whoosh on layout changes.

## B-roll needs (what to collect first)

Mostly screenshots and rebuilt UIs. Per scene: the product's real screens (page screenshots), logos, 1–2 Higgsfield
stills for abstract ideas. Very few moving clips.

## Ending

A handwritten "comment" above a blue pill with the keyword ("comment **office**"), on you full screen or in the split.

## Thumbnail

The clean blueprint cover (`KIT thumb`): kicker pill, huge topic word in a selection box with a cursor, you cut out in
front, optional logo stickers, dark chip at the bottom.
