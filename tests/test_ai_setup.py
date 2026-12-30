"""Run with: python3 -m unittest discover tests"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOOK = os.path.join(ROOT, "hooks", "ai_setup.py")
STARTER = os.path.join(ROOT, "skills", "get-started", "starter")


class AISetup(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.w = os.path.join(self.tmp, "my-ai")
        shutil.copytree(STARTER, self.w)

    def hook(self, kind, tool="", given=None, response=None, **more):
        event = dict({"hook_event_name": kind, "tool_name": tool, "tool_input": given or {}, "session_id": "a",
                      "cwd": self.w, "tool_response": response}, **more)
        return subprocess.run([sys.executable, "-I", HOOK], input=json.dumps(event), capture_output=True, text=True,
                              timeout=20, env=dict(os.environ, TMPDIR=self.tmp))

    def read(self, *pages):
        for p in pages:
            self.hook("PostToolUse", "Read", {"file_path": os.path.join(self.w, p)})

    def edit(self, path):
        return self.hook("PreToolUse", "Edit", {"file_path": os.path.join(self.w, path)})

    def stop(self, **more):
        out = self.hook("Stop", **more).stdout
        return json.loads(out) if out else {}

    ALL = ("AGENTS.md", "CONTEXT.md", "weekly-email/CONTEXT.md", "weekly-email/02_write/CONTEXT.md")
    EMAIL = "weekly-email/02_write/output/email.md"

    def test_a_change_waits_for_every_page_down_to_it(self):
        r = self.edit(self.EMAIL)
        self.assertEqual(r.returncode, 2)
        for page in self.ALL:
            self.assertIn(os.path.join(self.w, page), r.stderr)
        self.read(*self.ALL[:3])
        self.assertEqual(self.edit(self.EMAIL).returncode, 2)
        self.read(self.ALL[3])
        self.assertEqual(self.edit(self.EMAIL).returncode, 0)

    def test_a_folder_without_the_pages_is_left_alone(self):
        self.assertEqual(self.edit(os.path.join(self.tmp, "other", "a.txt")).returncode, 0)

    def test_the_line_says_what_was_opened(self):
        self.assertEqual(self.stop(), {})
        self.read(*self.ALL)
        self.hook("PostToolUse", "Skill", {"skill": "pack:humanizer"})
        self.assertEqual(self.stop()["systemMessage"], "Step: my-ai > weekly-email > 02_write · Skills: humanizer")
        self.read("weekly-email/03_check/CONTEXT.md")
        self.assertEqual(self.stop()["systemMessage"], "Step: my-ai > weekly-email > 03_check · Skills: none")

    def test_a_page_printed_in_the_shell_counts_only_when_all_of_it_shows(self):
        page = os.path.join(self.w, "CONTEXT.md")
        with open(page) as f:
            text = f.read()
        self.hook("PostToolUse", "Bash", {"command": "head -2 CONTEXT.md"}, {"stdout": text[:20]})
        self.assertEqual(self.stop(), {})
        self.hook("PostToolUse", "Bash", {"command": "cd %s && cat CONTEXT.md" % self.w}, {"stdout": text})
        self.assertIn("my-ai", self.stop()["systemMessage"])

    def test_it_asks_once_to_save_the_status(self):
        self.read(*self.ALL)
        self.hook("PostToolUse", "Write", {"file_path": os.path.join(self.w, self.EMAIL)})
        self.assertEqual(self.stop()["decision"], "block")
        self.assertNotIn("decision", self.stop(stop_hook_active=True))

    def test_it_doesnt_ask_when_the_status_was_saved(self):
        self.read(*self.ALL)
        for p in (self.EMAIL, "weekly-email/CONTEXT.md"):
            self.hook("PostToolUse", "Edit", {"file_path": os.path.join(self.w, p)})
        self.assertNotIn("decision", self.stop())

    def test_pages_count_as_unread_after_the_chat_is_shortened(self):
        self.read(*self.ALL)
        self.assertIn("AI Setup is on", self.hook("SessionStart", source="compact").stdout)
        self.assertEqual(self.edit(self.EMAIL).returncode, 2)

    def test_a_page_the_ai_wrote_counts_as_read(self):
        self.read("AGENTS.md", "CONTEXT.md")
        page = os.path.join(self.w, "new-job", "CONTEXT.md")
        os.makedirs(os.path.dirname(page))
        self.assertEqual(self.edit(page).returncode, 0)
        with open(page, "w") as f:
            f.write("# New job\n")
        self.hook("PostToolUse", "Write", {"file_path": page})
        self.assertEqual(self.edit("new-job/a.md").returncode, 0)

    def test_a_broken_event_lets_the_work_through(self):
        r = subprocess.run([sys.executable, "-I", HOOK], input="not json", capture_output=True, text=True, timeout=20)
        self.assertEqual(r.returncode, 0)

    def test_the_starters_links_work(self):
        r = subprocess.run([sys.executable, "-I", "_tools/links.py"], cwd=self.w, capture_output=True, text=True,
                           timeout=30)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_nothing_of_lewiss_own_is_inside(self):
        for d, dirs, files in os.walk(ROOT):
            dirs[:] = [x for x in dirs if x not in (".git", "__pycache__", "tests", "icm-architect")]
            for name in files:
                with open(os.path.join(d, name), encoding="utf-8", errors="replace") as f:
                    text = f.read().lower()
                for word in ("/users/", "icloud", "hearthbot", "ljdonkin@", "weeklies", "donkers", "skool.com"):
                    self.assertNotIn(word, text, name)


if __name__ == "__main__":
    unittest.main()
