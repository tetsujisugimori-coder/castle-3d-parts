"""Build a standalone no-network viewer using a pinned local Three.js vendor."""
from pathlib import Path
import subprocess,sys,tempfile
folder=Path(__file__).resolve().parent
out,bundler,vendor=[Path(x).resolve() for x in sys.argv[1:]]
with tempfile.TemporaryDirectory() as t:
    bundle=Path(t)/'viewer.js'
    subprocess.run([str(bundler),str(folder/'viewer.mjs'),'--bundle','--format=esm','--minify',f'--alias:three={vendor}/build/three.module.js',f'--alias:three/addons={vendor}/addons',f'--outfile={bundle}'],check=True)
    license=(vendor/'LICENSE').read_text().replace('--','—')
    page=(folder/'interface.html').read_text().replace('CAD_JSON',(out/'meshes.json').read_text()).replace('VIEWER_BUNDLE',bundle.read_text().replace('</script','<\\/script'))
    (out/'West-Gate-Bearing-3D.html').write_text('<!-- '+license+' -->\n'+page)
