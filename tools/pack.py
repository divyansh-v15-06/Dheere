"""Write the prepared chapters as one private text file for a host: python -m tools.pack

It goes to private/prepared.txt, which git ignores. On Render, paste it as a secret file named prepared.txt.
"""
from pathlib import Path

from app import store

if __name__ == "__main__":
    text = store.pack()
    out = Path("private/prepared.txt")
    out.write_text(text, encoding="ascii")
    print(f"{out}: {len(text) // 1000} KB")
