"""Run the project's HyperFrames version with local ffmpeg. Example: python hf.py FOLDER check"""
from runtime import *
if len(sys.argv)<3:sys.exit('Usage: hf.py FOLDER check|lint|inspect|validate|snapshot|map|render|doctor [flags]')
folder=Path(sys.argv[1]).resolve(strict=True)
op=sys.argv[2]
if op in {'check','lint','inspect','validate','snapshot','render','doctor','preview','info'}:
    args=['node',HF,op]
else:sys.exit('Unsupported operation')
if op=='render':
    for i,s in enumerate(sys.argv[3:],3):
        if s in ('--output','-o') or s.startswith('--output='):
            target=s.split('=',1)[1] if '=' in s else sys.argv[i+1]
            if (folder/target).exists():raise FileExistsError(target)
raise SystemExit(subprocess.call([*args,*sys.argv[3:]],cwd=folder))
