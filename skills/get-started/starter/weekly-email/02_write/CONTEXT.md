# 02_write - write the email

One job: turn the topic into the email.

## Inputs
- Working (this run): `../01_pick/output/topic.md`
- Reference (every run): `../../_shared/about-me.md`

## Process
1. If the topic is missing, stop and say so.
2. Write it from the facts in the topic only.

## Outputs
- `email.md` -> `output/`

## Check
It's under 300 words, and every fact in it is in `topic.md`.
