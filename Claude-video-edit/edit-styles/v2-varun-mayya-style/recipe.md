# v2 · Varun Mayya style

**One line:** B-roll first: you only in short 50/50 split windows, full-screen B-roll and blueprint mock-ups the rest
of the time, small boxed captions on the seam, heavy SFX.

- **Starter tools:** `tools/` here: `build.py` (SPLIT, SHOTS, CAPS, PUNCH, SFX, MUSIC tables → `edit/index.html`),
  `template.html` (blueprint mock-up kit + every `<template id="ui-…">` + GSAP timeline), `prep_media.py` (cuts every
  B-roll video or still in SHOTS to `edit/assets/shots/shNN.mp4`, split or full size). They come from a finished 50 s
  reel: replace every table row and mock-up with this reel's; keep the mechanics.
- **Mock-up look:** `blueprint-style-card.md`.
- **Speaker media the tools expect:** `edit/assets/cam.mp4` (1080 x 960 + voice), `cam-full.mp4`, `voice.wav`, fonts. `KIT panel` makes all of them.

## Layouts

| Layout | When | What's on screen |
| --- | --- | --- |
| Split, 50/50 | Hook, section intros ("one / two / three"), personal lines | Top half: B-roll or mock-up. Bottom half: you, full width, head room above your hair |
| Full screen (1080 x 1920) | Everything else | B-roll cropped to full height, or a blueprint mock-up on full paper |
| 100 % speaker | Once or twice, a punchy line | You full frame with a punch-in |

- You are on screen ~25–30 % of the runtime, in windows of 1.5–4.5 s. The layout only changes on a cut.
- For "from THIS … to THIS" hooks: hold the split through "…from", cut to full-screen B-roll on "THIS".
- Never leave white bars: crop to the picture.

## B-roll and mock-ups

- A new shot every 1–2 s, slow push-ins and punch-ins.
- Real footage first (official media, page screenshots, free stock), then Higgsfield stills animated with
  `KIT kenburns`, then a few Higgsfield motion clips for the hook. Credit everything in `CREDITS.md`.
- When the script talks through an app, a list, a price or a flow, build a blueprint mock-up instead: white cards with
  selection boxes and a cursor drag, blue pills, typed text, counters.

## Captions

One track: small lower-case Inter 600 (42 px), white on a black rounded box, centred on the split line (y ≈ 929) in
both layouts, so full-screen mock-ups keep the band y 880–1010 clear. No big outlined titles.

## Audio

Pauses cut to ~0.12 s (`KIT jumpcut`), voice −16 LUFS, music bed ~0.15, heavy SFX: whooshes and clicks on cuts and UI
moments (about 60–80 in a 50 s reel; Higgsfield `search_sound_effects` or Mixkit).

## B-roll needs (what to collect first)

Lots: one visual per 1–2 s of script. For a 50 s reel plan ~25–30 shots: ~40 % mock-ups, ~40 % real/stock, ~20 %
Higgsfield (stills first; at most 3 motion clips, hook first).

## Thumbnail

The clean blueprint cover (`KIT thumb`): kicker pill, huge topic word in a selection box with a cursor, you cut out in
front, product/logo stickers with a white sticker edge, one dark chip.
