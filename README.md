# agent-memory

Persistent lessons for coding agents. A single-file Python script on a SQLite FTS5
database, packaged as an agent skill you can install with `npx skills`.

The agent saves short rules when you correct it or it hits a non-obvious fix, and
searches them later, so the same mistake isn't made twice.

## Install

```bash
npx skills add danmu1ji/agent-memory
```

Pick the agent(s) you use when prompted. The skill is installed into that agent's
skills folder, with `scripts/memory.py` alongside `SKILL.md`.

Requirements: Python 3.8+ with SQLite 3.34+ (for the trigram tokenizer). Check with:

```bash
python3 -c "import sqlite3; print(sqlite3.sqlite_version)"
```

### Enable automatic recall (Claude Code)

Without this step the agent still uses the skill, but only when the skill triggers.
To inject matching lessons into every prompt, run once from the installed skill folder:

```bash
python3 <skill-folder>/scripts/memory.py install-hook
```

This adds a `UserPromptSubmit` hook to `~/.claude/settings.json`. It is idempotent,
keeps your other hooks, and updates the path if you move the skill.

## Use it directly

```bash
python3 scripts/memory.py add "Run pytest from api/, not the repo root" --why "conftest path" --tags python,tests
python3 scripts/memory.py search "pytest api"
python3 scripts/memory.py forget 1
```

Data lives in `~/.agent-memory/memory.db`. Set `AGENT_MEMORY_DB=/path/to/test.db` to use
a different file, for example while testing.

## How it works

- `search` matches any of the prompt's distinct 3+ character words (trigram FTS5,
  case-insensitive) and ranks by BM25.
- The hook never blocks a prompt. Any error is swallowed and nothing is printed.
- Rules with specific nouns match precisely. Short generic rules can match unrelated prompts.

## Repo layout

```
skills/agent-memory/SKILL.md          # instructions the agent loads
skills/agent-memory/scripts/memory.py # add / search / forget / hook / install-hook
```

## Development

```bash
export AGENT_MEMORY_DB=$(mktemp -d)/test.db
python3 skills/agent-memory/scripts/memory.py add "example rule" --why "example"
python3 skills/agent-memory/scripts/memory.py search "example"
echo '{"prompt": "an example prompt"}' | python3 skills/agent-memory/scripts/memory.py hook
```
