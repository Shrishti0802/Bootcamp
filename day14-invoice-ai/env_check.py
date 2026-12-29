import sys

print("python:", sys.executable)
for m in ("pymupdf", "pydantic", "reportlab", "PIL", "openai", "dotenv", "rapidocr"):
    try:
        __import__(m)
        print("ok     ", m)
    except ImportError:
        print("MISSING", m)