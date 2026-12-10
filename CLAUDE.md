# Reel Studio workspace

This folder holds two project skills: `/edit-reel` (`.claude/skills/edit-reel/SKILL.md`) and `/copy-edit`
(`.claude/skills/copy-edit/SKILL.md`). README.md explains them for the user.

- **First run on a computer**, or when the user says "set me up" / "install": run `bash setup.sh` and follow what it
  prints (NEED_BREW: give them the Homebrew line to paste themselves; NEED_ZIP: ask them to drop that zip into this
  folder). Re-run until the last line is `READY`. Then, if `Claude-video-edit/settings.json` says Higgsfield is
  `not asked yet`, do `/edit-reel` step 0.2 (ask once: connect Higgsfield, recommended, or skip).
- Everything the skills make goes in `Claude-video-edit/`: styles in `edit-styles/` (registry `styles.json`, never edit
  README.md there by hand: `reelkit.py style-add` rewrites it), reels in `reels/reelN-<topic>/`.
- The user is a creator, not a coder: short plain sentences, do the work for them, never ask them to run commands
  except the Homebrew install (it needs their password).
- One reel per chat. Style labels (v1, v2, vN) are styles; render revisions are r1, r2 ….
- The two zips are other creators' skills with their own licences: install them as they are, don't modify them.
