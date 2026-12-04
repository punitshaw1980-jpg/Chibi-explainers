# plan.json schema

All times are **absolute seconds** in the reel (take them from phrases.json). Scenes run from their `t` until the next scene's `t`.

```json
{
  "theme": "dots | paper | navy",
  "poses_dir": "poses",
  "full_poses": ["A04", "A09"],
  "total_steps": 7,
  "scenes":    [ {"t": 0.0, "type": "...", "...": "...", "overlays": []} ],
  "headlines": [ {"t": 0.0, "kicker": "// step 1 · skill", "step": 1, "segments": [["Secret ","ink"],["skill","pink"]]} ],
  "poses":     [[0.0, "B04"], [1.9, "B02"]],
  "emotes":    [[0.15, 1.6, "!"]],
  "chunks":    {"0": ["aisi *shorts* dalkar", "tumhara bhi *youtuber*"], "1": ["..."]}
}
```
- `chunks` keys = phrase index in phrases.json. Chunk words are spread over the phrase by syllables; `*word*` = purple keyword pill.
- `headlines.segments`: `[text, color]`; colors: ink orange pink purple teal yellow green red blue white grey (or `[r,g,b]`). Accent (non-ink) segments get an animated underline. `step` > 0 shows the numbered badge + progress dots (needs `total_steps`). Keep headline <= ~28 characters per line; it auto-shrinks, wraps to 2 lines at most.
- `emotes`: `[t0, t1, kind]`, kind in `! ? bulb zzz heart star`.
- Colors named in scenes use the same names.

## Scene types
| type | purpose | fields |
|---|---|---|
| `phone_video` | a video playing inside a phone frame (e.g. a sample result) | `video` (cfr mp4 path), `src0` (source second at scene start), `speed`, `tags:[{text,t,color,x,y,rot}]`, `play_btn` |
| `big_number` | huge number/price/count card | `prefix`, `number`, `label`, `count_t0/count_t1` (count-up), `color`, `stamp:{text,t,color}`, `coins` (t), `confetti` (t) |
| `list` | rows (options/steps) or `layout:"grid2"` (ideas grid) | `title`, `title_color`, `items:[{text|null, t, hi_t?}]` (`hi_t` = highlight + tap ring + check; `text:null` = grey placeholder bars) |
| `flow` | 2-3 stacked boxes with arrows | `nodes:[{text,t,color,style:"dark",h,wave}]`, `chip:{text,t0,t1,from,to,no_check}` (file chip travelling between boxes) |
| `chat` | chat UI with typed command + send tap | `title`, `text`, `type_t0`, `type_t1`, `send_t`, `suggest`, `reply_dots` |
| `recording` | the user's screen recording in a card with camera + tap rings | `video`, `src:[[out_t, src_t],..]`, `cam:[[out_t,cx,cy,zoom],..]`, `marks:[{t0,t1,x,y,label,tap}]`, `tag:{text,t,color,x}` |
| `progress` | night card + moon + Zzz + progress bar ("wait / sleep / rendering") | `pill`, `text`, `prog_t0`, `prog_t1` |
| `doc` | document card whose text lines write in | `title`, `color`, `lines_t0`, `lines_t1`, `note` |
| `text_card` | big text card | `lines:[..]`, `size`, `sub`, `stamp:{text,t,color}` |
| `cta` | Follow -> Following, comment keyword typed, Post tap | `follow_t`, `flip_t`, `word`, `type_t0`, `type_t1`, `post_t`, `note:{text,t}` |
| `doubts` | "Koi doubt? Comment me pucho" bubble | `text`, `sub` |
| `heart_text` | pulsing heart + pill (thank you) | `text` |
| `end_card` | bye card | `text` |

### overlays (any scene)
`[{kind, t, x, y, ...}]`: `no_sign` (size) | `stamp` (text,color,size,rot) | `pill` (text,color,fg,size,rot) | `check` | `sparkles` (seed,n) | `confetti` | `tg_icon` | `arrow`.

### recording scene details
- Card is 620x630. `cam` = `[out_t, cx, cy, zoom]` in **recording pixel coordinates (720 wide after normalize)**; zoom 1.0 shows the full width, 1.5 shows 480 px of width. Keys ease between each other; hold a pose by repeating the same values.
- `src` maps output time -> recording time; slope < 1 = slow-mo, > 1 = fast-forward, repeated src = freeze. Use it to skip loading screens and to land the recorded tap exactly on the spoken word.
- `marks`: ring at (x,y) in recording pixels between `t0..t1` (output time). `tap` = output time of a REAL tap (ripple burst); `null` = instruction pulse only (use when the recording has no tap there).
- A mark outside the visible camera window is silently hidden - check with `--test`.

## SFX (automatic)
Whoosh on every scene change, pop on elements, click on taps/sends/posts/highlights, thud on stamps/no-signs, ding on checks, sparkle on confetti/sparkles. Voice is untouched; SFX peak is far below it. There is no music bed (reference reels have none).
