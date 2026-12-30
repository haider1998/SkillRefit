# Contributing to SkillRefit

Use Python 3.11 or later for the development tools. The plugin itself must keep working on Python 3.9. On Windows use py -3 in place of python3. The engine and tests use the standard library.

## How much to test

Match the checks to the change. GitHub runs the full suite once per pull request: on Linux, on Windows, and the plugin's tests on Python 3.9. A new job or step there must catch something the others cannot.

| What changed | Run on your computer |
|---|---|
| Website or documentation | `python3 tools/publish_docs.py --check`, then look at the page |
| Plugin code | The test files for that part |
| Hooks | Those tests, and the `bench/*_smoke.py` script for that hook |
| A new version | The tests for what changed, and an update from the last version |
| Haiku's instructions, or what is learned | The [benchmark on real sessions](#benchmark-on-real-sessions). It uses a Claude account, so a contributor can leave it to the maintainer. It never runs by itself |
| A new version | The benchmark too, if anything about learning changed |

### Benchmark on real sessions

Every change to what SkillRefit learns is measured on the same real, published sessions, so we can see whether it helped.

```sh
python3 bench/real_sessions.py dev --score --show
python3 bench/real_sessions.py held-out --compare
```

1. **Improve on `dev`.** Read what was missed or wrong there, and fix it.
2. **Compare on `held-out`, once, when you are done.** It runs twice and prints your result next to the last release: lessons caught, share of good ones, wrong ones. Each line says better, worse, or within normal variation.
3. **Put that table in the pull request.** A change that makes a line worse needs a good reason. “Within normal variation” means the benchmark shows no difference, so say what else the change is good for.

Do not read the misses of `held-out` to improve the plugin. If they were read, that project moves to `dev` and a new one is needed. The first run downloads the sessions. Both commands call Claude Haiku many times and a larger model a few times, through your own account.

For a release, the maintainer adds `--record VERSION`, which adds a line to `bench/real-sessions-history.json`. To add a project, pin its commit in `bench/real_sessions.py`, and have its answer key written by someone, or a model, that has not seen the plugin's results. Use only sessions that were published under an open licence, and never commit the sessions themselves.

To run everything offline:

```sh
python3 -m unittest discover -s tests -v
python3 bench/demo.py
python3 bench/continuity.py
python3 bench/brief_demo.py
python3 bench/latency.py
```

With Claude Code installed, validate both manifests and optionally run the local CLI test.

```sh
claude plugin validate ./plugins/skillrefit
claude plugin validate ./.claude-plugin/marketplace.json
python3 bench/claude_smoke.py
python3 bench/retry_smoke.py
python3 bench/judge_smoke.py
python3 bench/autoload_smoke.py
python3 bench/memory_compare.py
```

The optional integration scripts require Claude Code with python3 on PATH. The comparison uses 48 isolated CLI sessions to measure first-request context delivery. See [results and limitations](docs/results.md). The smoke test starts a loopback HTTP server and runs the installed Claude CLI in a temporary project with an isolated configuration, dummy API key and synthetic model responses. The offline tests require no Claude account.

For a new learning rule include a matching case, an exception and a rollback test. Use synthetic examples. Do not post transcripts, API keys, private project paths or customer data. Keep rules scoped and reversible. Use a model only when fixed rules cannot decide. Report sensitive issues privately to the repository owner.

## Lessons and skill tracking

`scripts/lessons.py` and `scripts/skills.py` hold this layer. Skill files are read only. Anything inferred by an agent must start as pending, except a fix seen to work that weakens no safeguard. Run `python3 bench/lessons_recall.py` after changing matching, and both `bench/*_smoke.py` lesson scripts with Claude Code installed after changing hooks.

## Keep site examples and documentation in sync

Edit [the shared examples](docs/skills.json) and run the following commands from the repository root.

```sh
python3 tools/publish_docs.py
python3 tools/publish_docs.py --check
python3 bench/skill_guides.py
python3 bench/scenarios.py
```

The publisher regenerates the marked README and homepage sections, Markdown and HTML skill guides, sitemap and llms.txt. It reads the plugin version from the manifest. Edit the rest of the README and website directly. Keep public examples synthetic. Link to the upstream skill and describe the part of the workflow that SkillRefit can verify. Keep diagrams readable without motion. The generator checks local page links, anchors, canonical URLs and the syntax of SVG, JSON-LD and sitemap files.

Commit the source and generated files together. CI checks for drift. Site changes on main deploy through GitHub Pages after the documentation and demo checks pass. The pull request has already run the tests. Manual deployment remains available.

Before publishing a new version, update both plugin and marketplace manifests, regenerate documentation and wait for GitHub's checks. For a release, also run `python3 tools/release_check.py --marketplace --loopback --latency` on a Mac, which GitHub does not test, from an environment that permits loopback listeners. This gate does not push, deploy or make paid calls. Only publish after checking failed or unverified integration tests and reviewing the versioned changes.

For search maintenance, check the [public sitemap](https://haider1998.github.io/SkillRefit/sitemap.xml) after deployment. Only a verified property owner or authorized user can manage submission in [Google Search Console](https://search.google.com/search-console). This project lives under a subpath, so [host-level robots rules](https://developers.google.com/crawling/docs/robots-txt/create-robots-txt) are outside the project site. The optional llms.txt is a reading index. Follow [Google’s search guidance](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide) for visible content and discovery.

## Bring SkillRefit to another agent

SkillRefit works in Claude Code today. Codex is the next one we want. We checked the official hook documentation on December 30, 2026:

| What SkillRefit needs | Claude Code | [Codex](https://learn.chatgpt.com/docs/hooks) | [GitHub Copilot CLI](https://docs.github.com/en/copilot/reference/hooks-reference) |
|---|---|---|---|
| Read each message | Yes | Yes | Yes |
| Add a rule when a message is sent | Yes | Yes | No. The output of that hook is dropped |
| Add a rule after a tool runs | Yes | Yes | Yes |
| Know that a skill is running | Yes, the `Skill` tool | No skill event is documented | No skill event is documented |

The last row is the open question. A good first contribution is a small test that shows what a Codex hook receives when a skill runs, both when you name the skill and when Codex picks it. Open an issue with the output and your Codex version. Please do that before writing an adapter.
