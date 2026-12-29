"""Compose the film's sound from its cue list: python3 score.py cues.json out.wav. Original, no samples.

Before: one low D for every time you repeat yourself, over a clock. After: the same D becomes the root of a tune.
120 beats a minute, so a beat is half a second and the picture's cues sit on the same grid."""
import json, sys, wave
import numpy as np

RATE = 48000
film = json.load(open(sys.argv[1]))
N = int(film["duration"] * RATE)
music, hits, wet = (np.zeros((N, 2)) for _ in range(3))
rng = np.random.default_rng(7)
hz = lambda note: 440 * 2 ** ((note - 69) / 12)
secs = lambda d: np.arange(int(d * RATE)) / RATE
fall = lambda d, k: np.exp(-secs(d) * k)

def add(t, sound, gain, pan=0., room=.25, to=None):
    i = int(round(t * RATE)); sound = np.asarray(sound)
    if i < 0 or i >= N: return
    s = sound[:N - i] * gain
    pair = s if s.ndim == 2 else np.stack([s * np.cos((pan + 1) * np.pi / 4), s * np.sin((pan + 1) * np.pi / 4)], 1)
    (hits if to is None else to)[i:i + len(s)] += pair; wet[i:i + len(s)] += pair * room

def noise(d, low, high):
    n = int(d * RATE); f = np.fft.rfftfreq(n, 1 / RATE)
    s = np.fft.irfft(np.fft.rfft(rng.standard_normal(n)) * np.exp(-(f / high) ** 4) * (1 - np.exp(-(f / low) ** 4)), n)
    return s / np.abs(s).max()

def sweep(d, a, b, width=.5):
    """Air that rises or falls: overlapping noise bands."""
    out, step = np.zeros(int(d * RATE) + RATE), .06
    for k in range(int(d / step)):
        c = a * (b / a) ** (k * step / d); g = noise(step * 2.2, c * (1 - width / 2), c * (1 + width)); g *= np.hanning(len(g)); i = int(k * step * RATE); out[i:i + len(g)] += g
    return out[:int(d * RATE)]

def piano(note, d=2.6, hard=.6):
    t, f = secs(d), hz(note); s = 0
    for k in range(1, 9):
        s = s + np.sin(2 * np.pi * f * k * np.sqrt(1 + 3e-4 * k * k) * t + k) * hard ** (k - 1) / k ** .6 * np.exp(-t * (1.1 + .75 * k))
    knock = np.zeros_like(t); m = int(.03 * RATE); knock[:m] = noise(.03, 200, 2600) * fall(.03, 140)[:m]
    return (s + .25 * knock) * np.minimum(1, t / .003) * np.minimum(1, (d - t) / .2)

def bell(note, d=3.2):
    t = secs(d); f = hz(note)
    return (np.sin(2 * np.pi * f * t) * np.exp(-t * 2) + .4 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 5) + .3 * np.sin(2 * np.pi * f * 2 * t) * np.exp(-t * 3)) * np.minimum(1, t / .003)

def strings(notes, d, bright=.45, rise=.7, end=.9):
    t = secs(d); pair = np.zeros((len(t), 2))
    for j, n in enumerate(notes):
        for v, cents in enumerate((-9, -3, 4, 10)):
            f = hz(n + cents / 100); wob = .12 / f * f * np.sin(2 * np.pi * (4.6 + .3 * v) * t + j + v) * .02
            s = sum(np.sin(2 * np.pi * f * k * t + k * wob * 6 + 2.1 * v + j * k) * bright ** (k - 1) for k in range(1, 7))
            a = (v - 1.5) / 1.5 * .7; pair[:, 0] += s * np.cos((a + 1) * np.pi / 4); pair[:, 1] += s * np.sin((a + 1) * np.pi / 4)
    env = np.minimum(1, t / rise) ** 1.5 * np.minimum(1, (d - t) / end)
    return pair / len(notes) / 3 * env[:, None]

def kick(d=.5, f=46, drop=6, k=8.5):
    t = secs(d); return np.sin(2 * np.pi * (f * t + drop * (1 - np.exp(-t * 30)))) * np.exp(-t * k) * np.minimum(1, t / .001)

def boom(d=2.6, f=34): return np.tanh(1.8 * kick(d, f, 9, 2.1)) + .3 * noise(d, 40, 320) * fall(d, 5)

click = noise(.03, 1400, 6000) * fall(.03, 150); tick = noise(.05, 3500, 9000) * fall(.05, 95); hat = noise(.09, 6000, 14000) * fall(.09, 55)
clap = noise(.16, 900, 6500) * fall(.16, 26)

# ---- Before
add(0, strings([26, 38], 11.6, .5, 1.5, .4), .2, to=music); add(6.5, strings([38, 39], 6.4, .5, 3, .15), .16, to=music)   # a second that rubs
for i, t in enumerate(np.arange(0, 11.25, .5)): add(t, tick, .1 + .004 * i, .35 * (-1) ** i, .3)
for t in np.arange(6.5, 11.2, .5): add(t, kick(.35), .3)
add(15.4, strings([26, 38, 45], 4.9, .5, .8, .5), .24, to=music); add(17, strings([50, 53, 57], 3.3, .5, 1.2, .5), .2, to=music)
for t in np.arange(15.5, 20, 1): add(t, kick(.4), .42); add(t + .25, kick(.3), .2)
add(20.1, strings([34, 41, 50], 3.5, .45, .3, .3), .24, to=music); add(23.5, strings([26, 38, 45, 51], 1.9, .5, .1, .05), .22, to=music)

# ---- After: D major, one more voice at every stop
BARS = [(28, [38, 50, 57, 66]), (30, [35, 50, 59, 66]), (32, [38, 57, 62, 66]), (34, [43, 55, 62, 67]), (36, [35, 54, 59, 66]), (38, [45, 57, 61, 64]),
        (40, [40, 55, 59, 67]), (42, [43, 59, 62, 67]), (44, [38, 57, 62, 69]), (46, [43, 59, 62, 71]), (48, [45, 57, 64, 69, 73])]
kicks = []
for i, (t, c) in enumerate(BARS):
    level = min(1, .45 + .06 * i)
    add(t - .12, strings(c, 2.9, .38 + .015 * i, .5, .8), .3 * level, room=.4, to=music)
    if i > 1: add(t, strings([c[0] - 12, c[0]], 2.2, .55, .05, .25), .2 * level, to=music)
    if i > 6: add(t - .1, strings([n + 12 for n in c[1:]], 2.8, .3, .7, .8), .15 * level, room=.5, to=music)
    for b in range(8):
        n = [c[1], c[2], c[3], c[2], c[1] + 12, c[3], c[2], c[3]][b]; at = t + b * .25
        if at > 29.9: add(at, piano(n + 12, 1.3, .42), .06 + .008 * i, .45 * (-1) ** b, .5, music)
    for b in range(4):
        at = t + b * .5
        if 31.7 < at < 49.3: kicks.append(at); add(at, kick(), .46)
        if 35.4 < at < 49: add(at + .25, hat, .11, .25)
        if 37.9 < at < 49 and b % 2: add(at, clap, .15, 0, .5)
        if 43.9 < at < 49: add(at + .125, hat, .05, -.4); add(at + .375, hat, .06, -.4)
# The tune starts as the note you kept repeating.
TUNE = [(32, 74), (32.75, 76), (33, 78), (34, 79), (34.75, 78), (35, 74), (36, 78), (36.75, 81), (37, 83), (38, 81), (38.75, 78), (39, 76), (40, 79), (40.75, 83), (41, 86),
        (42, 86), (42.75, 83), (43, 81), (44, 81), (44.5, 86), (45, 90), (46, 91), (46.75, 90), (47, 86), (48, 88), (48.5, 85), (49, 88)]
for t, n in TUNE: add(t, piano(n, 2.4, .5), .2, .1, .6, music); add(t, bell(n, 1.8), .035, -.2, .8, music)

RISE = [62, 66, 69, 71, 74, 76, 78, 81, 83, 86, 88, 90, 93]
for c in film["cues"]:
    t, v, kind = c["t"], c["v"], c["sound"]
    if kind == "say":
        if v == 100: add(t, piano(62, 3, .55), .5, 0, .6); add(t, piano(74, 3, .4), .22, 0, .8)
        else: add(t, piano(38, 2, .72), .55 + .03 * v, 0, .3); add(t, piano(50, 1.4, .7), .24 + .02 * v, 0, .3); add(t, kick(.5, 44), .5 + .03 * v); add(t, click, .3)
    elif kind == "cut": add(t, tick, .5 * v); add(t - .16, sweep(.18, 800, 5000), .22 * v)
    elif kind == "riser": add(t, sweep(1.75, 160, 7000) * np.linspace(.1, 1, int(1.75 * RATE)) ** 2, .8, 0, .4); add(t, strings([50, 51, 57, 63], 1.75, .6, 1.7, .02), .35, to=music)
    elif kind == "pass": add(t - .06, sweep(.22, 2600, 500) * np.hanning(int(.22 * RATE)), .5, .8 * (-1) ** (int(v) // 2), .1); add(t, piano(38, .5, .75), .3); add(t, kick(.2), .3)
    elif kind == "stop": add(t - .02, click, .3)
    elif kind == "alone": add(t, piano(38, 2.2, .5), .5, 0, .9)
    elif kind == "open": add(t, boom(), .55); add(t, sweep(2.2, 200, 1800) * np.hanning(int(2.2 * RATE)), .3, 0, .5)
    elif kind == "light": add(t, bell([62, 65, 69, 74][int(v) // 4 % 4] + 12, .7), .05, .6 * np.sin(v), .6)
    elif kind == "swell": add(t, boom(1.6, 38), .5)
    elif kind == "key": add(t, click * rng.uniform(.8, 1.1), .26 * v, rng.uniform(-.25, .25), .12)
    elif kind == "wave": add(t, sweep(.95, 500, 6500) * np.hanning(int(.95 * RATE)), .5, 0, .5)
    elif kind == "dust":
        for i in range(90): add(t + rng.uniform(0, 1.1), click * rng.uniform(.2, 1), .13 * rng.uniform(.3, 1), rng.uniform(-.9, .9), .7)
    elif kind == "tick": add(t, piano(57, .16, .6), .26 * v)
    elif kind == "thud": add(t, boom(1.4, 32), .8); add(t, piano(26, 1.4, .75), .5)
    elif kind == "bell": add(t, piano(74, 4, .4), .34, 0, 1.); add(t + .55, piano(81, 3.6, .35), .22, .2, 1.)
    elif kind == "dawn": add(t, strings([50, 57, 62], 2.4, .3, 1.4, .8), .3, room=.6, to=music)
    elif kind == "lift": add(t, sweep(1.7, 500, 3800) * np.hanning(int(1.7 * RATE)), .2, .3, .7)
    elif kind == "arrive":
        for j in range(3): add(t + .1 + j * .06, bell(RISE[int(v) * 2 % 9 + j * 2], 2.2), .1, .4 * (j - 1), .8)
    elif kind == "build":
        for j in range(5): add(t + j * .1, piano(RISE[(int(v) + j * 2) % 13], .8, .4), .07, .5 * np.sin(j * 2), .5)
    elif kind == "fail": add(t, piano(43, .6, .8), .3)
    elif kind == "star": add(t, bell(RISE[int(v) // 3 % 13] + 12, 1.6), .05, .8 * np.sin(v * 1.7), .9)
    elif kind == "rise": add(t, sweep(2.8, 300, 2400) * np.hanning(int(2.8 * RATE)), .22, 0, .6)
    elif kind == "gather": s = sweep(.62, 400, 6000); add(t, s * np.linspace(0, 1, len(s)) ** 2, .5, 0, .3)
    elif kind == "finale":
        add(t, boom(3, 36.7), .75); add(t, strings([26, 38, 50, 57, 62, 66, 69, 74], 4, .42, .03, 2.4), .62, room=.7, to=music)
        for i, n in enumerate((62, 74, 78, 81, 86)): add(t + .125 * i, piano(n, 3.6, .45), .3, .3 * (i - 2) / 2, .8)

# The music breathes around the kick, then everything shares one room.
duck = np.ones(N)
for t in kicks: i = int(t * RATE); s = secs(.42)[:N - i]; duck[i:i + len(s)] = np.minimum(duck[i:i + len(s)], 1 - .5 * np.exp(-s * 9))
mix = music * duck[:, None] + hits
swell = np.interp(np.arange(N) / RATE, [0, 11, 13, 27.9, 28, 34, 44, 49.9, 50, 54], [.8, 1, .9, .9, 1.7, 2, 2.4, 2.3, 1.9, 1.9]); mix *= swell[:, None]; wet *= swell[:, None]
n = int(2.4 * RATE); size = 1 << int(np.ceil(np.log2(N + n)))
for ch in range(2):
    room = rng.standard_normal(n) * fall(2.4, 3.1)[:n]; spec = np.fft.rfft(room, size); f = np.fft.rfftfreq(size, 1 / RATE); spec *= 1 / (1 + (f / 4200) ** 2)
    spec /= np.sqrt((room ** 2).sum()) * .6
    mix[:, ch] += np.fft.irfft(np.fft.rfft(wet[:, ch], size) * spec, size)[:N] * .42
gate = np.ones(N)
for a, b, fade in ((13.02, 13.44, .05), (25.38, 26.49, .3)):      # real silence
    i, j = int(a * RATE), int(b * RATE); gate[i:j] = np.maximum(0, 1 - np.arange(j - i) / (fade * RATE))
mix *= gate[:, None] * np.minimum(1, (N - np.arange(N)) / (1.4 * RATE))[:, None]
mix = np.tanh(mix / np.sqrt((mix ** 2).mean()) * .15) ; mix *= .89 / np.abs(mix).max()
db = lambda x: 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9)
print(f"average {db(mix):.1f} dB | " + "  ".join(f"{t}s {db(mix[t * RATE:(t + 3) * RATE]):.0f}" for t in range(0, int(film['duration']), 3)))
# Is every big moment heard when it is seen? Compare energy just after the cue with just before.
mono = mix.mean(1)
for c in film["cues"]:
    if c["sound"] in ("say", "open", "thud", "bell", "finale", "alone"):
        i = int(round(c["t"] * RATE)); w = mono[max(0, i - int(.12 * RATE)):i + int(.12 * RATE)] ; e = np.convolve(np.abs(w), np.ones(240) / 240, "same"); at = np.argmax(np.diff(e[::48])) / 1000 - min(i, int(.12 * RATE)) / RATE
        print(f"  {c['sound']} at {c['t']}: sound starts {at * 1000:+.0f} ms")
with wave.open(sys.argv[2], "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(RATE); w.writeframes((mix * 32767).astype("<i2").tobytes())
