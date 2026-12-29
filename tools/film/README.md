# The SkillRefit films

## The first day (on the homepage)

2:43 at 60 frames a second, wide and tall, plus a 66-second cut. It starts with what Claude and a skill are, so nobody needs to know either before the problem arrives. One page, one skill and three requests carry the whole story. It was drawn, scored and narrated on a Mac with a separate film tool, and its scene source is not in this repository. The music is original and played on public-domain recordings. The narrator is synthetic (Qwen3-TTS VoiceDesign, Apache 2.0) and copies no real person.

Facts, checked in the original papers on December 29, 2026:

- **33.9% and 50.5%.** Average pass rate without and with curated skills, over 87 tasks and 18 model and harness setups ([SkillsBench, arXiv 2602.12670](https://arxiv.org/abs/2602.12670)).
- **Half of all turns.** Users correct, reject, report a failure or interrupt on 50.2% of prompts in Claude Code sessions ([SWE-chat, arXiv 2604.20779](https://arxiv.org/abs/2604.20779)). Not all of these are repeated requests.
- **57% and 19%.** Users who had fixed a refused Slurm job and met the same refusal in a later session, with agents and by hand, over 26 days on one Harvard cluster ([arXiv 2612.22614](https://arxiv.org/abs/2612.22614)).
- **Up to 67%.** The same authors' estimate of repeat failures that per-user lessons would stop, if owners approve every accepted fix and agents follow it. An upper limit, and not a test of SkillRefit.
- **289 updates.** The replay in [results](../../docs/results.md). It measures upkeep, not better answers.
- **100 and 5.** Example arithmetic: five rules in twenty projects, if you would repeat each one every time.

SkillRefit's effect on Claude's answers has not been measured. `python3 tools/film/check_examples.py` runs the examples of both films through the real hooks.

## Skills that learn you (the earlier film)

*Skills that learn you*, 103 seconds at 60 frames a second, wide and tall, plus a 34-second cut for social posts. `film.html` draws every frame (the sky, light and water are a shader on the graphics chip), `score.py` composes the sound and `encode.swift` joins them. The music is original and played on public-domain recordings of real instruments. No stock or generated footage is used.

**The idea.** People learn from being corrected. Skills don’t. The film shows what that costs, then what changes when they can. The form makes the argument too. Before: hard cuts, amber light and one low D each time you repeat yourself. After: one camera move with no cuts, green light, and the same D becomes the root of a tune. The wall of identical skills comes back near the end, and this time one of them is yours.

Preview: open `film.html?play` in Chrome. Add `&tall` for the phone cut and `&from=28` to start later.

| Time | Scene | Job |
|---|---|---|
| 0:00 | Nine o’clock, five mornings. The same request, the same correction. A storm of 60, then silence | Recognition |
| 0:12 | 200 turns on a floor, half of them light up | It happens to everyone |
| 0:19 | “Every correction is a lesson. So where do they all go?” The corrections turn to dust. The later tune, small and minor | The loss, felt |
| 0:24 | A long `CLAUDE.md`. Claude’s notes for one project, other projects empty | What you have today, told fairly |
| 0:30 | One skill, then 1.3 million installs of it. Corrections bounce off | The real problem: it never learns |
| 0:45 | You edit it, it updates, your line turns to dust. 289 | Why the obvious fix fails |
| 0:51 | A hundred people fix a problem. 57 meet it again. By hand, 19 | Fixes get lost too |
| 1:03 | Dark. “People learn. Skills don’t. What if they could?” | The turn |
| 1:09 | Light breaks on the name. You say it once, and the counter stops at 1 | The answer |
| 1:14 | One light carries the rule to a page, a budget, a letter, a fix and an update | Automatic, everywhere |
| 1:29 | Every rule is a light. Then the wall again, with one skill glowing | It becomes yours |
| 1:38 | Promise and install command | One action |

**The voice.** `voice.wav` is one continuous take by a synthetic narrator, made on a Mac with Qwen3-TTS VoiceDesign (Apache 2.0) from this description: “A mature British man in his late forties narrating a premium cinematic documentary. Warm, low, slightly textured voice recorded close to the microphone, natural breaths. He speaks to one person he cares about. He begins wry and weary with recognition, grows quieter and more serious, asks his questions with real curiosity and leaves silence after them, then turns gently hopeful and ends with calm certainty. Crisp consonants, varied rhythm, unhurried pauses, never like an advert.” No real person was copied. `T` in `film.html` says when each scene starts, and both the picture and the score follow it. `SAID` in `score.py` sets each phrase where the picture says the same thing. The music drops under every phrase by as much as that phrase needs. To use your own voice, record the same words, replace `voice.wav` and update the times in `SAID`.

Its source is in this folder. Rebuild on macOS with Chrome, Node 22+, NumPy and the Xcode command line tools (about ten minutes):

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
```

**Publishing.** The finished films live on the `films` branch, not on `main`: Claude Code copies `main` to every user, and the films were most of the download. Commit new ones to that branch, then run “Publish SkillRefit website” from the Actions tab. The addresses on the website stay the same.

Facts, checked December 29, 2026:

- **Half of all turns.** Users correct, report a failure or interrupt in 50% of turns (50.2% of prompts). Almost 18,000 sessions and 229,000 prompts from open-source developers ([SWE-chat, arXiv 2604.20779](https://arxiv.org/abs/2604.20779)).
- **One project.** Claude Code’s automatic memory is kept per repository. `~/.claude/CLAUDE.md` covers all projects and is written by you ([docs](https://code.claude.com/docs/en/memory)).
- **1.3 million installs.** `frontend-design` on [skills.sh](https://skills.sh/anthropics/skills/frontend-design). Installs are not people.
- **289 updates.** The replay in [results](../../docs/results.md).
- **57% and 19%.** Users who had fixed a refused Slurm job and met the same refusal in a later session, with agents and by hand, over 26 days on one Harvard cluster ([arXiv 2612.22614](https://arxiv.org/abs/2612.22614)). It covers cluster jobs, not all work.

None of these studies tested SkillRefit, and its effect on Claude’s answers has not been measured. Chats and files are examples, and the counter counts the messages shown in the film.
