# Installation / 安装与启用

## Requirements

- An agent host that loads `SKILL.md` and can write to a user-selected journal directory.
- For the optional local Codex collector: Python 3.10+ on a Unix-like host and a compatible local Codex history schema. Live validation so far is on macOS only.
- No Python package dependencies are required for the collector or its regression tests.

## Codex

The current official user skill location is `$HOME/.agents/skills`. Project-local skills can live under `.agents/skills`. See [OpenAI's skill documentation](https://learn.chatgpt.com/docs/build-skills).

```sh
mkdir -p "$HOME/.agents/skills"
git clone https://github.com/EddieTzy/learning-journal.git "$HOME/.agents/skills/learning-journal"
```

If you already installed a copy elsewhere, including an existing `~/.codex/skills/learning-journal`, keep one active installation and use that copy's actual script path. Do not overwrite it or install duplicate same-named skills without checking local changes.

Invoke `$learning-journal`. If your client does not discover the new installation, check the skill list and restart the client if necessary.

## Claude Code and other hosts

For Claude Code, the documented personal skill location is `~/.claude/skills`; invocation is `/learning-journal`. See [Claude Code's documentation](https://code.claude.com/docs/en/skills).

```sh
mkdir -p "$HOME/.claude/skills"
git clone https://github.com/EddieTzy/learning-journal.git "$HOME/.claude/skills/learning-journal"
```

This is the instruction-based journaling workflow, not a tested Claude history reader. The included Codex database adapter does not read Claude conversations. Other hosts must supply their own permitted history-reading tools or adapters.

## One-time project setup / 一次性项目设置

Choose a separate learning directory or private repository. Do not use the public skill distribution repository for your own journal.

Tell the agent where to save notes and which main learning task they belong to. The agent should reuse existing notes and progress files, creating a `.learning-journal.json` only when needed. See [the notebook contract](../references/notebook-contract.md).

To make the behavior explicit for subsequent Codex learning turns, add a short instruction to the learning project's `AGENTS.md` (adapt existing instructions rather than replacing them):

```text
When teaching, answering course questions, or reviewing this project, use
learning-journal. Read the learning progress before teaching and save meaningful
Q&A/corrections before ending each learning turn. Administrative side chats
are not course material. Keep outline progress separate from demonstrated
understanding. Do not publish private journals by default.
```

## Enable local Codex side-chat collection

Ask the agent to set this up once for the main learning conversation. It should resolve the actual parent ID from its context/tools, discover children, classify purposes, and store the configuration inside your private learning project. You should not need to provide IDs or screenshots each turn.

```text
Enable local Codex side-chat collection for this learning task.
Include its knowledge-question side chats; exclude administrative side chats.
Run collection at the beginning and end of each learning turn and merge the
new Q&A into the existing notes and progress.
```

The full configuration and commands are in [the adapter guide](../references/codex-sidechats.md). A resulting project instruction can run:

```sh
python3 "$HOME/.agents/skills/learning-journal/scripts/sync_codex_sidechats.py" sync \
  --config /path/to/private-learning-project/.learning-journal-sidechats.json
```

Replace the example project path once with your real destination. If the skill was installed elsewhere, use that installation's script. These project instructions do not install a daemon or add application hooks.

## Update and remove

Review changes before updating your skill checkout with Git, especially if you customized it. Removing the skill directory removes the skill, not your journals. Remove or adjust the project instruction too, so future agents do not try to run a missing collector. Journal deletion is a separate user decision.
