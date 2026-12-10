# Reel Studio starter: copied from a finished reel in this style. /edit-reel copies it into each new reel and
# replaces every table row (timings, shots, captions, SFX) with that reel's beats; the mechanics stay.
"""Builds edit/index.html for reel 13 (5 Claude connectors, v2 edit) from tools/template.html.
Timings are seconds on source/voice.wav (jump-cut by tools/jumpcut.py, 50.53 s); words from study/raw/words.json.
Layout: speaker (edit/assets/cam.mp4, 1080 x 960 crop of the HeyGen 9:16 render) shows only in SPLIT windows,
visuals 1080 x 960 on top. Everywhere else the visuals are full screen (1080 x 1920).
B-roll shots are pre-cut by tools/prep_media.py (it imports SHOTS from here) into edit/assets/shots/<id>.mp4."""
import json, html, pathlib, subprocess, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
DUR = 50.53
TOP_H = 960

SPLIT = [(0.00, 2.28),    # "Here are five powerful Claude connectors"
         (9.22, 10.95),   # "First, Perplexity."
         (15.94, 17.46),  # "Second, Firecrawl."
         (22.96, 24.59),  # "Third, PostHog."
         (29.53, 31.13),  # "Fourth, Playwright."
         (35.48, 37.63),  # "And fifth, Composio."
         (47.76, 50.53)]  # "Comment CONNECT for the setup guide and starter prompts"


def is_split(t):
    return any(a - 1e-6 <= t < b - 1e-6 for a, b in SPLIT)


P = 'broll/pages/'
S = 'broll/stock/'
H = 'broll/higgsfield/'
# kinds: ui (template block), intro (connector intro card, split), vid (B-roll, pre-cut by prep_media.py)
#   vid spec: src (mp4 or png), ms (in-point), mode 'cover' (full-bleed crop; xc = x centre 0..1) or 'ui' (sharp video
#   over a blurred copy; z = zoom, cx/cy = crop centre 0..1), pill = blue pill text, ui='name' adds a template overlay
SHOTS = [
    (0.00, 'vid', dict(src=H + 'hook-claude-core-plugs.mp4', ms=0.0, mode='cover', xc=0.5, ui='hook')),
    (2.28, 'ui', dict(ui='compete')),
    (4.24, 'ui', dict(ui='issues')),
    (5.38, 'ui', dict(ui='apps')),
    (7.35, 'ui', dict(ui='save')),
    (8.29, 'ui', dict(ui='list')),
    (9.22, 'intro', dict(n='01', logo='perplexity', name='perplexity', sub='fresh web research', at=9.98)),
    (10.95, 'vid', dict(src=P + 'perplexity_landing_1920x1080.png', ms=0, mode='ui', z=1.7, cx=0.5, cy=0.42, pill='fresh web research')),
    (13.23, 'ui', dict(ui='pplx')),
    (15.94, 'intro', dict(n='02', logo='firecrawl', name='firecrawl', sub='pages → data', at=16.57)),
    (17.46, 'vid', dict(src=P + 'firecrawl_landing_scroll_1080x1920.mp4', ms=0.6, mode='cover', xc=0.5, pill='public pages')),
    (18.96, 'ui', dict(ui='crawl')),
    (22.96, 'intro', dict(n='03', logo='posthog', name='posthog', sub='product analytics', at=23.57)),
    (24.59, 'vid', dict(src=P + 'posthog_landing_1920x1080.png', ms=0, mode='ui', z=1.55, cx=0.4, cy=0.3, pill='your analytics')),
    (26.71, 'ui', dict(ui='funnel')),
    (28.40, 'ui', dict(ui='error')),
    (29.53, 'intro', dict(n='04', logo='playwright', name='playwright', sub='browser hands', at=30.15)),
    (31.13, 'vid', dict(src=P + 'playwright_landing_scroll_1080x1920.mp4', ms=0.3, mode='cover', xc=0.5, pill='controls a browser')),
    (32.80, 'ui', dict(ui='signup')),
    (35.48, 'intro', dict(n='05', logo='composio', name='composio', sub='all your apps', at=36.85)),
    (37.63, 'ui', dict(ui='hub')),
    (41.60, 'ui', dict(ui='auth')),
    (44.19, 'camfull', dict()),   # 100% speaker: "Research the market, understand the problem…"
    (45.44, 'ui', dict(ui='flow')),
    (47.76, 'ui', dict(ui='comment')),
]

CAPS = [
    (0.01, 'here are 5 powerful'), (1.18, 'claude connectors'), (2.28, 'that help you research competitors,'),
    (4.24, 'find website issues,'), (5.38, 'and get work done'), (6.41, 'across your apps.'),
    (7.35, 'save this reel.'), (8.29, "here's what to connect."),
    (9.22, 'first, perplexity.'), (10.95, 'give claude access'), (11.97, 'to fresh web research.'),
    (13.23, 'ask it to compare competitors'), (14.81, 'and bring back sources.'),
    (15.94, 'second, firecrawl.'), (17.46, 'turn public website pages'), (18.96, 'into structured information,'),
    (20.24, 'like competitor pricing,'), (21.71, 'features, and messaging.'),
    (22.96, 'third, posthog.'), (24.59, 'connect your product analytics'), (26.17, 'so claude can investigate'),
    (27.25, 'where users drop off'), (28.23, 'and which errors they hit.'),
    (29.53, 'fourth, playwright.'), (31.13, 'let claude use a browser.'), (32.80, 'click buttons,'),
    (33.82, 'fill forms,'), (34.28, 'and test your signup flow.'),
    (35.48, 'and fifth, composio.'), (37.63, 'connect apps like'), (39.09, 'gmail, notion, and github'),
    (40.42, 'through one integration.'), (41.60, 'you still authorize'), (42.90, 'the accounts it can use.'),
    (44.19, 'research the market,'), (45.44, 'understand the problem,'), (46.82, 'then test the fix.'),
    (47.76, 'comment "connect"'), (48.69, 'for the setup guide'), (49.49, 'and starter prompts.'),
]

# speaker framing per window: alternate punch-ins so every return to the speaker reads as an editor's jump cut
PUNCH = [(0.0, 1.0), (1.18, 1.12), (9.22, 1.08), (9.98, 1.0), (15.94, 1.0), (16.57, 1.1), (22.96, 1.1), (23.57, 1.0),
         (29.53, 1.0), (30.15, 1.1), (35.48, 1.08), (36.08, 1.0), (36.85, 1.12), (44.19, 1.0), (47.76, 1.1), (48.69, 1.0)]
CAMFULL_PUNCH = [(44.19, 1.0), (44.94, 1.12)]

# sound: (start, file, volume[, max duration])
SFX = [
    # hook
    (0.00, 'new-impact-big-cinematic', 0.32, 1.2), (0.05, 'new-riser-cinematic-synth', 0.16, 2.2),
    (0.46, 'pop-hard', 0.35), (0.62, 'click-select', 0.3), (0.78, 'click-select', 0.3), (0.94, 'click-select', 0.3),
    (1.10, 'click-select', 0.3), (1.26, 'click-select', 0.3), (1.53, 'sparkle', 0.25),
    (2.28, 'new-swoosh-fast-transition', 0.35), (2.60, 'pop-message', 0.28), (2.80, 'pop-message', 0.28),
    (3.00, 'pop-message', 0.28), (3.30, 'whoosh-air', 0.25),
    (4.24, 'new-glitch-digital-break', 0.32), (4.40, 'pop-hard', 0.3), (4.55, 'pop-hard', 0.3), (4.70, 'pop-hard', 0.3),
    (5.38, 'whoosh-fast', 0.32), (5.70, 'pop-whoosh', 0.26), (5.90, 'pop-whoosh', 0.26), (6.10, 'pop-whoosh', 0.26),
    (6.45, 'new-success-software-tone', 0.25),
    # save + list
    (7.35, 'new-swoosh-fast-transition', 0.3), (7.62, 'pop-hard', 0.4), (7.66, 'sparkle', 0.25),
    (8.29, 'whoosh-arrow', 0.25),
    # intros
    (9.22, 'new-impact-big-cinematic', 0.22, 1.0), (15.94, 'new-impact-big-cinematic', 0.22, 1.0),
    (22.96, 'new-impact-big-cinematic', 0.22, 1.0), (29.53, 'new-impact-big-cinematic', 0.22, 1.0),
    (35.48, 'new-impact-big-cinematic', 0.22, 1.0),
    # perplexity
    (13.35, 'typing-laptop', 0.18, 1.0), (14.40, 'ui-start', 0.22), (14.85, 'pop-message', 0.25), (15.05, 'pop-message', 0.25),
    (15.25, 'pop-message', 0.25), (15.45, 'ding-tech', 0.25),
    # firecrawl
    (19.10, 'new-glitch-scifi-rewind-transition', 0.18, 0.8), (20.30, 'click-select', 0.35), (21.10, 'click-select', 0.35),
    (21.75, 'click-select', 0.35), (22.40, 'new-success-software-tone', 0.22),
    # posthog
    (26.90, 'whoosh-air', 0.22), (27.81, 'new-glitch-digital-break', 0.2), (28.50, 'pop-hard', 0.32), (28.77, 'click-mouse', 0.3),
    # playwright
    (33.12, 'click-mouse', 0.35), (33.40, 'typing-laptop', 0.2, 0.8), (34.28, 'click-mouse', 0.35),
    (34.70, 'pop-message', 0.26), (34.90, 'pop-message', 0.26), (35.10, 'ding-tech', 0.28),
    # composio
    (38.30, 'pop-whoosh', 0.26), (39.09, 'click-select', 0.35), (39.51, 'click-select', 0.35), (40.05, 'click-select', 0.35),
    (40.85, 'new-success-fantasy-notification', 0.22),
    (42.40, 'click-mouse', 0.35), (43.10, 'new-success-software-tone', 0.25),
    # flow + cta
    (44.19, 'whoosh-fast', 0.3), (45.50, 'click-select', 0.35), (46.30, 'click-select', 0.35), (47.11, 'click-select', 0.35),
    (47.40, 'new-levelup-experience-increased', 0.2),
    (48.10, 'typing-laptop', 0.2, 0.45), (48.60, 'pop-hard', 0.35), (49.40, 'notif-bell', 0.28), (50.00, 'sparkle', 0.3),
]
special = {round(s[0], 2) for s in SFX}
for t0, kind, spec in SHOTS[1:]:
    if round(t0, 2) in special:
        continue
    SFX.append((t0, 'sweep-small' if len(SFX) % 2 else 'whoosh-arrow', 0.2))
MUSIC = ('infected-mushroom-vibes', 0.15)


def dur_of(path):
    out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(path)],
                         capture_output=True, text=True).stdout.strip()
    return float(out)


SEL = '<div class="sel">' + ''.join(f'<i class="h {p}"></i>' for p in ('tl', 'tc', 'tr', 'ml', 'mr', 'bl', 'bc', 'br')) + '</div>'
CURSOR = ('<svg class="cur pre" width="42" height="52" viewBox="0 0 18 22"><path d="M1.5 1.5 L1.5 17.5 L5.8 13.6 L8.7 20.2 '
          'L11.4 19 L8.6 12.5 L14.4 12.5 Z" fill="#141318" stroke="#fff" stroke-width="1.5" stroke-linejoin="round"/></svg>')
TICK = ('<svg width="44" height="44" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" '
        'stroke-linejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>')
XMARK = ('<svg width="52" height="52" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="3.4" stroke-linecap="round">'
         '<path d="M6 6l12 12M18 6 6 18"/></svg>')
OKMARK = TICK.replace('width="44" height="44"', 'width="56" height="56"')


def paper(h):
    tick = 'stroke-dasharray="2 22" stroke-width="14" stroke-opacity="0.35"'
    arcs = f'<circle cx="1240" cy="-60" r="900"/><circle cx="1240" cy="-60" r="900" {tick}/>'
    if h > 1500:
        arcs += (f'<circle cx="-260" cy="2150" r="820"/><circle cx="-260" cy="2150" r="820" {tick}/>'
                 '<line x1="0" y1="1330" x2="1080" y2="1310" stroke-opacity="0.3"/>')
    else:
        arcs += f'<circle cx="-300" cy="1130" r="640"/><circle cx="-300" cy="1130" r="640" {tick}/>'
    nums = ''.join(f'<div class="rnum" style="left:11px;top:{round(266.67 * k) - 10}px">{5 + 5 * k}</div>'
                   f'<div class="rnum" style="right:11px;top:{round(266.67 * k) - 10}px">{5 + 5 * k}</div>'
                   for k in range(1, 8) if 266.67 * k < h - 30)
    return (f'<div class="paper"><svg width="1080" height="{h}" viewBox="0 0 1080 {h}"><g fill="none" stroke="#96969C" '
            f'stroke-opacity="0.45" stroke-width="1.6">{arcs}</g></svg>{nums}</div>')


def intro_html(s, t0, timing):
    """Split-window tool intro: logo tile dragged in, number pill, tool name typed on, role in grey."""
    return (f'<div class="clip fillv blk" {timing}>{paper(TOP_H)}'
            f'<div class="inum" style="top:70px"><span class="bpill pre" data-at="{t0 + 0.05:.2f}"><i>{s["n"]} / 05</i></span></div>'
            f'<div class="bx itile pre" data-drag="{t0 + 0.02:.2f}" style="left:390px;top:180px;width:300px;height:300px">'
            f'<div class="bcard"><img src="assets/logos/{s["logo"]}.png"></div>{SEL}</div>'
            f'<div class="t1" style="top:540px;font-size:{88 if len(s["name"]) < 14 else 76}px"><span class="tw" data-at="{s["at"]:.2f}">{s["name"]}</span></div>'
            f'<div class="kick pop pre" data-at="{s["at"] + 0.3:.2f}" style="top:660px;font-size:40px">for: {s["sub"]}</div>'
            f'{CURSOR}</div>')


def build():
    for a, b in SPLIT:
        for edge in (a, b):
            assert edge in (0.0, DUR) or any(abs(t - edge) < 1e-6 for t, _, _ in SHOTS), f'split edge {edge} is not a cut'
    shots_html, shot_meta = [], []
    for i, (t0, kind, s) in enumerate(SHOTS):
        t1 = SHOTS[i + 1][0] if i + 1 < len(SHOTS) else DUR
        d = round(t1 - t0, 3)
        sid = f'sh{i:02d}'
        full = not is_split(t0)
        H = 1920 if full else TOP_H
        timing = f'id="c-{sid}" data-start="{t0:.2f}" data-duration="{d:.3f}"'
        kb = 'none'
        if kind == 'vid':
            f = f'shots/{sid}.mp4'
            assert (ROOT / 'edit/assets' / f).exists(), f'missing {f} (run tools/prep_media.py)'
            inner = f'<video class="clip fillv" src="assets/{f}" {timing} data-media-start="0" muted playsinline></video>'
            if s.get('pill'):
                top = s.get('pt', 1090)
                inner += (f'<div class="clip ovp" id="ov-{sid}" data-start="{t0:.2f}" data-duration="{d:.3f}" style="top:{top}px">'
                          f'<span class="bpill big pre" data-at="{t0 + 0.06:.2f}">'
                          f'<i>{html.escape(s["pill"])}</i></span></div>')
            if s.get('ui'):
                inner += f'<!--UI:{s["ui"]}:id="ov2-{sid}" data-start="{t0:.2f}" data-duration="{d:.3f}":{H}-->'
            kb = 'in' if s['mode'] == 'cover' else 'out'
        elif kind == 'camfull':
            inner = (f'<video class="clip fillv" src="assets/cam-full.mp4" {timing} data-media-start="{t0:.2f}" '
                     f'muted playsinline></video>')
            kb = 'camfull'
        elif kind == 'intro':
            inner = intro_html(s, t0, timing)
        elif kind == 'ui':
            inner = f'<!--UI:{s["ui"]}:{timing}:{H}-->'
        cls = 'kb full' if full else 'kb'
        shots_html.append(f'  <div class="{cls}" style="z-index:{i + 1}"><div class="kz" id="kb-{sid}">{inner}</div></div>')
        shot_meta.append(dict(id=sid, t0=t0, t1=t1, kb=kb, kind=kind, full=full))

    caps_html = []
    for i, (t0, txt) in enumerate(CAPS):
        t1 = CAPS[i + 1][0] if i + 1 < len(CAPS) else DUR
        caps_html.append(f'  <div class="clip cap" id="cp{i:02d}" data-start="{t0:.2f}" data-duration="{t1 - t0:.3f}">'
                         f'<span class="in">{html.escape(txt)}</span></div>')

    audio_html, lens = [], {}
    for k, item in enumerate(sorted(SFX)):
        t0, name, vol = item[:3]
        if name not in lens:
            lens[name] = dur_of(ROOT / 'edit/assets/sfx' / f'{name}.mp3')
        d = min(item[3] if len(item) > 3 else lens[name], lens[name], DUR - t0)
        audio_html.append(f'  <audio class="clip" id="fx{k:03d}" src="assets/sfx/{name}.mp3" data-start="{t0:.2f}" '
                          f'data-duration="{d:.3f}" data-volume="{vol}"></audio>')
    audio_html.append(f'  <audio class="clip" id="music" src="assets/music/{MUSIC[0]}.mp3" data-start="0" '
                      f'data-duration="{DUR}" data-volume="{MUSIC[1]}" data-fade-in="0.05" data-fade-out="1.5"></audio>')

    tpl = (ROOT / 'tools/template.html').read_text()
    lib = dict(re.findall(r'<template id="ui-([a-z0-9]+)">(.*?)</template>', tpl, re.S))
    tpl = re.sub(r'<template id="ui-[a-z0-9]+">.*?</template>\s*', '', tpl, flags=re.S)
    tpl = re.sub(r'<!-- [0-9.]+ [^>]*-->\s*', '', tpl)
    out = '\n'.join(shots_html)
    for name, block in lib.items():
        m = re.search(rf'<!--UI:{name}:(.*?):(\d+)-->', out)
        if m:
            b = block.strip().replace('data-ui="' + name + '"', f'data-ui="{name}" {m.group(1)}', 1)
            out = out.replace(m.group(0), b.replace('<!--PAPER-->', paper(int(m.group(2)))).replace('<!--CUR-->', CURSOR))
    missing = re.findall(r'<!--UI:([a-z0-9]+):', out)
    assert not missing, f'missing UI blocks: {missing}'
    out = (out.replace('<div class="sel"></div>', SEL).replace('<!--TICK-->', TICK)
              .replace('<!--X-->', XMARK).replace('<!--OK-->', OKMARK))
    # selection boxes with a custom colour keep their style attribute
    out = re.sub(r'<div class="sel" style="([^"]*)"></div>',
                 lambda m: SEL.replace('<div class="sel">', f'<div class="sel" style="{m.group(1)}">'), out)

    edit = dict(dur=DUR, shots=shot_meta, caps=[c[0] for c in CAPS], punch=PUNCH, campunch=CAMFULL_PUNCH)
    tpl = (tpl.replace('<!--SHOTS-->', out).replace('<!--CAPTIONS-->', '\n'.join(caps_html))
              .replace('<!--AUDIO-->', '\n'.join(audio_html))
              .replace('/*EDIT*/null', json.dumps(edit)).replace('{{DUR}}', f'{DUR}'))
    (ROOT / 'edit/index.html').write_text(tpl)
    n_full = sum(1 for m in shot_meta if m['full'])
    print(f'{len(SHOTS)} shots ({n_full} full screen), {len(CAPS)} captions, {len(audio_html)} audio clips')
    print('speaker visible for', round(sum(b - a for a, b in SPLIT) + sum(m['t1'] - m['t0'] for m in shot_meta if m['kind'] == 'camfull'), 2), 's of', DUR)


if __name__ == '__main__':
    build()
