#!/usr/bin/env python3
"""Installs this kit in an AI coding program other than Claude Code. Python standard library only.

  python install.py opencode                       for you, in every project
  python install.py codex --project path/to/book   only in one project
  python install.py qwen --model my-model          all the kit's agents on that model
  python install.py opencode --model player=deepseek/deepseek-flash --model game-master=openai/gpt-5.4
  python install.py other                          only the skills, for any program that reads .agents/skills

Programs: antigravity, codex, copilot, cursor, gemini, opencode, qwen, other.

The skills are copied as they are. The agents, if the kit has any, have one source, the "agents" folder, and are
rewritten here in the format each program reads. With no --model, they use the model of your session.
Nothing you already have is overwritten unless you say --replace. Add --dry-run to only see what would be done.
"""
import argparse
import filecmp
import json
import os
import re
import shutil
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent


def read_agent(path):
    head, body = re.match(r"---\n(.*?)\n---\n(.*)", path.read_text(encoding="utf-8"), re.S).groups()
    a = dict(line.split(": ", 1) for line in head.splitlines() if ": " in line)
    a["can"] = [t.strip() for t in a.get("tools", "").split(",") if t.strip()]
    a["writes"] = bool({"Write", "Edit"} & set(a["can"]))
    a["body"] = body.strip() + "\n"
    return a


def markdown(a, **fields):
    """JSON strings, lists and maps are valid YAML, so nothing needs escaping by hand."""
    lines = [f"{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in fields.items() if v not in (None, "")]
    return "---\n" + "\n".join(lines) + "\n---\n\n" + a["body"]


def renamed(a, **names):
    return [names[t] for t in a["can"] if t in names]


def for_opencode(a, model):
    can = "allow" if a["writes"] else "deny"
    return markdown(a, description=a["description"], mode="subagent", model=model,
                    permission={"edit": can, "bash": "deny", "webfetch": "deny", "task": "deny"})


def for_gemini(a, model):
    return markdown(a, name=a["name"], description=a["description"], model=model, tools=renamed(
        a, Read="read_file", Write="write_file", Edit="replace", Glob="glob", Grep="grep_search"))


def for_qwen(a, model):
    return markdown(a, name=a["name"], description=a["description"], model=model, tools=renamed(
        a, Read="read_file", Write="write_file", Edit="edit", Glob="glob", Grep="grep_search"))


def for_cursor(a, model):
    return markdown(a, name=a["name"], description=a["description"], model=model or "inherit", readonly=not a["writes"])


def for_copilot(a, model):
    return markdown(a, name=a["name"], description=a["description"], model=model)


def for_antigravity(a, model):
    if model and model not in ("inherit", "flash", "pro"):
        sys.exit("Antigravity only takes inherit, flash or pro as the model of an agent.")
    return markdown(a, name=a["name"], description=a["description"], model=model or "inherit", mainAgent=False)


def for_codex(a, model):
    text = lambda s: json.dumps(s, ensure_ascii=False)
    out = [f"name = {text(a['name'])}", f"description = {text(a['description'])}"]
    out += [f"model = {text(model)}"] if model else []
    out += [] if a["writes"] else ['sandbox_mode = "read-only"']
    return "\n".join(out + [f"developer_instructions = '''\n{a['body']}'''\n"])


HOME = Path.home()
CODEX = Path(os.environ.get("CODEX_HOME") or HOME / ".codex")
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or HOME / ".config")
PROGRAMS = {  # how to write an agent, the end of its file name, where agents live for you, and inside a project
    "antigravity": (for_antigravity, ".md", HOME / ".gemini/config/agents", ".agents/agents"),
    "codex": (for_codex, ".toml", CODEX / "agents", ".codex/agents"),
    "copilot": (for_copilot, ".agent.md", HOME / ".copilot/agents", ".github/agents"),
    "cursor": (for_cursor, ".md", HOME / ".cursor/agents", ".cursor/agents"),
    "gemini": (for_gemini, ".md", HOME / ".gemini/agents", ".gemini/agents"),
    "opencode": (for_opencode, ".md", CONFIG / "opencode/agents", ".opencode/agents"),
    "qwen": (for_qwen, ".md", HOME / ".qwen/agents", ".qwen/agents"),
    "other": (None, "", None, None),
}


def same(a, b):
    c = filecmp.dircmp(a, b, ignore=["__pycache__"])
    return not (c.left_only or c.right_only or c.funny_files or filecmp.cmpfiles(a, b, c.common_files, False)[1]
                or any(not same(Path(a, d), Path(b, d)) for d in c.common_dirs))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("program", choices=sorted(PROGRAMS) + ["claude"])
    p.add_argument("--project", type=Path, help="install only in this folder")
    p.add_argument("--model", action="append", default=[], metavar="[AGENT=]NAME", help="a model, for all the agents or for one")
    p.add_argument("--replace", action="store_true", help="overwrite what is there with the same name")
    p.add_argument("--dry-run", action="store_true")
    o = p.parse_args(argv)
    kit = json.loads((KIT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
    if o.program == "claude":
        slug = kit["repository"].split("github.com/")[1]
        sys.exit(f"Claude Code installs it by itself:\n  claude plugin marketplace add {slug}\n"
                 f"  claude plugin install {kit['name']}@{kit['name']}")
    if o.project and not o.project.is_dir():
        sys.exit(f"There is no folder {o.project}")
    write, end, mine, inside = PROGRAMS[o.program]
    agents = {a["name"]: a for a in map(read_agent, sorted(KIT.glob("agents/*.md")))}
    models = dict(m.split("=", 1) if m.split("=", 1)[0] in agents else ("", m) for m in o.model)

    todo = []  # (where, folder to copy or text to write)
    skills = (o.project or HOME) / ".agents/skills"
    for s in sorted(KIT.glob("skills/*/SKILL.md")):
        todo.append((skills / s.parent.name, s.parent))
    if write:
        for name, a in agents.items():
            todo.append(((o.project / inside if o.project else mine) / (name + end), write(a, models.get(name, models.get("")))))

    def there(where, what):
        if not where.exists():
            return "no"
        equal = where.is_dir() and same(what, where) if isinstance(what, Path) else \
            where.is_file() and where.read_text(encoding="utf-8") == what
        return "same" if equal else "other"

    state = [(there(*t), *t) for t in todo]
    clash = [str(w) for s, w, _ in state if s == "other"]
    if clash and not o.replace:
        sys.exit("These already exist and are different:\n  " + "\n  ".join(clash)
                 + "\nNothing was changed. If they are an older copy of this kit, run it again with --replace.")
    for s, where, what in state:
        print({"no": "new     ", "same": "same    ", "other": "replaced"}[s], where)
        if o.dry_run or s == "same":
            continue
        where.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(what, Path):
            if where.exists():
                shutil.rmtree(where)
            shutil.copytree(what, where, ignore=shutil.ignore_patterns("__pycache__"))
        else:
            where.write_text(what, encoding="utf-8")
    print("Only a rehearsal: nothing was written." if o.dry_run else f"{kit['displayName']} is in. Open {o.program if write else 'your program'} again to see it.")
    if agents and not write:
        print("This kit also has agents, and only the skills were installed: " + ", ".join(agents))


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()
