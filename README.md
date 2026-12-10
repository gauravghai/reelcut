# ReelCut: your AI reel editor, built on Claude

Drop raw footage, get a finished reel. Copy any creator's edit style in one command.
Two Claude Code skills that edit your Instagram/TikTok reels: `/edit-reel` and `/copy-edit`.


| Command | You give it | You get back |
| --- | --- | --- |
| **`/edit-reel`** | your raw talking-head video, a style label (**v1**, **v2**, **v3** …), the script, a one-line brief | a finished 1080 x 1920 reel (B-roll, jump cuts, captions, mock-ups, SFX, music) **and** a clean thumbnail made from the best frame |
| **`/copy-edit`** | any reel whose editing you like (file or link) | that editing style saved as the next label (v3, v4 …) with your name for it, ready for `/edit-reel` |

Only **Higgsfield** is used for AI B-roll, and even that is optional. No ElevenLabs, no HeyGen.

---

## 1. What's in this folder

```
reelcut/
├── README.md                       ← this file
├── setup.sh                        ← one-time setup (Claude runs it for you)
├── CLAUDE.md                       ← tells Claude how this folder works
├── claude-copy-style-main.zip      ← helper skill: studies a reference video   (you add this)
├── claude-video-effects-main.zip   ← helper skill: 51 face-tracked effects      (you add this)
├── .claude/skills/
│   ├── edit-reel/                  ← /edit-reel  (+ kit/: the editing tools, thumbnail template, fonts)
│   └── copy-edit/                  ← /copy-edit
└── Claude-video-edit/              ← where Claude stores everything
    ├── edit-styles/                ← saved styles: v1, v2, and every vN you add (README.md lists them)
    ├── reels/                      ← one folder per reel: reel1-<topic>/renders, thumb, source …
    ├── asset-library/              ← reusable B-roll from past reels
    └── settings.json               ← Higgsfield on/off, credit limit per reel
```

**Get it:** `git clone https://github.com/gauravghai/reelcut.git` (or Code → Download ZIP on GitHub and unzip it).
Then drop the two helper zips into the folder and follow step 2. Your reels and styles stay on your own computer.

The two zip files are separate free skills by other creators. Put them in this folder exactly as downloaded
(`claude-copy-style-main.zip`, `claude-video-effects-main.zip`); setup unzips and installs them for you. If they're
in your Downloads folder, setup finds them there too.

## 2. Set it up (once, about 10 minutes)

1. Install the **Claude desktop app** and sign in.
2. Open the **Code** tab and choose this **`reelcut`** folder as the project folder.
3. Type: **`set me up`** (or just run `/edit-reel` — it sets itself up the first time).

   Claude runs `setup.sh`, which:
   - installs ffmpeg, Node, whisper and yt-dlp with Homebrew (if Homebrew itself is missing, Claude gives you one line
     to paste in Terminal, because it needs your Mac password)
   - downloads the speech-to-text model (~140 MB) for captions
   - unzips and installs the two helper skills, and prepares their Python and render engine (~200 MB)
   - ends with a checklist that says **READY**
4. **Higgsfield (optional, recommended).** The first time you run `/edit-reel`, Claude asks whether to connect it:
   - **Connect**: in Claude, Settings → Connectors → search **Higgsfield** → connect and sign in. Then tell Claude "done".
   - **Skip**: Claude edits with free stock footage, screenshots and built-in motion graphics instead.

   You can change your mind later: "turn Higgsfield on/off for reels".

Want the commands in every folder, not just this one? Ask Claude to run `bash setup.sh --global`. Reels still save here.

## 3. Edit a reel: `/edit-reel`

In a **new chat** (one reel per chat), type `/edit-reel` and give it, in one message:

- your **raw video** (drag the file in)
- the **style**: `v1`, `v2`, or any label you saved
- the **script** (paste it)
- a **brief**: topic, the comment keyword for the CTA, anything to show or avoid

Example:

> /edit-reel v2 — reel about 5 free AI tools for students, CTA "comment TOOLS". Script: …  *(+ video attached)*

Missing something? Claude asks for exactly that and waits. Then it runs on its own:

1. **B-roll first.** Maps every line of the script to a visual, reuses past assets, grabs official screenshots and free
   stock, and generates the rest on Higgsfield with the cheapest model that works (still images at ~0.75 credits,
   animated for free; at most 3 real motion clips at ~5 credits). It tells you the credit total and only asks if it's
   above your limit (150 credits per reel by default).
2. **Understands your video.** Transcribes it, compares it with the script, drops retakes and false starts, cuts the
   pauses (jump cuts), and frames you with head room for split layouts.
3. **Edits in the style.** Layouts, captions, mock-ups, punch-ins, SFX and music exactly as the style's recipe says,
   checks stills for mistakes, then renders `renders/reelN-<topic>-r1.mp4`.
4. **Thumbnail.** Scores every frame (sharp, eyes open, face big and centred), picks the best, cuts you out (upscaled
   on Higgsfield if the frame is soft) and builds the clean cover: kicker pill, huge topic word in a blue selection box,
   you in front, logo stickers, a dark chip.
5. **Delivers** the reel and the thumbnail in the chat, with a README in the reel folder for later fixes.

Changes? Just say them in the same chat ("make the captions bigger", "less of me in the middle"); you get r2, r3 …

## 4. Save a new style: `/copy-edit`

Type `/copy-edit` and drop a reel you love (file, or an Instagram/TikTok/YouTube link).

1. Claude studies it frame by frame: layout, how much the speaker is on screen, B-roll share, cut pace, captions,
   colours, fonts, motion, transitions, SFX, hook and ending.
2. It writes the style down (`recipe.md`, `style-card.md`) and builds a template in that look (no frames, logos or words
   from the reference, only the look), and shows you a test sheet.
3. It asks **what to call it**, and saves it as the next number: **v3**, then v4, v5 …, with a one-line reminder.
4. It tells you: *"Saved as **v4 · Bold yellow captions**. Next time: `/edit-reel` + your raw + **v4**."*

All your styles, with their one-line reminders: `Claude-video-edit/edit-styles/README.md`.

## 5. Styles that come with it

| Label | Name | In one line |
| --- | --- | --- |
| **v1** | Nick style | Every visual is custom motion on blueprint drafting paper: rebuilt app screens on white cards, you in a 50/50 bottom panel, word-by-word captions with blue pills |
| **v2** | Varun Mayya style | B-roll first: you only in short 50/50 split windows, full-screen B-roll and blueprint mock-ups the rest of the time, small boxed captions on the seam, heavy SFX |

## 6. If something goes wrong

| Problem | Fix |
| --- | --- |
| `/edit-reel` isn't in the command list | The Code tab must have **this folder** open (or run `bash setup.sh --global`). Start a new chat after setup. |
| Setup says `NEED_ZIP` | Put the two zip files in this folder with their original names, then say "run setup again". |
| Setup says `NEED_BREW` | Paste the Homebrew line it shows into Terminal, type your Mac password, then "run setup again". |
| A link won't download | Instagram/TikTok sometimes block it. Save the video and drag the file in. |
| Higgsfield says out of credits | Top up on Higgsfield, or say "skip Higgsfield for this reel". |
| The render failed | Say "check the setup and render again". |

Requirements: macOS 14+ recommended (Apple Vision makes the thumbnail cut-out; other systems fall back to MediaPipe),
~3 GB free disk, Google Chrome (for the thumbnail snapshot; setup's render browser works too).

Credits: [claude-copy-style](https://github.com/jasonc00person/claude-copy-style) by Jason Cooperson (MIT),
[claude-video-effects](https://github.com/Vibha-Ramprakash/claude-video-effects) by Vibha Ramprakash (PolyForm Shield
1.0.0), rendering by [HyperFrames](https://github.com/heygen-com/hyperframes) (Apache 2.0). Each keeps its own licence.
