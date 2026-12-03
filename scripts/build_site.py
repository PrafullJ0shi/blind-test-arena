"""Copy the leaderboard, figures and fonts into site/ so the page can be served as is.

    python scripts/build_site.py
"""
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"


def main() -> None:
    (SITE / "data").mkdir(parents=True, exist_ok=True)
    (SITE / "img").mkdir(parents=True, exist_ok=True)
    shutil.copy(ROOT / "reports" / "leaderboard.json", SITE / "data" / "leaderboard.json")
    for f in (ROOT / "docs" / "img").glob("*.svg"):
        shutil.copy(f, SITE / "img" / f.name)
    print("site built")


if __name__ == "__main__":
    main()
