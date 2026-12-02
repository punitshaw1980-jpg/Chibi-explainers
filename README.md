# Chibi-explainers
AI agent skill to turn chibi character sheets, voiceovers, and screen recordings into 720x1280 Hinglish tech-explainer Reels/Shorts.
# Chibi Explainer Reel

An AI agent skill that turns a **Chibi poses & expressions sheet**, **voiceover**, and optional **screen recordings** into ready-to-post **720×1280 vertical Reels / Shorts (MP4)** in a clean-tech explainer style.

## Features

- **Automatic Character Cutouts**: Extracts and indexes poses/expressions from your chibi character sheet (`scripts/cutout_poses.py`).
- **Voiceover-Synced Timing**: Aligns animated karaoke captions and scene transitions using OpenAI Whisper word timestamps or script-based fallback alignment (`scripts/transcribe_align.py`).
- **Screen Recording Enhancement**: Normalizes variable-FPS phone recordings and adds tap rings, zoom/pan keyframes, and dead-wait compression (`scripts/rec_tools.py`).
- **Modular Scene Engine**: Renders clean-tech backgrounds, animated headlines, step badges, UI mock cards, emotes, and pop/whoosh/click SFX (`scripts/engine.py`, `scripts/render_reel.py`).
- **Hinglish-First Workflow**: Built for fast, conversational Roman Hinglish tech-explainer scripts (`references/script-writing.md`).

## Repository Structure

```text
chibi-explainer-reel/
├── SKILL.md                    # Main skill instructions and workflow
├── assets/
│   └── example_plan.json       # Sample storyboard plan
├── references/
│   ├── plan-schema.md          # Scene types and JSON schema
│   ├── recordings.md           # Screen recording normalization & tap guide
│   ├── script-writing.md       # Hinglish reel script guidelines
│   └── style-guide.md          # Visual layout and styling rules
└── scripts/
    ├── cutout_poses.py         # Character sheet cutout tool
    ├── engine.py               # Core video rendering engine
    ├── lib.py                  # Shared rendering utilities
    ├── rec_tools.py            # Screen recording normalizer & tap inspector
    ├── render_reel.py          # Final MP4 render entrypoint
    ├── setup.sh                # Environment dependency installer
    └── transcribe_align.py     # Whisper / fallback audio-script aligner
```

## Installation

### Option 1: Install as a `.skill` package
1. Download the latest `chibi-explainer-reel.skill` file from the **Releases** section.
2. Upload/import it into your AI assistant's Skills manager.

### Option 2: Use from source
```bash
git clone [https://github.com/](https://github.com/)<your-username>/chibi-explainer-reel.git
cd chibi-explainer-reel
bash scripts/setup.sh
```

## Requirements

- Python 3.9+
- OpenCV, Pillow, NumPy
- OpenAI Whisper (optional, for automatic word-level audio alignment)
- FFmpeg

## License

This project is licensed under the [MIT License](LICENSE).
