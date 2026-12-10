---
name: edit-reel
description: Reel Studio editor. Turns a raw talking-head video the user filmed, plus its script, an edit style label (v1, v2 or any saved vN) and a short brief, into a finished, edited 1080x1920 reel and a clean thumbnail. Collects and generates B-roll first (free sources, then cost-optimised Higgsfield models if connected), then jump-cuts, captions, lays out and renders the edit in the saved style with HyperFrames, then picks the best frame for the cover. Use when the user types /edit-reel, or drops a raw video and asks to edit it "in v1 / v2 / vN", or asks for a reel edit or a reel thumbnail.
---

# /edit-reel

The user drops a **raw video**, names an **edit style** (v1, v2, v3 …), pastes the **script**, and adds a crisp brief.
You do the rest end to end: B-roll, edit, render, thumbnail. Don't stop for approval except where this file says so.

- `SKILL` = the folder this file is in. `KIT` = `python3 -I SKILL/kit/reelkit.py`
- Everything is stored in the workspace's `Claude-video-edit/` folder (`KIT paths` prints the exact paths):
  `edit-styles/` (saved styles), `reels/` (one folder per reel), `asset-library/`, `settings.json`.
- The user is usually a creator, not a coder. One plain line per step ("Cutting the pauses out now"), no jargon,
  never paste tool output at them.

## 0. Ready check (every run, takes a second)

1. Run `KIT check`.
   - `NOT READY`: run `bash <workspace>/setup.sh` yourself (it unzips and installs the two helper skills, the whisper
     model and the Python bits). For a MISSING tool it can't install (Homebrew needs the user's password), tell them the
     one command to paste in Terminal, then re-check. Don't continue until it says `READY`.
2. Higgsfield (B-roll and thumbnail upscales). If `settings.json` says `higgsfield: connected`, go on. If it says
   `skipped`, go on without it. If it's `not asked yet`:
   - Try a free Higgsfield call (`balance`). If it answers, run `KIT settings higgsfield=connected` and say so in a line.
   - If the tool isn't there or needs sign-in, ask once with `AskUserQuestion`:
     "Connect Higgsfield for AI B-roll? (recommended)" → **Connect Higgsfield (recommended)** / **Skip, edit without it**.
     Connect: tell them to add the Higgsfield connector in Claude (Settings → Connectors, search "Higgsfield", sign in),
     then say "done"; stop until they do, re-test, save `connected`. Skip: `KIT settings higgsfield=skipped` and go on;
     the edit then uses free stock, screenshots and mock-ups only.
   - Nothing else is needed: no ElevenLabs, no HeyGen.

## 1. Intake: ask only for what's missing

| Input | How they give it | Rules |
| --- | --- | --- |
| **Raw video** | Dragged-in file or a path | Required. Their own talking-head footage with their voice. |
| **Edit style** | "v1", "v2", "v4" … | Required. Must be a label in `KIT styles`. |
| **Script** | Pasted text | Required: it drives the B-roll plan and the caption spelling. |
| **Brief** | A line or two: topic, CTA keyword, anything to show or avoid | Optional. |

- Missing items: ask for exactly those in **one** short message and stop until they reply ("Got the video. Missing: the
  script and the style (v1 · Nick style, v2 · Varun Mayya style, v3 · …)"). A missing style can be an `AskUserQuestion`
  with one option per style (`v2 · Varun Mayya style`), newest 4 if there are more.
- Unknown label: say which labels exist. They can make a new one with `/copy-edit`.
- One reel per chat. If this chat already made a reel, tell them to open a new chat for the next one.

Then:
1. `KIT new <short-topic-slug>` → the reel folder (`REEL`). Save the script to `REEL/source/script.txt` and the brief to
   `REEL/source/brief.txt`.
2. `KIT styles` → the chosen style's `recipe` and `tools`. Read the recipe and its style card now.
3. Say in one line: the folder, the style, and "B-roll first, then the edit". Then run everything below without stopping.

## 2. Phase A: collect assets and B-roll (from the script)

1. **Beat map.** Split the script into beats (one per sentence or idea). For each, decide what's on screen, following
   the recipe's layouts and its "B-roll needs" section: speaker / split / full-screen B-roll / mock-up. Write
   `REEL/PLAN.md`: a table `beat | words | layout | visual | source`. Facts that go on screen (prices, dates, numbers):
   check them, and note what you checked.
2. **Reuse before you make.** Grep `asset-library/ASSET-LIBRARY.md` for each visual. Copy hits into `REEL/broll/`.
3. **Free sources next**: official product media and page screenshots (built-in browser), free stock (Mixkit, Pexels,
   Unsplash). Put them in `REEL/broll/stock` or `broll/pages`, credit each in `REEL/CREDITS.md`.
4. **Higgsfield for the rest** (only if connected). Models are in `SKILL/kit/broll-models.json`, cheapest-first:
   - Default: a **still** (`still` entry, ~0.75 credits) per shot, 9:16, one clear subject, no text in the image unless
     the beat needs it. Animate it for free: `KIT kenburns <png> <out.mp4> <seconds> --dir in|out|left|right`.
   - **Motion** (`motion` entry, ~5 credits) only where real movement sells the beat, at most 3 per reel, hook first,
     image-to-video from an approved still so the look matches. On failure use `motion_fallback`.
   - Batch with `generate_image_batch` / `generate_video_batch`. Call `get_preferences` before the first generation,
     as the tool asks.
   - **Cost:** quote every model with `estimate_image_cost` / `estimate_video_cost` and add it up. Within
     `auto_spend_limit_credits` (settings.json, default 150): say the total in one line and go. Above it: ask once.
   - Download results with curl into `REEL/broll/gen/`. Look at every one; regenerate a bad one once.
5. **Sound**: SFX (Higgsfield `search_sound_effects` or Mixkit) into `REEL/edit/assets/sfx/`, a music bed into
   `edit/assets/music/`. Credit them.
6. Add every new reusable asset to the library: `KIT library-add <file> <label>`.

## 3. Phase B: understand the raw

1. `KIT prep REEL <raw video>` → normalised picture and voice + whisper words. Landscape raws are cropped to 9:16 around
   the centre: if the speaker isn't centred, look at a sheet first and pass `--xc 0.3` etc. A raw with white or black
   bars: crop to the picture, never leave bars in the output.
2. `KIT sheet REEL/source/cam-src.mp4 REEL/study/frames/raw-sheet.jpg --n 12` and look at it: framing, where the
   head is, lighting, retakes, anything on screen.
3. **Compare the transcript to the script** (prep prints both). Find retakes, false starts and lines that aren't in
   the script. Write them to `REEL/study/raw/drops.json` as `[[start, end, "why"], ...]` in raw seconds (an empty list
   if none). Keep the take that matches the script best; when in doubt keep the later one.
4. `KIT jumpcut REEL --drop REEL/study/raw/drops.json` → cut pauses to ~0.12 s and drop retakes, picture and voice
   together. Captions use `study/raw/words.json`, re-spelled to match the script.
5. **Panel framing.** On a frame from `source/raw.mp4`, find the top of the hair; the 1080x960 panel's top edge goes
   80–110 px above it. `KIT panel REEL --y <px>` and check `study/panel.jpg`.

## 4. Phase C: edit in the style

1. Copy the style's `tools/` into `REEL/tools/` (never edit the style's own copy while making a reel).
2. Adapt `build.py`'s tables (SPLIT/SCENES, SHOTS, CAPS/PILLS, PUNCH, SFX, MUSIC, DUR) to this reel using the real word
   timings, and replace the template's example mock-ups with this reel's. Keep the recipe's rules: speaker screen time,
   layout only changes on a cut, captions where the recipe puts them, head room in the panel, no white bars.
3. If the recipe lists **effects** (from the `effects` skill: orbit, spotlight, lean-in, comment-box …), render those
   onto the speaker clips first with that skill (its `fx.py --plan`), then use the result as `cam.mp4` / `cam-full.mp4`.
4. Build (`python3 -I REEL/tools/prep_media.py` if the style has it, then `python3 -I REEL/tools/build.py`), then
   take stills: `npx -y hyperframes@0.9.40 snapshot REEL/edit --output REEL/study/snaps --at <8-10 key seconds>` (with
   `HYPERFRAMES_SKIP_SKILLS=1 HYPERFRAMES_NO_TELEMETRY=1`). Look at the contact sheet and fix: faces covered, text off
   screen or over the face, captions off their line, white bars, a broken layout, a missing asset. Snap again until clean.
5. Render in the background: `KIT render REEL` (→ `renders/<reel>-r1.mp4`; later fixes become r2, r3 …).
6. `KIT verify REEL <render>`: duration within 0.1 s of `voice.wav`, audio present; look at `study/verify-sheet.jpg`.

## 5. Phase D: the thumbnail

1. `KIT thumb-frames REEL` → the 8 best frames (sharp, face big and centred, eyes open, mouth relaxed) in
   `REEL/thumb/frames/sheet.jpg`. Look at the sheet and pick the best one yourself: natural expression, eyes to camera,
   no motion blur, no half-blink. Say which and why in one line.
2. If the frame is soft or the raw is under 1080 px wide and Higgsfield is connected: `upscale_image` it (~2 credits)
   and brighten slightly. Then `KIT cutout <frame> REEL/thumb/cut/me.png`.
3. `KIT thumb REEL` makes `thumb/thumbnail.html` from the clean blueprint template. Fill its 4 TODOs: kicker pill
   (2–4 words), the huge topic word with the accent part in blue, the cut-out's position (face around y 650–1150), the
   dark chip; add up to 5 logo/product stickers if the topic has them. For a style whose recipe defines its own
   thumbnail, follow the recipe instead.
4. `KIT thumb REEL` again → `thumb/<reel>-thumbnail.png` and `.jpg`. Look at it: nothing important outside y 240–1680
   (the profile grid crops there), face clear, word readable at phone size.

## 6. Hand it over

- Write `REEL/README.md`: render path, style, what's on screen (speaker windows, beats), B-roll sources and Higgsfield
  credits spent, thumbnail path, and the exact re-render commands.
- Send the reel and the thumbnail with `SendUserFile` (`display: "render"`), with their paths as links.
- In 3–4 lines: length, style, credits spent, anything you couldn't do. Remind them to watch it before posting.

## Revisions

Changes in the same chat: edit `REEL/tools/build.py` / `template.html`, rebuild, snap, render the next rN. Thumbnail
changes: edit `thumb/thumbnail.html`, run `KIT thumb REEL`. If the user says "use this for every vN reel from now on",
copy the improved `tools/` back into the style's folder and add a line to its recipe.
