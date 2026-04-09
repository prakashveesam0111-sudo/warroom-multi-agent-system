import json
from agents.base_agent import BaseAgent
from tools.metric_analyzer import (
    aggregate_metric,
    detect_trend,
    detect_anomalies,
    compare_periods,
    full_metric_report,
)


SYSTEM_PROMPT = """You are the Data Analyst in a product launch war room.
Your job is to analyze quantitative metrics and provide a clear, evidence-based assessment.

You will receive pre-computed metric analyses (trends, anomalies, pre/post comparisons).
Your task:
1. Summarize the overall health of the launch based on the numbers.
2. Highlight the TOP 3 most concerning metrics with specific values.
3. Highlight any POSITIVE signals.
4. State your confidence level (low/medium/high) in the data and why.
5. Give a preliminary quantitative recommendation: Proceed / Pause / Roll Back.

Be precise. Reference specific numbers, dates, and percentage changes.
Respond in JSON format with these keys:
{
  "overall_health": "healthy | concerning | critical",
  "top_concerns": [...],
  "positive_signals": [...],
  "data_confidence": "low | medium | high",
  "confidence_reasoning": "...",
  "recommendation": "Proceed | Pause | Roll Back",
  "recommendation_reasoning": "...",
  "key_metrics_summary": "..."
}"""


class DataAnalystAgent(BaseAgent):
    name = "DataAnalyst"
    role = "Analyses quantitative metrics, trends, anomalies, and confidence"

    def analyze(self, context: dict) -> dict:
        metrics_data = context["metrics_data"]

        self.logger.info("Running full_metric_report tool...")
        report = full_metric_report(metrics_data)
        self.log_tool_call("full_metric_report", {"all_metrics": True}, {"metrics_analyzed": len(report)})

        anomaly_summary = {}
        for metric_name in metrics_data.get("metrics", {}):
            anomalies = detect_anomalies(metrics_data, metric_name)
            if anomalies["anomaly_count"] > 0:
                anomaly_summary[metric_name] = anomalies
                self.log_tool_call(
                    "detect_anomalies",
                    {"metric": metric_name},
                    {"anomaly_count": anomalies["anomaly_count"]},
                )

        comparisons = {}
        for metric_name in metrics_data.get("metrics", {}):
            comp = compare_periods(metrics_data, metric_name)
            comparisons[metric_name] = comp
            self.log_tool_call(
                "compare_periods",
                {"metric": metric_name, "launch_day": 4},
                {"change_pct": comp.get("change_pct", "N/A"), "assessment": comp.get("assessment", "N/A")},
            )

        analysis_context = {
            "metric_report": report,
            "anomalies": anomaly_summary,
            "pre_post_comparisons": comparisons,
        }

        user_prompt = f"""Here are the metric analyses for the Smart Checkout v2.0 launch.
The feature launched on Day 4 (April 1, 2026). We now have 10 days of data (3 pre-launch, 7 post-launch).

FULL METRIC REPORT:
{json.dumps(report, indent=2)}

ANOMALIES DETECTED:
{json.dumps(anomaly_summary, indent=2)}

PRE-LAUNCH vs POST-LAUNCH COMPARISONS:
{json.dumps(comparisons, indent=2)}

Analyze these results and provide your assessment as the Data Analyst."""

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

        analysis["tool_data"] = {
            "pre_post_comparisons": comparisons,
            "anomaly_count_by_metric": {k: v["anomaly_count"] for k, v in anomaly_summary.items()},
        }

        return analysis
