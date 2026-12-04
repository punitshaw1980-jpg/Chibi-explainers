#!/usr/bin/env python3
"""Render a reel:  python3 render_reel.py --plan plan.json --phrases phrases.json --voice voice.mp3 --out reel.mp4
Quick preview of single frames:  ... --test 1.0 4.5 9.0   (writes test.jpg contact sheet)"""
import argparse, json, subprocess, sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine
from engine import *

ap = argparse.ArgumentParser()
ap.add_argument('--plan', required=True); ap.add_argument('--phrases', required=True)
ap.add_argument('--voice', required=True); ap.add_argument('--out', default='reel.mp4')
ap.add_argument('--test', nargs='*', type=float); ap.add_argument('--test-out', default='test.jpg')
a = ap.parse_args()
plan = json.load(open(a.plan)); ph = json.load(open(a.phrases))
phrases = ph['phrases'] if isinstance(ph, dict) else ph
engine.load_plan(plan, phrases)
dur = (ph.get('duration') if isinstance(ph, dict) else None) or float(subprocess.check_output(
    ['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', a.voice]).decode().strip())

if a.test:
    ts = sorted(a.test); ims = [engine.frame(t).resize((360, 640)) for t in ts]
    cols = min(len(ims), 6); rows = (len(ims) + cols - 1) // cols
    sh = Image.new('RGB', (cols * 360, rows * 640))
    for i, im in enumerate(ims): sh.paste(im, ((i % cols) * 360, (i // cols) * 640))
    sh.save(a.test_out, quality=90); print('wrote', a.test_out, sh.size); sys.exit(0)

N = int(dur * 30) + 1
tmp_v = a.out + '.noaudio.mp4'; tmp_a = a.out + '.mix.wav'
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '30', '-i', '-',
                      '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', tmp_v], stdin=subprocess.PIPE)
t0 = time.time()
for f in range(N):
    p.stdin.write(engine.frame(f / 30).tobytes())
    if f % 90 == 0: print(f'{f}/{N}  {time.time() - t0:.0f}s', flush=True)
p.stdin.close(); p.wait()
engine.build_mix(plan, a.voice, tmp_a)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', tmp_v, '-i', tmp_a, '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', a.out], check=True)
os.remove(tmp_v); os.remove(tmp_a); print('done ->', a.out)
