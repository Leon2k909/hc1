from pathlib import Path
import json,sys,bpy
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path.home()/".agents/skills/blender-asset-qa/scripts"))
import qa_check
path=Path(__file__).resolve().parent
def inspect(ob):
    report=qa_check.run(objects=[ob.name],profile='game',eps=.00035,tol=.002)
    (path/'mesh_check.json').write_text(json.dumps(report,indent=2,default=str))
    print("Geometry audit:",report['pass'],report['errors'][:15],report['warnings'][:15],report.get('enclosed'),flush=True)
    return report
if __name__=="__main__":
    ob=bpy.data.objects['lionfish_coral']
    assert inspect(ob)['pass']
    assert len(bpy.context.scene.objects)==1 and all(t.packed_file for t in bpy.data.images if t.source=="FILE" and t.users)
    print("Checked standalone model and packed texture")
