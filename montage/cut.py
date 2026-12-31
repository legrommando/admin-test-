import json, subprocess, sys, glob, os, re
SP="/tmp/claude-0/s/077611155985/scratchpad"
U="/root/.claude/uploads/9d34f70b-bdcc-533d-87f1-9390e5c0918b"
SRC={n:glob.glob(f"{U}/*IMG_454{n}.mp4")[0] for n in range(1,10)}
TR=json.load(open(f"{SP}/tr.json"))
FIX={"gague,":"gag,","prétation":"une prestation","boubleur":"boomer","ch'tard":"boutons","bouton":"boutons","réseau.":"réseaux.",
     "aller":"allez","Gourmand,":""}
# reel definitions: list of (rush, start, end)
REELS={
 "01_intro_jour1":[
  (5,6.55,11.2),
  (3,5.75,12.55),(3,14.15,20.42),(3,22.55,24.65),
  (4,37.3,39.75),(4,43.42,45.0),
  (3,25.7,31.4),(3,32.55,33.95),
  (3,34.22,35.6),(3,37.7,39.05),(3,41.2,41.65),(3,42.02,46.4),
  (6,46.8,49.1),(3,68.3,72.95),
  (6,53.78,55.25),(6,58.15,63.6),
  (9,1.0,9.05),(9,24.95,26.2),(9,27.2,27.95),(9,28.15,32.0),(9,34.22,35.03),
  (8,0.0,5.28),
 ],
 "02_betisier":[
  (1,0.85,7.3),(1,11.8,15.6),
  (6,4.45,10.65),
  (2,16.25,22.4),
  (3,56.1,59.6),
  (4,70.6,74.7),
  (6,16.4,21.85),
  (8,0.0,5.28),
 ],
 "03_pourquoi_je_me_lance":[
  (5,16.4,23.35),
  (3,25.7,31.4),(3,32.55,33.95),
  (3,34.22,35.6),(3,37.7,39.05),(3,41.2,41.65),(3,42.02,46.4),
  (4,85.55,87.85),(4,89.1,90.05),(4,91.1,93.85),
  (9,24.95,26.2),(9,27.2,27.95),(9,28.15,32.0),(9,34.22,35.03),
 ],
}

import numpy as _np
_ENV={}
def _env(n):
    if n not in _ENV:
        x=_np.frombuffer(open(f"{SP}/audio/{n}.wav","rb").read()[44:],dtype=_np.int16).astype(_np.float32)/32768
        hop=160  # 10 ms
        k=len(x)//hop
        r=_np.sqrt((x[:k*hop].reshape(k,hop)**2).mean(1)+1e-12)
        db=20*_np.log10(r)
        thr=_np.percentile(db,15)+8   # seuil silence relatif au bruit de fond
        _ENV[n]=(db<thr)
    return _ENV[n]
def _snap(n,a,b):
    q=_env(n); L=len(q)
    def silent(i,w=6): return q[max(0,i):min(L,i+w)].all()
    i=int(b*100); j=i
    while j<min(L,i+70) and not silent(j): j+=1
    b2=min(j/100+0.06,len(q)/100)
    i=int(a*100); j=i
    while j>max(0,i-40) and not silent(j-6): j-=1
    a2=max(0,j/100-0.06)
    W=[(ws,we) for sg in TR[str(n)] for ws,we,_w in sg["w"]]
    nxt=[ws for ws,we in W if ws>=b-0.02]
    if nxt: b2=min(b2,nxt[0]-0.03)
    prv=[min(we,ws+0.45) for ws,we in W if ws<a-0.05]
    if prv: a2=max(a2,prv[-1]+0.02)
    b2=max(b2,b); a2=min(a2,a)
    return (round(a2,2),round(b2,2))
for _k,_v in REELS.items():
    REELS[_k]=[(n,*_snap(n,a,b)) for n,a,b in _v]

TITLE={"01_intro_jour1":"JOUR 1/7","02_betisier":"BÊTISIER","03_pourquoi_je_me_lance":"POURQUOI JE ME LANCE"}

def words(n,a,b):
    out=[]
    for s in TR[str(n)]:
        for ws,we,w in s["w"]:
            mid=(ws+we)/2
            if a<=mid<=b: out.append([max(ws,a),min(we,b),w.strip()])
    return out

def ts(t):
    h=int(t//3600);m=int(t%3600//60);s=t%60
    return f"{h}:{m:02d}:{s:05.2f}"

def build(name,segs):
    out=f"{SP}/build/{name}"
    os.makedirs(out,exist_ok=True)
    parts=[];t0=0;events=[]
    for i,(n,a,b) in enumerate(segs):
        d=b-a
        z=1.0 if i%2==0 else 1.12   # punch-in alterné sur les jump cuts
        p=f"{out}/s{i:02d}.mp4"
        vf=(f"scale={int(1080*z)}:{int(1920*z)}:flags=lanczos,crop=1080:1920:(iw-1080)/2:(ih-1920)/2.6,"
            "eq=contrast=1.05:saturation=1.08:gamma=0.98,fps=30,format=yuv420p")
        af=f"afade=t=in:d=0.02,afade=t=out:st={d-0.03:.3f}:d=0.03"
        subprocess.run(["ffmpeg","-v","error","-y","-ss",f"{a:.3f}","-i",SRC[n],"-t",f"{d:.3f}",
            "-vf",vf,"-af",af,"-ar","48000","-ac","2","-c:v","libx264","-preset","medium","-crf","18",
            "-c:a","pcm_s16le","-f","matroska",p.replace(".mp4",".mkv")],check=True)
        parts.append(p.replace(".mp4",".mkv"))
        # subtitles
        ws=words(n,a,b)
        ws=[[x[0]-a+t0,x[1]-a+t0,FIX.get(x[2],x[2])] for x in ws]
        ws=[x for x in ws if x[2]]
        # group: max 3 words, break after punctuation
        g=[]
        for w in ws:
            g.append(w)
            if len(g)>=3 or re.search(r"[,.?!]$",w[2]) or len(" ".join(x[2] for x in g))>16:
                events.append((g[0][0],g[-1][1],g)); g=[]
        if g: events.append((g[0][0],g[-1][1],g))
        t0+=d
    # ASS
    ass=["[Script Info]","ScriptType: v4.00+","PlayResX: 1080","PlayResY: 1920","",
     "[V4+ Styles]","Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
     "Style: Sub,Inter ExtraBold,78,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,6,2,2,80,80,620,1",
     "Style: Title,Inter ExtraBold,64,&H00000000,&H00000000,&H00FFFFFF,&H00FFFFFF,-1,0,0,0,100,100,2,0,3,18,0,8,80,80,170,1",
     "","[Events]","Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    ass.append(f"Dialogue: 1,{ts(0)},{ts(3.0)},Title,,0,0,0,,{{\\fad(150,300)}}{TITLE[name]}")
    for k,(s,e,g) in enumerate(events):
        e2=events[k+1][0] if k+1<len(events) else t0
        e=min(max(e+0.15,s+0.35),e2)
        # mot actif en jaune
        for j,w in enumerate(g):
            ws_=w[0]; we_=g[j+1][0] if j+1<len(g) else e
            txt=" ".join(("{\\c&H00E5FF&}"+x[2].upper()+"{\\c&HFFFFFF&}") if jj==j else x[2].upper() for jj,x in enumerate(g))
            ass.append(f"Dialogue: 0,{ts(ws_)},{ts(max(we_,ws_+0.05))},Sub,,0,0,0,,{{\\fscx100\\fscy100}}{txt}")
    open(f"{out}/subs.ass","w").write("\n".join(ass)+"\n")
    if os.environ.get("CUTONLY"):
        return
    lst=f"{out}/list.txt"
    open(lst,"w").write("".join(f"file '{p}'\n" for p in parts))
    af="highpass=f=80,afftdn=nf=-28:nr=10,acompressor=threshold=-24dB:ratio=3:attack=5:release=120:makeup=4,loudnorm=I=-14:TP=-1.5:LRA=9"
    final=f"{SP}/../../../../../home/user/admin-test-/exports/{name}.mp4"
    final=f"/home/user/admin-test-/exports/{name}.mp4"
    os.makedirs(os.path.dirname(final),exist_ok=True)
    subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",lst,
        "-vf",f"ass={out}/subs.ass:fontsdir=/usr/share/fonts/opentype/inter","-af",af,"-ar","48000",
        "-c:v","libx264","-preset","slow","-crf","19","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-movflags","+faststart",final],check=True)
    print(name,f"{t0:.1f}s ->",final)
    open(f"{out}/script.txt","w").write("\n".join(" ".join(x[2] for x in g) for _,_,g in events))

if __name__=="__main__":
    for k in (sys.argv[1:] or REELS): build(k,REELS[k])
