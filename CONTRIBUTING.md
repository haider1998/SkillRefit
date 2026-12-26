# Contributing to SkillRefit

Use Python 3.11 or later. On Windows use py -3 in place of python3. The engine and tests use the standard library.

```sh
python3 -m unittest discover -s tests -v
python3 bench/demo.py
python3 bench/brief_demo.py
python3 bench/latency.py
```

With Claude Code installed, validate both manifests and optionally run the local CLI test.

```sh
claude plugin validate ./plugins/skillrefit
claude plugin validate ./.claude-plugin/marketplace.json
python3 bench/claude_smoke.py
python3 bench/memory_compare.py
```

The optional integration scripts require Claude Code with python3 on PATH. The comparison uses 48 isolated CLI sessions to measure first-request context delivery. See [results and limitations](docs/results.md). The smoke test starts a loopback HTTP server and runs the installed Claude CLI in a temporary project with an isolated configuration, dummy API key and synthetic model responses. The offline tests require no Claude account.

For a new learning rule include a matching case, an exception and a rollback test. Use synthetic examples. Do not post transcripts, API keys, private project paths or customer data. Keep rules scoped and reversible. Contributions should preserve the default of zero model calls by the learning engine. Report sensitive issues privately to the repository owner.
