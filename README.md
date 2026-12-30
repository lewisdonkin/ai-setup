# AI Setup

You know when you give AI a job and then have no idea what it's doing? AI Setup shows you, and makes it follow your folders.

- **It shows the step.** When a reply ends you see a line like this one. It comes from the pages the AI really opened, not from what it says.

  `Step: my-ai > weekly-email > 02_write · Skills: humanizer`

- **It reads before it writes.** The AI can't edit a file until it has opened the instructions for that folder.
- **It saves where it's up to.** If the AI changed something and didn't update the status, it's reminded once.
- **It sets up the folders with you.** Say "get started", answer a few questions, and one of your own jobs becomes a set of numbered steps.

## Install

In Claude Code:

```
/plugin marketplace add lewisdonkin/ai-setup
/plugin install ai-setup@ai-setup
```

Start a new chat and say:

```
Get started with AI Setup
```

It needs Python 3 on your computer.

## What's inside

| Part | What it does |
|---|---|
| `hooks/ai_setup.py` | the step line, reading first, and the save reminder |
| `skills/get-started` | asks about your job and copies in the starter folder |
| `skills/icm-architect` | lays out folders for a job, by Jake Van Clief |

## What it can't do

- It only covers folders that have an `AGENTS.md` and a `CONTEXT.md` at the top.
- It doesn't stop a file being changed by a shell command.
- It can't tell whether the work is any good. Each step has a check for that.

Nothing you do is sent anywhere. It keeps a small note of which pages each chat opened in your computer's temporary folder.

## Credit

The folder method is the Interpretable Context Methodology, by Jake Van Clief and David McDermott: [the paper](https://arxiv.org/abs/2603.16021). [ICM Architect](https://github.com/RinDig/icm-architect) is Jake Van Clief's, included unchanged under its MIT licence.

AI Setup is by Lewis Donkin, under the MIT licence.
