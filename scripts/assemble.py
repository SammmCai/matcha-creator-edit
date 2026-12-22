"""Frame-quantized vertical edits from an explicit list. Shot sound is replaced by selected audio stems."""
from runtime import *
def assemble(plan,out):
    cfg=load(plan); fps=int(cfg.get('fps',30));w,h=cfg.get('size',[1080,1920])
    if not (1<=fps<=120 and w%2==h%2==0 and min(w,h)>0):raise ValueError('invalid size or fps')
    def src(row):
        return (Path(plan).resolve().parent/row['file']).resolve(strict=True)
    pts=[0]+[round(float(x['end'])*fps) for x in cfg['shots']]
    if len(pts)<2 or any(b<=a for a,b in zip(pts,pts[1:])):raise ValueError('invalid shot boundaries')
    tracks=cfg.get('tracks',[])
    if not tracks and not cfg.get('silent'):raise ValueError('select audio tracks or set silent=true explicitly')
    cmd=[];filt=[];shotlog=[]
    for i,x in enumerate(cfg['shots']):
        path=src(x); offset=float(x.get('start',0));speed=float(x.get('speed',1))
        n=pts[i+1]-pts[i];length=n/fps
        if offset<0 or not .1<=speed<=6:raise ValueError('invalid offset/speed')
        meta=probe(path);v=next(s for s in meta['streams'] if s['codec_type']=='video')
        if offset+length*speed>float(v.get('duration') or meta['format']['duration'])+.001:
            raise ValueError(f'not enough source frames for shot {i+1}')
        cmd+=['-ss',offset,'-t',round(length*speed+.16,6),'-threads',3,'-i',path]
        crop=''
        if x.get('crop'):
            cw,ch,cx,cy=map(int,x['crop'])
            if min(cw,ch)<=0 or min(cx,cy)<0 or cx+cw>v['width'] or cy+ch>v['height']:
                raise ValueError(f'invalid crop {i+1}')
            crop=f'crop={cw}:{ch}:{cx}:{cy},'
        g,s,c=map(float,x.get('grade',[1,1,1]))
        filt.append(f'[{i}:v:0]setpts=(PTS-STARTPTS)/{speed},fps={fps},{crop}scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1,format=yuv420p,eq=gamma={g}:saturation={s}:contrast={c},tpad=stop_mode=clone:stop_duration=0.10,trim=end_frame={n},setpts=N/({fps}*TB)[v{i}]')
        shotlog.append(dict(id=i+1,start=round(pts[i]/fps,6),end=round(pts[i+1]/fps,6),frame=pts[i],frames=n,file=path.name,source_rate=v['avg_frame_rate']))
    duration=pts[-1]/fps
    filt.append(''.join(f'[v{i}]' for i in range(len(shotlog)))+f'concat=n={len(shotlog)}:v=1:a=0,setpts=N/({fps}*TB)[video]')
    for j,t in enumerate(tracks):
        delay=int(round(float(t.get('at',0))*1000))
        if delay<0 or delay>=duration*1000:raise ValueError('invalid audio delay')
        cmd+=['-ss',float(t.get('start',0)),'-t',duration,'-i',src(t)]
        filt.append(f"[{len(shotlog)+j}:a:0]asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,volume={float(t.get('db',0))}dB,adelay={delay}:all=1,apad,atrim=duration={duration}[a{j}]")
    if tracks:
        filt.append(''.join(f'[a{j}]' for j in range(len(tracks)))+f'amix=inputs={len(tracks)}:normalize=0,afade=t=out:st={max(0,duration-.35)}:d=0.35,alimiter=limit=.83:latency=1[audio]')
    dest=out/'rough.mp4'
    ff(*cmd,'-filter_complex_threads',4,'-filter_complex',';'.join(filt),'-map','[video]',
       *(['-map','[audio]','-c:a','aac','-b:a','192k'] if tracks else ['-an']),
       '-c:v','libx264','-threads',6,'-crf',16,'-preset','fast','-pix_fmt','yuv420p','-r',fps,
       '-movflags','+faststart','-map_metadata','-1',dest)
    v=probe(dest)['streams'][0]
    if int(v['nb_frames'])!=pts[-1]:raise ValueError('frame count mismatch')
    write(out/'timeline.json',dict(shots=shotlog,frames=pts[-1],duration=round(duration,6),fps=fps))
    print(dest)
