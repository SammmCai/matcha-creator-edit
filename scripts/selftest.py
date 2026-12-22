"""Deterministic local smoke tests. All generated fixtures stay in the specified new directory."""
from vision import *
from sound import grid
from edit import dashboard
from assemble import assemble
import argparse
def main(out):
    rng=np.random.default_rng(7)
    f=out/'mixed-pts.mp4'
    # Two distinct scenes with 40 ms frames followed by 20 ms frames, no audio.
    with av.open(str(f),'w') as c:
        st=c.add_stream('libx264',rate=50);st.width=216;st.height=384;st.pix_fmt='yuv420p'
        st.time_base=st.codec_context.time_base=Fraction(1,1000)
        base=rng.integers(10,118,(384,320,3),dtype=np.uint8)
        for i in range(55):
            x=80-i
            img=base[:,x:x+216].copy()
            if i>=25:img=255-img
            v=av.VideoFrame.from_ndarray(img,format='bgr24'); v.time_base=Fraction(1,1000);v.pts=i*40 if i<25 else 1000+20*(i-25)
            for p in st.encode(v):c.mux(p)
        for p in st.encode():c.mux(p)
    d=analyze_video(f,out);write(out/'pts.json',d)
    assert d['variable_intervals'] and d['frames']==55
    assert [s['start'] for s in d['shots']]==[0,1.0],d['shots']
    assert d['shots'][0]['motion']['dx_pct']>5
    dashboard(d,out,f)
    assert grid(np.zeros(64000))['beats']==[]
    known=[]
    for bpm in [90,120,135]:
        audio=np.zeros(16000*16,dtype='f')
        for n in np.arange(.17,15.9,60/bpm):
            pos=int(n*16000);audio[pos:pos+800]=np.hanning(1600)[800:]*rng.standard_normal(800)
        a=grid(audio);assert abs(a['bpm']-bpm)<.3,a;assert abs(a['beats'][0]-.17)<.035
        known.append([bpm,a['bpm'],a['beats'][0]])
    silent={'shots':[dict(file=f.name,start=0,end=.8)],'fps':25,'size':[216,384],'silent':True}
    write(out/'silent.json',silent)
    assemble(out/'silent.json',new_dir(out/'silent'))
    assert probe(out/'silent/rough.mp4')['streams'][0]['nb_frames']=='20'
    try:new_dir(out/'silent')
    except FileExistsError:pass
    else:raise AssertionError('collision not rejected')
    print('PASS VFR, rightward tracking, silence, 25 fps edit, collision guard, pulses',known)
    write(out/'report.json',dict(known_beats=known,pts=d,output_frames=20))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',required=True);main(new_dir(p.parse_args().out))
