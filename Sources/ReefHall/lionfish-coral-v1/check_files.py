"""Verify the shipped fish is untouched and the alternate resource paths are self-consistent."""
from pathlib import Path
import hashlib,json,sys
from PIL import Image
here=Path(__file__).resolve().parent
project=Path(r"C:\sbox-projects\hc1\forked-shooter-main")
model=Path("Assets/models/maps/reefhall/fauna")
expected={
    model/"lionfish.obj":"FC6CF1FAB7F317A2B6DD98EDE9C0814C209385E288F42ECFB72CA557B420FEAA",
    model/"lionfish_color.png":"1F0315B8AD3AAA5849F74BCE7053ABF303B7EF83A24DB9F5052E5676C8BD5886",
    model/"lionfish.vmdl":"FA8B5CA0E9E1F003FF66E71D13AA222FA435C4DCFC7EA74A9B7CB6DBF47C3F5E",
    model/"lionfish.vmat":"E4967BB624E3785CBA6236257D50BFB55A8C859D75761C9FF8B1ADD20418C36A",
    Path("Tools/reefhall_fauna.py"):"265D704A465E76F6E7750839E4AB9A6B655A7DD754CC11831D582872D5D069A8"}
for file,signature in expected.items():
    assert hashlib.sha256((project/file).read_bytes()).hexdigest().upper()==signature,file
print("Original model, material, mesh, texture and source hashes passed.")
data=json.loads((here/'measurements.json').read_text())
for key in ('up','reach','length','nose'):
    assert data['variant'][key]<=data['original'][key]
assert (project/'Assets/shaders/hc1_fish.shader').exists()
asset=here/model
vmdl=(asset/'lionfish_coral.vmdl').read_text()
vmat=(asset/'lionfish_coral.vmat').read_text()
for use in ('lionfish_coral.obj','lionfish_coral.vmat'):
    assert 'models/maps/reefhall/fauna/'+use in vmdl and (asset/use).exists()
assert 'models/maps/reefhall/fauna/lionfish_coral_color.png' in vmat and 'hc1_fish.shader' in vmat
assert 'mtllib lionfish_coral.mtl' in (asset/'lionfish_coral.obj').read_text()
assert 'map_Kd lionfish_coral_color.png' in (asset/'lionfish_coral.mtl').read_text()
with Image.open(asset/'lionfish_coral_color.png') as image:
    assert image.size==(4096,2048)
    image.verify()
print("ModelDoc, OBJ, MTL, atlas and swim parameters passed.")
for name in ('hero','side','face','front'):
    with Image.open(here/('before_'+name+'.png')) as a, Image.open(here/('after_'+name+'.png')) as b:
        assert a.size==b.size and a.size[0]>=900
        a.verify(); b.verify()
assert (here/'Lionfish_Coral.blend').stat().st_size>100000
print("Matching viewport dimensions and nonempty Blender source confirmed.")
