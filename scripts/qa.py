"""Decode and sample cuts + lower-right; compare the sound with a known rough cut."""
from runtime import *
from vision import av,cv2,np
from sound import signal
import argparse, re
def inspect(src,analysis,d,rough=None):
    meta=probe(src);v=next(s for s in meta['streams'] if s['codec_type']=='video')
    a=next((s for s in meta['streams'] if s['codec_type']=='audio'),None)
    shots=load(analysis)
    if shots.get('source',src.name)!=src.name:raise ValueError('choose the matching analysis')
    log=subprocess.run([str(FF),'-hide_banner','-nostats','-xerror','-i',str(src),'-map','0:v:0','-map','0:a:0?',
                        '-vf','blackdetect=d=0.10:pix_th=0.08,freezedetect=n=-52dB:d=0.45',*(['-af','ebur128=peak=true'] if a else []),
                        '-f','null','-'],capture_output=True,check=True).stderr.decode('utf8','replace')
    (d/'decode.log').write_text(log,encoding='utf8')
    out=dict(file=src.name,resolution=[v['width'],v['height']],video=v['codec_name'],rate=v['avg_frame_rate'],
             audio=a and a['codec_name'],black=re.findall(r'black_start:(\S+)',log),freeze=re.findall(r'freeze_start: (\S+)',log))
    if a:
        m=re.findall(r'I:\s+([-\d.]+) LUFS',log)
        tp=re.findall(r'Peak:\s+([-\d.]+) dBFS',log)
        out.update(lufs=float(m[-1]) if m else None,peak_dbtp=float(tp[-1]) if tp else None)
        if 'duration' in a and 'duration' in v:out['stream_length_diff_ms']=round(1000*(float(a['duration'])-float(v['duration'])),2)
        if rough:
            x,y=(signal(f,45) for f in (src,rough))
            length=1<<(len(x)+len(y)-1).bit_length()
            cross=np.fft.irfft(np.fft.rfft(x,length)*np.conj(np.fft.rfft(y,length)),length)
            j=int(np.argmax(cross));out['audio_lag_ms']=round((j-length if j>length//2 else j)/16,3)
            out['audio_correlation']=round(float(cross[j]/max(1e-7,np.linalg.norm(x)*np.linalg.norm(y))),4)
    selected={0,shots['frames']-1}
    for c in shots['shots']:
        selected.update([max(0,c['frame']-1),c['frame'],c['frame']+c['frames']//2])
    # Build review contact sheets from the decoded export; include the brightest corner.
    corners={};views={};best=-1
    def tile(img,label,width,height):
        k=min(width/img.shape[1],height/img.shape[0]);img=cv2.resize(img,(round(k*img.shape[1]),round(k*img.shape[0])),interpolation=cv2.INTER_AREA)
        panel=np.full((height+24,width,3),24,dtype='uint8')
        left=(width-img.shape[1])//2;panel[:img.shape[0],left:left+img.shape[1]]=img
        cv2.putText(panel,label,(5,height+17),cv2.FONT_HERSHEY_SIMPLEX,.45,(238,247,235),1,cv2.LINE_AA)
        return panel
    with av.open(str(src)) as c:
        stream=c.streams.video[0];stream.thread_type='AUTO'
        for i,f in enumerate(c.decode(stream)):
            frame=f.to_ndarray(format='bgr24')
            rot=round(getattr(f,'rotation',0)/90)%4
            if rot:frame=np.rot90(frame,rot)
            h,w=frame.shape[:2];cr=frame[int(.83*h):,int(.60*w):]
            lum=float(cr[::6,::6].mean())
            if i==0:origin=float(f.time)
            label=f'{i} / {float(f.time)-origin:.3f}s'
            if lum>best:
                best=lum;bright=(i,tile(cr,label,220,150))
            if i in selected:
                corners[i]=tile(cr,label,220,150)
                views[i]=tile(frame,label,174,310)
    if i+1!=shots['frames']:raise ValueError('frame count mismatch')
    corners[bright[0]]=bright[1]
    out.update(decoded_frames=i+1,bright_corner_frame=bright[0],corner_samples=sorted(corners))
    for name,items in [('corners',corners),('frames',views)]:
        panels=[items[k] for k in sorted(items)]
        for q in range(0,len(panels),30):
            page=panels[q:q+30];page+=[np.zeros_like(page[0])]*(-len(page)%5)
            img=np.vstack([np.hstack(page[j:j+5]) for j in range(0,len(page),5)])
            (d/f'{name}-{q//30+1}.jpg').write_bytes(cv2.imencode('.jpg',img,[1,94])[1].tobytes())
    write(d/'qa.json',out)
    print(json.dumps(out,ensure_ascii=False))
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video');parser.add_argument('analysis');parser.add_argument('--out',required=True)
    parser.add_argument('--rough')
    args=parser.parse_args()
    inspect(Path(args.video),args.analysis,new_dir(args.out),args.rough)
