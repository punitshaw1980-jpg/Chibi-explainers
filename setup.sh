#!/bin/bash
# One-time setup per chat session (the sandbox resets between tasks).
# Installs the reel dependencies and OpenAI Whisper straight from GitHub (https://github.com/openai/whisper.git).
# Whisper failing is NOT fatal: transcribe_align.py falls back to silence+syllable alignment.
echo "== reel dependencies"
python3 -m pip install --break-system-packages -q opencv-python-headless pillow numpy fonttools 2>&1 | tail -2
command -v ffmpeg >/dev/null && echo "ffmpeg: ok" || echo "ffmpeg: MISSING (needed)"
python3 - <<'PY'
import sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath('.')) + '/scripts')
try:
    import cv2, PIL, numpy; print('cv2/PIL/numpy: ok')
except Exception as e: print('dependency problem:', e)
PY
if [ "$1" = "--skip-whisper" ]; then echo "== whisper skipped"; exit 0; fi
echo "== whisper (git+https://github.com/openai/whisper.git)"
if python3 -c "import whisper" 2>/dev/null; then echo "whisper already installed"; else
  timeout 900 python3 -m pip install --break-system-packages -q "git+https://github.com/openai/whisper.git" 2>&1 | tail -3
  python3 -c "import whisper; print('whisper installed:', whisper.__version__)" 2>/dev/null || echo "whisper NOT installed -> fallback alignment will be used (needs the user's script text)"
fi
echo "== whisper model host check"
code=$(curl -s -o /dev/null -m 10 -w "%{http_code}" -I https://openaipublic.azureedge.net/main/whisper/models/65147644a518d12f04e32d6f3b26facc3f8dd46e5390956a9424a650c0ce22b9/tiny.pt)
if [ "$code" = "200" ] || [ "$code" = "302" ]; then echo "model download host reachable (HTTP $code)"; else
  echo "model download host NOT reachable (HTTP $code). Whisper cannot fetch weights."
  echo "-> tell the user: Settings > Capabilities > allow network domain 'openaipublic.azureedge.net', or just give the script text (fallback works)."
fi
