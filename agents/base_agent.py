import json
import logging
from abc import ABC, abstractmethod
from llm_utils import call_llm


class BaseAgent(ABC):
    """Abstract base class for all agents."""

    name: str = "BaseAgent"
    role: str = "Generic Agent"

    def __init__(self):
        self.logger = logging.getLogger(f"warroom.agent.{self.name}")
        self.tool_calls_log: list[dict] = [] 

    def log_tool_call(self, tool_name: str, inputs: dict, output: dict):
        """Record a tool invocation for traceability."""
        entry = {
            "agent": self.name,
            "tool": tool_name,
            "inputs": {k: (str(v)[:100] + "..." if len(str(v)) > 100 else v) for k, v in inputs.items()},
            "output_summary": str(output)[:300] + "..." if len(str(output)) > 300 else output,
        }
        self.tool_calls_log.append(entry)
        self.logger.info(f"TOOL CALL: {tool_name} -> {str(output)[:150]}...")

    def call_llm(self, system_prompt: str, user_prompt: str) -> str:
        """Wrapper that logs LLM interactions."""
        self.logger.info(f"{self.name} calling LLM...")
        response = call_llm(system_prompt, user_prompt)
        self.logger.info(f"{self.name} received LLM response ({len(response)} chars)")
        return response

    @abstractmethod
    def analyze(self, context: dict) -> dict:
        """
        Run the agent's analysis.
        context: shared state with metrics_data, feedback_data, release_notes, etc.
        Returns: dict with the agent's findings.
        """
        pass

    def get_trace(self) -> dict:
        """Return trace information for this agent."""
        return {
            "agent": self.name,
            "role": self.role,
            "tool_calls": self.tool_calls_log,
        }
