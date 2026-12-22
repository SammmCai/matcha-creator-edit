"""Populate a newly scaffolded portrait HyperFrames workspace from a reviewed word list."""
from runtime import *
from html import escape
from fractions import Fraction
def build(folder,src,words,groups,design,font):
    if (folder/'index.html').exists() and 'Placeholders: replace' not in (folder/'index.html').read_text(encoding='utf-8'):
        raise FileExistsError('Please choose an empty workspace or fresh CLI starter')
    video=probe(src)
    s=next(st for st in video['streams'] if st['codec_type']=='video')
    if (s['width'],s['height'])!=(1080,1920):raise ValueError('This subtitle design is for 1080x1920')
    D=float(s['duration'])
    if not (folder/'DESIGN.md').exists():shutil.copy2(design,folder/'DESIGN.md')
    for path,name in [(Path(src),'rough.mp4'),(RT/'hf/node_modules/gsap/dist/gsap.min.js','gsap.min.js'),(Path(font),'display.ttf')]:
        dest=folder/name
        if dest.exists():
            if not path.samefile(dest): raise FileExistsError(dest)
        else:shutil.copy2(path,dest)
    if sum(groups)!=len(words) or min(groups)<1:raise ValueError('phrase sizes must cover the transcript once')
    markup=[];js=[];index=0;events=[]
    for i,g in enumerate(groups):
        group=words[index:index+g];index+=g
        # A phrase can lead the words into a pause. Keep the highlights on voice time.
        start=round(float(group[0].get('show',group[0]['start'])),4)
        following=words[index] if index<len(words) else {}
        ceiling=following.get('show',following.get('start',D))-.01
        end=round(min(group[-1].get('hide',group[-1]['end']+.18),ceiling),4)
        if start<0 or end>D or end-start<.19:raise ValueError('invalid subtitle cue')
        spans=[]
        target=f'#cap{i}'
        js.append(f"tl.fromTo('{target}',{{autoAlpha:0,y:14}},{{autoAlpha:1,y:0,duration:.1,ease:'power2.out',immediateRender:false}},{start});")
        for j,word in enumerate(group):
            key=f'w{i}_{j}'
            spans.append(f'<span id="{key}">{escape(word["word"])}</span>')
            js.append(f"tl.to('#{key}',{{color:'#D2F596',duration:.05,ease:'none'}},{float(word['start']):.4f});")
        js.append(f"tl.to('{target}',{{opacity:0,duration:.07,ease:'power2.in'}},{end-.07:.4f});tl.set('{target}',{{opacity:0,visibility:'hidden'}},{end});")
        markup.append(f'<div id="cue{i}" class="captions clip" data-start="{start}" data-duration="{end-start:.6f}" data-track-index="1"><span class="phrase" id="cap{i}">'+' '.join(spans)+'</span></div>')
        events.append(dict(start=start,end=end,text=' '.join(w['word'] for w in group)))
    write(folder/'cues.json',events)
    audio='data-has-audio="true"' if any(s['codec_type']=='audio' for s in video['streams']) else 'muted'
    html='''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=1080,height=1920">
<script src="gsap.min.js"></script>
<style>
@font-face{font-family:Bricolage;src:url('display.ttf') format('truetype');font-weight:200 900}
*{box-sizing:border-box;margin:0}
body{background:#102D25}
#root{width:1080px;height:1920px;position:relative;overflow:hidden}
video{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.captions{position:absolute;inset:0;z-index:3}
.phrase{visibility:hidden;opacity:0;position:absolute;top:24%;left:45%;transform:translate(-50%,-50%);max-width:664px;width:max-content;text-align:center;text-wrap:balance;padding:16px 24px 18px;border-radius:26px;font:760 56px/1.08 Bricolage,sans-serif;color:#FFFDF4;letter-spacing:0;background:#102D25}
</style></head><body>''' + f'''
<div id="root" data-composition-id="main" data-start="0" data-width="1080" data-height="1920" data-duration="{D}">
<video id="movie" class="clip" data-start="0" data-duration="{D}" data-track-index="0" {audio} src="rough.mp4" playsinline></video>
{''.join(markup)}
</div><script>
window.__timelines=window.__timelines||{{}};
const tl=gsap.timeline({{paused:true}});
{chr(10).join(js)}
tl.to({{}},{{duration:{D}}},0); window.__timelines["main"]=tl;
</script></body></html>'''
    (folder/'index.html').write_text(html,encoding='utf8')
    pkg=folder/'package.json'
    if pkg.exists():
        cfg=load(pkg)
        try: rel=Path(os.path.relpath(HF,folder)).as_posix()
        except ValueError: rel=HF.as_posix()
        for key in ('check','render','dev'):
            cfg['scripts'][key]='node "'+rel+'" '+('preview' if key=='dev' else key)
        write(pkg,cfg)
    return events
