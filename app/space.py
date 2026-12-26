"""Where files are kept, and how much room they may take. A host sets these; on your own computer the defaults are fine."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()
DATA = Path(os.getenv("DATA_DIR") or ".")  # on a host: the folder that survives a restart
KEEPS = os.getenv("KEEPS_FILES", "yes").lower() not in ("no", "0", "false")  # "no" on a host that forgets files when it sleeps
MAX_STORE = int(os.getenv("MAX_STORE_MB") or 0) * 1_000_000  # books and saved replies together; 0 means no limit
MAX_UPLOAD = int(os.getenv("MAX_UPLOAD_MB") or 120) * 1_000_000


def size(folder: Path) -> int:
    total = 0
    for f in folder.rglob("*"):
        try:
            total += f.stat().st_size if f.is_file() else 0
        except FileNotFoundError:  # deleted while we were counting
            pass
    return total


def fits(folder: Path, new: int, share: float = 1) -> bool:
    return not MAX_STORE or size(folder) + new <= MAX_STORE * share
