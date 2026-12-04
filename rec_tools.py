#!/usr/bin/env python3
"""Screen-recording helpers.
  normalize  in.mp4 out.mp4        -> constant 30fps, width 720 (REQUIRED before use in a plan; phone recordings are variable-fps)
  events     clip.cfr.mp4          -> timeline of UI changes (taps / page loads) with approx position
  grid       clip.cfr.mp4 T [x0 y0 x1 y1] [scale] out.png -> frame at T seconds with a coordinate grid (real pixel coords)
  sheet      clip.cfr.mp4 out.jpg [step_s] -> contact sheet of the clip
"""
import sys, subprocess, cv2, numpy as np
from PIL import Image, ImageDraw
cmd = sys.argv[1]
if cmd == 'normalize':
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', sys.argv[2], '-vf', 'fps=30,scale=720:-2', '-an', '-c:v', 'libx264', '-crf', '14', '-pix_fmt', 'yuv420p', sys.argv[3]], check=True)
    c = cv2.VideoCapture(sys.argv[3]); print('ok', int(c.get(3)), 'x', int(c.get(4)), 'frames', int(c.get(7)), 'dur', round(c.get(7) / 30, 2))
elif cmd == 'events':
    cap = cv2.VideoCapture(sys.argv[2]); prev = None; i = 0; ev = []
    while True:
        ok, f = cap.read()
        if not ok: break
        g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(float)
        if prev is not None:
            d = np.abs(g - prev); m = d.mean()
            if m > 0.5:
                ys, xs = np.where(d > 30); ev.append((i / 30, round(m, 2), int(xs.mean()) if len(xs) else -1, int(ys.mean()) if len(ys) else -1))
        prev = g; i += 1
    last = -9
    for e in ev:
        if e[0] - last > 0.15: print(f't={e[0]:.2f}s  change={e[1]}  near=({e[2]},{e[3]})')
        last = e[0]
    print('NOTE: a tap usually happens ~0.05-0.3s BEFORE the big change. Confirm with `grid` on the frames around it.')
elif cmd == 'grid':
    cap = cv2.VideoCapture(sys.argv[2]); T = float(sys.argv[3]); cap.set(cv2.CAP_PROP_POS_FRAMES, int(round(T * 30))); ok, f = cap.read()
    im = Image.fromarray(cv2.cvtColor(f, cv2.COLOR_BGR2RGB)); out = sys.argv[-1]
    nums = [float(x) for x in sys.argv[4:-1]]
    box = tuple(int(v) for v in nums[:4]) if len(nums) >= 4 else (0, 0, im.width, im.height); s = nums[4] if len(nums) >= 5 else 1.0
    x0, y0, x1, y1 = box; c = im.crop(box); d = ImageDraw.Draw(c)
    for x in range((x0 // 50 + 1) * 50, x1, 50):
        d.line([(x - x0, 0), (x - x0, y1 - y0)], fill=(255, 0, 0), width=1); d.text((x - x0 + 2, 2), str(x), fill=(255, 0, 0))
    for y in range((y0 // 50 + 1) * 50, y1, 50):
        d.line([(0, y - y0), (x1 - x0, y - y0)], fill=(0, 0, 255), width=1); d.text((2, y - y0 + 2), str(y), fill=(0, 0, 255))
    c.resize((int(c.width * s), int(c.height * s))).save(out); print('saved', out)
elif cmd == 'sheet':
    cap = cv2.VideoCapture(sys.argv[2]); step = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0; ims = []; t = 0.0; n = int(cap.get(7))
    while t * 30 < n:
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(t * 30)); ok, f = cap.read()
        if not ok: break
        im = Image.fromarray(cv2.cvtColor(f, cv2.COLOR_BGR2RGB)); im = im.resize((130, int(130 * im.height / im.width)))
        ImageDraw.Draw(im).text((3, 3), f'{t:.1f}s', fill=(255, 0, 0)); ims.append(im); t += step
    cols = 12; rows = (len(ims) + cols - 1) // cols; h = ims[0].height
    sh = Image.new('RGB', (cols * 130, rows * h), 'white')
    for i, im in enumerate(ims): sh.paste(im, ((i % cols) * 130, (i // cols) * h))
    sh.save(sys.argv[3], quality=85); print('saved', sys.argv[3], len(ims), 'frames')
