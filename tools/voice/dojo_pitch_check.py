"""Measure how far apart the two words of each pitch pair sound in each dojo voice (VOICEVOX does not always apply
the accent it is given). Prints, per pair and voice, the largest gap in semitones between the two pitch contours cut in
thirds; under about 1.8 the pair is hard to tell apart and belongs in PITCH_UNCLEAR of dojo_voices.py.
Needs numpy and ffmpeg (not used by the app or the tests): python3 tools/voice/dojo_pitch_check.py [repo root]
"""
import json, subprocess, sys, numpy as np
root = sys.argv[1] if len(sys.argv) > 1 else str(__import__("pathlib").Path(__file__).resolve().parents[2])
SR = 16000
def load(path):
    raw = subprocess.run(["ffmpeg","-v","quiet","-i",path,"-ac","1","-ar",str(SR),"-f","s16le","-"],capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.int16).astype(float)/32768
def f0(x):
    fr, hop = 640, 160; out=[]
    for i in range(0, len(x)-fr, hop):
        s = x[i:i+fr]; s = s - s.mean()
        if np.sqrt((s**2).mean()) < 0.02: out.append(np.nan); continue
        ac = np.correlate(s, s, "full")[fr-1:]
        lo, hi = SR//500, SR//70
        k = lo + np.argmax(ac[lo:hi])
        out.append(SR/k if ac[k] > 0.4*ac[0] else np.nan)
    return np.array(out)
def shape(path):
    v = f0(load(path)); v = v[~np.isnan(v)]
    if len(v) < 6: return None
    st = 12*np.log2(v/np.median(v))
    n=len(st); a,b,c = st[:n//3].mean(), st[n//3:2*n//3].mean(), st[2*n//3:].mean()
    return np.array([a,b,c])
p = json.load(open(f"{root}/backend/content/dojo/pairs.json"))
acc = {w["slug"]: w.get("accent") for w in p["words"]}
voices = [v["id"] for v in json.load(open(f"{root}/frontend/public/audio/dojo/index.json"))["voices"]]
for pair in [x for x in p["pairs"] if x["contrast"]=="pitch"]:
    a, b = pair["words"]
    row=[]
    for v in voices:
        sa, sb = shape(f"{root}/frontend/public/audio/dojo/{v}/{a}.m4a"), shape(f"{root}/frontend/public/audio/dojo/{v}/{b}.m4a")
        if sa is None or sb is None: row.append(f"{v}:?"); continue
        d = np.abs(sa-sb).max()
        row.append(f"{v}:{d:4.1f}")
    print(f"{a}({acc[a]}) / {b}({acc[b]}): ", "  ".join(row))
