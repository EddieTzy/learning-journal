# learning-journal · 学习伴记

Learn with an agent. Keep the questions, corrections, and progress after the chat.

[中文说明](README.zh-CN.md) · [Installation](docs/installation.md) · [Examples](examples/README.md) · [Validation](docs/validation.md)

An Agent Skill that turns an ongoing learning conversation into a reviewable Markdown journal. It preserves why the learner asked a question, what changed in their understanding, and where to resume. Related learning side chats can be merged into the same topic without advancing the main syllabus by accident.

## What it does

- Saves incremental concept notes, meaningful Q&A, corrections, and review questions during teaching turns.
- Separates **explained**, **learner demonstrated understanding**, **source checked**, and **experiment completed**.
- Merges repeated concepts while retaining new questions, assumptions, and source references.
- Keeps the main learning outline separate from deeper side-chat exploration.
- Resumes from unresolved questions instead of replaying a whole transcript.

This repository contains the reusable skill and synthetic examples. Your personal journal belongs in your own directory or private repository. The skill does not publish notes or push to GitHub by default.

## Quick start

For Codex, install the skill into a user skill directory:

```sh
mkdir -p "$HOME/.agents/skills"
git clone https://github.com/EddieTzy/learning-journal.git "$HOME/.agents/skills/learning-journal"
```

If that directory already exists, inspect your existing installation rather than cloning over it. Avoid installing multiple copies under the same skill name.

Then start a learning task:

```text
Use $learning-journal to teach me a topic step by step.
Save the journal in my private learning project.
Keep the main outline separate from questions explored in learning side chats.
```

Once activated, the skill instructs the agent to save meaningful learning increments each turn. You should not have to ask for a summary after every answer. Installation and a project-local instruction example are in [the installation guide](docs/installation.md).

## Side chats: what is actually implemented?

| Environment | Behavior |
| --- | --- |
| Current conversation + writable files | Instruction-driven notes, Q&A, corrections, and progress |
| Host provides conversation-reading tools | Agent can inspect explicitly related chats |
| Local Codex on the tested macOS setup | Included Python adapter discovers attached chats by parent ID and collects submitted text/final answers from local databases |
| Other hosts, Cloud, or unavailable local history | No automatic cross-chat access is promised; report the missing source |

The local adapter opens application databases **read-only**. It does not read credentials, call a model, operate the UI, or send data over the network. It archives only sources classified as learning Q&A, plus the main thread when enabled. Agent reasoning and tool output are not collected.

Each learning turn can run collection at its start and end. A final answer may only appear in stored history after the turn finishes, so the next turn picks it up. This is **turn-driven**, not an always-on background service. Skill instructions are not a runtime guarantee that every model follows them perfectly.

The databases and schema are undocumented application internals. The adapter has been exercised on one local macOS setup; it is not a stable Codex API and has not been validated on Windows or Cloud. See [adapter setup and limitations](references/codex-sidechats.md).

### New and removed side chats

- New attached chats are discovered on the next scan. The agent classifies their purpose; administrative side chats stay excluded.
- IDs, rather than titles, identify sources. Renaming does not duplicate a journal.
- Archived, detached, and missing-from-local-index sources have separate statuses.
- A missing source does not erase already learned material. A missing local row alone does not prove permanent deletion.
- Restored sources resume by message ID/content hash. A new chat about an old concept still needs semantic deduplication by the agent.

## Repository layout

```text
SKILL.md                         Teaching and journaling instructions
agents/openai.yaml               Skill UI metadata
references/notebook-contract.md  Journal structure and source coverage
references/codex-sidechats.md     Optional local Codex adapter
scripts/sync_codex_sidechats.py  Read-only collector
tests/                          Synthetic database regression tests
examples/                       Fictional main/side-chat learning example
docs/                           Installation and validation scope
```

The collector preserves raw Q&A in a private inbox. The agent performs semantic summarization and progress updates separately. Collected messages are not marked as merged until that work is complete.

## Validation

```sh
python3 -m unittest discover -s tests -v
```

The suite uses temporary synthetic databases and never reads your real conversations. It covers incremental collection, changed and late messages, deduplication, scope, source lifecycle, main/side increments, checkpoints, and content-free run receipts.

Local live checks also observed a normal main learning turn, a user-authorized side-chat test question without a sync reminder, and subsequent main-thread consolidation. These observations are documented separately from automated tests in [validation](docs/validation.md).

## Contributing

Useful contributions include host adapters, reproducible failure cases, and improvements to Q&A preservation. Use synthetic or explicitly shareable examples in issues and tests. State the host/version and whether a claim was tested live or only with fixtures. Do not commit private transcripts, IDs, databases, or generated journals.

## Related work

Other approaches include [agent-tutor-skill](https://github.com/Bhala-Srinivash/agent-tutor-skill), [guided-learning-skill](https://github.com/WSE-research/guided-learning-skill), and [the-learning-skill](https://github.com/toddward/the-learning-skill). This project focuses on preserving and reconnecting an ongoing learning process rather than claiming a new teaching methodology. Their implementations are not bundled here.

## License

[MIT](LICENSE), copyright 2026 EddieTzy.
