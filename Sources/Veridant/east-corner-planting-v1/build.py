"""Build the east retaining-wall corner planting with existing project assets."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "Tools"))
from veridant_east_corner_planting import build

if __name__ == "__main__":
    build()
