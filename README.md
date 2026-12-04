# Theseus ChatGPT Client Research Lab

Read [GOAL.md](GOAL.md) first. The research deliverable is new, reproducible evidence of structured conversation history and interaction-linked telemetry from the ordinary official desktop ChatGPT client, independently of presentation. A production exporter, replacement client and production synchronization are not deliverables. UNKNOWN is a limitation, not success; a negative result must discriminate between hypotheses.

**Upstream-first:** Prefer supported, documented access and explicitly supplied evidence. A verified upstream resolution is success. Session Search consumes history, telemetry destinations remain open, and Public Observatory supplies independent research context. RESONEO is a knowledge donor, not an implementation target. Discretionary QA, CI and tooling work is frozen; existing acceptance checks remain. See the [core specification](specs/export/core/spec.md) and [goal-first correction #30](https://github.com/TeaShaman-cyber/theseus-chat-exporter-lab/issues/30).

## Research methods

Prefer public source where available. Use version-pinned, read-only static analysis (including disassembly where appropriate), deterministic local DuckDB/Parquet projections, synthetic controls, and ordinary client diagnostics. Record source identity, reproducibility conditions, evidence limits and hypotheses separately. Static structure is not proof of runtime behavior or completeness.

The secondary objective is reproducible defect evidence for upstream OpenAI: minimal reproduction, version and environment, expected versus actual behavior, sanitized evidence, and uncertainty about root cause. Prepare reports; external submission is separately authorized.

## Boundaries and historical work

No credential collection, private authorized protocol reconstruction, automated account extraction, protection bypass, or production corpus writes. Offline tools consume explicitly supplied artifacts or synthetic fixtures. Raw proprietary packages and private conversation data stay local and outside Git/CI. Prior adapters and QA remain research witnesses, not a production acquisition commitment. The repository URL and existing spec identifier are retained for continuity. Scope decision: [#16](https://github.com/TeaShaman-cyber/theseus-chat-exporter-lab/issues/16).

Reference research: [Session Search #251](https://github.com/TeaShaman-cyber/theseus-session-search-lab/issues/251), [#3](https://github.com/TeaShaman-cyber/theseus-session-search-lab/issues/3), [#4](https://github.com/TeaShaman-cyber/theseus-session-search-lab/issues/4), [Research #77](https://github.com/TeaShaman-cyber/theseus-research/issues/77). Public code references (not runtime dependencies): [CoS](https://github.com/totec448-spec/chat-on-steroids), [chatgpt-codex-bridge](https://github.com/afan914/chatgpt-codex-bridge).

See [core specification](specs/export/core/spec.md), [verification](specs/export/core/verify.md) and [QA](qa/README.md).

Apache-2.0 covers our code and documentation, not private conversation data or third-party source material. Never commit actual exports or credentials.

Reusable QA source adapted from Brain CLI is retained under its MIT notice in [qa/LICENSE-MIT-BrainCLI](qa/LICENSE-MIT-BrainCLI). See the [QA source and coverage map](qa/CONTOUR.md) for precise donor revisions and applicability.
