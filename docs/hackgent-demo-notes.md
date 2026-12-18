# HackGent: demo and technical notes (draft)

## Problem
A reminder can tell you a deadline. It cannot tell you whether a corrected brief made your already-prepared submission incomplete. HackGent reads the current brief and your attachment inventory, then gives you an evidence-backed checklist for review.

## Show this in under three minutes
- 0:00–0:25: Show the fictional Civic Access Sprint brief and local inventory. Ask: “What do I still need before I can submit?”
- 0:25–1:05: Run the local-model replay. Show that the map is present but a consent plan is missing. Point to the exact source lines.
- 1:05–1:45: Show the correction: Jan 8 at 17:00 becomes Jan 10 at 12:00, and the missing item becomes an anonymization note. Keep the old review token on screen and show its rejection.
- 1:45–2:20: Show the duplicate notice being ignored and the application staying open without a verified receipt. Explain that the replay never actually submits anything.
- 2:20–2:45: Show the Raspberry Pi + Qwen runtime and the trace file. End with: “HackGent tells me what changed and why; I keep the final decision.”

## Reproduce on the Pi
Run the tests using the project virtual environment. With llama.cpp serving the Qwen model on loopback port 18081 under alias hackgent-local, run:

    .venv-replay/bin/python file_brief.py examples/fresh-brief --local-port 18081

Omitting --local-port selects the scripted, offline fixture, not live inference. The supplied competition brief and inventory are synthetic. The live demo reads structured plain text from a designated folder, not email, PDF attachments, or a submission portal.

## Architecture and limits
Deep Agents runs the read-sources tool and calls the local model to draft the checklist. Python checks the deadline and attachment facts against the selected files and attaches citations directly from the lines read. The replay engine, not the language model, controls duplicate, revision, approval, and receipt decisions. Two new/revised checklists and four deterministic gate outcomes are six event records in one replay, not six separate model calls or six independent evaluations. Broader evaluations should vary the input documents and attempt failure cases.

## Before submission
Package a reproducible pinned commit and fixture setup; separate model availability from fixture mode. Export the event evidence and verify the organizer's exact trace coverage requirements. Record and review the demo, then finalize the explanation and disclose the use of AI, sample data, and the difference between verified facts and generated prose. Nothing is submitted by this workflow.
