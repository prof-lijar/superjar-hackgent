"""One local competition workflow; no inbox, browser, or submission integration."""
import argparse
import hashlib
import json
import os

from replay_events import ReplayEngine
from replay_store import persistent_replay

from deepagents import create_deep_agent
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult

BRIEFS = {
    1: {"deadline": "2026-12-22T18:00:00+09:00",
        "required": ["poc-summary", "payment-receipt"], "redacted_receipt": False},
    2: {"deadline": "2026-12-23T12:00:00+09:00",
        "required": ["poc-summary", "payment-receipt"], "redacted_receipt": True},
}
INVENTORY = ["poc-summary"]


def payload(brief, inventory, language, revision):
    missing = [item for item in brief["required"] if item not in inventory]
    receipt = " (redacted copy accepted)" if brief["redacted_receipt"] else ""
    reply = ("PoC summary ready; payment receipt still needed" + receipt + "."
             if language == "en" else
             "\ud30c\uc77c\ub7ff \uc694\uc57d\uc740 \uc900\ube44\ub418\uc5c8\uc73c\uba70, \uacb0\uc81c \uc99d\ube59\uc774 \ud544\uc694\ud569\ub2c8\ub2e4."
             + (" \uac00\ub9bc \ucc98\ub9ac\ub41c \uc99d\ube59\ub3c4 \uc81c\ucd9c\ud560 \uc218 \uc788\uc2b5\ub2c8\ub2e4." if receipt else ""))
    return {**brief, "missing": missing, "reply": reply, "language": language,
            "sources": [f"brief-v{revision}", "attachment-inventory"]}


class FixtureModel(BaseChatModel):
    """Scripted chat model for a reproducible, genuinely executed Deep Agents graph."""

    @property
    def _llm_type(self):
        return "hackgent-fixture"

    def bind_tools(self, tools, **kwargs):
        return self

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        documents = [json.loads(m.content) for m in messages if isinstance(m, ToolMessage)]
        if not documents:
            request = json.loads(messages[-1].content)
            msg = AIMessage(content="", tool_calls=[{"name": "read_fixture",
                "args": {"revision": request["revision"]}, "id": "read-brief"}])
        else:
            doc = documents[-1]
            msg = AIMessage(content=json.dumps(payload(doc["brief"], doc["inventory"],
                                                        doc["language"], doc["revision"])))
        return ChatResult(generations=[ChatGeneration(message=msg)])


def prepare(model, revision, language):
    reads = []

    def read_fixture(revision: int) -> str:
        """Read a version of the synthetic contest brief and its sample attachment inventory."""
        if revision not in BRIEFS:
            raise ValueError("Unknown fixture revision")
        reads.append(revision)
        return json.dumps({"revision": revision, "brief": BRIEFS[revision],
                           "inventory": INVENTORY, "language": language})

    agent = create_deep_agent(model=model, tools=[read_fixture], system_prompt=(
        "You prepare an application checklist from fictional documents. Use read_fixture "
        "for the requested revision. Return only a JSON object, with keys deadline, required, "
        "redacted_receipt, missing, reply, language, sources. Sources must be brief-vN and "
        "attachment-inventory. Keep the deadline unchanged, identify missing attachments and "
        "draft a short reply in the requested language. Never submit or send anything."))
    result = agent.invoke({"messages": [{"role": "user", "content": json.dumps(
        {"revision": revision, "language": language})}]}, config={"recursion_limit": 20})
    if revision not in reads:
        raise ValueError("No source read for requested revision")
    answer = result["messages"][-1].content
    if not isinstance(answer, str):
        raise ValueError("Expected a text JSON response")
    card = json.loads(answer.removeprefix("```json").removesuffix("```").strip())
    expected = payload(BRIEFS[revision], INVENTORY, language, revision)
    fields = set(expected) - {"reply"}
    if any(card.get(k) != expected[k] for k in fields):
        raise ValueError("Draft did not match verified fixture facts")
    if not isinstance(card.get("reply"), str) or not card["reply"].strip():
        raise ValueError("Draft reply is blank")
    return card, [f"brief-v{r}" for r in reads] + ["attachment-inventory"]


def engine_for(model, language="ko"):
    return ReplayEngine(lambda revision, lang: prepare(model, revision, lang),
                        approval_token, verify_receipt, language)


def replay(model):
    engine = engine_for(model)
    case_id = "demo-call"

    def apply(kind, **kwargs):
        return engine.apply({"kind": kind, "case_id": case_id, **kwargs})

    first = apply("notice", revision=1)
    yield {"case": "new", **first}
    yield {"case": "duplicate", **apply("notice", revision=1)}
    yield {"case": "correction", **apply("notice", revision=2)}
    yield {"case": "stale-approval", **apply("approval", token=first["approval_token"])}
    before = apply("reminder")["closed"]
    receipt = apply("receipt", receipt_id="receipt-01", revision=2)
    yield {"case": "receipt-and-old-reminder", "closed_without_receipt": before,
           **apply("reminder"), "receipt_decision": receipt["decision"]}
    event = {"kind": "notice", "case_id": case_id, "revision": 1}
    yield {"case": "language", **engine_for(model, "en").apply(event)}


def verify_receipt(case_id, receipt_id, revision, active_revision):
    return (case_id, receipt_id) == ("demo-call", "receipt-01") and revision == active_revision


def approval_token(revision, draft):
    raw = json.dumps([revision, draft], sort_keys=True, ensure_ascii=False).encode()
    return hashlib.sha256(raw).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", help="Optional installed LangChain model ID (synthetic data only)")
    parser.add_argument("--events", type=argparse.FileType("r"),
                        help="Read trusted synthetic events in JSONL instead of the built-in demo")
    parser.add_argument("--language", choices=("ko", "en"), default="ko")
    parser.add_argument("--state-db", help="SQLite file for resuming a synthetic event stream")
    options = parser.parse_args()
    if options.state_db and not options.events:
        parser.error("--state-db requires --events")
    # Keep this standalone demo from exporting traces via an inherited setting.
    os.environ["LANGSMITH_TRACING"] = "false"
    os.environ["LANGCHAIN_TRACING_V2"] = "false"
    mode = "configured-model" if options.model else "fixture-model"
    model = options.model or FixtureModel()
    if options.events:
        engine = engine_for(model, options.language)
        events = (json.loads(line) for line in options.events if line.strip())
        if options.state_db:
            traces = persistent_replay(options.state_db, engine, events,
                                       profile={"language": options.language,
                                                "model": options.model or "fixture"})
        else:
            traces = (engine.apply(event) for event in events)
    else:
        traces = replay(model)
    for trace in traces:
        print(json.dumps({"model_mode": mode, **trace}, ensure_ascii=False))


if __name__ == "__main__":
    main()
