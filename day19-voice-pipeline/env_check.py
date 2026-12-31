import sys

print("python:", sys.executable)
for m in ("faster_whisper", "edge_tts", "openai", "dotenv"):
    try:
        __import__(m)
        print("ok     ", m)
    except ImportError:
        print("MISSING", m)