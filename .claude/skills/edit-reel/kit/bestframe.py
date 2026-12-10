"""Thumbnail helpers for Reel Studio. Runs with the effects skill's Python (numpy, opencv, mediapipe, pillow):
reelkit.py calls it, you don't need to.

  frames <video> <outdir> <n> <yunet.onnx>
      Scores a frame every 0.2 s: sharpness (Laplacian variance), face size and centring, both eyes open
      (eye-region contrast vs. the face), mouth not wide open. Keeps the best <n>, at least 1.5 s apart, as full-size
      PNGs (best_01.png ...) plus sheet.jpg with their numbers, and scores.json.
  cutout <in> <out.png> <selfie_segmenter.tflite>
      Person cut-out with a soft, guided alpha edge (fallback when Apple Vision isn't available).
"""
import json, sys, os
import numpy as np
import cv2


def eye_open_score(gray, lm):
    """YuNet landmarks: right eye, left eye, nose, mouth right, mouth left. An open eye has a dark pupil inside a
    lighter band, so the contrast in a small box around each eye point is higher than for a closed lid."""
    h, w = gray.shape
    sc = []
    iod = max(8.0, float(np.hypot(lm[0][0] - lm[1][0], lm[0][1] - lm[1][1])))
    r = int(iod * 0.22)
    for ex, ey in lm[:2]:
        x0, y0, x1, y1 = int(ex - r), int(ey - r * 0.6), int(ex + r), int(ey + r * 0.6)
        if x0 < 0 or y0 < 0 or x1 >= w or y1 >= h:
            return 0.0
        patch = gray[y0:y1, x0:x1].astype(np.float32)
        sc.append(float(patch.std()) / (float(patch.mean()) + 1))
    return min(sc)


def frames(video, outdir, n, yunet):
    os.makedirs(outdir, exist_ok=True)
    cap = cv2.VideoCapture(video)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    W, H = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    sw = 540
    sh = int(H * sw / W)
    fd = cv2.FaceDetectorYN.create(yunet, '', (sw, sh), 0.6, 0.3, 20)
    step = max(1, int(round(fps * 0.2)))
    cands, i = [], 0
    while True:
        ok = cap.grab()
        if not ok:
            break
        if i % step == 0:
            ok, fr = cap.retrieve()
            if ok:
                small = cv2.resize(fr, (sw, sh))
                _, f = fd.detect(small)
                if f is not None and len(f):
                    r = max(f, key=lambda r: r[2] * r[3])
                    x, y, fw, fh = r[:4]
                    lm = r[4:14].reshape(5, 2)
                    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
                    fx0, fy0 = max(0, int(x)), max(0, int(y))
                    face = gray[fy0:int(y + fh), fx0:int(x + fw)]
                    if face.size:
                        sharp = cv2.Laplacian(face, cv2.CV_64F).var()
                        size = fw / sw
                        centre = 1 - abs((x + fw / 2) / sw - 0.5) * 2
                        eyes = eye_open_score(gray, lm)
                        mouth = abs(lm[3][1] - lm[2][1]) / max(fh, 1)   # nose->mouth distance grows when mouth opens wide
                        cands.append(dict(t=round(i / fps, 2), sharp=float(sharp), size=float(size), centre=float(centre),
                                          eyes=float(eyes), mouth=float(mouth), conf=float(r[-1])))
        i += 1
    cap.release()
    if not cands:
        sys.exit("no face found in the video")
    sharp_n = np.percentile([c['sharp'] for c in cands], 90) or 1
    eyes_n = np.percentile([c['eyes'] for c in cands], 90) or 1
    mouth_med = float(np.median([c['mouth'] for c in cands]))
    for c in cands:
        c['score'] = round(min(1.0, c['sharp'] / sharp_n) * 0.35 + min(1.0, c['eyes'] / eyes_n) * 0.30
                           + min(1.0, c['size'] / 0.45) * 0.15 + c['centre'] * 0.10
                           + (0.10 if c['mouth'] <= mouth_med * 1.15 else 0.0), 4)
    cands.sort(key=lambda c: -c['score'])
    best = []
    for c in cands:
        if all(abs(c['t'] - b['t']) >= 1.5 for b in best):
            best.append(c)
        if len(best) >= n:
            break
    cap = cv2.VideoCapture(video)
    tiles = []
    for k, c in enumerate(best, 1):
        cap.set(cv2.CAP_PROP_POS_MSEC, c['t'] * 1000)
        ok, fr = cap.read()
        if not ok:
            continue
        c['file'] = os.path.join(outdir, f'best_{k:02d}.png')
        cv2.imwrite(c['file'], fr)
        t = cv2.resize(fr, (270, int(H * 270 / W)))
        cv2.rectangle(t, (0, 0), (120, 40), (0, 0, 0), -1)
        cv2.putText(t, f'#{k} {c["t"]:.1f}s', (6, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        tiles.append(t)
    cap.release()
    cols = 4
    while len(tiles) % cols:
        tiles.append(np.zeros_like(tiles[0]))
    rows = [np.hstack(tiles[r:r + cols]) for r in range(0, len(tiles), cols)]
    cv2.imwrite(os.path.join(outdir, 'sheet.jpg'), np.vstack(rows))
    with open(os.path.join(outdir, 'scores.json'), 'w') as f:
        json.dump(best, f, indent=1)
    for k, c in enumerate(best, 1):
        print(f"#{k} t={c['t']:6.2f}s score {c['score']:.3f}  sharp {c['sharp']:.0f}  eyes {c['eyes']:.2f}  face {c['size']:.2f}")
    print(os.path.join(outdir, 'sheet.jpg'))


def cutout(src, out, model):
    import mediapipe as mp
    from mediapipe.tasks.python import vision
    from mediapipe.tasks.python.core.base_options import BaseOptions
    bgr = cv2.imread(src)
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
        base_options=BaseOptions(model_asset_path=model), output_confidence_masks=True, output_category_mask=False))
    m = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb))).confidence_masks[-1]
    m = m.numpy_view().astype(np.float32).reshape(m.height, m.width)
    m = cv2.resize(m, (rgb.shape[1], rgb.shape[0]))
    I = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255
    r, eps = 8, 2e-3
    box = lambda x: cv2.boxFilter(x, -1, (2 * r + 1, 2 * r + 1))
    mI, mp_ = box(I), box(m)
    a = (box(I * m) - mI * mp_) / (box(I * I) - mI * mI + eps)
    b = mp_ - a * mI
    m = np.clip(box(a) * I + box(b), 0, 1)
    m = np.clip((m - 0.5) * 1.8 + 0.5, 0, 1)
    rgba = np.dstack([bgr, (m * 255).astype(np.uint8)])
    ys, xs = np.where(m > 0.1)
    if len(ys):
        rgba = rgba[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    cv2.imwrite(out, rgba)
    print(f'{out} (MediaPipe cut-out)')


if __name__ == '__main__':
    a = sys.argv[1:]
    if a and a[0] == 'frames':
        frames(a[1], a[2], int(a[3]), a[4])
    elif a and a[0] == 'cutout':
        cutout(a[1], a[2], a[3])
    else:
        sys.exit(__doc__)
