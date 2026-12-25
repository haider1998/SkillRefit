# Alpha test record

Local checks for 0.1.0-alpha.1 on macOS arm64, Python 3.14.0 and Claude Code 2.1.37. These checks cover plugin behavior. The [competitor comparison](validation.md) and adoption study remain open.

| Test | Observed |
|---|---|
| Python black-box suite | 23 passed. Each command and event runs in a separate process with temporary state. |
| Offline three-skill demo | Two synthetic corrections led to one reminder on a new admin task, none on marketing, and partial undo. |
| Plugin and marketplace validation | Both manifests passed. |
| Local marketplace install | Added a local marketplace in a disposable Claude configuration, installed the plugin, verified enabled state and uninstalled it. |
| Real Claude CLI with a loopback model stub | A preapproved density fact reached the outbound model request for an admin table and was absent on the marketing control. No production API or paid model evaluation. |

**What remains unverified.** Live multi-agent learning and model upgrades, actual time saved, superiority to native memory, model token costs, Linux compatibility and reliable human attribution need further validation. Hook delivery with a stub cannot establish better generated output. Upgrade tests use operator-provided scores and synthetic versions. A successful hook does not prove Claude followed the advice.

## Latency

The [latency script](../bench/latency.py) launches four Python processes per synthetic task for the prompt, a skill, an unrelated Bash command and Stop. It includes interpreter startup, SQLite access and process exit. It excludes Claude's orchestration and the optional launcher inventory. Both measurements used 30 tasks on the same machine. They are diagnostic samples, not guaranteed throughput.

| Sample | Aggregate p95 per hook | p95 per four-event task |
|---|---:|---:|
| After removing an unnecessary Python HTTP import | 54.0 ms | 215.3 ms |
| Subsequent alpha run | 144.0 ms | 574.5 ms |
| Target | under 50 ms | under 250 ms |

The latency gate is **not met**. Host load was not controlled. A real task with many tool calls can cost more. Prioritize narrowing hook dispatch and reducing interpreter startup before enabling this across many projects. The learning engine makes no model calls. The optional management skill and added reminder tokens still use normal Claude inference.

[Reproduce the tests](../CONTRIBUTING.md)
