# ProofPost | Evidence-led marketing for a solo founder

**Post the proof. Skip the noise.** New evidence arrives. ProofPost checks whether it's public, attributable, fresh for the chosen audience, and worth reviewing. It prepares one LinkedIn draft with its source, not a campaign of filler. No social account, inbox, or send/publish integration is included.

## Run

    python3 -m venv .venv
    .venv/bin/python -m pip install -r requirements.txt
    .venv/bin/python -m unittest -v
    .venv/bin/python proofpost.py --demo --trace evidence/fixture.jsonl --html evidence/fixture.html

Open the generated HTML locally for the review timeline. Add --local-port 18081 to use an already running llama.cpp Qwen server at 127.0.0.1, with model alias hackgent-local. Fixture mode is deterministic; live mode does not silently fall back. Add --db PATH for durable duplicate suppression and draft review across invocations. Use separate paths for inputs, DB and outputs.

## Input contract

Use --catalog PATH for manually verified public fact records and --events PATH for a UTF-8 JSONL file of operator-trusted events. The default fixtures use SuperJar's public website as fact evidence; event timing, private events and withdrawals are synthetic. Only super-jar.com is allowed by this MVP. Profile settings choose schools/builders and Korean/English. A later profile change or withdrawal invalidates affected drafts. Explicit review uses a concrete draft ID, except for the synthetic replay helper (--demo). Approval produces a local copy only.

## What the agent does

Deep Agents calls a scoped read-only tool with a single eligible public brief. Qwen can select only a permitted editorial angle; selected fact, source and deterministic phrasing are bound by code. Private and unsupported events never reach that tool. Model rejection produces a manual-review result, not a new post. No general web scraping, automatic source fact extraction, analytics, or publication is claimed. See docs/decision.md and docs/demo.md.
