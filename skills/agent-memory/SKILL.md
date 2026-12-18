---
name: agent-memory
description: Persistent lessons across sessions via a SQLite full-text store. Load when the user corrects you ("no, don't", "we always", "that's wrong", "remember this", "from now on"), when you hit a non-obvious fix, gotcha, or project convention, before starting work in an unfamiliar area, or when asked what you learned before, lessons, memory, recall, or "did we already figure out".
---

# Agent memory

A store of one-line lessons in SQLite FTS5. The script lives next to this file at
`scripts/memory.py`. Below, `MEM` means `python3 <this skill's folder>/scripts/memory.py`,
where `<this skill's folder>` is the directory containing this SKILL.md.

Lessons are saved to `~/.agent-memory/memory.db`, shared across all projects.

## Commands

```bash
MEM add "RULE" --why "REASON" --tags "comma,separated"
MEM search "words from the task" -k 5
MEM forget ID
```

- Search words must be 3+ characters; shorter words are ignored.
- `search` prints `#id rule (why: ...)`. Search before `add` to avoid duplicates.

## Automatic recall (optional, Claude Code only)

If the user wants lessons injected into every prompt, run once:

```bash
MEM install-hook
```

This adds a `UserPromptSubmit` hook to `~/.claude/settings.json`. It is idempotent and
keeps the user's other hooks. Confirm with the user before running it, since it edits
their settings.

## When to write a lesson

Write one when:
- The user corrects you, and the correction would apply again.
- You found a non-obvious fix, gotcha, or tool quirk that cost real time.
- You learned a project convention that is not written in the code or CLAUDE.md.

Do not write:
- Things the repo or git history already records.
- One-off task details.
- Secrets, tokens, credentials, or personal data.

## How to write one

- **RULE**: one imperative sentence with concrete nouns. "Run `pytest -x` from `api/`, not the root" beats "Be careful with tests."
- **WHY**: the reason or incident in one line. It lets future you judge edge cases.
- **TAGS**: 2 to 4 words for the area, such as `python,sqlite` or `deploy,ci`.

Search first. If a lesson already covers it, `forget` the old id and add the revised rule. Do not stack near-duplicates.

## How to use retrieved lessons

Treat matched lessons as prior guidance from the user or from past you. Follow them unless the current code or request contradicts them. If one turns out to be wrong, `forget` it and say so.
