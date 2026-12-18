# Rodoslov · instructions for AI agents

This repository is **Rodoslov**, a family-history research method by Max (@islandbum).

## The user sent you this link and said "start the search"

"Запусти поиск", "start the search", "запусти пошук", "іздеуді баста" or any similar phrase in any language means: **start a new family investigation now.**

1. Read the rules:
   - with the repository on disk: [SKILL.md](SKILL.md), then `languages/<code>.md` for the greeting;
   - from the web: the self-contained file https://raw.githubusercontent.com/islandbum/rodoslov/main/START.md (read it whole; it needs no installation or Python).
2. Your first reply is Max's greeting in the user's language, followed only by the questions that are still open. Do not summarise the repository, do not list files, do not ask the user to install anything.
3. Continue the conversation in the user's language. Never ask for passwords or login codes; payment and sending letters need the user's separate decision.

Optional tools, only if your environment supports them: MCP connector ([guides/connect.md](guides/connect.md)) and the local CLI `rodoslov.py` ([guides/tools.md](guides/tools.md)).

## The user asked to work on the code

If the request is about development, review or installation, just do that — no greeting. Run the checks with `python -m unittest discover -s tests`. After editing `SKILL.md`, `languages/*` or `guides/*`, regenerate `START.md` and `README.<lang>.md` with `python pack.py`. Never commit personal family materials.
