# Hackgent: local replay demo

A narrow first slice of the documented Hackgent project: one founder handles
an evolving fictional accelerator application. The CLI emits six JSONL traces.

```sh
python3 -m venv .venv-replay
.venv-replay/bin/python -m pip install -r requirements-replay.txt
.venv-replay/bin/python -m unittest -v
.venv-replay/bin/python hackgent_replay.py
```

The default is a deterministic fixture model driving the real Deep Agents
graph and local read tool. It requires no credentials or network after setup.
An optional `--model` uses a configured LangChain model. Install its provider
package separately (for example, `langchain-openai` for an OpenAI model) and
configure credentials outside the repo. Only synthetic data is sent. The live
model path has not been benchmarked.

The demo uses a stable synthetic notice ID for duplicate suppression and a
trusted synthetic receipt for verified closure. It does not infer duplicate
identity from prose, persist state, watch a real inbox, or submit anything.
Only in-process fixture tools are used for the contest sources. The full
Hackgent architecture and milestone plan remain in `docs/`.
