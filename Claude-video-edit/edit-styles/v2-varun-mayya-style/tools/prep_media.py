"""Pre-cuts every B-roll shot in build.SHOTS into edit/assets/shots/<id>.mp4 (1080 x 1920, 30 fps, muted, keyframe every
12 frames). mode 'cover': full-bleed crop around xc. mode 'ui': the clip sharp at full width (zoom z around cx/cy),
centred at y 500, over a blurred, darkened copy of itself filling the frame.
Run: python3 -I tools/prep_media.py   (add shot ids, e.g. sh04, to redo only those)"""
import subprocess, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import build

ROOT = build.ROOT
OUT = ROOT / 'edit/assets/shots'
OUT.mkdir(parents=True, exist_ok=True)


def size(p):
    s = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height',
                                   '-of', 'json', str(p)], capture_output=True, text=True).stdout)['streams'][0]
    return s['width'], s['height']


only = set(sys.argv[1:])
for i, (t0, kind, s) in enumerate(build.SHOTS):
    if kind != 'vid':
        continue
    sid = f'sh{i:02d}'
    if only and sid not in only:
        continue
    t1 = build.SHOTS[i + 1][0] if i + 1 < len(build.SHOTS) else build.DUR
    dur = t1 - t0 + 0.4
    full = not build.is_split(t0)
    FH = 1920 if full else build.TOP_H
    src = ROOT / s['src']
    still = src.suffix.lower() in ('.png', '.jpg', '.jpeg')
    w, h = size(src)
    if s['mode'] == 'cover':
        k = max(1080 / w, FH / h)
        sw, sh = round(w * k / 2) * 2, round(h * k / 2) * 2
        x = min(max(round(sw * s.get('xc', 0.5) - 540), 0), sw - 1080)
        y = (sh - FH) // 2
        sharpen = ',unsharp=5:5:0.5' if k > 1.5 else ''
        fc = f'[0:v]scale={sw}:{sh}:flags=lanczos,crop=1080:{FH}:{x}:{y}{sharpen},fps=30,format=yuv420p[v]'
    else:
        z = s.get('z', 1.0)
        cw, ch = round(w / z / 2) * 2, round(h / z / 2) * 2
        cx = min(max(round(w * s.get('cx', 0.5) - cw / 2), 0), w - cw)
        cy = min(max(round(h * s.get('cy', 0.5) - ch / 2), 0), h - ch)
        fh = round(1080 * ch / cw / 2) * 2
        top = max(0, (500 if full else 400) - fh // 2)
        kb = max(1080 / w, FH / h)
        bw, bh = round(w * kb / 2) * 2, round(h * kb / 2) * 2
        fc = (f'[0:v]split[a][b];'
              f'[a]scale={bw}:{bh},crop=1080:{FH},boxblur=40:2,eq=brightness=-0.18:saturation=1.2[bg];'
              f'[b]crop={cw}:{ch}:{cx}:{cy},scale=1080:{fh}:flags=lanczos[fg];'
              f'[bg][fg]overlay=0:{top},fps=30,format=yuv420p[v]')
    inp = ['-loop', '1', '-framerate', '30', '-t', f'{dur:.2f}', '-i', str(src)] if still else \
          ['-ss', str(s['ms']), '-t', f'{dur:.2f}', '-i', str(src)]
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *inp,
                    '-filter_complex', fc, '-map', '[v]', '-an', '-c:v', 'libx264', '-crf', '19', '-preset', 'medium',
                    '-g', '12', '-keyint_min', '12', str(OUT / f'{sid}.mp4')], check=True)
    got = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0',
                                str(OUT / f'{sid}.mp4')], capture_output=True, text=True).stdout)
    flag = '' if got >= t1 - t0 else f'  !! only {got:.2f}s (needs {t1 - t0:.2f})'
    print(sid, f'{t0:6.2f}', s['mode'], pathlib.Path(s['src']).name, f'{w}x{h}', flag)
