"""Standalone copy of the existing Veridant pedestal stool."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "Tools"))
import map_kit as K
import veridant_map as V
from veridant_terrace_stools import build_one

RESOURCE = "models/props/shared/veridant_reception_stool_v1"
STAGE = ROOT / "output/veridant/reception-stool-v1/stage"


def build():
    model = K.Model()
    build_one(model, (0, 0), 0)
    V.configure(model)
    K.write_model(STAGE / RESOURCE, RESOURCE, "stool", model)


if __name__ == "__main__":
    build()
