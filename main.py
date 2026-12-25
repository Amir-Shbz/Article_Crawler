from pathlib import Path
import subprocess,sys

root=Path(__file__).resolve().parent
for i in range(3,9):
    script=next(root.glob(f'{i:02}_*.py'))
    subprocess.run([sys.executable,str(script),*sys.argv[1:]],check=True)
