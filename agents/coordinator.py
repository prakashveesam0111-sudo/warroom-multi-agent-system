"""
Coordinator / Orchestrator Agent
==================================
Manages the workflow, passes context between agents, and synthesizes the final decision.

Workflow:
  Round 1: DataAnalyst + MarketingComms (independent, parallel analysis)
  Round 2: ProductManager (reads Round 1 outputs)
  Round 3: RiskCritic (reads all outputs, challenges everything)
  Round 4: Coordinator synthesizes final decision (JSON)
"""

import json
import logging
from datetime import datetime
from agents.base_agent import BaseAgent
from agents.data_analyst import DataAnalystAgent
from agents.marketing_agent import MarketingAgent
from agents.pm_agent import ProductManagerAgent
from agents.risk_agent import RiskCriticAgent


FINAL_DECISION_SYSTEM_PROMPT = """You are the War Room Coordinator synthesizing the final launch decision.
You have received analyses from four agents: Data Analyst, Marketing/Comms, Product Manager, and Risk/Critic.

Produce the FINAL structured decision. You must weigh all perspectives and make a definitive call.

Respond ONLY with a valid JSON object (no markdown fences) with EXACTLY these keys:
{
  "decision": "Proceed | Pause | Roll Back",
  "rationale": "A concise paragraph explaining the key drivers behind this decision, referencing specific metrics and feedback.",
  "risk_register": [
    {
      "risk": "description",
      "severity": "low | medium | high | critical",
      "likelihood": "low | medium | high",
      "mitigation": "specific action"
    }
  ],
  "action_plan_24_48h": [
    {
      "action": "specific action",
      "owner": "team/role responsible",
      "timeline": "e.g., Immediate / 4h / 24h / 48h",
      "priority": "P0 | P1 | P2"
    }
  ],
  "communication_plan": {
    "internal": "what to tell the team and stakeholders",
    "external_customer": "what to tell customers",
    "external_channels": ["list of channels to use"],
    "timing": "when to send communications"
  },
  "confidence_score": 0.75,
  "what_would_increase_confidence": ["list of things that would raise confidence"],
  "next_review": "when to reconvene the war room"
}"""


class CoordinatorAgent(BaseAgent):
    name = "Coordinator"
    role = "Orchestrates workflow and synthesizes final decision"

    def __init__(self):
        super().__init__()
        self.agents = {
            "DataAnalyst": DataAnalystAgent(),
            "MarketingComms": MarketingAgent(),
            "ProductManager": ProductManagerAgent(),
            "RiskCritic": RiskCriticAgent(),
        }
        self.execution_trace = []

    def _log_step(self, step: str, detail: str):
        entry = {
            "timestamp": datetime.now().isoformat(),
            "step": step,
            "detail": detail,
        }
        self.execution_trace.append(entry)
        self.logger.info(f"[ORCHESTRATOR] {step}: {detail}")

    def analyze(self, context: dict) -> dict:
        agent_outputs = {}
        context["agent_outputs"] = agent_outputs

        self._log_step("ROUND_1_START", "Running DataAnalyst and MarketingComms agents (independent analysis)")

        self._log_step("AGENT_START", "DataAnalyst beginning analysis")
        agent_outputs["DataAnalyst"] = self.agents["DataAnalyst"].analyze(context)
        self._log_step("AGENT_COMPLETE", f"DataAnalyst finished. Recommendation: {agent_outputs['DataAnalyst'].get('recommendation', 'N/A')}")

        self._log_step("AGENT_START", "MarketingComms beginning analysis")
        agent_outputs["MarketingComms"] = self.agents["MarketingComms"].analyze(context)
        self._log_step("AGENT_COMPLETE", f"MarketingComms finished. Recommendation: {agent_outputs['MarketingComms'].get('recommendation', 'N/A')}")

        self._log_step("ROUND_2_START", "Running ProductManager agent (reads Round 1 outputs)")

        self._log_step("AGENT_START", "ProductManager beginning analysis")
        agent_outputs["ProductManager"] = self.agents["ProductManager"].analyze(context)
        self._log_step("AGENT_COMPLETE", f"ProductManager finished. Recommendation: {agent_outputs['ProductManager'].get('recommendation', 'N/A')}")

        self._log_step("ROUND_3_START", "Running RiskCritic agent (challenges all previous analyses)")

        self._log_step("AGENT_START", "RiskCritic beginning analysis")
        agent_outputs["RiskCritic"] = self.agents["RiskCritic"].analyze(context)
        self._log_step("AGENT_COMPLETE", f"RiskCritic finished. Recommendation: {agent_outputs['RiskCritic'].get('recommendation', 'N/A')}")

        self._log_step("ROUND_4_START", "Coordinator synthesizing final decision from all agents")

        recommendations = {}
        for agent_name, output in agent_outputs.items():
            rec = output.get("recommendation", "Unknown")
            recommendations[agent_name] = rec
        self._log_step("RECOMMENDATION_TALLY", json.dumps(recommendations))

        user_prompt = f"""Here are the outputs from all four war room agents.
Synthesize them into a single final decision.

RECOMMENDATION TALLY:
{json.dumps(recommendations, indent=2)}

DATA ANALYST:
{json.dumps(agent_outputs['DataAnalyst'], indent=2, default=str)}

MARKETING/COMMS:
{json.dumps(agent_outputs['MarketingComms'], indent=2, default=str)}

PRODUCT MANAGER:
{json.dumps(agent_outputs['ProductManager'], indent=2, default=str)}

RISK/CRITIC:
{json.dumps(agent_outputs['RiskCritic'], indent=2, default=str)}

KEY CONTEXT:
- Feature flag can revert checkout in 5 minutes
- Payment-gateway-v2 runs alongside v1
- Database is backward-compatible
- The launch has been live for 7 days

Produce the final structured decision."""

        llm_response = self.call_llm(FINAL_DECISION_SYSTEM_PROMPT, user_prompt)

        try:
            cleaned = llm_response.strip()
            if cleaned.startswith("```"):
                cleaned = cleaned.split("\n", 1)[1]
                cleaned = cleaned.rsplit("```", 1)[0]
            final_decision = json.loads(cleaned)
        except json.JSONDecodeError:
            self.logger.error("Failed to parse final decision JSON. Using fallback.")
            final_decision = {"raw_output": llm_response, "decision": "Pause", "error": "JSON parse failed"}

        self._log_step("DECISION", f"Final decision: {final_decision.get('decision', 'UNKNOWN')}")

        return final_decision

    def get_full_trace(self) -> dict:
        """Return the complete execution trace for all agents."""
        traces = {
            "orchestration_flow": self.execution_trace,
            "agent_traces": {},
        }
        for agent_name, agent in self.agents.items():
            traces["agent_traces"][agent_name] = agent.get_trace()
        traces["agent_traces"]["Coordinator"] = self.get_trace()
        return traces
