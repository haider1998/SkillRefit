"""The 27-second social cut, from the phone cut's frames and sound: python3 short.py FRAMES SOUND OUT_FRAMES OUT_SOUND

It only picks moments; every picture and note is from the full film. Then run encode.swift on the result."""
import os, sys, wave
import numpy as np

KEEP = [(0, 3.5), (10, 15), (23.1, 29.5), (43, 45), (46.4, 51.8), (66.5, 71)]      # seconds of the full film, never mid-phrase
frames, sound, out, out_sound = sys.argv[1:]
os.makedirs(out, exist_ok=True)
picks = [f for a, b in KEEP for f in range(round(a * 60), round(b * 60))]
for i, f in enumerate(picks):
    link = f"{out}/{i:05}.jpg"
    if os.path.lexists(link): os.remove(link)
    os.symlink(os.path.abspath(f"{frames}/{f:05}.jpg"), link)
with wave.open(sound) as w: rate = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, 2).astype(float)
parts, fade = [], int(.012 * rate); ramp = np.linspace(0, 1, fade)[:, None]
for i, (a, b) in enumerate(KEEP):
    s = x[round(a * rate):round(b * rate)].copy()
    if i: s[:fade] *= ramp                    # no clicks where moments meet
    if i < len(KEEP) - 1: s[-fade:] *= ramp[::-1]
    parts.append(s)
with wave.open(out_sound, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(rate); w.writeframes(np.concatenate(parts).astype("<i2").tobytes())
print(f"{len(picks)} frames, {len(picks) / 60:.1f} seconds")
