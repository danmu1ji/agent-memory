#!/usr/bin/env python3
"""Agent memory: add lessons, search them, inject them via hook.

  memory.py add RULE [--why WHY] [--tags TAGS]
  memory.py search QUERY [-k N]
  memory.py forget ID
  memory.py hook            # Claude Code UserPromptSubmit hook (JSON on stdin)
  memory.py install-hook    # add the hook to ~/.claude/settings.json

Set AGENT_MEMORY_DB to use a different database (e.g. for tests).
"""
import argparse, json, os, re, sqlite3, sys
from contextlib import closing

DB = os.environ.get("AGENT_MEMORY_DB", os.path.expanduser("~/.agent-memory/memory.db"))
STOP = {"the", "and", "for", "with", "that", "this", "you", "are", "not", "but",
        "from", "have", "can", "use", "make", "how", "what", "when", "into",
        "about", "your", "just", "please", "should", "will", "does", "there"}


def db():
    os.makedirs(os.path.dirname(DB), exist_ok=True)
    c = sqlite3.connect(DB)
    c.execute("CREATE VIRTUAL TABLE IF NOT EXISTS lessons USING fts5("
              "rule, why, tags, created UNINDEXED, tokenize='trigram')")
    return c


def terms(text):
    """Distinct 3+ char words (trigram needs 3+), stop words dropped, capped at 20."""
    out = []
    for w in re.findall(r"\w{3,}", text.lower()):
        if w not in STOP and w not in out:
            out.append(w)
    return out[:20]


def add(rule, why="", tags=""):
    with closing(db()) as c:
        cur = c.execute("INSERT INTO lessons(rule, why, tags, created) "
                        "VALUES (?, ?, ?, datetime('now'))", (rule, why, tags))
        c.commit()
        return cur.lastrowid


def search(text, k=5):
    words = terms(text)
    if not words:
        return []
    match = " OR ".join(f'"{w}"' for w in words)
    with closing(db()) as c:
        return c.execute("SELECT rowid, rule, why FROM lessons WHERE lessons MATCH ? "
                         "ORDER BY rank LIMIT ?", (match, k)).fetchall()


def forget(rowid):
    with closing(db()) as c:
        n = c.execute("DELETE FROM lessons WHERE rowid = ?", (rowid,)).rowcount
        c.commit()
        return n


SETTINGS = os.path.expanduser("~/.claude/settings.json")


def install_hook():
    """Add or refresh the UserPromptSubmit hook in ~/.claude/settings.json.
    Idempotent: an existing memory hook is updated in place, other hooks are kept."""
    command = f'python3 "{os.path.abspath(__file__)}" hook'
    try:
        with open(SETTINGS) as f:
            settings = json.load(f)
    except FileNotFoundError:
        settings = {}
    entries = settings.setdefault("hooks", {}).setdefault("UserPromptSubmit", [])
    for entry in entries:
        for h in entry.get("hooks", []):
            cmd = h.get("command", "")
            if "memory.py" in cmd and cmd.endswith("hook"):
                if cmd == command:
                    return f"hook already installed in {SETTINGS}"
                h["command"] = command
                _write_settings(settings)
                return f"hook path updated in {SETTINGS}"
    entries.append({"hooks": [{"type": "command", "command": command}]})
    _write_settings(settings)
    return f"hook installed in {SETTINGS}"


def _write_settings(settings):
    os.makedirs(os.path.dirname(SETTINGS), exist_ok=True)
    with open(SETTINGS, "w") as f:
        json.dump(settings, f, indent=2)
        f.write("\n")


def hook():
    """Print relevant lessons to stdout; Claude Code adds them to the prompt context.
    Never fails: a broken memory must not block the user's prompt."""
    try:
        prompt = json.load(sys.stdin).get("prompt", "")
        hits = search(prompt) if prompt else []
    except Exception:
        return 0
    if hits:
        print("Lessons from agent memory that may apply:")
        for _, rule, why in hits:
            print(f"- {rule}" + (f" (why: {why})" if why else ""))
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description="Agent memory")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add", help="store a lesson")
    a.add_argument("rule")
    a.add_argument("--why", default="")
    a.add_argument("--tags", default="")
    s = sub.add_parser("search", help="find lessons matching words in QUERY")
    s.add_argument("query")
    s.add_argument("-k", type=int, default=5)
    f = sub.add_parser("forget", help="delete a lesson by id")
    f.add_argument("id", type=int)
    sub.add_parser("hook", help="UserPromptSubmit hook mode")
    sub.add_parser("install-hook", help="wire the hook into ~/.claude/settings.json")
    args = p.parse_args(argv)

    if args.cmd == "add":
        if not args.rule.strip():
            p.error("rule must not be empty")
        print(f"added #{add(args.rule.strip(), args.why.strip(), args.tags.strip())}")
    elif args.cmd == "search":
        for rid, rule, why in search(args.query, args.k):
            print(f"#{rid} {rule}" + (f"  (why: {why})" if why else ""))
    elif args.cmd == "forget":
        print("deleted" if forget(args.id) else f"no lesson #{args.id}")
    elif args.cmd == "hook":
        return hook()
    elif args.cmd == "install-hook":
        print(install_hook())
    return 0


if __name__ == "__main__":
    sys.exit(main())
