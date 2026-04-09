import json
from agents.base_agent import BaseAgent
from tools.sentiment_analyzer import (
    analyze_sentiment,
    extract_themes,
    sentiment_over_time,
    generate_feedback_summary,
)


SYSTEM_PROMPT = """You are the Marketing & Communications lead in a product launch war room.
Your job is to assess customer perception, brand risk, and recommend communication actions.

You will receive pre-computed sentiment analyses, theme extraction, and feedback trends.
Your task:
1. Assess the overall customer sentiment and brand risk level.
2. Identify the TOP communication risks (what are customers complaining about publicly?).
3. Determine if there is a narrative forming (e.g., "the app is broken").
4. Recommend INTERNAL messaging (what to tell the team and stakeholders).
5. Recommend EXTERNAL messaging (what to tell customers — social media, in-app, email).
6. Give your recommendation on the launch: Proceed / Pause / Roll Back.

Respond in JSON format with these keys:
{
  "brand_risk_level": "low | medium | high | critical",
  "customer_sentiment_summary": "...",
  "top_communication_risks": [...],
  "narrative_forming": "...",
  "internal_messaging": "...",
  "external_messaging": "...",
  "recommended_channels": [...],
  "recommendation": "Proceed | Pause | Roll Back",
  "recommendation_reasoning": "..."
}"""


class MarketingAgent(BaseAgent):
    name = "MarketingComms"
    role = "Assesses messaging, customer perception, and communication actions"

    def analyze(self, context: dict) -> dict:
        feedback_data = context["feedback_data"]

        self.logger.info("Running generate_feedback_summary tool...")
        summary = generate_feedback_summary(feedback_data)
        self.log_tool_call(
            "generate_feedback_summary",
            {"feedback_entries": len(feedback_data.get("feedback", []))},
            {"sentiment_dist": summary["sentiment"], "avg_rating": summary["average_rating"]},
        )

        self.logger.info("Running extract_themes tool...")
        themes = extract_themes(feedback_data, top_n=7)
        self.log_tool_call(
            "extract_themes",
            {"top_n": 7},
            {"themes_found": list(themes["top_themes"].keys())},
        )

        self.logger.info("Running sentiment_over_time tool...")
        timeline = sentiment_over_time(feedback_data)
        self.log_tool_call(
            "sentiment_over_time",
            {},
            {"trend": timeline["sentiment_trend"], "days_tracked": len(timeline["daily_sentiment"])},
        )

        user_prompt = f"""Here are the user feedback analyses for the Smart Checkout v2.0 launch.

SENTIMENT DISTRIBUTION:
{json.dumps(summary['sentiment'], indent=2)}

AVERAGE RATING: {summary['average_rating']} / 5.0

TOP THEMES IN FEEDBACK:
{json.dumps(themes['top_themes'], indent=2)}

SENTIMENT OVER TIME:
{json.dumps(timeline['daily_sentiment'], indent=2)}
Sentiment trend: {timeline['sentiment_trend']}

CHANNEL BREAKDOWN:
{json.dumps(summary['channel_breakdown'], indent=2)}

RELEASE NOTES (for context on known issues):
{context.get('release_notes', 'Not available')}

Analyze these results and provide your assessment as the Marketing/Comms lead."""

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
            "sentiment_distribution": summary["sentiment"],
            "average_rating": summary["average_rating"],
            "top_themes": list(themes["top_themes"].keys()),
            "sentiment_trend": timeline["sentiment_trend"],
        }

        return analysis
