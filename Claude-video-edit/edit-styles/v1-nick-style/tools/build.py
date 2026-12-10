# Reel Studio starter: copied from a finished reel in this style. /edit-reel copies it into each new reel and
# replaces every table row (timings, shots, captions, SFX) with that reel's beats; the mechanics stay.
"""Reel 11 Jellykit (v1 · Nick style): builds edit/index.html from tools/template.html.
Generates: captions (word-by-word, blue pills), Jellykit screenshot shots, tiles/CSV/tabs markup, SFX + music + voice.
Run: python3 -I tools/build.py
"""
import json, re, html, pathlib, subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
A = ROOT / 'edit/assets'
DUR = 45.02

# ---------------------------------------------------------------- words (whisper → script spelling)
W = [(w['start'], w['end'], w['w']) for w in json.load(open(ROOT / 'study/raw/words.json'))]
MERGE = {('Jelly', 'Kit,'): 'Jellykit,', ('sign', 'up.'): 'sign-up.', ('home', 'page'): 'homepage'}
FIX = {'one': 'ONE', 'Comment,': 'Comment', 'tools,': 'TOOLS', 'application,': 'application?', 'form,': 'form?', '10': 'ten'}
words, i = [], 0
while i < len(W):
    a, b, t = W[i]
    if i + 1 < len(W) and (t, W[i + 1][2]) in MERGE:
        words.append([a, W[i + 1][1], MERGE[(t, W[i + 1][2])]]); i += 2; continue
    words.append([a, b, FIX.get(t, t) if not (t == 'one' and a > 5) else t]); i += 1

# ---------------------------------------------------------------- scenes: (start, end, caption style)
SCENES = [
    (0.00, 4.30, 'split'), (4.30, 7.15, 'big'), (7.15, 8.10, 'full'), (8.10, 11.30, 'big'), (11.30, 16.60, 'big'),
    (16.60, 19.95, 'split'), (19.95, 22.70, 'big'), (22.70, 24.95, 'big'), (24.95, 28.90, 'split'), (28.90, 32.95, 'big'),
    (32.95, 33.84, 'big'), (33.84, 35.85, 'split'), (35.85, 38.80, 'big'), (38.80, 42.75, 'big'), (42.75, DUR, 'cta'),
]
# word (lower, no punctuation) per scene that drops into a blue pill
PILLS = ['540', 'bookmark', 'save', 'csv', 'chart', 'present', 'jellykit', 'spreadsheets', 'compress', 'resize',
         'invoice', 'qr', 'drop', 'suggests', 'sign-up', 'browser', 'uploaded', 'ten']

# ---------------------------------------------------------------- screenshot shots inside cards (card body 992x930)
CARD = (0, 0, 992, 930)
STATE = (0, 370, 860, 806)        # 2x CSV Charts states: chart-type buttons + chart
SHOTS = {
    'E': [(11.30, 12.10, 'img/csv-chart-mobile.png', (0, 880, 1290, 1209)),
          (12.10, 13.30, 'img/state-2-bar.png', STATE), (13.30, 13.70, 'img/state-3-line.png', STATE),
          (13.70, 14.12, 'img/state-4-area.png', STATE), (14.12, 14.75, 'img/state-5-pie.png', STATE),
          (14.75, 16.60, 'img/state-2-bar.png', STATE)],
    'J': [(28.90, 31.00, 'img/home-mobile.png', (0, 1350, 1290, 1209)),
          (31.00, 32.95, 'img/home-drop-csv-mobile.png', (0, 1350, 1290, 1209))],
}
K2 = 992 / 860
TAP = {k: [round(x * 2 * K2), round((406 - 370) * K2)] for k, x in {'bar': 35, 'line': 76, 'area': 122, 'pie': 307}.items()}

def size(p):
    o = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height',
                        '-of', 'csv=p=0', str(A / p)], capture_output=True, text=True).stdout.strip().split(',')
    return int(o[0]), int(o[1])

shots_html, vis, n = {}, [], 0
for seg, lst in SHOTS.items():
    out = []
    for t0, t1, src, crop in lst:
        n += 1
        L, T, Wd, H = CARD
        sw, sh = size(src)
        x, y, w, h = crop
        k = max(Wd / w, H / h)
        st = f'left:{-x * k - (w * k - Wd) / 2:.1f}px;top:{-y * k - (h * k - H) / 2:.1f}px;width:{sw * k:.1f}px;height:{sh * k:.1f}px'
        out.append(f'      <div id="m{n:03d}" class="mw" style="left:{L}px;top:{T}px;width:{Wd}px;height:{H}px"><div class="mb">'
                   f'<img class="mi kb" src="assets/{src}" style="{st}"></div></div>')
        vis.append((f'#m{n:03d}', t0, t1))
    shots_html[seg] = '\n'.join(out)

# ---------------------------------------------------------------- generated markup
CATS = [('IMAGES', '#7B83F0'), ('PDF', '#EE6B6B'), ('DATA', '#7FD08A'), ('DEVELOPER', '#A98BEB'), ('TEXT', '#EFCF5C'), ('DESIGN', '#E78BC6'),
        ('FILES', '#6CCFA0'), ('UTILITIES', '#E7A55A'), ('BUSINESS', '#C9A27C'), ('SOCIAL', '#F07FA8'), ('SECURITY', '#5FC9D6'), ('MEDIA', '#C77BE0')]
TILES = ''.join(f'<div class="tile"><div class="ic" style="background:{c}"></div><div class="nm">{nm}</div></div>' for nm, c in CATS)
TILES_A = ''.join(f'<div class="tile" style="height:64px;padding:8px 12px;display:flex;align-items:center;gap:10px"><div class="ic" style="background:{c};width:28px;height:28px"></div><div class="nm" style="margin:0;font-size:17px">{nm}</div></div>' for nm, c in CATS)
CSVL = [l.split(',') for l in (ROOT / 'source/sales-2026.csv').read_text().strip().splitlines()]
rows = [f'<div class="hd"><span class="ln">1</span>{",".join(CSVL[0])}</div>']
for j, r in enumerate(CSVL[1:], 2):
    rows.append(f'<div><span class="ln">{j}</span>{r[0]},' + ','.join(f'<span class="num">{v}</span>' for v in r[1:]) + '</div>')
TABS = [('Compress PDF free online', '#EE6B6B'), ('Resize image online', '#7B83F0'), ('CSV to chart maker', '#7FD08A'),
        ('Free invoice generator', '#C9A27C'), ('QR code generator', '#141318'), ('Merge PDF files', '#EE6B6B'),
        ('JPG to PNG converter', '#7B83F0'), ('Remove EXIF data', '#5FC9D6'), ('Word counter', '#EFCF5C'), ('Unit converter', '#E7A55A')]
TABS_H = ''.join(f'<div class="tab"><i style="background:{c}"></i>{html.escape(t)}</div>' for t, c in TABS) + \
         '<div class="tab jk"><div class="jlogo"><i></i><i></i><i></i><i></i></div>Jellykit · 540+ tools</div>'
WM = ''.join(f'<span>{c}</span>' for c in 'JELLYKIT')

# ---------------------------------------------------------------- captions
def clean(t):
    return re.sub(r'[.,?!"“”]', '', t)

chunks = []
for s0, s1, kind in SCENES:
    if kind == 'cta':
        continue
    seg = [w for w in words if s0 <= w[0] < s1]
    used, cur = False, []
    for a, b, t in seg:
        if cur and (len(cur) >= 3 or re.search(r'[.,?!—]"?$', cur[-1][4]) or sum(len(c[1]) + 1 for c in cur) + len(clean(t)) > 17):
            chunks.append((s1, kind, cur)); cur = []
        p = (not used) and clean(t).lower() in PILLS
        used = used or p
        cur.append((a, clean(t), p, b, t))
    if cur:
        chunks.append((s1, kind, cur))
caps = []
for idx, (s1, kind, ws) in enumerate(chunks):
    start = ws[0][0]
    nxt = chunks[idx + 1][2][0][0] if idx + 1 < len(chunks) else s1
    end = max(min(nxt, s1, ws[-1][3] + 0.8), start + 0.25)
    spans = ''.join(f'<span class="w pill" data-t="{a:.2f}" data-pill="1"><i>{html.escape(x)}</i></span>' if p
                    else f'<span class="w" data-t="{a:.2f}">{html.escape(x)}</span>' for a, x, p, b, _ in ws)
    caps.append(f'  <div id="cap{idx:02d}" class="clip cap {kind}" data-start="{start:.2f}" data-duration="{end - start:.2f}" '
                f'data-track-index="{9 + idx % 2}" style="z-index:8"><div class="in">{spans}</div></div>')

# ---------------------------------------------------------------- audio
CUTS = [4.30, 8.10, 11.30, 16.60, 19.95, 22.70, 24.95, 28.90, 32.95, 33.84, 35.85, 38.80]
SFX = [
    (0.00, 'impact-deep', 0.9), (0.02, 'whoosh-fast', 0.6), (0.36, 'pop-whoosh', 0.5),
    *[(0.40 + i * 0.07, 'pop-message', 0.32) for i in range(0, 12, 2)], (1.45, 'ding-tech', 0.5), (3.32, 'pop-hard', 0.5),
    *[(t, 'whoosh-air' if k % 2 else 'whoosh-fast', 0.45) for k, t in enumerate(CUTS)],
    (4.75, 'pop-hard', 0.45), (5.05, 'pop-message', 0.4), (5.35, 'pop-message', 0.4), (6.50, 'pop-whoosh', 0.5), (6.70, 'click-select', 0.6),
    (7.15, 'whoosh-fast', 0.55), (7.48, 'pop-hard', 0.6),
    (8.15, 'typing-laptop', 0.45), (10.18, 'sweep-small', 0.5), (10.62, 'pop-message', 0.45),
    (11.36, 'whoosh-arrow', 0.5), (11.95, 'pop-hard', 0.5), (12.10, 'ui-start', 0.45),
    (13.30, 'click-mouse', 0.7), (13.70, 'click-mouse', 0.7), (14.12, 'click-mouse', 0.7), (14.75, 'click-mouse', 0.7),
    (16.10, 'ding-tech', 0.55), (16.19, 'sparkle', 0.5),
    (16.95, 'pop-message', 0.4), (17.10, 'pop-message', 0.4), (17.40, 'sparkle', 0.5), (18.20, 'sweep-small', 0.45),
    (20.46, 'impact-deep', 0.6), (20.50, 'glitch', 0.5), (22.02, 'sweep-small', 0.6), (22.32, 'pop-hard', 0.5), (22.40, 'ding-tech', 0.5),
    (22.76, 'pop-whoosh', 0.5), (23.53, 'glitch', 0.45), (24.30, 'whoosh-arrow', 0.5), (24.55, 'ding-tech', 0.5),
    (25.40, 'pop-message', 0.35), (25.56, 'pop-message', 0.35), (25.72, 'pop-message', 0.35), (25.95, 'pop-hard', 0.45),
    (26.45, 'sweep-small', 0.5), (27.30, 'click-select', 0.55),
    (29.10, 'click-mouse', 0.6), (29.50, 'whoosh-arrow', 0.5), (30.10, 'pop-hard', 0.55), (31.00, 'ui-start', 0.45),
    (31.44, 'click-select', 0.5), (31.90, 'click-select', 0.5), (32.30, 'click-select', 0.5), (32.40, 'pop-message', 0.4),
    (33.06, 'impact-deep', 0.6), (34.05, 'pop-message', 0.35), (34.17, 'pop-message', 0.35), (34.29, 'pop-message', 0.35),
    (35.05, 'click-select', 0.4), (35.20, 'ding-tech', 0.45), (37.11, 'pop-hard', 0.45), (37.62, 'glitch', 0.5),
    (37.64, 'pop-hard', 0.6), (38.36, 'ding-tech', 0.45),
    *[(38.95 + i * 0.29, 'pop-message', 0.3) for i in range(10)], (41.89, 'impact-deep', 0.5), (42.30, 'whoosh-fast', 0.55),
    (42.42, 'sparkle', 0.55), (42.10, 'riser', 0.35),
    (42.75, 'whoosh-fast', 0.6), (43.29, 'pop-hard', 0.75), (43.30, 'notif-bell', 0.4), (43.88, 'pop-whoosh', 0.5),
    (44.30, 'pop-hard', 0.45), (44.70, 'click-select', 0.7),
]
def adur(p):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(A / p)],
                                capture_output=True, text=True).stdout)
aud, busy = [], {}
for k, (t0, name, vol) in enumerate(sorted(SFX)):
    d = min(adur(f'sfx/{name}.mp3'), DUR - t0, 1.3 if name.startswith('typing') else 2.6)
    tr = next(t for t in range(20, 30) if busy.get(t, -1) <= t0)
    busy[tr] = t0 + d + 0.01
    aud.append(f'  <audio class="clip" id="fx{k:03d}" src="assets/sfx/{name}.mp3" data-start="{t0:.2f}" data-duration="{d:.3f}" '
               f'data-track-index="{tr}" data-volume="{vol}"></audio>')
aud.append(f'  <audio class="clip" id="music" src="assets/music/bed.mp3" data-start="0" data-duration="{DUR}" data-track-index="30" data-volume="1"></audio>')
aud.append(f'  <audio class="clip" id="voice" src="assets/voice.wav" data-start="0" data-duration="{DUR}" data-track-index="31" data-volume="1"></audio>')

# ---------------------------------------------------------------- write
tpl = (ROOT / 'tools/template.html').read_text()
out = (tpl.replace('<!--SHOTS_E-->', shots_html['E']).replace('<!--SHOTS_J-->', shots_html['J'])
          .replace('<div class="tiles">TILES</div>', f'<div class="tiles">{TILES_A}</div>')
          .replace('TILES</div>', TILES + '</div>').replace('CSVROWS', ''.join(rows)).replace('TABS</div>', TABS_H + '</div>')
          .replace('WORDMARK', WM).replace('<!--CAPTIONS-->', '\n'.join(caps)).replace('<!--AUDIO-->', '\n'.join(aud))
          .replace('/*VIS*/', json.dumps(vis)).replace('/*TAP*/', json.dumps(TAP))
          .replace('{{CTA_D}}', f'{DUR - 42.75:.3f}').replace('{{DUR}}', f'{DUR}'))
(ROOT / 'edit/index.html').write_text(out)
print(f'{n} shots, {len(chunks)} captions, {len(SFX)} sfx')
for s1, kind, ws in chunks:
    print(f'{ws[0][0]:6.2f} {kind:5s} ' + ' '.join(('[' + w[1] + ']') if w[2] else w[1] for w in ws))
