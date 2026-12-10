"""Builds reel soundtrack: voice (with voice effect) + background music + SFX, voice-ducked."""
import numpy as np, subprocess, sys, wave, json

SR = 44100
DUR = float(sys.argv[1])          # seconds
VOICE_PLAN = json.loads(sys.argv[2])  # [[start_sec, wav_path], ...]
SFX_PLAN = json.loads(sys.argv[3])    # [[start_sec, kind], ...]
OUT = sys.argv[4]
n = int(DUR * SR)
rng = np.random.default_rng(3)

def load(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()

import os
# "ai" = deepen + speed the stock AI voice; "own" = keep the owner's cloned voice natural (only EQ/comp/room)
FX_PRE = "asetrate=22050*0.96,aresample=44100,atempo=1.04," if os.environ.get("REEL_VOICE_FX", "own") == "ai" else ""
# ---------- voice track with voice effect (EQ + compression + slight deep + room reverb)
voice = np.zeros(n, np.float32)
for st, p in VOICE_PLAN:
    fx = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-af",
                         FX_PRE +
                         "highpass=f=90,equalizer=f=180:t=q:w=1:g=3,equalizer=f=3500:t=q:w=1.2:g=4,"
                         "acompressor=threshold=-20dB:ratio=4:attack=5:release=80:makeup=3,"
                         "aecho=0.8:0.6:45|90:0.18|0.10",
                         "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    v = np.frombuffer(fx, np.float32)
    i = int(st * SR); v = v[: n - i]
    voice[i:i + len(v)] += v
voice /= max(1e-6, np.abs(voice).max()); voice *= 0.9

# ---------- background music: 92 bpm, minor pad + kick + hat + soft pluck
t = np.arange(n) / SR
bpm = 92; beat = 60 / bpm
chords = [[220.0, 261.63, 329.63], [174.61, 220.0, 261.63], [196.0, 246.94, 293.66], [164.81, 207.65, 246.94]]
music = np.zeros(n, np.float32)
bar = 4 * beat
for ci in range(int(DUR / bar) + 1):
    ch = chords[ci % 4]; s0 = int(ci * bar * SR); s1 = min(n, int((ci + 1) * bar * SR))
    if s0 >= n: break
    tt = t[s0:s1] - ci * bar
    env = np.minimum(1, tt / 0.4) * np.minimum(1, (bar - tt) / 0.4)
    for f in ch:
        music[s0:s1] += 0.06 * env * (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * 2 * f * tt + 0.5))
    # bass
    music[s0:s1] += 0.10 * env * np.sin(2 * np.pi * ch[0] / 2 * tt)
for bi in range(int(DUR / beat) + 1):
    s0 = int(bi * beat * SR)
    if s0 >= n: break
    L = min(int(0.25 * SR), n - s0); tt = np.arange(L) / SR
    if bi % 2 == 0:   # kick
        music[s0:s0 + L] += 0.35 * np.sin(2 * np.pi * (50 + 90 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 12)
    hs = s0 + int(beat / 2 * SR); Lh = min(int(0.05 * SR), max(0, n - hs))
    if Lh > 0:  # hat
        music[hs:hs + Lh] += 0.05 * rng.standard_normal(Lh) * np.exp(-np.arange(Lh) / SR * 80)
    # pluck arpeggio
    ch = chords[(bi // 4) % 4]; f = ch[bi % 3] * 2
    Lp = min(int(0.4 * SR), n - s0); tp = np.arange(Lp) / SR
    music[s0:s0 + Lp] += 0.04 * np.sin(2 * np.pi * f * tp) * np.exp(-tp * 9)

# ---------- SFX
sfx = np.zeros(n, np.float32)
def add(st, sig):
    i = int(st * SR); sig = sig[: max(0, n - i)]; sfx[i:i + len(sig)] += sig
def whoosh():
    L = int(0.6 * SR); x = rng.standard_normal(L)
    tt = np.arange(L) / L; env = np.sin(np.pi * tt) ** 2
    # moving lowpass via cumulative smoothing
    y = np.zeros(L); a = 0; out = 0
    for k in range(L):
        a = 0.02 + 0.3 * tt[k]; out += a * (x[k] - out); y[k] = out
    return 0.5 * env * y
def pop():
    L = int(0.12 * SR); tt = np.arange(L) / SR
    return 0.4 * np.sin(2 * np.pi * (900 - 3000 * tt) * tt) * np.exp(-tt * 40)
def impact():
    L = int(1.0 * SR); tt = np.arange(L) / SR
    return 0.8 * np.sin(2 * np.pi * (40 + 120 * np.exp(-tt * 15)) * tt) * np.exp(-tt * 4) \
        + 0.25 * rng.standard_normal(L) * np.exp(-tt * 20)
def rise():
    L = int(0.9 * SR); tt = np.arange(L) / SR
    return 0.22 * np.sin(2 * np.pi * (500 * tt + 800 * tt ** 2)) * np.minimum(1, tt * 5) * np.exp(-tt * 2)
def ding():
    L = int(1.2 * SR); tt = np.arange(L) / SR
    return 0.25 * (np.sin(2 * np.pi * 1318.5 * tt) + 0.5 * np.sin(2 * np.pi * 1975.5 * tt)) * np.exp(-tt * 4)
def tick():
    L = int(0.03 * SR); tt = np.arange(L) / SR
    return 0.08 * np.sin(2 * np.pi * 2200 * tt) * np.exp(-tt * 150)
KINDS = dict(whoosh=whoosh, pop=pop, impact=impact, rise=rise, ding=ding, tick=tick)
for st, k in SFX_PLAN:
    add(st, KINDS[k]())

# ---------- duck music under voice
envv = np.convolve(np.abs(voice), np.ones(int(0.25 * SR)) / int(0.25 * SR), "same")
duck = 1 - 0.6 * np.clip(envv / 0.05, 0, 1)
fade = np.minimum(1, t / 1.0) * np.minimum(1, (DUR - t) / 1.5)
mix = voice * 1.0 + music * duck * fade * 0.9 + sfx
mix = np.tanh(mix * 1.1) * 0.92
pcm = (mix * 32767).astype(np.int16)
with wave.open(OUT, "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
