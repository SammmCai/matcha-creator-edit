"""Local audio analysis. Music grid assumes a roughly fixed tempo."""
from runtime import *
import numpy as np
def signal(file,seconds=None):
    cut=['-t',seconds] if seconds else []
    return np.frombuffer(ff('-i',file,*cut,'-map','0:a:0','-ac',1,'-ar',16000,'-f','f32le','-'),dtype='<f4')

def grid(a,bpm=None):
    if len(a)<16000*2 or np.max(np.abs(a))<.0001:
        return dict(status='insufficient',beats=[],bpm=None)
    # 5 ms stride. Chunk to bound memory. Half-wave positive flux, independent band levels.
    frames=np.lib.stride_tricks.sliding_window_view(np.pad(a,(512,512)),1024)[::80]
    win=np.hanning(1024).astype('f')
    prev=0
    env=[]
    for k in range(0,len(frames),1000):
        x=np.abs(np.fft.rfft(frames[k:k+1000]*win,axis=1))
        x=np.log1p(10*x)
        dx=np.maximum(0,np.diff(x,axis=0,prepend=np.broadcast_to(prev,x[:1].shape)))
        prev=x[-1:]
        env.append(np.stack([dx[:,2:12].mean(1),dx[:,12:95].mean(1),dx[:,95:450].mean(1)]))
    bands=np.hstack(env)
    y=np.minimum(3,bands/np.maximum(1e-5,np.quantile(bands,.98,axis=1)[:,None])).mean(0)
    y=np.maximum(0,y-np.convolve(y,np.ones(41)/41,'same')*.9)
    y=np.convolve(y,[.15,.5,.9,1,.9,.5,.15],'same')
    if y.max()<.001:return dict(status='weak',beats=[],bpm=None)
    n=len(y)
    p=1<<(2*n-1).bit_length()
    corr=np.fft.irfft(abs(np.fft.rfft(y-y.mean(),p))**2,p)[:n]
    corr/=max(float(corr[0]),1.e-8)
    rates=np.arange(65,181,.1)
    period=12000/rates
    scores=sum(w*np.interp(period*m,np.arange(n),corr,right=0) for m,w in [(1,1.),(2,.7),(3,.45),(4,.4)])
    i=int(np.argmax(scores))
    best=float(rates[i]) if bpm is None else float(bpm)
    if not 30<=best<=300:raise ValueError('BPM outside 30–300')
    # A one-sample lag error accumulates over many bars. Refine the local peak by
    # folding the onsets onto nearby pulse trains and measuring their concentration.
    if bpm is None and n>2400:
        candidates=np.arange(best-.65,best+.651,.01)
        time=np.arange(n)
        def support(rate):
            phase=(time*rate/12000)%1
            bins=np.bincount((phase*120).astype(int),weights=y,minlength=120)[:120]
            return np.max(np.convolve(np.r_[bins[-4:],bins,bins[:4]],np.hanning(9),'valid'))
        best=float(candidates[np.argmax([support(v) for v in candidates])])
    step=12000/best
    # Use the most strongly supported phase. Never present a grid as verified downbeats.
    phase=np.arange(0,step,1)
    idx=np.rint(phase[:,None]+np.arange(0,n,step)[None,:]).astype(int)
    strengths=np.where(idx<n,y[np.minimum(n-1,idx)],0).sum(1)
    start=float(phase[strengths.argmax()])
    ticks=np.arange(start,n,step)
    beats=[round((x+2)/200,4) for x in ticks if x+2<n]
    top=float(scores[i])
    s='manual-tempo' if bpm else ('estimated' if n>=1000 and top>.27 else 'weak')
    return dict(status=s,bpm=round(best,2),beats=beats,periodicity=round(top,3),phase_s=round((start+2)/200,4))
def transcribe(a,lang):
    from faster_whisper import WhisperModel
    model=WhisperModel(str(RT/'asr'),device='cpu',compute_type='int8',cpu_threads=6,local_files_only=True)
    segments,info=model.transcribe(a,language=lang if lang!='auto' else None,
                  word_timestamps=True,beam_size=3,vad_filter=True,condition_on_previous_text=False)
    return [dict(start=round(w.start,3),end=round(w.end,3),word=w.word.strip(),prob=round(w.probability,3))
            for s in segments for w in (s.words or []) if w.word.strip()]
def stamp(t):
    t=int(round(t*1000));s,ms=divmod(t,1000);m,s=divmod(s,60);h,m=divmod(m,60)
    return f'{h:02d}:{m:02d}:{s:02d},{ms:03d}'
def srt(words):
    groups=[]; group=[]
    for w in words:
        if group and (len(group)>=5 or w['start']-group[-1]['end']>.4 or w['end']-group[0]['start']>2.5):
            groups.append(group);group=[]
        group.append(w)
        if w['word'].endswith(tuple('!?.,。！？，')):groups.append(group);group=[]
    if group:groups.append(group)
    return '\n\n'.join(f"{i}\n{stamp(g[0]['start'])} --> {stamp(g[-1]['end'])}\n"+' '.join(w['word'] for w in g) for i,g in enumerate(groups,1))+'\n'
