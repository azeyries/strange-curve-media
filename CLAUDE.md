# Working on this repository

Publishing runs from `main` twice a day, so a broken `main` means no posts. This repository is public: never commit keys.

## Code changes: the smallest complete change

For code only. Scripts, facts, sources and captions follow `agent/DAILY_EDITOR.md` and are never shortened by these rules.

1. Read the code you will touch and grep every caller first. Fix the cause once, in the shared code.
2. Reuse what is here, then the standard library, then an installed package. Add a package only if there is no short way without it.
3. No options, wrappers or "for later" code nobody asked for. Deleting beats adding.
4. Finish the change: callers, tests and docs it breaks are part of it.
5. New logic gets one small test. Run `python -m pytest -q tests` and `python -m pipeline.validate` before pushing.
6. Never cut: the checks in `pipeline/qc.py`, licence checks, the daily post cap, error handling, security.
7. End by saying what you skipped or did not check.

Adapted from [Ponytail](https://github.com/DietrichGebert/ponytail) (MIT, Copyright (c) 2026 DietrichGebert).

## YouTube skills

`.claude/skills/yt-*` are 11 skills from [youtube-agent-skill](https://github.com/jakeschincariol/youtube-agent-skill)
(MIT, commit a2feb21). Only the path of the voice file was changed. `agent/VOICE.md` and the daily editor's fact,
pronunciation and proofreading rules win over them.

## Before installing any skill, plugin or MCP server

1. Find the official source. Lookalike repositories are common.
2. Scan only the folder that would be installed:
   `uv tool install --python 3.13 skillspector==2.14.0 && skillspector scan <folder> --no-llm`
3. Read every CRITICAL and HIGH line it lists. The score alone is not a verdict: it marks harmless test files as
   critical, and a clean score does not prove a tool is safe.
4. Nothing paid, and no new account or terms without the owner's yes.
