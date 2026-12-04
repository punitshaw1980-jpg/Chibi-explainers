# Turning a screen recording into tap-highlighted scenes

1. **Normalize** (mandatory): `python3 scripts/rec_tools.py normalize raw.mp4 rec.cfr.mp4` -> constant 30 fps, 720 wide. Phone screen recordings are variable fps; without this, timestamps drift by seconds.
2. **See it**: `rec_tools.py sheet rec.cfr.mp4 sheet.jpg 1.0` and view it. Note which screens appear, loading waits, keyboards.
3. **Find taps**: `rec_tools.py events rec.cfr.mp4`. Big changes (> 3) are page/menu changes; the tap is ~0.05-0.3 s before. Confirm by viewing frames around it.
4. **Get coordinates**: `rec_tools.py grid rec.cfr.mp4 <t> x0 y0 x1 y1 <scale> out.png` and read the red/blue grid labels (they are real recording pixels). Tap target = centre of the tapped button/row. Phone recordings are 720x~1600; desktop recordings are scaled to 720 wide.
5. **Warp time (`src`)**: list `[out_t, src_t]` keys so each real tap lands on the spoken word. Typical: idle 1x, fast-forward waits at 2-4x, jump over loading skeletons (equal out_t gap, big src gap -> use two keys 0.05 s apart), freeze on result screens. Keep src monotonic non-decreasing.
6. **Camera (`cam`)**: zoom 1.3-1.8 on the target area when it is tapped, zoom 1.0-1.1 on overview screens; make sure the target is inside the visible window: window width = 720/zoom, height = width*630/620; centre is clamped to the recording.
7. **Marks**: one per tap: `t0` ~0.3 s before the tap, `t1` ~0.4 s after, `tap` = tap time. For things the narrator mentions but the recording never taps, use `tap:null`.
8. **Gaps in the recording** (a step is spoken but not recorded): do not fake the user's UI; use a clearly illustrated mock (`list`/`chat`/`flow`) and tell the user.
9. Typos or private info visible in the recording: do not edit; avoid zooming on them and tell the user.
10. Recordings' own audio is never used.
