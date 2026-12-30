"""AI Setup's one hook file. It does three things.

1. Folders first. A workspace is a folder with an AGENTS.md and a CONTEXT.md at its top. A change to a file in it is
   refused, naming what to open, until the chat has opened every CONTEXT.md from the top down to that file's folder.
2. The step line. "Step: my-workspace > newsletter > 02_write · Skills: humanizer" is shown when a reply ends. It comes
   from the pages and skills that were really opened, never from what the AI says.
3. The save check. A chat that changed something in a workspace, but no CONTEXT.md, is asked once to save where it's up to.

What was opened is kept per chat in <temp folder>/ai-setup/. Nothing is sent anywhere.

What it can't do: hold back a file changed by a shell command, or judge whether the work is any good. If the hook itself
breaks, it lets the change through. Standard library only."""
import json
import os
import re
import shlex
import sys
import tempfile

MAPS = ("AGENTS.md", "CONTEXT.md")
CHANGES = ("Edit", "Write", "MultiEdit", "NotebookEdit")
READERS = {"cat", "head", "tail", "less", "more", "bat", "nl"}
SKILL_FILE = re.compile(r"/skills/([^/]+)/SKILL\.md$")
START = """AI Setup is on. In a folder that has an AGENTS.md and a CONTEXT.md, those files say how the work is done.
- Start at AGENTS.md, then CONTEXT.md, then the CONTEXT.md of the step being worked on.
- The step's CONTEXT.md says what to read, which skills to load, what to make and how it is checked.
- A file can't be changed until every CONTEXT.md from the top down to its folder has been opened.
- When a step is finished, update the status line in its CONTEXT.md.
- AI Setup shows the person the step line by itself, so don't write one."""


def real(path):
    return os.path.realpath(path).replace(os.sep, "/")


def note_path(session):
    folder = os.path.join(tempfile.gettempdir(), "ai-setup")
    os.makedirs(folder, mode=0o700, exist_ok=True)
    return os.path.join(folder, re.sub(r"[^A-Za-z0-9_-]", "_", session or "none") + ".json")


def load(session):
    fresh = {"opened": [], "skills": [], "step": "", "changed": False, "saved": False}
    try:
        with open(note_path(session), encoding="utf-8") as f:
            return dict(fresh, **json.load(f))
    except (OSError, ValueError):
        return fresh


def store(session, notes):
    path = note_path(session)
    spare = "%s.%d" % (path, os.getpid())
    with open(spare, "w", encoding="utf-8") as f:
        json.dump(notes, f)
    os.replace(spare, path)


def workspace(path):
    """The nearest folder above path with both an AGENTS.md and a CONTEXT.md, or None."""
    d = os.path.dirname(real(path))
    while True:
        if all(os.path.isfile(d + "/" + m) for m in MAPS):
            return d
        if os.path.dirname(d) == d:
            return None
        d = os.path.dirname(d)


def needed(path):
    """The pages to open before path changes: AGENTS.md, then each CONTEXT.md down to its folder."""
    path, top = real(path), workspace(path)
    if not top:
        return []
    pages, d = [top + "/AGENTS.md"], top
    for part in [""] + path[len(top) + 1:].split("/")[:-1]:
        d = d + "/" + part if part else d
        pages.append(d + "/CONTEXT.md")
    return [p for p in pages if p != path and os.path.isfile(p)]


def shell_pages(command, cwd):
    """The maps and skills that a shell command prints in full view, following its cd."""
    found, here, program = [], cwd, ""
    lexer = shlex.shlex(command.replace("\n", " ; "), posix=True, punctuation_chars=";&|()<>")
    lexer.whitespace_split, lexer.commenters = True, ""
    try:
        words = list(lexer)
    except ValueError:
        return []
    for w in words:
        if all(c in ";&|()<>" for c in w):
            program = ""
        elif not program:
            program = os.path.basename(w)
        elif program == "cd":
            here = os.path.join(here, os.path.expanduser(w))
        elif program in READERS and os.path.basename(w) in MAPS + ("SKILL.md",):
            found.append(os.path.join(here, os.path.expanduser(w)))
    return found


def was_printed(path, response):
    """True when a shell command's output really holds the whole page."""
    out = str(response.get("stdout", "")) if isinstance(response, dict) else str(response or "")
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            text = f.read().strip()
    except OSError:
        return False
    return bool(text) and text in out


def add(items, item):
    if item not in items:
        items.append(item)


def note_opened(notes, path):
    path = real(path)
    skill = SKILL_FILE.search(path)
    if skill:
        add(notes["skills"], skill.group(1))
    elif os.path.basename(path) in MAPS:
        add(notes["opened"], path)
        top = workspace(path)
        if top and path.endswith("/CONTEXT.md"):
            inside = [p for p in path[len(top) + 1:].split("/")[:-1] if p != "stages"]
            step = " > ".join([os.path.basename(top)] + inside)
            if step != notes["step"]:
                notes["step"], notes["skills"] = step, []


def line(notes):
    return "Step: %s · Skills: %s" % (notes["step"] or "no folder opened", ", ".join(notes["skills"]) or "none")


def main():
    try:
        event = json.load(sys.stdin)
        session, kind = str(event.get("session_id") or ""), event.get("hook_event_name")
        tool, given = str(event.get("tool_name") or ""), event.get("tool_input") or {}
        cwd = event.get("cwd") or os.getcwd()
        notes = load(session)
        target = given.get("file_path") or given.get("notebook_path")
        target = os.path.join(cwd, target) if target else ""

        if kind == "SessionStart":
            if event.get("source") in ("compact", "clear"):  # the chat no longer holds the pages' words
                notes["opened"] = []
                store(session, notes)
            print(START)
        elif kind == "PreToolUse" and target:
            missing = [p for p in needed(target) if p not in notes["opened"]]
            if missing:
                sys.stderr.write("AI Setup: changing %s waits until this chat has read the folder's own instructions. "
                                 "Open these in full, then try again:\n%s\n" % (target, "\n".join(missing)))
                return 2
        elif kind == "PostToolUse":
            if tool == "Skill" and given.get("skill"):
                add(notes["skills"], str(given["skill"]).split(":")[-1])
            elif tool == "Read" and target:
                note_opened(notes, target)
            elif tool == "Bash":
                for page in shell_pages(str(given.get("command", "")), cwd):
                    if was_printed(page, event.get("tool_response")):
                        note_opened(notes, page)
            elif tool in CHANGES and target:
                if tool == "Write" and os.path.basename(target) in MAPS:  # it wrote the page, so it knows the page
                    note_opened(notes, target)
                if workspace(target):
                    notes["changed"] = True
                    notes["saved"] = notes["saved"] or os.path.basename(target) == "CONTEXT.md"
            store(session, notes)
        elif kind == "Stop":
            owed = notes["changed"] and not notes["saved"] and not event.get("stop_hook_active")
            notes["changed"] = notes["saved"] = False
            store(session, notes)
            if owed:
                print(json.dumps({"decision": "block", "reason":
                                  "AI Setup: before you finish, update the status line in this step's CONTEXT.md so the "
                                  "next chat can carry on from the files alone. If the work is still going, or there is "
                                  "nothing to save, carry on: this is asked once."}))
            elif notes["step"] or notes["skills"]:
                print(json.dumps({"systemMessage": line(notes)}))
    except Exception:  # noqa: BLE001 - a broken hook never stops the chat
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
