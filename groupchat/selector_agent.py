from autogen_agentchat.messages import ToolCallSummaryMessage, BaseAgentEvent, BaseChatMessage
from typing import Sequence, List

def selector_func(messages: Sequence[BaseAgentEvent | BaseChatMessage], summary_agent) -> str | None:
    last_msg = messages[-1]
    if isinstance(last_msg, ToolCallSummaryMessage):
        for tool_call in last_msg.tool_calls:
            if tool_call.name == "scan_osmedeus":
                return [summary_agent]