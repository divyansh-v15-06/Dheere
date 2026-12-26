"""Write the prepared chapters and the warehouse pages as one private text file for a host: python -m tools.pack

It goes to private/prepared.txt, which git ignores. On Render, paste it as a secret file named prepared.txt.
Needs ffmpeg, to make the pictures small.
"""
import subprocess
from pathlib import Path

from app import library, store

ROOM = 950_000  # Render takes 1 MB of secret files


def small(pic: Path) -> bytes:
    return subprocess.run(["ffmpeg", "-v", "error", "-i", str(pic), "-vf", "scale='min(480,iw)':-2", "-q:v", "9", "-f", "mjpeg", "-"], capture_output=True, check=True).stdout


if __name__ == "__main__":
    text = store.pack(library.ROOT / "shared", ROOM, small)
    if len(text) > ROOM:
        raise SystemExit(f"{len(text) // 1000} KB is too much for a secret file")
    out = Path("private/prepared.txt")
    out.write_text(text, encoding="ascii")
    print(f"{out}: {len(text) // 1000} KB")
