"""Standalone Dong Kinh scene builder. No IsoForge import."""
import argparse, hashlib, json, os, shutil, subprocess, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
DEST=ROOT/"output"/"final"/"scenes"/"thang_long_imperial_citadel"
PLAN=ROOT/"data"/"master_plan.json"
REF=ROOT/"docs"/"historical_references.md"
def invoke(blender,*args):
    subprocess.run([blender,"-b",*map(str,args)],check=True,timeout=900,cwd=ROOT)
def verify(blender,folder):
    invoke(blender,folder/"thang_long_imperial_citadel.blend","--python-exit-code","1","--python",ROOT/"tests"/"verify_scene.py","--python",ROOT/"tests"/"verify_realism.py")
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--blender",default=os.environ.get("BLENDER_EXE",r"D:\blender.exe"))
    p.add_argument("--width",type=int,default=1600);p.add_argument("--height",type=int,default=900)
    p.add_argument("--verify-only",action="store_true")
    p.add_argument("--smoke",action="store_true",help="Build in temp without rendering or modifying canonical outputs")
    p.add_argument("--dragon-preview",action="store_true",help="Build the R2 dragon stair sandbox into work/dragon_preview (never touches canonical output)")
    p.add_argument("--no-render",action="store_true",help="With --dragon-preview: skip the three close-up renders")
    p.add_argument("--diagnose",action="store_true",help="Run R4 read-only diagnostics on canonical blend into work/diagnostics")
    p.add_argument("--no-crops",action="store_true",help="With --diagnose: skip crop renders")
    a=p.parse_args()
    if a.width<320 or a.height<240: p.error("Resolution too small")
    if not Path(a.blender).is_file() and not shutil.which(a.blender):p.error("Blender not found")
    if a.verify_only:verify(a.blender,DEST);return
    if a.dragon_preview:
        out=ROOT/"work"/"dragon_preview";out.mkdir(parents=True,exist_ok=True)
        payload=out/"payload.json"
        payload.write_text(json.dumps({"out_dir":str(out),"width":a.width if a.width!=1600 else 1280,"height":a.height if a.height!=900 else 720,"render":not a.no_render}),encoding="utf8")
        invoke(a.blender,"--factory-startup","--python-exit-code","1","--python",ROOT/"blender"/"dragon_preview.py","--",payload)
        print(payload.with_suffix(".result.json").read_text(encoding="utf8"));return
    if a.diagnose:
        out=ROOT/"work"/"diagnostics";out.mkdir(parents=True,exist_ok=True)
        payload=out/"payload.json"
        payload.write_text(json.dumps({"out_dir":str(out),"crop_render":not a.no_crops,"res_list":[[1280,720],[1920,1080]]}),encoding="utf8")
        invoke(a.blender,DEST/"thang_long_imperial_citadel.blend","--python-exit-code","1","--python",ROOT/"blender"/"diagnostics.py","--",payload)
        print(out/"report.json");return
    work=ROOT/"work";work.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=work) as td:
        stage=Path(td)/"scene";stage.mkdir()
        shutil.copy2(PLAN,stage/"master_plan.json");shutil.copy2(REF,stage/"historical_references.md")
        payload=Path(td)/"payload.json"
        payload.write_text(json.dumps({"plan":str(PLAN),"out_dir":str(stage),"width":a.width,"height":a.height,"render":not a.smoke}),encoding="utf8")
        invoke(a.blender,"--factory-startup","--python-exit-code","1","--python",ROOT/"blender"/"thang_long_scene.py","--",payload)
        stats=json.loads(payload.with_suffix(".result.json").read_text(encoding="utf8"))
        assert (stage/"thang_long_imperial_citadel.blend").stat().st_size>10000
        print(json.dumps(stats,indent=2))
        if a.smoke:return
        verify(a.blender,stage)
        DEST.mkdir(parents=True,exist_ok=True)
        # Validate all outputs before promoting, keep the stable paths.
        for name in ("thang_long_imperial_citadel.blend","master_plan.json","historical_references.md","overview.png","imperial_axis.png","ground_view.png"):
            os.replace(stage/name,DEST/name)
if __name__=="__main__":main()
