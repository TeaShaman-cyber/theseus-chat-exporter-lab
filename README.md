# Theseus Chat Exporter Lab

Experimental Go laboratory for conversation-history acquisition and portable evidence for Session Search. Issue #1 establishes the QA and specification baseline.

**Offline only at present.** User-supplied local artifacts and synthetic fixtures are the first source candidates. No account login, browser automation, private API, credential collection, quota bypass or live corpus writes. A future acquisition channel requires a separate permission and terms review.

Reference research: [Session Search #251](https://github.com/TeaShaman-cyber/theseus-session-search-lab/issues/251), [#3](https://github.com/TeaShaman-cyber/theseus-session-search-lab/issues/3), [#4](https://github.com/TeaShaman-cyber/theseus-session-search-lab/issues/4), [Research #77](https://github.com/TeaShaman-cyber/theseus-research/issues/77). Public code references (not runtime dependencies): [CoS](https://github.com/totec448-spec/chat-on-steroids), [chatgpt-codex-bridge](https://github.com/afan914/chatgpt-codex-bridge).

See [core specification](specs/export/core/spec.md), [verification](specs/export/core/verify.md) and [QA](qa/README.md).

Apache-2.0 covers our code and documentation, not private conversation data or third-party source material. Never commit actual exports or credentials.

Reusable QA source adapted from Brain CLI is retained under its MIT notice in [qa/LICENSE-MIT-BrainCLI](qa/LICENSE-MIT-BrainCLI). See the [QA source and coverage map](qa/CONTOUR.md) for precise donor revisions and applicability.
