"""List the fingerprints of the official books in book/, so their pages can be shared (see app/shared.py).

  python -m tools.known
"""
import hashlib
from pathlib import Path

if __name__ == "__main__":
    files = [f for f in Path("book").rglob("*.pdf") if "[Hindi]" in str(f) or "[English]" in str(f)]
    marks = sorted({hashlib.sha256(f.read_bytes()).hexdigest()[:20] for f in files})
    Path("data/known.txt").write_text("\n".join(marks) + "\n")
    print(len(files), "files,", len(marks), "fingerprints")
