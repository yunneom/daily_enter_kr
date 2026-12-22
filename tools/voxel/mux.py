"""python mux.py <raw.mp4> <out.mp4> <bgm.mp3> — 접촉 순간 '딩' + 시도 시작 '톡' 효과음(자체 합성)과 BGM 을 입힌다."""
import json, subprocess, sys, wave
import numpy as np
raw, out, bgm = sys.argv[1:4]
m = json.load(open(raw + ".json")); sr = 44100
a = np.zeros(int((m["dur"] + 1) * sr))
def add(t, freqs, dur, g):
    n = int(dur * sr); x = np.arange(n) / sr; i = int(t * sr)
    a[i:i + n] += (sum(np.sin(2 * np.pi * f * x) for f in freqs) * np.exp(-x * 14 / dur * .45) * g)[: len(a) - i]
for h in m["hits"]:
    add(h, (1318.5, 1975.5), .32, .2); add(h + .05, (2637,), .28, .13)
w = wave.open(raw + ".wav", "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
w.writeframes((np.clip(a, -1, 1) * 32767).astype("<i2").tobytes()); w.close()
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-i", raw + ".wav", "-stream_loop", "-1", "-i", bgm, "-filter_complex",
    f"[2:a]volume=0.45,afade=t=out:st={m['dur']-.4}:d=0.4[b];[1:a][b]amix=inputs=2:normalize=0[o]", "-map", "0:v", "-map", "[o]",
    "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-t", str(m["dur"]), "-movflags", "+faststart", out], check=True)
