import asyncio
import csv
import sys

import edge_tts

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# (file, language, voice, spoken text). The Tamil lines mean:
#  ta_01: What is the capacity of the washing machine?   ta_02: How often should the water hose be replaced?
#  mix_01: How do I activate the child lock?  (Tamil with English words, as people really speak)
CLIPS = [
    ("en_01.mp3", "en", "en-IN-NeerjaNeural", "What is the wash capacity of the WF-T1477TP washing machine?"),
    ("en_02.mp3", "en", "en-US-AriaNeural", "How often should the inlet hoses be replaced?"),
    ("ta_01.mp3", "ta", "ta-IN-PallaviNeural", "வாஷிங் மெஷினின் கொள்ளளவு எவ்வளவு?"),
    ("ta_02.mp3", "ta", "ta-IN-ValluvarNeural", "நீர் குழாயை எத்தனை ஆண்டுகளுக்கு ஒருமுறை மாற்ற வேண்டும்?"),
    ("mix_01.mp3", "mix", "ta-IN-PallaviNeural", "child lock ஐ எப்படி activate பண்ணுவது?"),
]


async def show_voices():
    for v in await edge_tts.list_voices():
        if v["Locale"] in ("ta-IN", "en-IN"):
            print(v["ShortName"], v["Gender"])


async def make():
    failed = []
    for file, lang, voice, text in CLIPS:
        if lang in ("ta", "mix") and not any("\u0b80" <= c <= "\u0bff" for c in text):
            raise SystemExit("The Tamil text was damaged while pasting. Re-paste this file from VS Code instead of the terminal.")
        try:
            await edge_tts.Communicate(text, voice).save(f"clips/{file}")
            print("ok    ", file, voice)
        except Exception as exc:
            failed.append(file)
            print("FAILED", file, type(exc).__name__, str(exc)[:120])
    with open("clips.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["file", "language", "expected"])
        for file, lang, voice, text in CLIPS:
            w.writerow([file, lang, text])
    if failed:
        raise SystemExit("Some clips failed. Check your internet, or run: uv pip install --python .\\.venv\\Scripts\\python.exe -U edge-tts")
    print("clips.csv written with", len(CLIPS), "clips")


if __name__ == "__main__":
    if "--voices" in sys.argv:
        asyncio.run(show_voices())
    else:
        asyncio.run(make())