"""Real Deep Agents runtime with an offline scripted tool-calling model."""
import json
from deepagents import create_deep_agent
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult


class Reader(BaseChatModel):
    @property
    def _llm_type(self):
        return "scripted-reader"

    def bind_tools(self, tools, **kwargs):
        return self

    def _generate(self, messages, **kwargs):
        if isinstance(messages[-1], ToolMessage):
            response = AIMessage(content="Inspection complete")
        else:
            response = AIMessage(content="", tool_calls=[
                dict(name="inspect_event", args={}, id="inspection")])
        return ChatResult(generations=[ChatGeneration(message=response)])


def inspect(read):
    def inspect_event() -> str:
        """Read current event eligibility and permitted evidence only."""
        return json.dumps(read(), ensure_ascii=False)

    agent = create_deep_agent(model=Reader(), tools=[inspect_event])
    result = agent.invoke({"messages": [("user", "Inspect this founder event.")]})
    return json.loads(next(m.content for m in result["messages"]
                           if isinstance(m, ToolMessage) and m.name == "inspect_event"))
