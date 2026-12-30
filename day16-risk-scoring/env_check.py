import sys

print("python:", sys.executable)
for m in ("pandas", "numpy", "sklearn"):
    try:
        __import__(m)
        print("ok     ", m)
    except ImportError:
        print("MISSING", m)