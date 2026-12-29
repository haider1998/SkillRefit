"""Compose the film's sound from its cue list: python3 score.py cues.json SAMPLES out.wav [voice.wav] (samples.sh fetches SAMPLES).

Original music, played on real recorded piano, strings, timpani and glockenspiel (CC0).
Before: one low D for every time you repeat yourself, over a clock. After: the same D becomes the root of a tune.
120 beats a minute, so a beat is half a second and the picture's cues sit on the same grid."""
import glob, json, re, sys, wave
from pathlib import Path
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

SEMI = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)

def load(path):
    """One recording: stereo, at our rate, cut to where the note starts and made equally loud."""
    w = wave.open(path); size, ch = w.getsampwidth(), w.getnchannels()
    raw = np.frombuffer(w.readframes(w.getnframes()), np.uint8).reshape(-1, size); x = np.zeros(len(raw), np.int32)
    for i in range(size): x |= raw[:, i].astype(np.int32) << (8 * (4 - size + i))
    x = x.reshape(-1, ch) / 2 ** 31; x = np.repeat(x, 2, 1) if ch == 1 else x
    level = np.abs(x).max(1); return x[max(0, np.argmax(level > .06 * level.max()) - 200):], w.getframerate()

BAND = {}
def note_of(path): n = re.search(r"_([A-G])(#?)(-?\d)", path); return SEMI[n[1]] + bool(n[2]) + 12 * (int(n[3]) + 2)   # these libraries call middle C "C3"
for group in ("cello", "viola", "violin", "vspic", "cspic", "bass", "piano", "glock"): BAND[group] = {note_of(p): p for p in glob.glob(f"{sys.argv[2]}/{group}/*.wav")}
cache = {}
def play(group, note, d, rise=.0, end=.3):
    """A real note: the nearest recording, bent to pitch."""
    near = min(BAND[group], key=lambda n: abs(n - note))
    if (group, near) not in cache: cache[group, near] = load(BAND[group][near])
    x, rate = cache[group, near]; step = rate / RATE * 2 ** ((note - near) / 12); n = min(int(d * RATE), int((len(x) - 2) / step)); at = np.arange(n) * step
    y = np.stack([np.interp(at, np.arange(len(x)), x[:, c]) for c in (0, 1)], 1)
    loud = np.sqrt((y[:int(1.2 * RATE)] ** 2).mean()) if rise else np.abs(y[:int(.4 * RATE)]).max() * .45
    s = np.arange(n) / RATE; return y / loud * .2 * (np.minimum(1, s / max(rise, .002)) * np.minimum(1, (n / RATE - s) / end))[:, None]

def one(name, sub=""): x, rate = load(sorted(glob.glob(f"{sys.argv[2]}/{sub}/*{name}*"))[0]); at = np.arange(0, len(x) - 1, rate / RATE); y = np.stack([np.interp(at, np.arange(len(x)), x[:, c]) for c in (0, 1)], 1); return y / np.abs(y).max()

def piano(note, d=2.6, hard=.6): return play("piano", note, d, end=min(.5, d / 2)) * 2.4
def bell(note, d=3.2): return play("glock", min(note + 12, 108), d, end=d * .6) * 2.2

def strings(notes, d, bright=.45, rise=.7, end=.9):
    """The section: each note goes to whoever would play it."""
    out = np.zeros((int(d * RATE), 2))
    for n in notes:
        for g in (["bass", "cello"] if n < 45 else ["cello"] if n < 55 else ["viola", "cello"] if n < 62 else ["violin", "viola"] if n < 82 else ["violin"]):
            m = n + 12 if (g == "cello" and n < 36) or (g == "bass" and n < 34) else n; s = play(g, m, d, max(rise * .6, .03), end); out[:len(s)] += s
    return out / len(notes) ** .7

def kick(d=.5, f=46, drop=6, k=8.5):
    t = secs(d); return np.sin(2 * np.pi * (f * t + drop * (1 - np.exp(-t * 30)))) * np.exp(-t * k) * np.minimum(1, t / .001)

DRUM, HARD, SWELL, CRASH = one('v3_rr1', 'bdrum'), one('v7_rr1', 'bdrum'), one('roll4_fff_long', 'cym'), one('_ff.', 'cym')
TIMP = one('Timpani2', 'timp')
def thump(gain=1): n = min(len(HARD), len(TIMP)); return (HARD[:n] + .5 * TIMP[:n]) * gain
def boom(d=2.6, f=34): return np.tanh(1.8 * kick(d, f, 9, 2.1)) + .3 * noise(d, 40, 320) * fall(d, 5)

click = noise(.03, 1400, 6000) * fall(.03, 150); tick = noise(.05, 3500, 9000) * fall(.05, 95); hat = noise(.09, 6000, 14000) * fall(.09, 55)
clap = noise(.16, 900, 6500) * fall(.16, 26)

def ostinato(t0, t1, notes, gain, step=.25, group="cspic"):
    """Short bows, louder as they go."""
    for i, t in enumerate(np.arange(t0, t1 - .01, step)): add(t, play(group, notes[i % len(notes)], .5, end=.2), gain * np.interp(t, (t0, t1), (.5, 1)) * (1.25 if i % 4 == 0 else .85), 0, .35, music)

# ---- Before
add(0, strings([38], 6.4, rise=1.2), .30, to=music); add(6, strings([38, 45], 5.2, rise=1, end=.2), .36, to=music); add(7.5, strings([50, 51], 5.4, rise=2.6, end=.1), .30, to=music)   # a second that rubs
for i, t in enumerate(np.arange(0, 11, .5)): add(t, tick, .10 + .004 * i, .35 * (-1) ** i, .3)
ostinato(3.5, 6, [38, 38, 50, 38], .28); ostinato(6, 11, [38, 38, 50, 38, 38, 51, 38, 50], .48); ostinato(8.5, 11, [62, 62, 63, 62], .3, group="vspic"); ostinato(11, 12.95, [38, 50, 51, 50], .7, .125); ostinato(11, 12.95, [62, 63, 69, 63], .55, .125, "vspic")
# How big it is. From here the narrator leads and the music stays underneath.
add(15.4, strings([38, 45, 50], 4.9, rise=.5, end=1), .46, to=music); add(17, strings([53, 57, 62], 3.4, rise=1.2, end=.9), .40, to=music); add(20, strings([34, 46, 53, 58], 3.3, rise=.7, end=.5), .42, to=music); ostinato(18, 23, [50, 57, 53, 57], .2, .5)
for t in np.arange(16.5, 23, 1): add(t, DRUM, .34)
# "But Claude Code has memory." Hope, a floor missing, then busywork.
add(23.1, strings([34, 53, 58, 62], 4.9, rise=.4, end=.6), .42, to=music)
for t, n in ((25, 74), (25.25, 77), (25.75, 82), (27.25, 81)): add(t, piano(n, 2.4), .2, .3, .8, music)
add(28, strings([43, 50, 58], 1.8, rise=.15, end=.5), .36, to=music); ostinato(29.75, 34, [43, 55, 58, 55], .3); ostinato(32, 34, [67, 70, 74, 70], .24, group="vspic")
for t, n in ((34, 43), (36, 45)): add(t, strings([n, n + 7, n + 12], 2.05, rise=.15, end=.3), .4, to=music)
add(38, strings([38, 45, 50, 51, 57], 4.4, rise=.5, end=.1), .44, to=music)

# ---- After: D major, one more voice at every stop
BARS = [(45, [38, 50, 57, 66]), (47, [35, 50, 59, 66]), (49, [38, 57, 62, 66]), (51, [43, 55, 62, 67]), (53, [35, 54, 59, 66]), (55, [45, 57, 61, 64]),
        (57, [40, 55, 59, 67]), (59, [43, 59, 62, 67]), (61, [38, 57, 62, 69]), (63, [43, 59, 62, 71]), (65, [45, 57, 64, 69, 73])]
kicks = []
for a, b, g in ((49, 55, .3), (55, 61, .46), (61, 66.4, .7)):
    for t in np.arange(a, b, .25): c = next(x for s, x in reversed(BARS) if s <= t); k = int(round((t - a) * 4)) % 4; add(t, play('vspic', [c[1], c[2], c[3], c[2]][k] + 12, .5, end=.2), g * (1.2 if k == 0 else .8), .3, .4, music); add(t, play('cspic', c[1] if k % 2 == 0 else c[2], .5, end=.2), g * .8, -.3, .35, music)
for i, (t, c) in enumerate(BARS):
    level = min(1, .45 + .06 * i)
    add(t - .12, strings(c, 2.9, .38 + .015 * i, .5, .8), .62 * level, room=.4, to=music)
    if i > 1: add(t, strings([c[0]], 2.2, .55, .05, .25), .36 * level, to=music)
    if i > 6: add(t - .1, strings([n + 12 for n in c[1:]], 2.8, .3, .7, .8), .42 * level, room=.5, to=music)
    for b in range(8):
        n = [c[1], c[2], c[3], c[2], c[1] + 12, c[3], c[2], c[3]][b]; at = t + b * .25
        if at > 46.9: add(at, piano(n + 12, 1.3, .42), .10 + .008 * i, .45 * (-1) ** b, .5, music)
    for b in range(4):
        at = t + b * .5
        if 48.7 < at < 66.3: kicks.append(at); add(at, kick(), .34); add(at, DRUM, .34 if b % 2 else .5)
        if 52.4 < at < 66: add(at + .25, hat, .11, .25)
        if 54.9 < at < 66 and b % 2: add(at, clap, .15, 0, .5)
        if 60.9 < at < 66: add(at + .125, hat, .05, -.4); add(at + .375, hat, .06, -.4)
# The tune starts as the note you kept repeating.
TUNE = [(49, 74), (49.75, 76), (50, 78), (51, 79), (51.75, 78), (52, 74), (53, 78), (53.75, 81), (54, 83), (55, 81), (55.75, 78), (56, 76), (57, 79), (57.75, 83), (58, 86),
        (59, 86), (59.75, 83), (60, 81), (61, 81), (61.5, 86), (62, 90), (63, 91), (63.75, 90), (64, 86), (65, 88), (65.5, 85), (66, 88)]
for t, n in TUNE: add(t, piano(n, 2.4, .5), .42, .1, .6, music); add(t, bell(n, 1.8), .06, -.2, .8, music)
for (t, n), (u, _) in zip(TUNE, TUNE[1:] + [(67, 0)]):       # the violins take it up
    if t >= 55: add(t - .06, play('violin', n, u - t + .25, .09, .22), .5 + .035 * (t - 55), .15, .6, music)

RISE = [62, 66, 69, 71, 74, 76, 78, 81, 83, 86, 88, 90, 93]
for c in film["cues"]:
    t, v, kind = c["t"], c["v"], c["sound"]
    if kind == "say":
        if v == 100: add(t, piano(62, 3, .55), .5, 0, .6); add(t, piano(74, 3, .4), .22, 0, .8)
        else: add(t, piano(38, 2), .62 + .03 * v, 0, .3); add(t, piano(50, 1.4), .3 + .02 * v, 0, .3); add(t, thump(), .3 + .08 * v, 0, .3); add(t, click, .3)
    elif kind == "cut": add(t, tick, .5 * v); add(t - .16, sweep(.18, 800, 5000), .22 * v)
    elif kind == "nine":
        for k in (0, .13): add(t + k, bell(74 if t < 13 else 78 if k else 74, .5), .16, .2, .3)         # the same alarm every morning
    elif kind == "got": add(t, play("vspic", 69, .3, end=.15), .3, -.4, .4); add(t + .09, play("vspic", 74, .3, end=.15), .34, -.4, .4)
    elif kind == "memo":
        for k in range(4): add(t + k * .12, click, .3, -.3 + .2 * k, .3)
    elif kind == "whoosh": add(t, sweep(.85, 300, 3200) * np.hanning(int(.85 * RATE)), .55, .2, .4)
    elif kind == "empty": add(t, piano(43, 1.6), .5, 0, 1.)
    elif kind == "riser": top = int(np.argmax(np.abs(np.convolve(SWELL.mean(1) ** 2, np.ones(4800), "same")))); part = SWELL[max(0, top - int(1.95 * RATE)):top]; add(t + 1.97 - len(part) / RATE, part, .5, 0, .3); add(t + .2, sweep(1.75, 160, 7000) * np.linspace(.1, 1, int(1.75 * RATE)) ** 2, .8, 0, .4); add(t, strings([50, 51, 57, 63], 1.97, .6, 1.7, .02), .6, to=music)
    elif kind == "pass": add(t - .06, sweep(.22, 2600, 500) * np.hanning(int(.22 * RATE)), .5, .8 * (-1) ** (int(v) // 2), .1); add(t, piano(38, .5, .75), .3); add(t, kick(.2), .3)
    elif kind == "stop": add(t - .02, click, .3)
    elif kind == "alone": add(t, piano(38, 2.2, .5), .5, 0, .9)
    elif kind == "open": add(t, boom(), .4); add(t, thump(), .8, 0, .7); add(t, sweep(2.2, 200, 1800) * np.hanning(int(2.2 * RATE)), .3, 0, .5)
    elif kind == "light": add(t, bell([62, 65, 69, 74][int(v) // 4 % 4] + 12, .7), .05, .6 * np.sin(v), .6)
    elif kind == "swell": add(t, boom(1.6, 38), .5)
    elif kind == "key": add(t, click * rng.uniform(.8, 1.1), .26 * v, rng.uniform(-.25, .25), .12)
    elif kind == "wave": add(t, sweep(.95, 500, 6500) * np.hanning(int(.95 * RATE)), .5, 0, .5)
    elif kind == "dust":
        for i in range(90): add(t + rng.uniform(0, 1.1), click * rng.uniform(.2, 1), .13 * rng.uniform(.3, 1), rng.uniform(-.9, .9), .7)
    elif kind == "tick": add(t, piano(57, .16, .6), .26 * v)
    elif kind == "thud": add(t, boom(1.1, 32), .5); add(t, HARD[:int(1.1 * RATE)], .8); add(t, piano(26, 1.4, .75), .5)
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
        add(t, boom(3, 36.7), .5); add(t, thump(), 1, 0, .7); add(t, CRASH, .4, 0, .5); add(t - .04, strings([38, 50, 57, 62, 66, 69, 74, 78], 4, .42, .05, 2.6), 1.1, room=.7, to=music)
        for i, n in enumerate((62, 74, 78, 81, 86)): add(t + .125 * i, piano(n, 3.6, .45), .3, .3 * (i - 2) / 2, .8)

# The music breathes around the kick, then everything shares one room.
duck = np.ones(N)
for t in kicks: i = int(t * RATE); s = secs(.42)[:N - i]; duck[i:i + len(s)] = np.minimum(duck[i:i + len(s)], 1 - .5 * np.exp(-s * 9))
mix = music * duck[:, None] + hits
swell = np.interp(np.arange(N) / RATE, [0, 11, 13, 44.8, 45, 51, 61, 66.9, 67, 71], [.8, 1, .9, .9, 1.1, 1.25, 1.45, 1.45, 1.35, 1.35]); mix *= swell[:, None]; wet *= swell[:, None]
n = int(2.4 * RATE); size = 1 << int(np.ceil(np.log2(N + n)))
for ch in range(2):
    room = rng.standard_normal(n) * fall(2.4, 3.1)[:n]; spec = np.fft.rfft(room, size); f = np.fft.rfftfreq(size, 1 / RATE); spec *= 1 / (1 + (f / 4200) ** 2)
    spec /= np.sqrt((room ** 2).sum()) * .6
    mix[:, ch] += np.fft.irfft(np.fft.rfft(wet[:, ch], size) * spec, size)[:N] * .42
gate = np.ones(N)
for a, b, fade in ((13.02, 13.44, .05), (42.38, 43.49, .3)):      # real silence
    i, j = int(a * RATE), int(b * RATE); gate[i:j] = np.maximum(0, 1 - np.arange(j - i) / (fade * RATE))
mix *= gate[:, None] * np.minimum(1, (N - np.arange(N)) / (1.4 * RATE))[:, None]
mix *= .13 / np.sqrt((mix ** 2).mean())

# ---- The place it happens in: a quiet room before, open air after
air = np.stack([noise(film["duration"], 60, 900) for _ in (0, 1)], 1)[:N]; breeze = np.stack([noise(film["duration"], 300, 5200) for _ in (0, 1)], 1)[:N]; clock = np.arange(N) / RATE
place = air * np.interp(clock, [0, 1, 42.3, 42.5, 70, 71], [0, .012, .012, 0, 0, 0])[:, None] + breeze * (np.interp(clock, [43.5, 46, 66, 71], [0, .02, .026, 0]) * (1 + .4 * np.sin(clock * .9)))[:, None]

# ---- The narrator. One continuous take (voice.wav); each phrase is set where the picture says the same thing: from, to, at
SAID = [(0, .72, .25), (1.13, 3.4, 1.15), (4.33, 5.0, 3.7), (5.5, 6.6, 4.5), (7.1, 7.95, 6.5), (8.6, 10.15, 13.45), (10.67, 12.05, 15.9), (12.57, 13.6, 17.55), (13.75, 17.85, 18.6),
        (18.44, 20.5, 23.3), (21.07, 21.85, 25.45), (22.26, 23.3, 26.2), (23.63, 24.8, 27.7), (25.2, 28.5, 29.95), (29.08, 30.5, 34.35), (30.84, 31.95, 36.35), (32.2, 33.8, 37.35), (34.17, 36.3, 38.98), (36.74, 38.45, 41.05),
        (39.1, 41.4, 43.15), (41.83, 42.85, 46.5), (43.07, 44.45, 47.55), (44.83, 45.7, 48.85), (46.31, 47.2, 49.75), (47.69, 48.7, 50.7), (49.0, 49.75, 52.9), (50.04, 50.9, 55.6), (51.3, 53.45, 58.15), (53.93, 55.1, 61), (55.67, 56.9, 62.15), (57.23, 59.4, 64.15), (59.86, 61.3, 67.35), (61.67, 62.85, 68.75)]
with wave.open(str(Path(__file__).with_name("voice.wav"))) as w: take, tr = np.frombuffer(w.readframes(w.getnframes()), "<i2") / 32768, w.getframerate()
spec = np.fft.rfft(take); f = np.fft.rfftfreq(len(take), 1 / tr); spec *= 1 / np.sqrt(1 + (72 / np.maximum(f, 1)) ** 6) * (1 + .22 * np.exp(-np.log2(np.maximum(f, 1) / 150) ** 2)) * (1 + .16 * np.exp(-np.log2(np.maximum(f, 1) / 3400) ** 2 * 1.5))   # no rumble, a little chest, a little presence
size = len(take) * RATE // tr; take = np.fft.irfft(np.pad(spec, (0, size // 2 + 1 - len(spec))), size) * size / len(take)
smooth = lambda x, s: np.convolve(x, np.hanning(int(s * RATE)) / np.hanning(int(s * RATE)).sum(), "same")
level = np.sqrt(smooth(take ** 2, .12) + 1e-9); loud = np.sqrt((take[level > .02] ** 2).mean()); take *= (np.maximum(level, .3 * loud) / loud) ** -.35; take /= np.sqrt((take[level > .02] ** 2).mean())   # even, not flat
voice, down, carve = np.zeros(N), np.zeros(N), np.zeros(N)
for a, b, at in SAID:
    s = take[int(a * RATE):int(b * RATE)].copy(); k = int(.02 * RATE); s[:k] *= np.linspace(0, 1, k); k = int(.12 * RATE); s[-k:] *= np.linspace(1, 0, k) ** 2; i = int(at * RATE); s = s[:N - i]; voice[i:i + len(s)] += s * .125

# The music makes room for him: enough at every phrase, and no more than it needs.
def band(x, low, high): X = np.fft.rfft(x, axis=0); f = np.fft.rfftfreq(len(x), 1 / RATE); return np.fft.irfft(X * (np.exp(-(f / high) ** 6) * (1 - np.exp(-(f / low) ** 6))).reshape(-1, *[1] * (x.ndim - 1)), len(x), axis=0)
speech, under = band(voice, 300, 4000), band(mix, 300, 4000); ratio = lambda bed, i, j: 10 * np.log10((speech[i:j] ** 2).mean() / ((bed[i:j].mean(1)) ** 2).mean())
spans = [(int(at * RATE), int((at + b - a - .1) * RATE)) for a, b, at in SAID]
for i, j in spans: need = np.clip(13 - ratio(under, i, j), 3, 20); lead, tail = int(.18 * RATE), int(.25 * RATE); down[max(0, i - lead):j + tail] = np.maximum(down[max(0, i - lead):j + tail], need)
down = smooth(down, .3); carve = np.clip(down * .6, 0, 9); low = mix - under
mix = low * 10 ** (-(down - carve) / 20)[:, None] + under * 10 ** (-down / 20)[:, None]
clear = [ratio(band(mix, 300, 4000), i, j) for i, j in spans]
n = int(.5 * RATE); size = 1 << int(np.ceil(np.log2(N + n))); near = np.zeros((N, 2))       # the same small room for every phrase
for ch in range(2): room = noise(.5, 250, 5000)[:n] * fall(.5, 13)[:n]; room[:int(.008 * RATE)] = 0; near[:, ch] = np.fft.irfft(np.fft.rfft(voice, size) * np.fft.rfft(room / np.sqrt((room ** 2).sum()), size), size)[:N] * .075
mix = mix + place + voice[:, None] + near

# Finish at the loudness the web plays at, about -16 LUFS, with no peak near clipping.
def lufs(x):
    f = np.fft.rfftfreq(len(x), 1 / RATE); k = np.abs(np.fft.rfft(x, axis=0)) ; w = (1 + .585 / (1 + (1700 / np.maximum(f, 1)) ** 4)) / np.sqrt(1 + (38 / np.maximum(f, 1)) ** 4)
    y = np.fft.irfft(np.fft.rfft(x, axis=0) * w[:, None], len(x), axis=0); h = int(.4 * RATE); e = np.array([(y[i:i + h] ** 2).mean(0).sum() for i in range(0, len(y) - h, h // 4)]); e = e[e > 10 ** -7]; return -.691 + 10 * np.log10(e[e > e.mean() / 10].mean())
for _ in range(4): mix *= 10 ** ((-16 - lufs(mix)) / 20); mix = np.where(np.abs(mix) > .6, np.sign(mix) * (.6 + .27 * np.tanh((np.abs(mix) - .6) / .27)), mix)
print(f"loudness {lufs(mix):.1f} LUFS, peak {20 * np.log10(np.abs(mix).max()):.1f} dB | voice above music, every phrase: lowest {min(clear):.0f} dB, middle {np.median(clear):.0f} dB | gaps between phrases: shortest {min(b[0] - a[1] for a, b in zip(spans, spans[1:])) / RATE:.2f} s")
if len(sys.argv) > 4:
    with wave.open(sys.argv[4], "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE); w.writeframes((np.clip(voice * 2, -1, 1) * 32767).astype("<i2").tobytes())
db = lambda x: 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9)
print(f"average {db(mix):.1f} dB | " + "  ".join(f"{t}s {db(mix[t * RATE:(t + 3) * RATE]):.0f}" for t in range(0, int(film['duration']), 3)))
# Is every big moment heard when it is seen? Compare energy just after the cue with just before.
mono = mix.mean(1)
for c in film["cues"]:
    if c["sound"] in ("say", "open", "thud", "bell", "finale", "alone"):
        i = int(round(c["t"] * RATE)); w = mono[max(0, i - int(.12 * RATE)):i + int(.12 * RATE)] ; e = np.convolve(np.abs(w), np.ones(240) / 240, "same"); at = np.argmax(np.diff(e[::48])) / 1000 - min(i, int(.12 * RATE)) / RATE
        print(f"  {c['sound']} at {c['t']}: sound starts {at * 1000:+.0f} ms")
with wave.open(sys.argv[3], "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(RATE); w.writeframes((mix * 32767).astype("<i2").tobytes())
