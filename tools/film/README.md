# The SkillRefit film

*Say it once*, 54 seconds at 60 frames a second, wide and tall. `film.html` draws every frame, `score.py` composes the sound and `encode.swift` joins them. Nothing is downloaded and no stock or generated footage is used.

**The idea.** The form makes the argument. Before: hard cuts, amber light and one low D each time you repeat yourself. After: one camera move with no cuts, green light, and the same D becomes the root of a tune.

Preview: open `film.html?play` in Chrome. Add `&tall` for the phone cut and `&from=28` to start later.

| Time | Scene | Job |
|---|---|---|
| 0:00 | A counter, and four everyday corrections that come back in every project | Recognition. The counter is the open question |
| 0:11 | The corrections become a storm. 60, then silence | The cost, felt |
| 0:15 | 200 skills on a floor, 94 light up | One person, then the 47% |
| 0:20 | You edit the skill, it updates, your line turns to dust. 289 | Why the obvious fix fails |
| 0:26 | Dark. “What if you only had to say it once?” | The turn |
| 0:28 | You say it. The counter stops at 1 | The answer begins |
| 0:31 | A light carries the rule to a pricing page, a budget and a letter | “Already there”, three times |
| 0:41 | The proxy that fixed an install is kept | It learns while you work |
| 0:44 | The same update passes. The rule stays | The earlier loss, repaired |
| 0:46 | Pull back: every rule is a light. They gather into the mark | Compounding |
| 0:50 | Promise and install command | One action |

`python3 tools/film/check_examples.py` runs the film's examples through the real hooks, before and after every skill updates.

Rebuild on macOS with Chrome, Node 22+, NumPy and the Xcode command line tools (about six minutes):

```sh
cp tools/film/encode.swift /tmp/main.swift && swiftc -O /tmp/main.swift -o /tmp/encode
node tools/film/render.mjs /tmp/wide
node tools/film/render.mjs /tmp/tall tall
python3 tools/film/score.py /tmp/wide/cues.json /tmp/score.wav
/tmp/encode /tmp/wide /tmp/score.wav /tmp/film.mp4 3.4
/tmp/encode /tmp/tall /tmp/score.wav /tmp/film-phone.mp4 3.4
cp /tmp/film.mp4 /tmp/film-phone.mp4 site/
```

Facts: 47% is 1,167 of 2,462 reused skills ([arXiv 2607.00911](https://arxiv.org/abs/2607.00911)). 289 updates is the replay in [results](../../docs/results.md). Chats and files are examples, and the counter counts the messages shown in the film.
