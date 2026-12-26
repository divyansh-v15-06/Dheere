"""Write the prepared chapters and the warehouse pages as private text files for a host: python -m tools.pack

They go to private/prepared.txt, prepared-2.txt and so on, which git ignores. On Render, paste each as a secret file with the same name.
Needs ffmpeg, to make the pictures small.
"""
import functools
import subprocess
from pathlib import Path

from app import library, store

ROOM = 500_000  # Render refuses a secret file over 500 KiB,
TOTAL = 1_000_000  # and more than 1 MB of them together


def small(pic: Path) -> bytes:
    return subprocess.run(["ffmpeg", "-v", "error", "-i", str(pic), "-vf", "scale='min(400,iw)':-2", "-c:v", "libwebp", "-quality", "40", "-f", "webp", "-"], capture_output=True, check=True).stdout


def split(shelf: Path) -> list[str]:
    """Files that each fit and are each complete in themselves: the chapters come with the first folders, the other folders follow."""
    marks, out = sorted(d.name for d in shelf.glob("*") if d.is_dir()), []
    while marks or not out:
        low, high, best = 0 if not out else 1, len(marks), ""
        while low <= high:  # the most folders that fit
            k = (low + high) // 2
            made = store.pack(shelf, 10 * ROOM, small, set(marks[:k]), chapters=not out)
            if len(made) <= ROOM:
                low, best, took = k + 1, made, k
            else:
                high = k - 1
        if not best:
            raise SystemExit("one piece alone is too big for a secret file")
        out.append(best)
        marks = marks[took:]
    return out


if __name__ == "__main__":
    small = functools.cache(small)
    made = split(library.ROOT / "shared")
    if sum(map(len, made)) > TOTAL:
        raise SystemExit(f"{sum(map(len, made)) // 1000} KB is more than a host takes")
    for old in Path("private").glob("prepared*.txt"):
        old.unlink()
    for n, text in enumerate(made, 1):
        out = Path(f"private/prepared{f'-{n}' if n > 1 else ''}.txt")
        out.write_text(text, encoding="ascii")
        print(f"{out}: {len(text) // 1024} KiB")
