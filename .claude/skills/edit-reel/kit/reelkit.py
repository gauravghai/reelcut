#!/usr/bin/env python3
"""Reel Studio kit: the deterministic steps behind /edit-reel and /copy-edit.
Run with: python3 -I <this file> <command> ...      (KIT in the skills)

  paths                         where everything lives (workspace, styles, reels, helper skills)
  check                         is this computer ready? prints OK / MISSING lines, then READY or NOT READY
  settings [key=value ...]      show or change Claude-video-edit/settings.json (higgsfield, spend limit)
  styles                        the saved edit styles (JSON), newest last
  style-next                    the next free style label (v3, v4 ...)
  style-add <label> <folder> <name> <one-liner>
                                register a saved style and rewrite edit-styles/README.md
  new <slug>                    make the next reels/reelN-<slug>/ folder, print its path
  prep <reel> <raw-video> [--xc 0.5]
                                raw -> 1080x1920 30 fps picture (source/cam-src.mp4), -16 LUFS voice
                                (source/voice-norm.wav), whisper words (study/raw/words_src.json)
  sheet <video> <out.jpg> [--n 12] [--from s] [--to s]
                                contact sheet of N frames (timestamps burned into the file name list)
  jumpcut <reel> [--keep 0.12] [--min-gap 0.30] [--drop drops.json]
                                cut long pauses (and dropped retakes) out of picture + voice together:
                                source/raw.mp4, source/voice.wav, study/raw/words.json, study/raw/cuts.json
  panel <reel> --y <px> [--zoom 1.0]
                                speaker media for the edit: edit/assets/cam.mp4 (1080x960 panel, + cam-panel.mp4),
                                cam-full.mp4 (muted 1080x1920), voice.wav, fonts
  kenburns <image> <out.mp4> <seconds> [--zoom 1.12] [--dir in|out|left|right]
                                free motion for a still B-roll image (1080x1920, 30 fps)
  thumb-frames <reel> [--n 8]   best thumbnail frames (sharp, face big, eyes open) -> thumb/frames/ + sheet
  cutout <in.png> <out.png>     subject cut-out (Apple Vision on Mac, MediaPipe elsewhere)
  thumb <reel>                  thumb/thumbnail.html -> thumb/<reel>-thumbnail.png + .jpg (makes the html first if missing)
  render <reel> [rN]            HyperFrames render of edit/ -> renders/<reel>-rN.mp4 (prints the path)
  verify <reel> <video>         duration vs voice, audio present, 6-frame sheet -> study/verify-sheet.jpg
  library-add <file> <label>    add a reusable asset to asset-library/ASSET-LIBRARY.md
"""
import json, math, os, re, shutil, subprocess, sys, glob, platform
from pathlib import Path

KIT = Path(__file__).resolve().parent
SKILLS = KIT.parents[1]                       # .../.claude/skills
HF = "hyperframes@0.9.40"
HF_ENV = {"HYPERFRAMES_SKIP_SKILLS": "1", "HYPERFRAMES_NO_TELEMETRY": "1", "npm_config_before": "2026-11-13T00:45:00Z"}
WHISPER_MODEL = Path.home() / ".cache/whisper/ggml-base.en.bin"


# ------------------------------------------------------------------ where things live
def workspace():
    """The 'Claude Edit Skills' folder: the one holding Claude-video-edit/. Project install: 3 levels above
    the skill. Global install (~/.claude/skills): the path saved in ~/.config/reel-studio/workspace by setup.sh."""
    cand = KIT.parents[3]
    if (cand / "Claude-video-edit").is_dir():
        return cand
    ptr = Path.home() / ".config/reel-studio/workspace"
    if ptr.exists():
        p = Path(ptr.read_text().strip()).expanduser()
        if (p / "Claude-video-edit").is_dir():
            return p
    sys.exit("Can't find the Claude-video-edit folder. Run setup.sh from the 'Claude Edit Skills' folder first.")


WS = workspace()
STORE = WS / "Claude-video-edit"
STYLES = STORE / "edit-styles"
REELS = STORE / "reels"
LIB = STORE / "asset-library" / "ASSET-LIBRARY.md"
SETTINGS = STORE / "settings.json"


def helper(name):
    """A helper skill folder (copy-video-style, effects): project install first, then the personal one."""
    for base in (WS / ".claude/skills", SKILLS, Path.home() / ".claude/skills"):
        if (base / name / "SKILL.md").exists():
            return base / name
    return None


def effects_python():
    fx = helper("effects")
    if not fx:
        return None
    for p in (fx / ".venv/bin/python", fx / ".venv/Scripts/python.exe"):
        if p.exists():
            return p
    return None


# ------------------------------------------------------------------ small helpers
def run(cmd, **kw):
    r = subprocess.run([str(c) for c in cmd], text=True, capture_output=True, **kw)
    if r.returncode:
        sys.exit(f"failed: {' '.join(map(str, cmd))[:300]}\n{(r.stderr or r.stdout)[-1500:]}")
    return r


def dur(path):
    out = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]).stdout
    return float(out.strip())


def probe(path):
    j = json.loads(run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path]).stdout)
    v = next((s for s in j["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in j["streams"] if s["codec_type"] == "audio"), None)
    info = {"duration": float(j["format"]["duration"]), "has_audio": a is not None}
    if v:
        w, h = int(v["width"]), int(v["height"])
        rot = 0
        for sd in v.get("side_data_list", []) or []:
            rot = int(sd.get("rotation", 0) or 0)
        rot = rot or int((v.get("tags") or {}).get("rotate", 0) or 0)
        if abs(rot) in (90, 270):
            w, h = h, w
        num, den = (v.get("avg_frame_rate") or "30/1").split("/")
        info.update(width=w, height=h, fps=round(float(num) / max(float(den), 1), 2),
                    orientation="vertical" if h > w else ("square" if h == w else "landscape"))
    return info


def opt(args, name, default=None, cast=str):
    if name in args:
        i = args.index(name)
        v = args[i + 1]
        del args[i:i + 2]
        return cast(v)
    return default


def load_json(p, default):
    return json.loads(Path(p).read_text()) if Path(p).exists() else default


# ------------------------------------------------------------------ commands
def cmd_paths():
    print(json.dumps({"workspace": str(WS), "store": str(STORE), "styles": str(STYLES), "reels": str(REELS),
                      "kit": str(KIT), "copy_style_skill": str(helper("copy-video-style") or ""),
                      "effects_skill": str(helper("effects") or ""), "effects_python": str(effects_python() or ""),
                      "settings": str(SETTINGS)}, indent=2))


def cmd_check():
    ok = True

    def line(good, what, fix=""):
        nonlocal ok
        print(("OK       " if good else "MISSING  ") + what + ("" if good or not fix else f"   -> {fix}"))
        ok &= bool(good)

    mac = platform.system() == "Darwin"
    for t, fix in [("ffmpeg", "brew install ffmpeg"), ("ffprobe", "brew install ffmpeg"),
                   ("node", "brew install node"), ("npx", "brew install node"),
                   ("whisper-cli", "brew install whisper-cpp")]:
        line(shutil.which(t), t, fix if mac else f"install {t}")
    line(WHISPER_MODEL.exists(), f"whisper model {WHISPER_MODEL}", "bash setup.sh (downloads it, ~140 MB)")
    line(helper("copy-video-style"), "copy-video-style skill (from claude-copy-style-main.zip)", "bash setup.sh")
    line(helper("effects"), "effects skill (from claude-video-effects-main.zip)", "bash setup.sh")
    line(effects_python(), "effects Python environment", "bash setup.sh")
    line(STYLES.is_dir() and styles(), f"{len(styles())} edit styles: " + ", ".join(s["label"] for s in styles()))
    s = load_json(SETTINGS, {})
    print(f"INFO     Higgsfield: {s.get('higgsfield', 'not asked yet')}   spend limit: {s.get('auto_spend_limit_credits', 150)} credits per reel")
    print("READY" if ok else "NOT READY")


def cmd_settings(*kv):
    s = load_json(SETTINGS, {"higgsfield": "not asked yet", "auto_spend_limit_credits": 150})
    for item in kv:
        k, v = item.split("=", 1)
        s[k] = int(v) if v.isdigit() else v
    SETTINGS.write_text(json.dumps(s, indent=2) + "\n")
    print(json.dumps(s, indent=2))


def styles():
    return load_json(STYLES / "styles.json", {"styles": []})["styles"]


def write_styles(rows):
    (STYLES / "styles.json").write_text(json.dumps({"_note": "Saved edit styles. Edited by reelkit.py style-add; "
                                                    "README.md is generated from this.", "styles": rows}, indent=2) + "\n")
    t = ["# Edit styles", "",
         "Pick a style by its label when you edit a reel: `/edit-reel` + your raw video + **v2**.",
         "`/copy-edit` + any reference video saves a new style as the next label (v3, v4 ...).", "",
         "| Label | Name | In one line | Folder | Added |", "| --- | --- | --- | --- | --- |"]
    for r in rows:
        t.append(f"| **{r['label']}** | {r['name']} | {r['oneliner']} | [{r['folder']}/]({r['folder']}/recipe.md) | {r.get('added', '')} |")
    t += ["", "Each style folder holds `recipe.md` (how it looks and how it's built), `style-card.md` (measured palette,",
          "type, motion), and `tools/` (template.html + build.py) that every new reel in that style starts from.",
          "Render revisions of a reel are r1, r2 ... so they never clash with style labels."]
    (STYLES / "README.md").write_text("\n".join(t) + "\n")


def cmd_styles():
    out = []
    for r in styles():
        f = STYLES / r["folder"]
        out.append({**r, "recipe": str(f / "recipe.md"), "tools": str(f / "tools"),
                    "has_tools": (f / "tools/template.html").exists()})
    print(json.dumps(out, indent=2))


def next_label():
    nums = [int(r["label"][1:]) for r in styles() if re.fullmatch(r"v\d+", r["label"])]
    return f"v{max(nums, default=0) + 1}"


def cmd_style_next():
    print(next_label())


def cmd_style_add(label, folder, name, oneliner):
    import datetime
    old = next((r for r in styles() if r["label"] == label), {})
    rows = [r for r in styles() if r["label"] != label]
    if not (STYLES / folder / "recipe.md").exists():
        sys.exit(f"{STYLES / folder / 'recipe.md'} is missing: write the recipe first")
    rows.append({"label": label, "name": name, "oneliner": oneliner, "folder": folder,
                 "added": old.get("added") or datetime.date.today().isoformat()})
    rows.sort(key=lambda r: int(r["label"][1:]) if r["label"][1:].isdigit() else 999)
    write_styles(rows)
    print(f"saved {label} · {name} -> {STYLES / folder}")


def cmd_new(slug):
    slug = re.sub(r"[^a-z0-9]+", "-", slug.lower()).strip("-")[:40] or "reel"
    REELS.mkdir(parents=True, exist_ok=True)
    nums = [int(m.group(1)) for d in REELS.iterdir() if (m := re.match(r"reel(\d+)", d.name))]
    reel = REELS / f"reel{max(nums, default=0) + 1}-{slug}"
    for sub in ["source", "broll/gen", "broll/stock", "broll/pages", "study/raw", "study/snaps", "study/frames",
                "edit/assets/fonts", "edit/assets/sfx", "edit/assets/music", "renders", "thumb", "tools"]:
        (reel / sub).mkdir(parents=True, exist_ok=True)
    print(reel)


def levels_db(wav, hop_s=0.01):
    """Loudness of every 10 ms window (RMS, dBFS)."""
    import array
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(wav), "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
                         capture_output=True).stdout
    a = array.array("h", raw)
    hop = int(8000 * hop_s)
    return [20 * math.log10(max(1.0, math.sqrt(sum(x * x for x in a[i:i + hop]) / hop)) / 32768)
            for i in range(0, len(a) - hop, hop)]


def silence_threshold(lv):
    """Adapts to the room: a third of the way from the floor (quietest 10 %) up to speech level (70th percentile)."""
    if not lv:
        return -40.0
    q = sorted(lv)
    floor, speech = q[len(q) // 10], q[len(q) * 7 // 10]
    return max(-55.0, min(-28.0, floor + 0.35 * (speech - floor)))


def silences(wav, total=None, db=None, min_d=0.2):
    """Pauses: runs of 10 ms windows under the threshold lasting at least min_d seconds (a 30 ms blip inside a
    pause, like a breath click, doesn't break it)."""
    lv = levels_db(wav)
    thr = silence_threshold(lv) if db is None else db
    out, start, loud = [], None, 0
    for i, v in enumerate(lv + [0.0]):
        if v < thr:
            start = i if start is None else start
            loud = 0
        elif start is not None:
            loud += 1
            if loud > 3 or i == len(lv):
                end = i - loud + 1
                if (end - start) / 100 >= min_d:
                    out.append((start / 100, end / 100))
                start, loud = None, 0
    return out


def whisper_words(wav16k, outbase):
    run(["whisper-cli", "-m", WHISPER_MODEL, "-f", wav16k, "-ml", "1", "-sow", "-oj", "-of", outbase])
    data = json.loads(Path(f"{outbase}.json").read_text())
    return [{"w": s["text"].strip(), "start": s["offsets"]["from"] / 1000, "end": s["offsets"]["to"] / 1000}
            for s in data["transcription"] if s["text"].strip()]


def cmd_prep(reel, raw, *rest):
    rest = list(rest)
    xc = opt(rest, "--xc", 0.5, float)
    reel = Path(reel)
    info = probe(raw)
    if not info.get("width"):
        sys.exit("that file has no picture")
    if not info["has_audio"]:
        sys.exit("that video has no sound: the edit needs the voice in the raw")
    ext = Path(raw).suffix.lower() or ".mp4"
    keep = reel / "source" / f"raw-in{ext}"
    if Path(raw).resolve() != keep.resolve():
        shutil.copy2(raw, keep)
    src = reel / "source"
    # picture: cover-crop to 1080x1920 at 30 fps (landscape raws: crop centred on xc)
    w, h = info["width"], info["height"]
    k = max(1080 / w, 1920 / h)
    sw, sh = math.ceil(w * k / 2) * 2, math.ceil(h * k / 2) * 2
    x = min(max(round(sw * xc - 540), 0), sw - 1080)
    run(["ffmpeg", "-y", "-v", "error", "-i", keep, "-an", "-vf",
         f"scale={sw}:{sh}:flags=lanczos,crop=1080:1920:{x}:{(sh - 1920) // 2},fps=30,format=yuv420p",
         "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-g", "15", src / "cam-src.mp4"])
    # voice: -16 LUFS mono 48 kHz, plus a 16 kHz copy for whisper
    run(["ffmpeg", "-y", "-v", "error", "-i", keep, "-vn", "-af", "highpass=f=70,loudnorm=I=-16:TP=-1.5:LRA=11",
         "-ar", "48000", "-ac", "1", src / "voice-norm.wav"])
    run(["ffmpeg", "-y", "-v", "error", "-i", src / "voice-norm.wav", "-ar", "16000", "-ac", "1",
         reel / "study/raw/audio16k.wav"])
    words = whisper_words(reel / "study/raw/audio16k.wav", reel / "study/raw/whisper_src")
    (reel / "study/raw/words_src.json").write_text(json.dumps(words, indent=1))
    gaps = [(a, b) for a, b in silences(src / "voice-norm.wav") if b - a > 0.30]
    summary = {"raw": str(keep), "orientation": info["orientation"], "size": f"{w}x{h}", "fps": info["fps"],
               "duration": round(info["duration"], 2), "words": len(words), "pauses_over_0.3s": len(gaps),
               "pause_seconds": round(sum(b - a for a, b in gaps), 2),
               "transcript": " ".join(x["w"] for x in words)}
    (reel / "study/raw/prep.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


def cmd_sheet(video, out, *rest):
    rest = list(rest)
    n = opt(rest, "--n", 12, int)
    t0 = opt(rest, "--from", 0.0, float)
    d = dur(video)
    t1 = opt(rest, "--to", d, float)
    cols = 4 if n > 6 else n
    rows = math.ceil(n / cols)
    tmp = Path(out).with_suffix("")
    tmp.mkdir(parents=True, exist_ok=True)
    times = [t0 + (i + 0.5) * (t1 - t0) / n for i in range(n)]
    for i, t in enumerate(times):
        run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", video, "-frames:v", "1", "-vf", "scale=360:-2",
             tmp / f"f{i:02d}.jpg"])
    run(["ffmpeg", "-y", "-v", "error", "-framerate", "1", "-i", tmp / "f%02d.jpg", "-vf", f"tile={cols}x{rows}:padding=6",
         "-frames:v", "1", out])
    shutil.rmtree(tmp, ignore_errors=True)
    print(out)
    print("frames at (s): " + ", ".join(f"{t:.2f}" for t in times))


def cmd_jumpcut(reel, *rest):
    """Cut pauses longer than --min-gap down to --keep, and drop retakes listed in drops.json
    ([[start, end, "why"], ...] in raw seconds). Cuts land between words, so speech is never clipped."""
    rest = list(rest)
    keep = opt(rest, "--keep", 0.12, float)
    min_gap = opt(rest, "--min-gap", 0.30, float)
    dp = opt(rest, "--drop", None)
    drops = load_json(dp, []) if dp else []
    reel = Path(reel)
    words = load_json(reel / "study/raw/words_src.json", None)
    if words is None:
        sys.exit("run prep first")
    total = dur(reel / "source/voice-norm.wav")
    kept = [w for w in words if not any(da <= (w["start"] + w["end"]) / 2 <= db for da, db, *_ in drops)]
    if not kept:
        sys.exit("every word was dropped")
    half = keep / 2
    # what to remove: real silences (from the audio, not whisper's word edges, which hide pauses), dropped retakes,
    # and the dead air before the first and after the last kept word
    cut = [(sa + half, sb - half) for sa, sb in silences(reel / "source/voice-norm.wav", total) if sb - sa > min_gap]
    cut += [(float(da), float(db)) for da, db, *_ in drops]
    cut += [(0.0, max(0.0, kept[0]["start"] - 0.08)), (min(total, kept[-1]["end"] + 0.25), total)]
    cut = sorted((x, y) for x, y in cut if y - x > 0.02)
    merged = []
    for x, y in cut:
        if merged and x <= merged[-1][1] + 0.02:
            merged[-1] = (merged[-1][0], max(merged[-1][1], y))
        else:
            merged.append((x, y))
    segs, t = [], 0.0
    for x, y in merged:
        if x > t:
            segs.append((t, x))
        t = max(t, y)
    if t < total:
        segs.append((t, total))
    segs = [(round(x, 3), round(y, 3)) for x, y in segs if y - x > 0.05]
    n = len(segs)
    fa = "".join(f"[0:a]atrim={x:.3f}:{y:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.01,"
                 f"afade=t=out:st={max(0, y - x - 0.01):.3f}:d=0.01[a{i}];" for i, (x, y) in enumerate(segs))
    fv = "".join(f"[1:v]trim={x:.3f}:{y:.3f},setpts=PTS-STARTPTS[v{i}];" for i, (x, y) in enumerate(segs))
    fc = (fa + fv + "".join(f"[a{i}]" for i in range(n)) + f"concat=n={n}:v=0:a=1[ao];"
          + "".join(f"[v{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0,fps=30,format=yuv420p[vo]")
    script = reel / "study/raw/jumpcut.filter"
    script.write_text(fc)
    raw = reel / "source/raw.mp4"
    run(["ffmpeg", "-y", "-v", "error", "-i", reel / "source/voice-norm.wav", "-i", reel / "source/cam-src.mp4",
         "-filter_complex", fc, "-map", "[vo]", "-map", "[ao]", "-c:v", "libx264", "-crf", "16",
         "-preset", "medium", "-g", "15", "-c:a", "aac", "-b:a", "192k", raw])
    run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-vn", "-ar", "48000", "-ac", "1", reel / "source/voice.wav"])
    segmap, t = [], 0.0
    for x, y in segs:
        segmap.append({"src": [x, y], "dst": [round(t, 3), round(t + y - x, 3)]})
        t += y - x

    def remap(s):
        for m in segmap:
            if s <= m["src"][1]:
                return round(m["dst"][0] + max(0.0, s - m["src"][0]), 3)
        return round(t, 3)

    out_words = [{"w": w["w"], "start": remap(w["start"]), "end": remap(w["end"])} for w in kept]
    (reel / "study/raw/words.json").write_text(json.dumps(out_words, indent=1))
    cuts = [m["dst"][1] for m in segmap][:-1]
    (reel / "study/raw/cuts.json").write_text(json.dumps({"dur": round(t, 3), "cuts": cuts, "segments": segmap,
                                                          "drops": drops}, indent=1))
    print(f"{n} segments, {len(cuts)} jump cuts, {total:.2f}s -> {t:.2f}s  ({len(words) - len(kept)} words dropped)")
    print(f"source/raw.mp4 {dur(raw):.2f}s, words -> study/raw/words.json")


def cmd_panel(reel, *rest):
    rest = list(rest)
    y = opt(rest, "--y", None, int)
    zoom = opt(rest, "--zoom", 1.0, float)
    if y is None:
        sys.exit("give --y: the panel's top edge in the 1080x1920 frame (leave 80-110 px above the hair)")
    reel = Path(reel)
    raw = reel / "source/raw.mp4"
    A = reel / "edit/assets"
    A.mkdir(parents=True, exist_ok=True)
    cw, ch = round(1080 / zoom / 2) * 2, round(960 / zoom / 2) * 2
    cx = (1080 - cw) // 2
    y = max(0, min(y, 1920 - ch))
    run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-vf", f"crop={cw}:{ch}:{cx}:{y},scale=1080:960:flags=lanczos",
         "-c:v", "libx264", "-crf", "17", "-g", "15", "-c:a", "aac", "-b:a", "192k", A / "cam.mp4"])
    shutil.copy2(A / "cam.mp4", A / "cam-panel.mp4")
    run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-an", "-c:v", "libx264", "-crf", "17", "-g", "15", A / "cam-full.mp4"])
    shutil.copy2(reel / "source/voice.wav", A / "voice.wav")
    (A / "fonts").mkdir(exist_ok=True)
    for f in (KIT / "fonts").glob("*.ttf"):
        shutil.copy2(f, A / "fonts" / f.name)
    run(["ffmpeg", "-y", "-v", "error", "-ss", "1", "-i", A / "cam.mp4", "-frames:v", "1", reel / "study/panel.jpg"])
    print(f"cam.mp4 (1080x960 from y {y}, zoom {zoom}), cam-full.mp4, voice.wav, fonts -> {A}")
    print(f"look at {reel / 'study/panel.jpg'}: hair 80-110 px below the top, face not cut")


def cmd_kenburns(img, out, seconds, *rest):
    rest = list(rest)
    z = opt(rest, "--zoom", 1.12, float)
    d = opt(rest, "--dir", "in")
    n = max(1, round(float(seconds) * 30))
    zexpr = {"in": f"1+({z}-1)*on/{n}", "out": f"{z}-({z}-1)*on/{n}"}.get(d, str(z))
    xexpr = {"left": f"(iw-iw/zoom)*(1-on/{n})", "right": f"(iw-iw/zoom)*on/{n}"}.get(d, "(iw-iw/zoom)/2")
    run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", img, "-vf",
         "scale=2160:3840:force_original_aspect_ratio=increase,crop=2160:3840,"
         f"zoompan=z='{zexpr}':x='{xexpr}':y='(ih-ih/zoom)/2':d={n}:s=1080x1920:fps=30,format=yuv420p",
         "-frames:v", str(n), "-c:v", "libx264", "-crf", "18", "-g", "12", out])
    print(out)


def cmd_thumb_frames(reel, *rest):
    py = effects_python()
    if not py:
        sys.exit("needs the effects skill's Python (bash setup.sh)")
    rest = list(rest)
    n = opt(rest, "--n", 8, int)
    reel = Path(reel)
    fx = helper("effects")
    r = subprocess.run([py, KIT / "bestframe.py", "frames", reel / "source/raw.mp4", reel / "thumb/frames", str(n),
                        fx / "models/yunet.onnx"], text=True)
    sys.exit(r.returncode)


def cmd_cutout(src, out):
    if platform.system() == "Darwin":
        r = subprocess.run(["osascript", "-l", "JavaScript", KIT / "cutout.js", str(Path(src).resolve()),
                            str(Path(out).resolve())], text=True, capture_output=True)
        if r.returncode == 0 and (r.stdout or "").startswith("ok") and Path(out).exists():
            print(f"{out} (Apple Vision: {r.stdout.strip()})")
            return
        print(f"Apple Vision cut-out failed ({(r.stdout + r.stderr).strip()[:200]}), trying MediaPipe")
    py, fx = effects_python(), helper("effects")
    if not py:
        sys.exit("no cut-out tool: needs macOS 14+ or the effects skill's Python (bash setup.sh)")
    r = subprocess.run([py, KIT / "bestframe.py", "cutout", src, out, fx / "models/selfie_segmenter.tflite"], text=True)
    sys.exit(r.returncode)


def browser():
    cands = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
             "/Applications/Chromium.app/Contents/MacOS/Chromium",
             "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
             "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser"]
    cands += [shutil.which(x) or "" for x in ("google-chrome", "chromium", "chromium-browser", "chrome")]
    cands += sorted(glob.glob(str(Path.home() / ".cache/puppeteer/chrome-headless-shell/*/*/chrome-headless-shell")))
    return next((c for c in cands if c and Path(c).exists()), None)


def cmd_thumb(reel):
    reel = Path(reel)
    T = reel / "thumb"
    html = T / "thumbnail.html"
    if not html.exists():
        shutil.copy2(KIT / "thumbnail.html", html)
        (T / "fonts").mkdir(exist_ok=True)
        for f in (KIT / "fonts").glob("*.ttf"):
            shutil.copy2(f, T / "fonts" / f.name)
        print(f"made {html}: fill in the text, the cut-out (thumb/cut/me.png) and stickers, then run thumb again")
        return
    b = browser()
    if not b:
        sys.exit("no Chrome/Chromium found. Install Google Chrome, or run: npx -y hyperframes@0.9.40 browser ensure")
    png = T / f"{reel.name}-thumbnail.png"
    run([b, "--headless=new", "--hide-scrollbars", "--force-device-scale-factor=1", "--window-size=1080,1920",
         "--virtual-time-budget=8000", "--allow-file-access-from-files", f"--screenshot={png}", html.resolve().as_uri()])
    run(["ffmpeg", "-y", "-v", "error", "-i", png, "-q:v", "2", png.with_suffix(".jpg")])
    print(png)
    print(png.with_suffix(".jpg"))


def cmd_render(reel, rn=None):
    reel = Path(reel)
    if rn is None:
        have = [int(m.group(1)) for f in (reel / "renders").glob("*.mp4") if (m := re.search(r"-r(\d+)\.mp4$", f.name))]
        rn = f"r{max(have, default=0) + 1}"
    out = reel / "renders" / f"{reel.name}-{rn}.mp4"
    cmd = ["npx", "-y", HF, "render", ".", "--fps", "30", "--quality", "high", "--output", str(out)]
    print(f"rendering {out} ...", flush=True)
    r = subprocess.run(cmd, cwd=reel / "edit", env={**os.environ, **HF_ENV})
    if r.returncode or not out.exists():
        sys.exit("render failed (see the output above)")
    print(out)


def cmd_verify(reel, video):
    reel = Path(reel)
    info = probe(video)
    vd = dur(reel / "source/voice.wav")
    print(f"video {info['duration']:.2f}s  voice {vd:.2f}s  diff {info['duration'] - vd:+.2f}s  "
          f"audio {'yes' if info['has_audio'] else 'NO'}  {info.get('width')}x{info.get('height')} @ {info.get('fps')}")
    cmd_sheet(video, str(reel / "study/verify-sheet.jpg"), "--n", "6")


def cmd_library_add(file, *label):
    LIB.parent.mkdir(parents=True, exist_ok=True)
    if not LIB.exists():
        LIB.write_text("# Asset library\n\nReusable assets from every reel. Check here before generating or downloading "
                       "anything new.\n\n| Label | File |\n| --- | --- |\n")
    rel = os.path.relpath(Path(file).resolve(), STORE)
    with LIB.open("a") as f:
        f.write(f"| {' '.join(label)} | `{rel}` |\n")
    print(f"added {rel}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help", "help"):
        sys.exit(__doc__)
    cmds = {"paths": cmd_paths, "check": cmd_check, "settings": cmd_settings, "styles": cmd_styles,
            "style-next": cmd_style_next, "style-add": cmd_style_add, "new": cmd_new, "prep": cmd_prep,
            "sheet": cmd_sheet, "jumpcut": cmd_jumpcut, "panel": cmd_panel, "kenburns": cmd_kenburns,
            "thumb-frames": cmd_thumb_frames, "cutout": cmd_cutout, "thumb": cmd_thumb, "render": cmd_render,
            "verify": cmd_verify, "library-add": cmd_library_add}
    if a[0] not in cmds:
        sys.exit(f"unknown command {a[0]}\n{__doc__}")
    cmds[a[0]](*a[1:])
