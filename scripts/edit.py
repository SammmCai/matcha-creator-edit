"""Local creator editing CLI. Creates new folders, never overwrites media."""
from runtime import *
import argparse,csv,html,os
from vision import analyze_video,compare
from sound import signal,grid,transcribe,srt
from assemble import assemble

def dashboard(d,out,src):
    from urllib.parse import quote
    # A relative link works from a local file, even if the directory is moved as a unit.
    try: link=quote(Path(os.path.relpath(src,out)).as_posix())
    except ValueError:link=src.as_uri()
    rows=[]
    for c in d['shots']:
        t=c['start']; end=c['end']
        nearest=c.get("nearest_beat_delta_ms")
        detail=f"距最近拍点 {nearest:+.0f} ms" if nearest is not None else ""
        if c.get('review_cut'):detail+=' · 低对比切点，请复核'
        desc=html.escape(c.get("text",""))
        rows.append(f'''<button data-t="{t}" data-end="{end}"><img src="{c['image']}" alt=""><div>
        <b>{c['id']:02d} &nbsp; {t:.3f} – {end:.3f} s</b><p>{c['frames']} 帧　{c['motion']['direction']}　{detail}</p>
        <span>{desc}</span></div></button>''')
    music=d.get('music',{}); bpm=music.get('bpm')
    info=f" · {bpm} BPM 候选" if bpm else ""
    if music.get('status')=='weak':info+='（节拍不稳定）'
    txt=(Path(__file__).with_name('review.html')).read_text(encoding='utf8')
    pairs={'NAME':html.escape(src.name),'MEDIA':link,'ITEMS':''.join(rows),'SUMMARY':f"{d['duration']:.3f} 秒 · {d['frames']} 帧 · {len(rows)} 镜头{info}"}
    import re
    (out/'review.html').write_text(re.sub(r'@@(\w+)@@',lambda m:pairs[m[1]],txt),encoding='utf8')

def scan(src,out,args):
    meta=probe(src);write(out/'streams.json',meta)
    d=analyze_video(src,out,args.threshold,args.minimum)
    d['source']=src.name
    words=[];beats=[]
    if any(s['codec_type']=='audio' for s in meta['streams']):
        a=signal(src)
        if args.speech:
            words=transcribe(a,args.speech)
            write(out/'words.json',words)
            (out/'captions.srt').write_text(srt(words),encoding='utf-8-sig')
        if not args.music:d['music']=grid(a,args.bpm)
    elif args.speech:
        d['speech_note']='No audio stream'
    if args.music:
        d['music']=grid(signal(Path(args.music).resolve(strict=True)),args.bpm)
        d['music']['file']=Path(args.music).name
    if 'music' in d:
        beats=[round(t+args.offset,5) for t in d['music']['beats'] if 0<=t+args.offset<d['duration']]
        d['music']['beats']=beats;d['music']['offset_s']=args.offset
        d['music']['source']='external' if args.music else 'mixed'
        if not args.music and words:d['music']['status']='mixed-review'
    with (out/'shots.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['序号','入点秒','出点秒','起始帧从0算','帧数','画面整体运动估计','跟踪有效比例','切点减拍点ms','口播','实拍匹配','缺镜动作','候选平台','生成时长','条数','单价','单位','估算金额','确认状态','切点提示'])
        for c in d['shots']:
            t=c['start']
            text=' '.join(w['word'] for w in words if t<=(w['start']+w['end'])/2<c['end'])
            c['text']=text
            if beats and t>0:c['nearest_beat_delta_ms']=round((t-min(beats,key=lambda x:abs(x-t)))*1000,2)
            writer.writerow([c['id'],t,c['end'],c['frame'],c['frames'],c['motion']['direction'],c['motion']['coverage'],c.get('nearest_beat_delta_ms',''),("'" if text.startswith(('=','+','-','@')) else '')+text]+['']*9+['低对比，需复核' if c['review_cut'] else ''])
    write(out/'analysis.json',d);dashboard(d,out,src)
    print(f"{len(d['shots'])} shots / {d['frames']} frames / {len(words)} words / {out/'review.html'}")
def doctor():
    import importlib.metadata as m
    print('Python',sys.version.split()[0])
    for lib in ('scenedetect','numpy','av'):
        print(lib,m.version(lib))
    import cv2
    print('OpenCV',cv2.__version__)
    for exe in [FF,FP]:
        print(run(exe,'-version').decode(errors='replace').splitlines()[0])
    print('Core ready')
    if HF.is_file() and shutil.which("node"):
        print('HyperFrames',run('node',HF,'--version').decode().strip())
    else:
        print('Optional: HyperFrames unavailable')
    try:
        print('faster-whisper',m.version('faster-whisper'))
    except m.PackageNotFoundError:
        print('Optional: faster-whisper unavailable')
    print('Local ASR model present' if (RT/'asr/model.bin').is_file() else 'Optional: ASR model not found')
def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='mode',required=True)
    sub.add_parser('doctor')
    s=sub.add_parser('analyze');s.add_argument('source');s.add_argument('--out',required=True)
    s.add_argument('--speech',choices=['auto','en','zh']);s.add_argument('--music',help='separate music stem')
    s.add_argument('--offset',type=float,default=0,help='time of stem 0 on video timeline in seconds')
    s.add_argument('--bpm',type=float);s.add_argument('--threshold',type=float,default=2.6)
    s.add_argument('--minimum',type=float,default=.12)
    b=sub.add_parser('assemble');b.add_argument('plan');b.add_argument('--out',required=True)
    c=sub.add_parser('compare');c.add_argument('reference');c.add_argument('result');c.add_argument('--tolerance',type=float,default=.06)
    m=sub.add_parser('beats');m.add_argument('source');m.add_argument('--bpm',type=float)
    t=sub.add_parser('titles');t.add_argument('source');t.add_argument('words');t.add_argument('--groups',required=True)
    t.add_argument('--design',required=True);t.add_argument('--font',required=True);t.add_argument('--out',required=True)
    a=p.parse_args()
    if a.mode=='doctor':doctor()
    elif a.mode=='analyze':scan(Path(a.source).resolve(strict=True),new_dir(a.out),a)
    elif a.mode=='assemble':assemble(Path(a.plan).resolve(strict=True),new_dir(a.out))
    elif a.mode=='compare':print(json.dumps(compare(load(a.reference),load(a.result),a.tolerance),indent=2))
    elif a.mode=='beats':print(json.dumps(grid(signal(a.source),a.bpm),indent=2))
    elif a.mode=='titles':
        from titles import build
        d=Path(a.out).resolve()
        if d.exists() or not d.name.isascii() or d.name.startswith('-'):raise ValueError('Use a fresh ASCII project name')
        d.parent.mkdir(exist_ok=True,parents=True)
        run('node',HF,'init',d.name,'--skip-skills','--non-interactive','--resolution','portrait',cwd=d.parent)
        print(build(d,a.source,load(a.words),list(map(int,a.groups.split(','))),a.design,a.font))
if __name__=='__main__':main()
