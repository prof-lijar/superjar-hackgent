# Hackgent

Hackgent helps a hackathon participant keep an application on track when the
organizer changes the rules. This prototype reads a fictional accelerator
brief and attachment inventory, drafts a cited checklist, and updates it when
the deadline or evidence requirements change. Approval for an old draft no
longer applies after a correction.

## Quick start

Requires Python 3.11 or newer. The replay was tested on an ARM64 Raspberry Pi
with Python 3.13. Installation downloads dependencies; the default demo
needs no network, API key, or account connection after installation.

```sh
python3 -m venv .venv-replay
.venv-replay/bin/python -m pip install -r requirements-replay.txt
.venv-replay/bin/python -m unittest -v
.venv-replay/bin/python hackgent_replay.py
```

The default command prints six JSONL (one JSON object per line) traces:
new request, duplicate, correction, stale approval, verified closure, and a
Korean-to-English comparison.

## Replay an event file

```sh
.venv-replay/bin/python hackgent_replay.py --events sample-events.jsonl
```

The sample includes an out-of-order notice and a receipt for the wrong
revision. The former stays quiet; the latter cannot close the case. Switch
the reply language with `--language en` (the default is Korean).

| Event | Example or required fields |
| --- | --- |
| Notice | `{"kind":"notice","case_id":"demo-call","revision":1}` |
| Reminder | `{"kind":"reminder","case_id":"demo-call"}` |
| Approval | `kind`, `case_id`, and the exact `token` returned as `approval_token` |
| Receipt | `kind`, `case_id`, `revision`, and `receipt_id` |

The built-in source tool supports revisions 1 and 2. The fictional portal
receipt is `receipt-01` for `demo-call`; it must match the active revision.
Use only trusted synthetic inputs. Nothing is sent, and the demo has no
connection to a real portal.

## Resume after a restart

Run these as separate processes. The first produces `new`; the second
produces `duplicate` instead of drafting again.

```sh
mkdir -p .hackgent
printf '%s\n' '{"kind":"notice","case_id":"resume-demo","revision":1}' |
  .venv-replay/bin/python hackgent_replay.py --events - --state-db .hackgent/demo.sqlite3
printf '%s\n' '{"kind":"notice","case_id":"resume-demo","revision":1}' |
  .venv-replay/bin/python hackgent_replay.py --events - --state-db .hackgent/demo.sqlite3
```

The database stores current drafts, revisions, approvals, and closure state
one event at a time. It is not an audit log; capture stdout if you want a
trace file. Omit `--state-db` for an in-memory run. Use a fresh database when
changing the language or model, or to reset the demo.

## How it works

- `hackgent_replay.py` invokes LangChain Deep Agents over a local source-reading
  tool and checks the draft's facts against the fixture.
- `replay_events.py` handles decisions in ordinary Python: case and revision
  matching, approval bound to the exact draft, and verified closure.
- `replay_store.py` stores state in SQLite across CLI processes. The state update
  commits before the event's result is printed.
- `test_*.py` covers the tool workflow, out-of-order input, stale or cross-case
  approvals, receipt validation, and restarts.

The default is a **scripted fixture model running a real Deep Agents graph**.
It is not a benchmark of an LLM's judgment. To try a configured model, install
the matching LangChain provider separately (for example, `langchain-openai`),
configure credentials outside the repo, and pass `--model` with its model ID.
That path can send the synthetic inputs to the provider and is not verified
by the offline tests.

## Scope and roadmap

The prototype does not watch an inbox, infer duplicates from prose, accept
real receipts, or submit applications. Start with the reproducible CLI demo;
then verify one configured model and package evidence for the judges.
The wider product plan is in the [proposal](docs/PROJECT_PROPOSAL.md),
[PRD](docs/PRD.md), and [implementation plan](docs/IMPLEMENTATION_PLAN.md).

## File-backed briefs and the Raspberry Pi demo

Run the file-backed demo with the same Python environment used for the replay tests:

    python file_brief.py examples/fresh-brief

This defaults to the scripted fixture. For live inference, start a llama.cpp server on loopback with alias hackgent-local, then run:

    python file_brief.py examples/fresh-brief --local-port 18081

The file-backed runner reads brief-v1.txt, brief-v2.txt, and inventory.txt from the selected directory. It supports structured plain text only. The model drafts the checklist; the program checks the facts, attaches source-line citations, and enforces approval and receipt rules. There is no inbox or submission connection.

See [the technical write-up](docs/hackgent-writeup.md) and [the demo notes](docs/hackgent-demo-notes.md) for the live configuration, test evidence, and limitations.
