---
name: get-started
description: Set up a folder that any AI can work from, with rules, a page about the person, and one repeating job split into numbered steps. Use when someone says "get started", "set up my folders", "set me up like this", or has just installed AI Setup.
---

# Get started

Give the person a working folder with one of their own jobs in it. Keep it small: one job, only the steps they really do.

## 1. Ask, one question at a time

1. What's one job you do with AI over and over?
2. Walk me through it once, start to finish. Where do you stop and check something?
3. What stays the same every time, such as your style or your rules?
4. Where should the folder go? Suggest `my-ai` in their Documents folder, or the current folder if they're already in a project.

Skip anything they've already told you.

## 2. Copy the starter

Copy everything in `starter/`, beside this file, to the place they chose. If that folder already exists and isn't empty, stop and ask. Never write over their files.

Then open the copy's `AGENTS.md`, `CONTEXT.md` and `weekly-email/CONTEXT.md` with its three steps, so you know its shape.

## 3. Make it theirs

1. Load the `icm-architect` skill and follow its Build mode, using their answers.
2. Rename the example job, `weekly-email`, and its steps to match their job. Each place they stop to check something ends a step. If their job is a weekly email, keep it and change the words.
3. Fill in `_shared/about-me.md` from what they said. Leave out what they didn't say. Never guess.
4. Add their own rules to `_shared/rules.md`, in their words.
5. Update the tables in `AGENTS.md`, `CONTEXT.md` and the job's `CONTEXT.md`.

## 4. Check it

- Run `python3 -I _tools/links.py` from the new folder. If Python isn't there, open each link by hand.
- Nothing from the example is left, unless they kept it.
- Every step says what it reads, what it makes and how it's checked.

## 5. Show them

Show the folder as a short list. Give them the exact words to start their first run, such as "Start this week's email", and tell them the step line appears when a reply ends.
