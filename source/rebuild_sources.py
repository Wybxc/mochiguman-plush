"""Recreate V3.2 standalone Blender script, A4 PDF/SVG, and geometry reports."""
from pathlib import Path
import subprocess,sys,os
R=Path(__file__).resolve().parent; os.chdir(R)
(R/'outputs').mkdir(exist_ok=True)
core=(R/'work/mochi_core.py').read_text(encoding='utf-8').split("\nif __name__=='__main__':")[0]+'\n'
tail=(R/'work/blender_build_tail.py').read_text(encoding='utf-8')
(R/'outputs/Mochiguman_30cm_V3_2_Blender.py').write_text(core+tail,encoding='utf-8')
for f in ('check_geometry.py','check_ears.py','draw_patterns.py'):
    subprocess.check_call([sys.executable,'work/'+f])
