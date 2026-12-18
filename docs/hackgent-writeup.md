# HackGent | A personal agent that knows when an approval has gone stale

## 1. The problem
Applicants track the same opportunity across announcement text, corrections, file lists and receipts. A static reminder can still be on time while its checklist is wrong. The risk is acting on yesterday's requirements after the organizer changes them.

## 2. The decision HackGent helps with
The user asks what is still needed and where that answer came from. HackGent drafts a checklist for the active revision. The user can inspect the deadline, required vs. available documents, and exact lines cited. A changed revision makes prior approval ineligible, and lack of a verified receipt leaves the case open. Nothing here sends or submits an application.

## 3. Demo: Civic Access Sprint (fictional)
The first brief says January 8 at 17:00 KST and calls for a map and consent plan. The inventory has the map. The corrected brief says January 10 at 12:00 KST and replaces the consent plan with an anonymization note. HackGent changes both displayed facts, credits the corresponding lines, ignores a duplicate notice, rejects approval of the old draft, and leaves the case open despite an unverified receipt. The captured replay is a live run on Raspberry Pi 5; all documents and events are synthetic.

## 4. What the model does and does not do
LangChain Deep Agents runs the read-only source tool and the model draft step. The runner selects the brief revision and reads only the selected directory. The live adapter calls Qwen2.5-1.5B-Instruct through a llama.cpp server on loopback. Python independently validates the deadline and attachment sets parsed from the source, then binds citations directly to the actual source lines. On our first run the model supplied incorrect citation IDs; that draft was rejected, and we moved citation assignment out of model output. Generated prose still needs human review and is not a receipt. Approval and receipt rules are enforced by deterministic code, not the model. The project also has a separate scripted replay to test without model weights.

## 5. Reproduce the evidence
From the repository root, after setting up the README environment, run ".venv-replay/bin/python -m unittest -q". Fixture mode runs with ".venv-replay/bin/python file_brief.py examples/fresh-brief". For the Pi live run, serve Qwen2.5-1.5B-Instruct GGUF (Q4_K_M) with llama.cpp release b13435 at 127.0.0.1:18081 and model alias hackgent-local, then append "--local-port 18081" to that command. Local artifacts: six replay events (two model-drafted checklists and four rule decisions), an Asciinema cast of a separate real replay, and five independent live evaluation records. The cast records terminal output, not model internals.

## 6. Limitations and disclosure
The prototype handles a deliberately small structured plain-text format, not arbitrary PDFs, mail, or portal content. The Pi evaluation uses a small, synthetic case set and is not a claim of open-domain accuracy or performance. Backend files or prompt contents should not be exported automatically. Generative AI was used during development and for live checklist drafting; the source checks and human-approval rules are ordinary code. No participant documents, private accounts, or submission receipts are included.

## 7. Pi evaluation
16 automated tests passed. The independent live checks passed 1 of 5. The table records rejected outputs as failures, not fixture fallbacks.

| Case | Expected missing | Outcome | Seconds |
|---|---|---|---:|
| education | accessibility-check | rejected: ValueError: Checklist facts failed source validation | 20.45 |
| robotics | demo-outline | rejected: ValueError: Checklist facts failed source validation | 19.4 |
| startup | founder-video | rejected: ValueError: Checklist facts failed source validation | 14.83 |
| research | None | rejected: ValueError: Checklist facts failed source validation | 17.09 |
| community | venue-plan, volunteer-roster | passed | 16.8 |
Terminal recording duration: 24.7 seconds (Asciinema v2).
