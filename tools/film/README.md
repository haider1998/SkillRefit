# The SkillRefit film

*Say it once*, 61 seconds at 60 frames a second, wide and tall, plus a 25-second cut for social posts. `film.html` draws every frame (the sky, light and water are a shader on the graphics chip), `score.py` composes the sound and `encode.swift` joins them. The music is original and played on public-domain recordings of real instruments. No stock or generated footage is used.

**The idea.** The form makes the argument. Before: hard cuts, amber light and one low D each time you repeat yourself. After: one camera move with no cuts, green light, and the same D becomes the root of a tune.

Preview: open `film.html?play` in Chrome. Add `&tall` for the phone cut and `&from=28` to start later.

| Time | Scene | Job |
|---|---|---|
| 0:00 | Nine o’clock, five mornings. The same request, the same correction, the same “Got it.” | Recognition. The counter is the open question |
| 0:11 | The corrections become a storm. 60, then silence | The cost, felt |
| 0:15 | 200 skills on a floor, 94 light up | One person, then the 47% |
| 0:20 | “But Claude Code has memory.” The next room is empty. A long `CLAUDE.md` | The objection everyone has, answered fairly |
| 0:27 | You edit the skill, it updates, your line turns to dust. 289 | Why the obvious fix fails |
| 0:33 | Dark. “What if you only had to say it once?” | The turn |
| 0:35 | You say it. The counter stops at 1. “SkillRefit keeps it. Automatically.” | The answer |
| 0:38 | A light carries the rule to a pricing page, a budget and a letter | “Already there”, three times |
| 0:48 | The proxy that fixed an install is kept | It learns while you work |
| 0:51 | The same update passes. The rule stays | The earlier loss, repaired |
| 0:53 | Pull back: every rule is a light. They gather into the mark | Compounding |
| 0:57 | Promise and install command | One action |

`python3 tools/film/check_examples.py` runs the film's examples through the real hooks, before and after every skill updates.

Rebuild on macOS with Chrome, Node 22+, NumPy and the Xcode command line tools (about eight minutes):

```sh
cp tools/film/encode.swift /tmp/main.swift && swiftc -O /tmp/main.swift -o /tmp/encode
sh tools/film/samples.sh /tmp/samples
node tools/film/render.mjs /tmp/wide
node tools/film/render.mjs /tmp/tall tall
python3 tools/film/score.py /tmp/wide/cues.json /tmp/samples /tmp/score.wav
/tmp/encode /tmp/wide /tmp/score.wav /tmp/film.mp4 3.4
/tmp/encode /tmp/tall /tmp/score.wav /tmp/film-phone.mp4 3.4
python3 tools/film/short.py /tmp/tall /tmp/score.wav /tmp/short /tmp/short.wav
/tmp/encode /tmp/short /tmp/short.wav /tmp/film-short.mp4 3.4
cp /tmp/film.mp4 /tmp/film-phone.mp4 /tmp/film-short.mp4 site/
```

Facts: Claude Code’s automatic memory is kept per repository, while `~/.claude/CLAUDE.md` covers all projects and is written by you ([docs](https://code.claude.com/docs/en/memory)). 47% is 1,167 of 2,462 reused skills ([arXiv 2607.00911](https://arxiv.org/abs/2607.00911)). 289 updates is the replay in [results](../../docs/results.md). Chats and files are examples, and the counter counts the messages shown in the film.
