from pathlib import Path
import os,sys,subprocess,json,shutil
ROOT=Path(__file__).resolve().parents[1]
RT=Path(os.environ.get('CREATOR_EDIT_RUNTIME',ROOT/'runtime')).resolve()
def media_tool(key):
    local=RT/'bin'/(key + ('.exe' if os.name=='nt' else ''))
    return str(local) if local.is_file() else (shutil.which(key) or key)
FF=media_tool('ffmpeg')
FP=media_tool('ffprobe')
HF=RT/'hf/node_modules/hyperframes/bin/hyperframes.mjs'
os.environ.update(HF_HUB_OFFLINE='1',DO_NOT_TRACK='1',HYPERFRAMES_NO_TELEMETRY='1',FFMPEG=FF,FFPROBE=FP)
for stream in (sys.stdout,sys.stderr):
    if hasattr(stream,"reconfigure"):stream.reconfigure(encoding='utf8')
def run(*parts,cwd=None):
    return subprocess.run([str(x) for x in parts],cwd=cwd,check=True,stdout=subprocess.PIPE).stdout
def ff(*parts):
    return run(FF,'-nostdin','-hide_banner','-v','error','-n',*parts)
def probe(path):
    return json.loads(run(FP,'-v','error','-show_streams','-show_format','-of','json',path))
def write(p,obj):
    p.write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')
def load(p):
    return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def new_dir(p):
    p=Path(p).resolve()
    p.mkdir(parents=True,exist_ok=False)
    return p
