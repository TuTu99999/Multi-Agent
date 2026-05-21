from autogen_agentchat.teams import SelectorGroupChat
from autogen_agentchat.conditions import TextMentionTermination
from model_client import model_client


from autogen_agentchat.messages import ToolCallSummaryMessage, BaseAgentEvent, BaseChatMessage
from typing import Sequence, List

def selector_func(messages: Sequence[BaseAgentEvent | BaseChatMessage]) -> str | None:
    last_msg = messages[-1]
    if isinstance(last_msg, ToolCallSummaryMessage):
        for tool_call in last_msg.tool_calls:
            if tool_call.name == "scan_osmedeus":
                return "summary_agent"

termination = TextMentionTermination("APPROVE")

def create_group1(planner, research, summary) -> SelectorGroupChat:
    return SelectorGroupChat(
        [planner,research,summary],
        model_client = model_client,
        termination_condition=termination,
        allow_repeated_speaker= True,
        selector_func=selector_func
    )