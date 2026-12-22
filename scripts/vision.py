from runtime import *
from fractions import Fraction
import av,cv2,numpy as np
from scenedetect import AdaptiveDetector,FrameTimecode
cv2.setNumThreads(3)

def track(a,b):
    p=cv2.goodFeaturesToTrack(a,120,.012,7)
    if p is None or len(p)<8:return None
    q,ok,err=cv2.calcOpticalFlowPyrLK(a,b,p,None,winSize=(19,19),maxLevel=2)
    pick=(ok.ravel()==1)&(err.ravel()<22)
    if pick.sum()<8:return None
    p,q=p[pick].reshape(-1,2),q[pick].reshape(-1,2)
    m,mask=cv2.estimateAffinePartial2D(p,q,ransacReprojThreshold=2.)
    if m is None or mask.sum()<7 or mask.mean()<.5:return None
    h,w=a.shape
    delta=(m-np.eye(2,3))@np.array([w/2,h/2,1])
    scale=np.linalg.norm(m[0,:2])
    if not .84<scale<1.18:return None
    return [float(delta[0]/w),float(delta[1]/h),float(scale-1),float(np.median(np.linalg.norm(q-p,axis=1))/w)]

def describe(points):
    good=[i for i in points if i is not None]
    ratio=round(len(good)/max(1,len(points)),3)
    if not good or ratio<.5:return dict(direction='特征不足',coverage=ratio)
    v=np.array(good)
    x,y,z=(v[:,:3].sum(0)*100).round(2)
    primary=('向右' if x>0 else '向左') if abs(x)>abs(y) else ('向下' if y>0 else '向上')
    if max(abs(x),abs(y))<2:primary='整体平稳'
    if abs(z)>3:primary+= ' · 放大' if z>0 else ' · 缩小'
    return dict(direction=primary,coverage=ratio,dx_pct=x,dy_pct=y,scale_delta_pct=z,
                median_flow_pct=round(float(np.median(v[:,3])*100),3))
def analyze_video(src,out,threshold=2.6,minimum=.12):
    times=[]; shifts=[]; cuts={0}; prev=None; events=[]; subtle=set()
    with av.open(str(src)) as demux:
        s=demux.streams.video[0]; s.thread_type='AUTO'
        rate=s.average_rate or s.guessed_rate or Fraction(30,1)
        detector=AdaptiveDetector(adaptive_threshold=threshold,min_scene_len=1,window_width=2,min_content_val=10)
        for i,f in enumerate(demux.decode(s)):
            if f.pts is None:raise ValueError('Video has missing timestamps')
            if i==0:
                origin=float(f.time)
                rotation=round(getattr(f,'rotation',0)/90)%4
            t=float(f.time)-origin
            if i and t<=times[-1]:raise ValueError('Video PTS must increase')
            times.append(t)
            w,h=f.width,f.height
            k=min(1,384/max(h,w))
            ar=f.reformat(width=round(k*w),height=round(k*h),format='bgr24').to_ndarray()
            if rotation: ar=np.ascontiguousarray(np.rot90(ar,rotation))
            gray=cv2.cvtColor(ar,cv2.COLOR_BGR2GRAY)
            # Use frame indices only for relative detector scores. Look up real timestamps for all I/O.
            cuts.update(c.frame_num for c in detector.process_frame(FrameTimecode(i,rate),ar))
            if i:
                shifts.append(track(prev,gray))
                events.append(float(cv2.absdiff(prev,gray).mean()))
            prev=gray
            last=float(f.duration*f.time_base) if f.duration else 0.
    if not times:raise ValueError('No decodable frames')
    dt=float(np.median(np.diff(times))) if len(times)>1 else 1/float(rate)
    end=times[-1]+(last or dt)
    # High-contrast adjacent frames with no surviving tracks also catch very short end cuts.
    for j,delta in enumerate(events):
        local=float(np.median(events[max(0,j-4):j+5]))
        if delta>38 and shifts[j] is None and delta>2.2*local:cuts.add(j+1)
        elif j+1 not in cuts and delta>=7.5 and delta>5.0*max(local,1.0):
            cuts.add(j+1);subtle.add(j+1)
    finals=[0]
    for i in sorted(cuts-{0}):
        if times[i]-times[finals[-1]]>=minimum and end-times[i]>=minimum:finals.append(i)
    idx=finals+[len(times)]
    shots=[]
    for n,(a,b) in enumerate(zip(idx,idx[1:]),1):
        start=times[a];stop=times[b] if b<len(times) else end
        shots.append(dict(id=n,frame=a,frames=b-a,start=round(start,6),end=round(stop,6),
                          motion=describe(shifts[a:b-1]),review_cut=a in subtle,image=f'shots/{n:03d}.jpg'))
    folder=out/'shots';folder.mkdir()
    targets={min(len(times)-1,int(np.searchsorted(times,(sh['start']+sh['end'])/2))):sh for sh in shots}
    with av.open(str(src)) as reader:
        stream=reader.streams.video[0];stream.thread_type='AUTO'
        for i,f in enumerate(reader.decode(stream)):
            if i not in targets:continue
            k=min(1,480/max(f.width,f.height))
            ar=f.reformat(width=round(k*f.width),height=round(k*f.height),format='bgr24').to_ndarray()
            if rotation:ar=np.ascontiguousarray(np.rot90(ar,rotation))
            (out/targets.pop(i)['image']).write_bytes(cv2.imencode('.jpg',ar)[1].tobytes())
            if not targets:break
    return dict(frames=len(times),duration=round(end,6),avg_rate=str(rate),first_pts_s=round(origin,6),
                variable_intervals=bool(len(times)>2 and np.max(np.abs(np.diff(times)-dt))>.0015),
                shots=shots)

def compare(ref,edit,tol):
    a=ref['shots'][1:];b=edit['shots'][1:]
    matched=[];miss=[];pending=list(b)
    for sh in a:
        cand=min(pending,key=lambda k:abs(k['start']-sh['start']),default=None)
        if cand and abs(cand['start']-sh['start'])<=tol+1e-6:
            matched.append(dict(ref=sh['start'],actual=cand['start'],error_ms=round((cand['start']-sh['start'])*1000,2)))
            pending.remove(cand)
        else:miss.append(sh['start'])
    return dict(tolerance_s=tol,matched=matched,unmatched_reference=miss,extra=[s['start'] for s in pending],
                duration_delta_s=round(edit['duration']-ref['duration'],6))
