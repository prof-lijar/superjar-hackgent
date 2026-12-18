# JarSignal | SuperJar founder desk

One LinkedIn draft per public story per session. A solo founder can review evidence when it arrives, switch audience, or let a draft expire. Silence is visible in the audit replay only.

## Free local run

From the extracted root with Python 3.11+, no install or keys required.

```sh
python3 -m unittest discover -s tests -v
python3 -m founder_marketing demo
python3 -m founder_marketing review --profile teacher
```

Demo replaces evidence/demo.jsonl. Review starts a fresh fixture session. Use edge for English builders or teacher for Korean educators. Enter skips. APPROVE writes the displayed text to a SHA-256 named .txt in the working directory, refusing overwrite. No account integration. Previously exported files stay under founder control.

## Deep Agents replay

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m founder_marketing deep
```

Installation requires packages. Replay needs no provider. In the supplied environment use `~/superjar-hackgent/.venv-replay/bin/python -m founder_marketing deep`. This replaces evidence/deep.jsonl. Direct requirements are pinned, transitive packages are resolver-selected.

graph.py runs create_deep_agent for each notice. A scripted chat model calls inspect_event and stops. The actual ToolMessage supplies the decision state. Desk checks it against a new snapshot before acting. Only the scripted reader is supported. Framework defaults may expose additional tools which this script never calls. Demo and review use direct Python inspection. No live model or web verification.

## Evidence contract

COPY in founder_marketing/__init__.py maps two approved source excerpts from the brief at https://super-jar.com/ko to original editorial templates. campus covers eight student projects and edge deployment in the completed Jeonju Vision University PoC. lesson covers the fractions activity and formative questions in the Studio demonstration. Verification flags simulate editorial review. Event keys are opaque, stable and non-sensitive. All timing, private placeholders and profiles in __main__.py are synthetic. Day means observation day, unrelated to the actual PoC date.

Feed revisions under the same key. Desk.notice advances time and refreshes drafts. Call refresh after preference changes. Approval refreshes again, checking current visibility, verification, audience, text and age. IDs track issuance within a session, not authentication. The trusted caller supplies time and events. No background polling or durable deduplication. Logs preserve earlier public copy even after simulated withdrawal. Never feed secrets. See submission/demo.md for judging notes.
