"""Flush stone floor through the reception doorway reveal."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "Tools"))
import map_kit as K
import veridant_map as V

RESOURCE = "models/props/shared/veridant_reception_threshold_floor_v1"
STAGE = ROOT / "output/veridant/threshold-floor-v1/stage"


def build():
    model = K.Model()
    model.uv_source_name = "veridant_buildings"
    V.floor(model, 140, 200, 200, 216, 0, "vr_floor")
    model.collision_box((140, 200, -.5), (200, 216, 0), "stone")
    V.configure(model)
    K.write_model(STAGE / RESOURCE, RESOURCE, "threshold", model)


if __name__ == "__main__":
    build()
