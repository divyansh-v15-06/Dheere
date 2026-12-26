"""The warehouse: a page of an official textbook is written once, then it opens at once for every student who adds the same PDF.

Only files listed in data/known.txt take part. The list holds fingerprints of official books, never their text.
Any other PDF is a student's own: its pages stay in that student's book and leave with it.
"""
import shutil
from functools import lru_cache
from pathlib import Path

from . import space

LIST = Path("data/known.txt")


@lru_cache(1)
def known() -> frozenset:
    return frozenset(LIST.read_text().split()) if LIST.exists() else frozenset()


def mark(sha: str | None, lang: str) -> str | None:
    """The name of this file's place in the warehouse. A book read in the wrong language gets a place of its own."""
    return f"{sha[:20]}-{lang}" if sha and sha[:20] in known() else None


def copy(files: list[Path], to: Path) -> None:
    to.mkdir(parents=True, exist_ok=True)
    for f in files:
        tmp = to / f"{f.name}.part"
        shutil.copyfile(f, tmp)
        tmp.replace(to / f.name)


def page_files(at: Path, k: int) -> list[Path]:
    """What the book prints on page k. The text comes last, because that file means "ready"."""
    return [f for f in (*sorted(at.glob(f"fig{k + 1}[0-9][0-9].jpg")), at / f"figures{k + 1}.json", at / f"p{k}.md") if f.exists()]


def lend(root: Path, files: list[Path], box: Path) -> bool:
    """Half the shelf is always left for students' own books."""
    if not space.fits(root, sum(f.stat().st_size for f in files), .5):
        return False
    copy(files, box)
    return True
