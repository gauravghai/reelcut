---
name: copy-edit
description: Reel Studio style copier. Reverse-engineers the editing style of a reference reel (a video file or an Instagram/TikTok/YouTube link) frame by frame, saves it as the next numbered edit style (v3, v4, v5 ...) with a name the user picks and a one-line reminder, and builds the starter template that /edit-reel uses for every future reel in that style. Use when the user types /copy-edit, or drops a video and says copy this edit, save this style, reverse-engineer this reel, or "I want my reels edited like this".
---

# /copy-edit

The user drops a reference reel. You study how it's edited, save that as a new style label, and from then on
`/edit-reel` + raw + that label edits their footage the same way.

- `SKILL` = the folder this file is in. `KIT` = `python3 -I SKILL/../edit-reel/kit/reelkit.py`
- `STYLEKIT` = `node <copy_style_skill>/kit/style.mjs` (path from `KIT paths`). You use only its study commands
  (`init`, `reference`, `cuts`, `sheet`, `frames`, `colors`) and its `style-card.md` form; this skill does the rest.
- Plain words to the user, one line per step, no tool output.

## 0. Ready check

Run `KIT check`. `NOT READY` → run `bash <workspace>/setup.sh` yourself and re-check (same as `/edit-reel` step 0).
Higgsfield isn't needed here. Links need `yt-dlp` (`brew install yt-dlp`); if a download fails, ask them to save the
video and drag the file in.

## 1. Intake

- **Reference video:** required (file or link). If missing, ask for it and stop.
- **Which part:** default the first minute (the hook is the most edited part). "The part at 1:10" → `--from 1:10`.
- **Name:** if they already gave one ("save it as Ali style"), use it; otherwise you'll ask in step 5.
- Run `KIT style-next` → the label this style will get (`vN`). Tell them in one line: "Studying it now; it'll be saved
  as **vN**."

## 2. Study it like an editor

```bash
STYLEKIT init <styles>/_decode/<short-slug>
cd <styles>/_decode/<short-slug>
node style.mjs reference "<file or link>" [--from 1:10]
node style.mjs cuts
node style.mjs sheet
node style.mjs colors
```

Read every sheet tile in order, then get close on each signature move (`sheet --from a --to b --fps 12`,
`frames --at t`). Measure what `/edit-reel` needs to rebuild it, in numbers wherever you can:

| Area | What to pin down |
| --- | --- |
| **Layout** | Is the speaker full frame, split (which ratio, top or bottom), boxed, cut out over a background? Speaker screen time in %, and how long each speaker window lasts. Where the face sits. |
| **B-roll** | Share of runtime that is B-roll vs mock-ups/graphics vs speaker. Full-bleed or framed? Real footage, screenshots, AI imagery, stock? |
| **Pace** | Cuts per minute (`cuts`), average shot length, jump cuts on the speaker, punch-ins (scale, how often). |
| **Captions** | Word-by-word or phrase, how many words, font look, size as share of frame height, case, colour, box or outline, position, keyword highlight. |
| **Graphics** | Background (paper, gradient, dark), cards, frames, stickers, arrows, counters; palette (from `study/colors.json`) with which hex is background / text / accent. |
| **Motion** | Entrance/exit timings in seconds and eases; transitions (hard cut, whip, flash, zoom). |
| **Audio** | Music under the voice? SFX on cuts/pops (estimate from cut density when you can't tell)? |
| **Effects** | Moves that match the `effects` skill's list (read its SKILL.md table: orbit, spotlight, lean-in, backdrop-word, comment-box, split-headline …): name them, so `/edit-reel` can call that skill. |
| **Hook and ending** | What the first 2 seconds do; how it ends (CTA, comment keyword, loop). |
| **Thumbnail** | If the reel's cover is visible, its layout; otherwise "clean blueprint cover" (the default). |

Fonts: name the look and pick the closest free font (Inter, Outfit, Montserrat, Anton, Archivo Black, Playfair Display,
Instrument Serif …); say it's a close match.

## 3. Write the style

In `<styles>/_decode/<slug>/`:
1. `style-card.md`: fill the copy-style form with the measured numbers.
2. `recipe.md`: the **same headings as the v1/v2 recipes** (One line · Starter tools · Layouts table · The look ·
   Captions · Motion and rhythm · Audio · B-roll needs · Effects · Ending · Thumbnail). The **One line** is the
   reminder the user will see in the style list: what makes it recognisable, under 30 words.

## 4. Build its starter tools

1. Start from the closest saved style's `tools/` (`KIT styles`): v2's for B-roll-heavy edits with split windows, v1's
   for card/motion-graphics edits. Copy them to `<styles>/_decode/<slug>/tools/`.
2. Restyle `template.html`: palette as the CSS variables, fonts, caption block (size, box, position, word-by-word or
   phrase), speaker panel geometry, background, card look, entrances/exits and transitions. Replace the old style's
   signature pieces with this style's. Strip the example mock-ups down to 2–3 generic ones built in the new look.
3. Adjust `build.py` so its layouts and caption logic match (split ratio, speaker windows, punch-ins, SFX density),
   with a short demo table (10–15 s) at the top.
4. **New content only.** Nothing from the reference goes into the tools: no frames, logos, people, footage or lines
   from its script. Copy the look, not the video.

### Prove it (free)
Make a 10–15 s demo in `<styles>/_decode/<slug>/proof/` laid out like a reel folder: a placeholder speaker clip
(`ffmpeg -f lavfi -i color=c=0x777777:s=1080x1920:d=15 -f lavfi -i anullsrc -shortest ...` → `source/raw.mp4` and
`source/voice.wav`, then `KIT panel <proof> --y 400`), demo words in `study/raw/words.json`, the tools copied in,
`build.py` run. Snapshot 8 stills with `npx -y hyperframes@0.9.40 snapshot <proof>/edit --output <proof>/snaps --at ...`
(`HYPERFRAMES_SKIP_SKILLS=1 HYPERFRAMES_NO_TELEMETRY=1`) and compare them with a reference sheet: same palette, type
feel, layout, amount of air, caption look? Fix and snap again until someone who knows the reference would say the same
editor made it. Show the user the contact sheet with `SendUserFile`.

## 5. Name it and save it

1. If you don't have a name yet, ask with `AskUserQuestion`: "What should I call this style? It'll be saved as
   **vN**." Options: your suggestion from the look (e.g. "Bold yellow captions"), one alternative; they can type their
   own in Other.
2. Folder: `vN-<name-slug>`. Move `<styles>/_decode/<slug>` to `<styles>/vN-<name-slug>` (keep `study/` sheets for
   later, delete downloaded reference video files from it).
3. `KIT style-add vN vN-<name-slug> "<Name>" "<one line>"` → it appears in `edit-styles/README.md` and in `/edit-reel`.

## 6. Tell them

In 3–4 lines:
- **Saved as vN · Name**: the one line.
- What you rebuilt (the 2–3 signature moves) and anything you could only match closely.
- "Next time: `/edit-reel`, drop your raw video, paste the script and say **vN**."

A later `/copy-edit` always takes the next number (vN+1). Re-copying over an existing label only when the user asks
("update v4 with this reel"): then edit that folder and run `style-add` with the same label.
