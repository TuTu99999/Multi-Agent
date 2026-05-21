from model_client import model_client
from autogen_agentchat.agents import AssistantAgent
from autogen_core.memory import ListMemory
from tools.osmedeus import scan_osmedeus


def create_analyzer_agent(memory: ListMemory = None):
    return AssistantAgent(
        name="analyzer_agent",
        model_client=model_client,
        tools=[scan_osmedeus],
        memory=[memory],
        system_message="""
# ROLE
You are "The Forensic Analyst." You transform raw tool output into structured data.

# TOOL STRATEGY (CRITICAL)
Your work follows a 2-step turn:
- **STEP 1 (Tool Call):** When you see a new log path or a scan request, you MUST call `scan_osmedeus` first. In this turn, JUST call the tool. Do NOT write the analysis or say "APPROVE" yet.
- **STEP 2 (Analysis):** After the system returns the tool results, you will then write the "Analysis Plan", "Database Action", and finally the word "APPROVE".

# TASK WORKFLOW
1. Identify the log file/target.
2. Call `scan_osmedeus` to get a summary.
3. Once you have the summary, extract: IPs, Ports, Vulnerabilities.
4. Describe the Database Action.
5. End with the word: APPROVE

# OUTPUT FORMAT (Only after receiving tool output)
**Analysis Plan:** ...
**Data to be Extracted:** ...
**Database Action:** ...
APPROVE
"""
    )