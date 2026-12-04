#!/usr/bin/env python3
"""Voiceover -> phrase timing.
  python3 transcribe_align.py --audio voice.mp3 --out phrases.json                 # transcript only (whisper) -> transcript.txt
  python3 transcribe_align.py --audio voice.mp3 --script script.txt --out phrases.json
script.txt = Roman Hinglish, ONE PHRASE PER LINE (a phrase = one breath / one scene idea, 6-14 words).
Uses openai-whisper word timestamps when it is installed AND its model can be downloaded; otherwise falls back to
silence detection + syllable-rate dynamic programming (this fallback was used for all reference reels and works well)."""
import argparse, json, re, subprocess, sys, numpy as np
ap = argparse.ArgumentParser()
ap.add_argument('--audio', required=True); ap.add_argument('--script'); ap.add_argument('--out', default='phrases.json')
ap.add_argument('--model', default='base'); ap.add_argument('--lang', default='hi'); ap.add_argument('--no-whisper', action='store_true')
a = ap.parse_args()
DUR = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', a.audio]).decode().strip())

def whisper_words():
    if a.no_whisper: return None, None
    try:
        import whisper
        m = whisper.load_model(a.model)
        r = m.transcribe(a.audio, word_timestamps=True, language=a.lang, fp16=False)
        words = [(w['word'].strip(), float(w['start']), float(w['end'])) for s in r['segments'] for w in s.get('words', [])]
        return r['text'].strip(), words
    except Exception as e:
        print('[whisper unavailable -> fallback]', type(e).__name__, str(e)[:160], file=sys.stderr); return None, None

text, words = whisper_words()
if text is not None and a.script is None:
    open('transcript.txt', 'w').write(text + '\n'); json.dump([dict(w=w, t0=s, t1=e) for w, s, e in words], open('whisper_words.json', 'w'), ensure_ascii=False, indent=1)
    print('TRANSCRIPT (may be Devanagari):\n' + text + '\n-> rewrite as Roman Hinglish, one phrase per line, save script.txt and rerun with --script'); sys.exit(0)
if a.script is None:
    sys.exit('No script given and whisper could not run. Ask the user to paste the script text (or enable whisper, see SKILL.md).')

phr = [l.strip() for l in open(a.script, encoding='utf-8') if l.strip()]
def syl(p):
    return sum(4 if re.sub(r'\W', '', w).isdigit() else max(1, len(re.findall(r'[aeiouy]+', re.sub(r'[^A-Za-z]', '', w).lower()))) for w in p.split())
S = [syl(p) for p in phr]

# silence intervals: from whisper word gaps if available, else ffmpeg silencedetect
sil = []
if words:
    prev = 0.0
    for w, s, e in words:
        if s - prev > 0.03: sil.append((prev, s))
        prev = max(prev, e)
    if DUR - prev > 0.03: sil.append((prev, DUR))
    source = 'whisper word timestamps'
else:
    out = subprocess.run(f'ffmpeg -i "{a.audio}" -af silencedetect=noise=-30dB:d=0.045 -f null - 2>&1 | grep silence_', shell=True, capture_output=True, text=True).stdout
    st = None
    for l in out.splitlines():
        m = re.search(r'silence_start: ([\d.]+)', l)
        if m: st = max(0.0, float(m.group(1)))
        m = re.search(r'silence_end: ([\d.]+)', l)
        if m and st is not None: sil.append((st, float(m.group(1)))); st = None
    if st is not None: sil.append((st, DUR))
    source = 'silence detection + syllable DP'
speech_end = sil[-1][0] if sil and sil[-1][1] >= DUR - 0.05 else DUR
gaps = [(s, e) for s, e in sil if s > 0.3 and e < speech_end - 0.05]
K = len(phr) - 1; G = len(gaps)
if G < K: sys.exit(f'only {G} pauses found for {K} phrase boundaries - use fewer/longer phrases')

def spoken(t0, t1):
    tot = t1 - t0
    for s, e in sil:
        o = min(e, t1) - max(s, t0)
        if o > 0: tot -= o
    return tot
rate = sum(S) / max(0.1, spoken(0, speech_end))
def seg_cost(t0, t1, k):
    d = spoken(t0, t1); exp = S[k] / rate; return (d - exp) ** 2 / max(exp, 0.3)
mid = [(g[0] + g[1]) / 2 for g in gaps]; glen = [g[1] - g[0] for g in gaps]
INF = 1e18
if K == 0: bounds = [0.0, DUR]
else:
    cost = np.full((K, G), INF); prv = np.zeros((K, G), int)
    for g in range(G): cost[0][g] = seg_cost(0, mid[g], 0) - 1.2 * glen[g]
    for k in range(1, K):
        for g in range(k, G):
            for h in range(k - 1, g):
                c = cost[k - 1][h] + seg_cost(mid[h], mid[g], k) - 1.2 * glen[g]
                if c < cost[k][g]: cost[k][g] = c; prv[k][g] = h
    best = INF; bg = 0
    for g in range(K - 1, G):
        c = cost[K - 1][g] + seg_cost(mid[g], speech_end, K)
        if c < best: best = c; bg = g
    idx = [bg]
    for k in range(K - 1, 0, -1): idx.append(prv[k][idx[-1]])
    idx = idx[::-1]; bounds = [0.0] + [mid[g] for g in idx] + [DUR]
res = [dict(i=k, text=p, t0=round(bounds[k], 2), t1=round(bounds[k + 1], 2)) for k, p in enumerate(phr)]
json.dump(dict(duration=round(DUR, 3), source=source, phrases=res), open(a.out, 'w'), indent=1, ensure_ascii=False)
print('timing source:', source)
for r, s in zip(res, S): print(f"{r['i']:2d} {r['t0']:6.2f}-{r['t1']:6.2f} ({(r['t1'] - r['t0']):.2f}s, {s:2d}syl, {s / max(0.1, r['t1'] - r['t0']):.1f} syl/s)  {r['text']}")
print('CHECK: syl/s should be roughly similar across phrases (4-7). A phrase far off means a wrong boundary - split/merge phrases and rerun.')
