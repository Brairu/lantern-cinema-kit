#!/usr/bin/env python3
"""Tests for install.py. Run: python tests/test_install.py"""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True
import install  # noqa: E402

SKILLS = sorted(p.parent.name for p in ROOT.glob("skills/*/SKILL.md"))
AGENTS = sorted(p.stem for p in ROOT.glob("agents/*.md"))


def run(*args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        install.main([str(a) for a in args])
    return out.getvalue()


class Install(unittest.TestCase):
    def test_every_program_gets_everything(self):
        for program, (write, end, _, inside) in install.PROGRAMS.items():
            with self.subTest(program), tempfile.TemporaryDirectory() as t:
                run(program, "--project", t)
                self.assertEqual(sorted(p.name for p in Path(t, ".agents/skills").iterdir()), SKILLS)
                self.assertFalse(list(Path(t).rglob("__pycache__")))
                if write and AGENTS:
                    self.assertEqual(sorted(p.name for p in Path(t, inside).iterdir()), sorted(a + end for a in AGENTS))
                self.assertNotIn("new", run(program, "--project", t))  # a second time changes nothing

    def test_no_model_of_anyone_is_forced(self):
        for path in ROOT.glob("agents/*.md"):
            a = install.read_agent(path)
            self.assertEqual(a.get("model"), "inherit", path.name)
            for program in ("opencode", "gemini", "qwen", "copilot"):
                self.assertNotIn("\nmodel:", install.PROGRAMS[program][0](a, None), program)
            self.assertNotIn("model =", install.for_codex(a, None))

    @unittest.skipUnless(AGENTS, "this kit has no agents")
    def test_a_model_for_all_and_for_one(self):
        with tempfile.TemporaryDirectory() as t:
            run("opencode", "--project", t, "--model", "x/small", "--model", f"{AGENTS[0]}=y/big")
            for name in AGENTS:
                text = Path(t, ".opencode/agents", name + ".md").read_text(encoding="utf-8")
                self.assertIn('model: "y/big"' if name == AGENTS[0] else 'model: "x/small"', text)

    def test_your_changes_are_safe(self):
        with tempfile.TemporaryDirectory() as t:
            run("other", "--project", t)
            mine = Path(t, ".agents/skills", SKILLS[0], "SKILL.md")
            mine.write_text("mine", encoding="utf-8")
            with self.assertRaises(SystemExit):
                run("other", "--project", t)
            self.assertEqual(mine.read_text(encoding="utf-8"), "mine")
            run("other", "--project", t, "--replace")
            self.assertNotEqual(mine.read_text(encoding="utf-8"), "mine")

    def test_dry_run_writes_nothing(self):
        with tempfile.TemporaryDirectory() as t:
            run("codex", "--project", t, "--dry-run")
            self.assertEqual(list(Path(t).iterdir()), [])

    def test_codex_files_open(self):
        try:
            import tomllib
        except ImportError:
            self.skipTest("needs Python 3.11")
        for path in ROOT.glob("agents/*.md"):
            a = install.read_agent(path)
            d = tomllib.loads(install.for_codex(a, "m"))
            self.assertEqual((d["name"], d["model"], d["developer_instructions"]), (a["name"], "m", a["body"]))

    def test_skill_heads_fit_every_program(self):
        """The common format asks for a name equal to the folder and a description of up to 1024 characters."""
        for name in SKILLS:
            head = (ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8").split("---")[1]
            self.assertIn(f"\nname: {name}\n", head)
            self.assertLessEqual(len(" ".join(head.split("description:")[1].split())), 1024, name)

    def test_manifest(self):
        kit = json.loads((ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
        self.assertTrue(kit["repository"].endswith("/" + kit["name"]))


if __name__ == "__main__":
    unittest.main()
