"""Wall-side cafe seating with a clear central circulation area, in plan inches."""
import veridant_parts as P
import veridant_table as T

PLACEMENTS = ((-350.0, -140.0), (-350.0, 155.0), (-480.0, 155.0))


def build_group(model, centre):
    e, n = centre
    T.build_pedestal_into(model, centre)
    T.build_top_into(model, centre)
    model.collision_box((e - 12, n - 12, 0), (e + 12, n + 12, 29.5), "metal")
    for offset in (-24.0, 24.0):
        P.chair(model, (e + offset, n), (-offset, 0))


def build_into(model):
    for centre in PLACEMENTS:
        build_group(model, centre)
