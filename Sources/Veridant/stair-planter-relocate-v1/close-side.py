"""Close previously wall-backed faces after relocating the grand-stair planter."""
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'Tools'))
import map_kit as K
import veridant_parts as P
import veridant_map as V
RESOURCE='models/props/shared/veridant_relocated_planter_closure_v1'
STAGE=ROOT/'output/veridant/stair-planter-relocate-v1/closure-stage'

def build():
    old=K.Model();full=K.Model();result=K.Model()
    P.planter(old,(220,202),(316,276),0,46,sides=('-e',))
    P.planter(full,(220,202),(316,276),0,46)
    def key(paint,points):return paint,tuple(sorted(tuple(float(v) for v in p) for p in points))
    existing={key(paint,points) for paint,faces in old.polygons.items() for points,_ in faces}
    for paint,faces in full.polygons.items():
        for points,normal in faces:
            if key(paint,points) not in existing:
                result.polygon(paint,[p+np.array((180,0,0)) for p in points],normal=normal)
    assert sum(map(len,result.polygons.values()))==4
    V.floor(result,218,318,200,281,.03,'vr_paving')
    V.configure(result)
    K.write_model(STAGE/RESOURCE,RESOURCE,'closure',result)

if __name__=='__main__':build()
