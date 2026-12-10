#!/usr/bin/env python3
"""Original 80s New Age synth-pad score for Astral Age Sprint entry 2.

8 chords (one per shot), detuned saw-ish pads through a one-pole lowpass
with a slow LFO, a soft pentatonic sparkle arpeggio with echo, and a sine
bass. Everything synthesized with numpy from scratch. No samples.
"""
import numpy as np
import wave
import struct

SR = 44100
DUR = 45.0
N = int(SR * DUR)

# 8 chords, one per shot (Hz). Am9 - Fmaj7 - Cmaj7 - Gadd9 - Dm9 - Em7 - Fmaj7 - Am9
CHORDS = [
    [110.00, 164.81, 196.00, 246.94, 293.66],   # A2 E3 G3 B3 D4  (Am9)
    [87.31, 174.61, 220.00, 261.63, 329.63],   # F2 F3 A3 C4 E4  (Fmaj7)
    [130.81, 196.00, 246.94, 293.66, 329.63],  # C3 G3 B3 D4 E4  (Cmaj7)
    [98.00, 146.83, 196.00, 246.94, 293.66],   # G2 D3 G3 B3 D4  (Gadd9)
    [73.42, 146.83, 174.61, 220.00, 293.66],   # D2 D3 F3 A3 D4  (Dm9)
    [82.41, 164.81, 196.00, 246.94, 311.13],   # E2 E3 G3 B3 D#4 (Em7)
    [87.31, 174.61, 220.00, 261.63, 329.63],   # Fmaj7 again
    [110.00, 164.81, 196.00, 246.94, 293.66],  # Am9 home
]
SHOT = DUR / 8.0

t = np.arange(N) / SR

# ---- pad: sum of detuned harmonics, one-pole lowpass, slow LFO cutoff ----
pad = np.zeros(N, dtype=np.float64)
for ci, chord in enumerate(CHORDS):
    start = int(ci * SHOT * SR)
    end = int(min((ci + 1) * SHOT, DUR) * SR)
    seg = np.arange(end - start) / SR
    # fade in/out across the chord (crossfade feel)
    env = np.minimum(1.0, seg / 1.2) * np.minimum(1.0, (len(seg) / SR - seg) / 1.5 + 0.35)
    env = np.clip(env, 0, 1)
    sig = np.zeros(end - start)
    for f in chord:
        for det in (-1.0, 0.0, 1.0):
            ff = f * (1.0 + det * 0.0016)
            sig += np.sin(2 * np.pi * ff * seg) * 0.5
            sig += np.sin(2 * np.pi * ff * 2 * seg) * 0.16   # octave shimmer
            sig += np.sin(2 * np.pi * ff * 0.5 * seg) * 0.25  # sub warmth
    # one-pole lowpass with LFO on the coefficient
    lfo = 0.5 + 0.5 * np.sin(2 * np.pi * 0.07 * (seg + ci * SHOT) + ci)
    alpha = 0.02 + 0.05 * lfo
    y = np.zeros_like(sig)
    acc = 0.0
    for k in range(len(sig)):
        acc += alpha[k] * (sig[k] - acc)
        y[k] = acc
    pad[start:end] += y * env * 0.55

# ---- bass: soft sine roots, one octave below chord root ----
bass = np.zeros(N)
for ci, chord in enumerate(CHORDS):
    start = int(ci * SHOT * SR)
    end = int(min((ci + 1) * SHOT, DUR) * SR)
    seg = np.arange(end - start) / SR
    env = np.clip(np.minimum(1.0, seg / 0.8), 0, 1)
    bass[start:end] += np.sin(2 * np.pi * chord[0] * 0.5 * seg) * env * 0.5

# ---- sparkle arpeggio: pentatonic plucks with a simple echo ----
PENTA = [440.00, 523.25, 587.33, 659.25, 783.99, 880.00, 1046.50]
arp = np.zeros(N)
rng = np.random.default_rng(7)
step = 0.375  # eighth notes at 80 bpm
nsteps = int(DUR / step)
for s in range(nsteps):
    # denser in the climax shot (shot 6), sparser early
    shot = int((s * step) // SHOT)
    if rng.random() < (0.35 if shot < 2 else 0.55 if shot < 6 else 0.75):
        f = PENTA[rng.integers(0, len(PENTA))]
        st = int(s * step * SR)
        ln = min(int(1.4 * SR), N - st)
        if ln <= 0:
            continue
        seg = np.arange(ln) / SR
        note = np.sin(2 * np.pi * f * seg) * np.exp(-seg * 3.2)
        note += 0.4 * np.sin(2 * np.pi * f * 2 * seg) * np.exp(-seg * 5.0)
        arp[st:st + ln] += note * 0.30
# echo: two taps
echo = np.zeros(N)
echo[int(0.375 * SR):] += arp[:-int(0.375 * SR)] * 0.35
echo[int(0.75 * SR):] += arp[:-int(0.75 * SR)] * 0.15
arp = arp + echo

mix = pad + bass + arp
# gentle master fade in/out
fade = np.minimum(1.0, t / 1.5) * np.minimum(1.0, (DUR - t) / 2.5)
mix *= np.clip(fade, 0, 1)
mix /= np.max(np.abs(mix)) * 1.05  # peak ~ -0.4 dB
# stereo: slight width via a 7 ms delayed copy on the right
delay = int(0.007 * SR)
right = np.zeros(N)
right[delay:] = mix[:-delay]
left = mix.copy()
stereo = np.stack([left, right], axis=1)
pcm = (np.clip(stereo, -1, 1) * 32767).astype(np.int16)

with wave.open("audio.wav", "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print("wrote audio.wav", N / SR, "s")
