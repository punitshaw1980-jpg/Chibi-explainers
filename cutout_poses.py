#!/usr/bin/env python3
"""Cut every pose out of a character poses/expressions sheet (white / light-grid background).
usage: cutout_poses.py sheet1.png [sheet2.png ...] --out poses
Writes poses/<A00>.png (transparent), poses/poses_sheet.jpg (labelled contact sheet) and poses/poses.json.
Sheets are tagged A, B, C... in the order given. Look at poses_sheet.jpg, then list full-body poses in plan['full_poses']."""
import sys, os, json, argparse, cv2, numpy as np
from PIL import Image, ImageDraw
ap = argparse.ArgumentParser(); ap.add_argument('sheets', nargs='+'); ap.add_argument('--out', default='poses'); a = ap.parse_args()
os.makedirs(a.out, exist_ok=True); meta = []; files = []
for si, fn in enumerate(a.sheets):
    tag = chr(ord('A') + si); im = cv2.imread(fn)
    if im is None: sys.exit(f'cannot read {fn}')
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV); mn = im.min(axis=2)
    cand = ((mn > 175) & (hsv[..., 1] < 70)).astype(np.uint8)          # near-white / pale-grid background
    n, lab = cv2.connectedComponents(cand, connectivity=4)
    border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    fg = (~np.isin(lab, list(border))).astype(np.uint8)                 # everything not connected to the border background
    fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))   # drops thin doodles / handwriting
    n2, lab2, stats, _ = cv2.connectedComponentsWithStats(fg, connectivity=8)
    min_area = 0.0035 * im.shape[0] * im.shape[1]
    ids = [i for i in range(1, n2) if stats[i, 4] > min_area]
    ids.sort(key=lambda i: (round(stats[i, 1] / (im.shape[0] / 8)), stats[i, 0]))
    for k, i in enumerate(ids):
        m = (lab2 == i).astype(np.uint8); cnts, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        filled = np.zeros_like(m); cv2.drawContours(filled, cnts, -1, 1, -1); filled = cv2.dilate(filled, np.ones((5, 5), np.uint8))
        al = cv2.GaussianBlur(filled.astype(np.float32), (0, 0), 1.2); ys, xs = np.where(filled > 0)
        y0, y1, x0, x1 = max(0, ys.min() - 6), ys.max() + 6, max(0, xs.min() - 6), xs.max() + 6
        rgba = np.dstack([cv2.cvtColor(im, cv2.COLOR_BGR2RGB), (al * 255).astype(np.uint8)])[y0:y1, x0:x1]
        name = f'{tag}{k:02d}'; Image.fromarray(rgba).save(f'{a.out}/{name}.png'); files.append(f'{a.out}/{name}.png')
        h, w = rgba.shape[:2]
        mk = rgba[..., 3] > 128; rows = mk[int(h * 0.94):int(h * 0.985)]
        bw = float(rows.sum(axis=1).mean() / max(1, mk.any(axis=0).sum()))   # bust poses end in a wide flat cut, full-body in narrow feet
        meta.append(dict(name=name, w=int(w), h=int(h), bottom_width=round(bw, 2), guess='full' if bw < 0.40 else 'bust'))
    print(f'{fn}: {len(ids)} poses')
cols = 7; cw, chh = 220, 300; rows = (len(files) + cols - 1) // cols
sh = Image.new('RGB', (cols * cw, rows * (chh + 16)), (120, 160, 200)); d = ImageDraw.Draw(sh)
for n_, p in enumerate(files):
    im = Image.open(p); im.thumbnail((cw - 8, chh - 8)); x = (n_ % cols) * cw; y = (n_ // cols) * (chh + 16)
    sh.paste(im, (x + 4, y + 16), im); d.text((x + 4, y + 2), os.path.basename(p), fill='white')
sh.save(f'{a.out}/poses_sheet.jpg', quality=88); json.dump(meta, open(f'{a.out}/poses.json', 'w'), indent=1)
print('contact sheet:', f'{a.out}/poses_sheet.jpg', '| full-body guess:', [m['name'] for m in meta if m['guess'] == 'full'])
