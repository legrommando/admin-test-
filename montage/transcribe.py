import json,sys,numpy as np
from faster_whisper import WhisperModel
m=WhisperModel("small",device="cpu",compute_type="int8",cpu_threads=4)
out={}
for n in range(1,10):
    segs,_=m.transcribe(np.frombuffer(open(f"audio/{n}.wav","rb").read()[44:],dtype=np.int16).astype(np.float32)/32768,language="fr",word_timestamps=True,vad_filter=False)
    out[n]=[{"s":s.start,"e":s.end,"t":s.text,"w":[(w.start,w.end,w.word) for w in s.words]} for s in segs]
    print(f"== {n}",flush=True)
    for s in out[n]: print(f"[{s['s']:.1f}-{s['e']:.1f}]{s['t']}",flush=True)
json.dump(out,open("tr.json","w"))
