# Contributing to SkillRefit

Use Python 3.11 or later for the development tools. The plugin itself must keep working on Python 3.9. On Windows use py -3 in place of python3. The engine and tests use the standard library.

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
python3 bench/autoload_smoke.py
python3 bench/memory_compare.py
```

The optional integration scripts require Claude Code with python3 on PATH. The comparison uses 48 isolated CLI sessions to measure first-request context delivery. See [results and limitations](docs/results.md). The smoke test starts a loopback HTTP server and runs the installed Claude CLI in a temporary project with an isolated configuration, dummy API key and synthetic model responses. The offline tests require no Claude account.

For a new learning rule include a matching case, an exception and a rollback test. Use synthetic examples. Do not post transcripts, API keys, private project paths or customer data. Keep rules scoped and reversible. Contributions should preserve the default of zero model calls by the learning engine. Report sensitive issues privately to the repository owner.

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

Commit the source and generated files together. CI checks for drift. Site changes on main deploy through GitHub Pages after Python regression tests, installer tests, recall checks, documentation checks and offline examples pass. Manual deployment remains available.

Before publishing a new version, update both plugin and marketplace manifests, regenerate documentation, then run `python3 tools/release_check.py --marketplace --loopback --latency` from an environment that permits loopback listeners. This gate does not push, deploy or make paid calls. Only publish after checking failed or unverified integration tests and reviewing the versioned changes.

For search maintenance, check the [public sitemap](https://haider1998.github.io/SkillRefit/sitemap.xml) after deployment. Only a verified property owner or authorized user can manage submission in [Google Search Console](https://search.google.com/search-console). This project lives under a subpath, so [host-level robots rules](https://developers.google.com/crawling/docs/robots-txt/create-robots-txt) are outside the project site. The optional llms.txt is a reading index. Follow [Google’s search guidance](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide) for visible content and discovery.
