import json
from agents.base_agent import BaseAgent


SYSTEM_PROMPT = """You are the Risk Analyst / Devil's Advocate in a product launch war room.
You have received analyses from the Data Analyst, Marketing/Comms, and Product Manager.

Your job is to CHALLENGE everything:
1. What assumptions are the other agents making that might be wrong?
2. What risks have been UNDERESTIMATED or IGNORED?
3. What additional data or evidence would you need to be confident?
4. What is the WORST CASE scenario if we proceed?
5. What is the COST of pausing or rolling back?
6. Are there any second-order effects being missed?

Be constructively critical. Don't just say "everything is bad" — prioritize the risks
and provide specific mitigation strategies.

Respond in JSON format with these keys:
{
  "assumption_challenges": [
    {"assumption": "...", "challenge": "...", "risk_if_wrong": "..."}
  ],
  "underestimated_risks": [...],
  "missing_evidence": [...],
  "worst_case_proceed": "...",
  "cost_of_pause": "...",
  "cost_of_rollback": "...",
  "risk_register": [
    {"risk": "...", "likelihood": "low|medium|high", "impact": "low|medium|high", "mitigation": "..."}
  ],
  "recommendation": "Proceed | Pause | Roll Back",
  "recommendation_reasoning": "...",
  "confidence_score": 0.0,
  "what_would_increase_confidence": [...]
}"""


class RiskCriticAgent(BaseAgent):
    name = "RiskCritic"
    role = "Challenges assumptions, highlights risks, and requests additional evidence"

    def analyze(self, context: dict) -> dict:
        agent_outputs = context.get("agent_outputs", {})
        release_notes = context.get("release_notes", "Not available")

        from tools.metric_analyzer import detect_anomalies
        metrics_data = context["metrics_data"]

        critical_anomalies = {}
        for metric_name in metrics_data.get("metrics", {}):
            result = detect_anomalies(metrics_data, metric_name, z_threshold=2.0)
            if result["anomaly_count"] > 0:
                critical_anomalies[metric_name] = result
                self.log_tool_call(
                    "detect_anomalies",
                    {"metric": metric_name, "z_threshold": 2.0},
                    {"anomaly_count": result["anomaly_count"]},
                )

        from tools.sentiment_analyzer import analyze_sentiment
        feedback_data = context["feedback_data"]
        sentiment = analyze_sentiment(feedback_data)
        severe_entries = [e for e in sentiment["entries"] if e["rating"] == 1]
        self.log_tool_call(
            "analyze_sentiment",
            {"filter": "rating==1"},
            {"severe_count": len(severe_entries), "total": len(sentiment["entries"])},
        )

        user_prompt = f"""Here are ALL agent analyses for the Smart Checkout v2.0 launch.
Your job is to challenge them, find gaps, and highlight risks.

DATA ANALYST OUTPUT:
{json.dumps(agent_outputs.get('DataAnalyst', {}), indent=2, default=str)}

MARKETING/COMMS OUTPUT:
{json.dumps(agent_outputs.get('MarketingComms', {}), indent=2, default=str)}

PRODUCT MANAGER OUTPUT:
{json.dumps(agent_outputs.get('ProductManager', {}), indent=2, default=str)}

CRITICAL ANOMALIES (z > 2.0):
{json.dumps(critical_anomalies, indent=2, default=str)}

SEVERE FEEDBACK (rating = 1):
{json.dumps(severe_entries, indent=2, default=str)}

RELEASE NOTES & KNOWN ISSUES:
{release_notes}

Challenge the analyses, identify what's being missed, and provide your risk assessment."""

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
