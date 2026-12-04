---
name: chibi-explainer-reel
description: Makes viral Hinglish tech-explainer Reels/Shorts (720x1280 MP4) starring the user's own chibi character cut out from a poses-and-expressions sheet, with animated captions, headline + step badges, tap-highlighted screen recordings, UI mock scenes, emotes and SFX, timed exactly to the user's voiceover. Use this skill whenever the user wants to make a reel, short, explainer video, tutorial reel or "viral tech video", mentions a chibi / cartoon character sheet, poses sheet, voiceover + script to video, or asks for a reel script. Also use it when they upload an ElevenLabs voiceover or screen recordings and say "reel banao" or "video banakar do". The FIRST thing to do is always ask for the chibi faces/poses sheet if it was not uploaded.
---

# Chibi Explainer Reel

Turns **chibi poses sheet + voiceover (+ script, screen recordings)** into a finished reel in a fixed, proven style:
modern clean-tech background (dots / paper / navy, animated colour blooms + floating shapes), headline with animated accent underline, step badge, the host cut out
at the bottom with a karaoke speech bubble, stage scenes in the middle, emotes, pop/whoosh/click SFX.

The user speaks Hinglish. Reply to them in Hinglish (Roman script), short and friendly.

## Hard rules
1. **No chibi sheet uploaded? Ask for it first and stop.** Say: "Pehle apni Chibi faces / Poses & Expressions Sheet bhejo (PNG)". Do nothing else until it arrives. (A second sheet is welcome but optional.)
2. **Never invent facts the user did not give**: handles, follower counts, prices, UI option names, real logos. Use clearly generic mock UI / placeholders and tell the user which ones are placeholders.
3. **You cannot hear audio.** Timing comes from whisper word timestamps or silence+syllable alignment, so say so and invite corrections.
4. Screen recordings are the user's footage: never alter what they show; add rings/labels/zoom only. If a step the script mentions is not in the recording, make an obviously illustrated mock card and say so.
5. Always preview frames (`--test`) and look at them before the final render. Fix overlaps, wrong taps, wrong poses.

## Workflow

### Step 1 - Setup (once per chat; the sandbox resets between tasks)
```bash
bash /mnt/skills/user/chibi-explainer-reel/scripts/setup.sh
```
(Use the skill's real path - check `ls /mnt/skills/user/`.) It installs OpenCV/Pillow/numpy and **downloads OpenAI Whisper from
`https://github.com/openai/whisper.git`**. Read its output:
- whisper installed + model host reachable -> word-level timing available.
- model host NOT reachable (`openaipublic.azureedge.net` blocked) or install failed -> fine, the fallback aligner needs the **script text**. Tell the user once: "Whisper ka model download nahi ho paya (network), isliye script se timing nikal raha hu. Chaho toh Settings me `openaipublic.azureedge.net` allow kar do."
Whisper is a Python library, not a Claude skill: it lives only in this chat's sandbox.

### Step 2 - Cut out the character
```bash
python3 scripts/cutout_poses.py sheet1.png [sheet2.png] --out poses
```
View `poses/poses_sheet.jpg`. Decide for every pose: mood (think, surprised, wink, thumbs-up, laugh, tired, angry/crossed arms, OK sign, jump/excited, explaining/open hands, taking notes, reading) and whether it is **full-body** (the script prints a guess from the foot shapes; verify by eye - put full-body names in `plan.full_poses`).
Skip poses that still contain leftover props or text (e.g. a teacher pose with board fragments). Pose names (A00, B03...) are per-sheet; always choose by looking, never by assuming.

### Step 3 - What does the user have?
| User gave | Do |
|---|---|
| Nothing but the sheet | Ask what the reel is about, then **write the script** (see `references/script-writing.md`), hand it over, tell them to generate the voice in ElevenLabs and upload the mp3 (+ any screen recordings / assets). Stop. |
| Script, no voiceover | Ask for the voiceover mp3 (you cannot generate voice). Offer to polish the script. Stop. |
| Voiceover, no script | Run `transcribe_align.py --audio voice.mp3` (whisper) -> read `transcript.txt` -> rewrite it as clean Roman Hinglish, **one phrase per line** -> `script.txt`. If whisper cannot run, ask the user to paste the script. |
| Voiceover + script | Continue. Split the script into phrases (one line each, one breath / one idea, 6-14 words). Keep their wording exactly. |

### Step 4 - Timing
```bash
python3 scripts/transcribe_align.py --audio voice.mp3 --script script.txt --out phrases.json
```
Check the printed syllables/second: all phrases should be within ~4-7. An outlier means a wrong boundary - merge/split phrases and rerun.

### Step 5 - Screen recordings (if any)
Read `references/recordings.md`. Short version: `rec_tools.py normalize` every recording first (phone recordings are variable-fps -> wrong timestamps otherwise), then `events` + `grid` to get **tap times and pixel coordinates**, then write `src` (output-time -> recording-time warp), `cam` (zoom/pan keys) and `marks` (rings) for a `recording` scene. Compress dead waits (loading skeletons) by warping past them.

### Step 6 - Storyboard -> `plan.json`
Read `references/plan-schema.md` (all scene types and fields) and `references/style-guide.md` (the look). Rules that matter:
- One scene per idea, **2.5-4.5 s each**, starting ~0.06 s before the phrase starts. Scenes + headlines + chunks all use absolute seconds from `phrases.json`.
- Structure: hook (0-3 s) -> problem/proof -> numbered steps (badge `step`) -> reveal/result -> CTA (follow + comment keyword) -> doubts -> bye. Only include CTA/keyword the user stated; ask if unsure.
- Map content to scene types: claim/hook -> `phone_video` or `text_card`; numbers/price -> `big_number`; options/steps/ideas -> `list`; pipelines/handoffs -> `flow`; command typing -> `chat`; real UI steps -> `recording`; waiting -> `progress`; script/doc -> `doc`; follow+comment -> `cta`; end -> `doubts`, `heart_text`, `end_card`.
- Headline: <= 5 words, one or two accent words (`orange/pink/purple/teal/blue`). `kicker` like `// step 3 - questions`.
- Captions (`chunks`): per phrase, 2-5 words per chunk, `*keyword*` marks the purple pill word (0-2 per chunk). Words must equal the script.
- Poses: change every 1.5-2.5 s, matched to the mood of the line (think for questions, surprised for twists, thumbs-up for "works", tired for waiting, jump for results). Last pose: thumbs-up or laugh.
- Emotes (`!`, `?`, `bulb`, `zzz`, `heart`, `star`) on 3-6 key beats.
- Theme: `dots` (default: pale lavender dot grid like the tutorial reference), `paper` (warm minimal), `navy` (dark tech/hacker topics). **Never use Indian/desi decorations** (garlands, marigold, diyas, rangoli, festive lights, temple arches) unless the user explicitly asks for them in this chat.

### Step 7 - Preview, fix, render
```bash
python3 scripts/render_reel.py --plan plan.json --phrases phrases.json --voice voice.mp3 --test 1 5 9 13 17 21 --test-out test.jpg
```
View the sheet. Check: headline never wraps into the stage, rings sit on the right element, captions match the audio phrase, no empty-looking scene, poses vary, text readable. Then:
```bash
python3 scripts/render_reel.py --plan plan.json --phrases phrases.json --voice voice.mp3 --out reel.mp4
```
~2 s of render per second of video on one core. Grab 10-12 frames from the final mp4 and look at them again before delivering. If a tool call risks timing out, start it detached: `setsid nohup python3 ... > render.log 2>&1 < /dev/null &` and poll the log.

### Step 8 - Deliver
Copy to `/mnt/user-data/outputs/`, `present_files`, then a short Hinglish summary + an honest list of: placeholders used, mock scenes, timing method (whisper vs fallback), anything the user should verify. Offer an Instagram caption (keywords in the first line, 3-5 hashtags in the caption, alt text, cover text).

## Files
- `scripts/setup.sh`, `cutout_poses.py`, `transcribe_align.py`, `rec_tools.py`, `render_reel.py` (+ `engine.py`, `lib.py`)
- `references/plan-schema.md` - every scene type / overlay / field
- `references/style-guide.md` - the visual and editing rules distilled from the reference reels
- `references/script-writing.md` - viral tech-explainer script formula (Hinglish)
- `references/recordings.md` - turning a phone/desktop screen recording into tap-highlighted scenes
- `assets/example_plan.json` - a complete small plan (12 s) to copy from
