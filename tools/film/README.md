# The SkillRefit film

*Say it once*, 71 seconds at 60 frames a second, wide and tall, plus a 27-second cut for social posts. `film.html` draws every frame (the sky, light and water are a shader on the graphics chip), `score.py` composes the sound and `encode.swift` joins them. The music is original and played on public-domain recordings of real instruments. No stock or generated footage is used.

**The idea.** The form makes the argument. Before: hard cuts, amber light and one low D each time you repeat yourself. After: one camera move with no cuts, green light, and the same D becomes the root of a tune.

Preview: open `film.html?play` in Chrome. Add `&tall` for the phone cut and `&from=28` to start later.

| Time | Scene | Job |
|---|---|---|
| 0:00 | Nine o’clock, five mornings. The same request, the same correction, the same “Got it.” | Recognition. The counter is the open question |
| 0:11 | The corrections become a storm. 60, then silence | The cost, felt |
| 0:15 | 200 skills on a floor, 94 light up | One person, then the 47% |
| 0:23 | “But Claude Code has memory.” The next room is empty. A long `CLAUDE.md` | The objection everyone has, answered fairly |
| 0:34 | You edit the skill, it updates, your line turns to dust. 289 | Why the obvious fix fails |
| 0:43 | Dark. “What if you only had to say it once?” | The turn |
| 0:45 | You say it. The counter stops at 1. “SkillRefit keeps it. Automatically.” | The answer |
| 0:48 | A light carries the rule to a pricing page, a budget and a letter | “Already there”, three times |
| 0:58 | The proxy that fixed an install is kept | It learns while you work |
| 1:01 | The same update passes. The rule stays | The earlier loss, repaired |
| 1:03 | Pull back: every rule is a light. They gather into the mark | Compounding |
| 1:07 | Promise and install command | One action |

**The voice.** `voice.wav` is one continuous take by a synthetic narrator, made on a Mac with Qwen3-TTS VoiceDesign (Apache 2.0) from this description: “A mature British man in his late forties narrating a premium documentary. Warm, low, slightly textured voice recorded close to the microphone. Calm and understated, natural conversational rhythm with real breaths and unhurried pauses, dry wit, never like an advert.” No real person was copied. `PACE` in `film.html` slows the explanation to his speed, and `SAID` in `score.py` sets each phrase where the picture says the same thing. The music drops under every phrase by as much as that phrase needs. To use your own voice, record the same words, replace `voice.wav` and update the times in `SAID`.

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
