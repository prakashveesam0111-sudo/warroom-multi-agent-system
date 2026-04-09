import json
from agents.base_agent import BaseAgent

SYSTEM_PROMPT = """You are the Product Manager in a product launch war room.
You have received analyses from the Data Analyst and Marketing/Comms agents.
Your job is to:

1. Define SUCCESS CRITERIA for this launch (what "good" looks like).
2. Assess whether the current data meets those criteria.
3. Evaluate USER IMPACT — how many users are affected, how severely.
4. Frame the GO / NO-GO decision with clear reasoning.
5. Identify what MUST be true to proceed vs what triggers a pause or rollback.

You have context about the feature (release notes) and the rollback plan.

Respond in JSON format with these keys:
{
  "success_criteria": [
    {"criterion": "...", "target": "...", "actual": "...", "met": true/false}
  ],
  "user_impact_assessment": "...",
  "affected_user_segments": [...],
  "go_nogo_framing": "...",
  "proceed_conditions": ["conditions that must be true to proceed"],
  "pause_triggers": ["conditions that trigger a pause"],
  "rollback_triggers": ["conditions that trigger a rollback"],
  "recommendation": "Proceed | Pause | Roll Back",
  "recommendation_reasoning": "...",
  "priority_actions": [...]
}"""


class ProductManagerAgent(BaseAgent):
    name = "ProductManager"
    role = "Defines success criteria, user impact, and go/no-go framing"

    def analyze(self, context: dict) -> dict:
        data_analysis = context.get("agent_outputs", {}).get("DataAnalyst", {})
        marketing_analysis = context.get("agent_outputs", {}).get("MarketingComms", {})
        release_notes = context.get("release_notes", "Not available")

        from tools.metric_analyzer import compare_periods
        metrics_data = context["metrics_data"]

        key_metrics = {}
        for metric_name in metrics_data.get("metrics", {}):
            comp = compare_periods(metrics_data, metric_name)
            key_metrics[metric_name] = comp
            self.log_tool_call(
                "compare_periods",
                {"metric": metric_name},
                {"assessment": comp.get("assessment", "N/A")},
            )

        user_prompt = f"""Here is all the information for you to frame the go/no-go decision.

DATA ANALYST FINDINGS:
{json.dumps(data_analysis, indent=2, default=str)}

MARKETING/COMMS FINDINGS:
{json.dumps(marketing_analysis, indent=2, default=str)}

KEY METRIC COMPARISONS (pre vs post launch):
{json.dumps(key_metrics, indent=2)}

RELEASE NOTES & KNOWN ISSUES:
{release_notes}

IMPORTANT CONTEXT:
- The feature has a rollback feature flag (smart_checkout_v2) that can revert in 5 minutes.
- Payment-gateway-v2 runs alongside v1; traffic can be rerouted.
- Database schema is backward-compatible.

Frame the decision and provide your recommendation."""

        llm_response = self.call_llm(SYSTEM_PROMPT, user_prompt)

        try:
            cleaned = llm_response.strip()
            if cleaned.startswith("```"):
                cleaned = cleaned.split("\n", 1)[1]
                cleaned = cleaned.rsplit("```", 1)[0]
            analysis = json.loads(cleaned)
        except json.JSONDecodeError:
            self.logger.warning("LLM response was not valid JSON, wrapping as raw text")
            analysis = {"raw_analysis": llm_response}

        return analysis
