import json
import time
import logging
import os
import sys
import pandas as pd
import streamlit as st
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

sys.path.insert(0, os.path.dirname(__file__))

from tools.metric_analyzer import (
    full_metric_report, aggregate_metric, detect_trend,
    detect_anomalies, compare_periods,
)
from tools.sentiment_analyzer import (
    analyze_sentiment, extract_themes, sentiment_over_time,
    generate_feedback_summary,
)

st.set_page_config(
    page_title="War Room — Launch Decision System",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    /* Main header */
    .main-header {
        background: linear-gradient(135deg, #6B21A8, #9333EA, #A855F7);
        padding: 2rem 2.5rem;
        border-radius: 12px;
        margin-bottom: 1.5rem;
        color: white;
    }
    .main-header h1 { color: white; margin: 0; font-size: 2rem; }
    .main-header p { color: #E9D5FF; margin: 0.3rem 0 0 0; font-size: 1rem; }

    /* Decision badges */
    .decision-proceed {
        background: #065F46; color: #6EE7B7; padding: 0.5rem 1.5rem;
        border-radius: 8px; font-size: 1.8rem; font-weight: 800;
        display: inline-block; border: 2px solid #6EE7B7;
    }
    .decision-pause {
        background: #78350F; color: #FCD34D; padding: 0.5rem 1.5rem;
        border-radius: 8px; font-size: 1.8rem; font-weight: 800;
        display: inline-block; border: 2px solid #FCD34D;
    }
    .decision-rollback {
        background: #7F1D1D; color: #FCA5A5; padding: 0.5rem 1.5rem;
        border-radius: 8px; font-size: 1.8rem; font-weight: 800;
        display: inline-block; border: 2px solid #FCA5A5;
    }

    /* Metric cards */
    .metric-card {
        background: #1E1E2E; border: 1px solid #333; border-radius: 10px;
        padding: 1.2rem; text-align: center;
    }
    .metric-card h3 { color: #A78BFA; margin: 0; font-size: 0.85rem; text-transform: uppercase; }
    .metric-card .value { font-size: 1.8rem; font-weight: 700; margin: 0.3rem 0; }
    .metric-card .delta { font-size: 0.85rem; }
    .delta-bad { color: #F87171; }
    .delta-good { color: #34D399; }
    .delta-neutral { color: #9CA3AF; }

    /* Agent cards */
    .agent-card {
        border-left: 4px solid; padding: 1rem 1.2rem;
        border-radius: 0 8px 8px 0; margin-bottom: 1rem;
        background: #1E1E2E;
    }
    .agent-data { border-left-color: #3B82F6; }
    .agent-marketing { border-left-color: #10B981; }
    .agent-pm { border-left-color: #F59E0B; }
    .agent-risk { border-left-color: #EF4444; }

    /* Trace log */
    .trace-entry {
        font-family: monospace; font-size: 0.8rem; padding: 0.3rem 0.6rem;
        border-left: 3px solid #6B21A8; margin-bottom: 0.3rem;
        background: #1a1a2e;
    }

    /* Confidence bar */
    .confidence-bar {
        height: 24px; border-radius: 12px; background: #333;
        overflow: hidden; margin: 0.5rem 0;
    }
    .confidence-fill {
        height: 100%; border-radius: 12px;
        transition: width 1s ease;
    }

    div[data-testid="stHorizontalBlock"] > div { padding: 0 0.3rem; }
</style>
""", unsafe_allow_html=True)

@st.cache_data
def load_data():
    metrics = json.load(open("data/metrics.json"))
    feedback = json.load(open("data/feedback.json"))
    release_notes = open("data/release_notes.md").read()
    return metrics, feedback, release_notes

def get_decision_badge(decision: str) -> str:
    d = decision.lower().replace(" ", "")
    if "proceed" in d:
        return f'<div class="decision-proceed">✅ PROCEED</div>'
    elif "pause" in d:
        return f'<div class="decision-pause">⏸️ PAUSE</div>'
    else:
        return f'<div class="decision-rollback">⛔ ROLL BACK</div>'


def render_metric_card(name: str, value, unit: str, delta_pct: float, higher_is_better: bool = True):
    if delta_pct > 0:
        delta_class = "delta-good" if higher_is_better else "delta-bad"
        arrow = "▲"
    elif delta_pct < 0:
        delta_class = "delta-bad" if higher_is_better else "delta-good"
        arrow = "▼"
    else:
        delta_class = "delta-neutral"
        arrow = "—"

    display_name = name.replace("_", " ").title()
    st.markdown(f"""
    <div class="metric-card">
        <h3>{display_name}</h3>
        <div class="value">{value}{unit}</div>
        <div class="delta {delta_class}">{arrow} {abs(delta_pct)}% vs pre-launch</div>
    </div>
    """, unsafe_allow_html=True)


def render_confidence_bar(score: float):
    pct = int(score * 100)
    if pct >= 70:
        color = "#10B981"
    elif pct >= 40:
        color = "#F59E0B"
    else:
        color = "#EF4444"
    st.markdown(f"""
    <div class="confidence-bar">
        <div class="confidence-fill" style="width: {pct}%; background: {color};"></div>
    </div>
    <div style="text-align:center; font-weight:600; font-size:1.1rem;">{pct}%</div>
    """, unsafe_allow_html=True)

def run_war_room(metrics_data, feedback_data, release_notes):
    """Execute the full multi-agent pipeline with live status updates."""
    from agents.coordinator import CoordinatorAgent

    coordinator = CoordinatorAgent()
    context = {
        "metrics_data": metrics_data,
        "feedback_data": feedback_data,
        "release_notes": release_notes,
    }

    progress = st.progress(0, text="Initializing agents...")
    status_area = st.empty()
    agent_outputs = {}
    context["agent_outputs"] = agent_outputs

    agents_info = [
        ("DataAnalyst", "📊 Data Analyst", "Analyzing metrics, trends, and anomalies...", 0.15),
        ("MarketingComms", "📣 Marketing & Comms", "Analyzing user sentiment and brand risk...", 0.35),
        ("ProductManager", "📋 Product Manager", "Framing go/no-go decision...", 0.55),
        ("RiskCritic", "⚠️ Risk / Critic", "Challenging assumptions and flagging risks...", 0.75),
    ]

    for agent_key, display_name, status_text, prog in agents_info:
        progress.progress(prog, text=f"{display_name}: {status_text}")
        status_area.info(f"🔄 **{display_name}** is working... {status_text}")
        agent_outputs[agent_key] = coordinator.agents[agent_key].analyze(context)

    progress.progress(0.90, text="🧠 Coordinator: Synthesizing final decision...")
    status_area.info("🧠 **Coordinator** is synthesizing the final decision from all agents...")

    from agents.coordinator import FINAL_DECISION_SYSTEM_PROMPT
    recommendations = {k: v.get("recommendation", "Unknown") for k, v in agent_outputs.items()}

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

    from llm_utils import call_llm
    llm_response = call_llm(FINAL_DECISION_SYSTEM_PROMPT, user_prompt)

    try:
        cleaned = llm_response.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.split("\n", 1)[1]
            cleaned = cleaned.rsplit("```", 1)[0]
        final_decision = json.loads(cleaned)
    except json.JSONDecodeError:
        final_decision = {"raw_output": llm_response, "decision": "Pause", "error": "JSON parse failed"}

    progress.progress(1.0, text="✅ Complete!")
    status_area.success("✅ All agents complete. Decision ready!")
    time.sleep(0.5)
    status_area.empty()
    progress.empty()

    trace = coordinator.get_full_trace()

    return final_decision, agent_outputs, trace

def render_sidebar():
    with st.sidebar:
        st.markdown("### ⚙️ Configuration")

        provider = os.getenv("LLM_PROVIDER", "groq")
        model = os.getenv("LLM_MODEL", "llama-3.3-70b-versatile")
        key_set = bool(os.getenv("GROQ_API_KEY"))

        st.markdown(f"**Provider:** `{provider}`")
        st.markdown(f"**Model:** `{model}`")
        st.markdown(f"**API Key:** {'✅ Set' if key_set else '❌ Missing'}")

        st.divider()
        st.markdown("### 📁 Mock Data")
        st.markdown("""
        - **Metrics:** 8 KPIs × 10 days
        - **Feedback:** 35 entries
        - **Feature:** Smart Checkout v2.0
        - **Launch:** April 1, 2026
        """)

        st.divider()
        st.markdown("### 🏗️ Architecture")
        st.markdown("""
        ```
        Round 1 (Independent):
          ├─ 📊 Data Analyst
          └─ 📣 Marketing/Comms

        Round 2 (Sequential):
          └─ 📋 Product Manager

        Round 3 (Challenge):
          └─ ⚠️ Risk/Critic

        Round 4 (Synthesis):
          └─ 🧠 Coordinator
        ```
        """)

        st.divider()

def render_dashboard(metrics_data, feedback_data):
    st.markdown("## 📊 Launch Dashboard — Smart Checkout v2.0")
    st.caption("Pre-launch baseline (Days 1-3) → Feature launched Day 4 (April 1) → Post-launch (Days 4-10)")

    comparisons = {}
    for metric_name in metrics_data["metrics"]:
        comparisons[metric_name] = compare_periods(metrics_data, metric_name)

    col1, col2, col3, col4 = st.columns(4)
    higher_is_better_map = {
        "daily_active_users": True, "signup_conversion_rate": True,
        "d1_retention": True, "payment_success_rate": True,
        "crash_rate": False, "api_latency_p95": False,
        "support_ticket_volume": False, "feature_adoption_funnel": True,
    }

    card_data = []
    for name, comp in comparisons.items():
        latest = metrics_data["metrics"][name]["values"][-1]["value"]
        unit_raw = metrics_data["metrics"][name].get("unit", "")
        unit_display = "%" if unit_raw == "percent" else ("ms" if unit_raw == "milliseconds" else "")
        change = comp.get("change_pct", 0)
        hib = higher_is_better_map.get(name, True)
        card_data.append((name, latest, unit_display, change, hib))

    cols = st.columns(4)
    for i, (name, val, unit, delta, hib) in enumerate(card_data):
        with cols[i % 4]:
            render_metric_card(name, val, unit, delta, hib)
    st.markdown("")

    st.markdown("### 📈 Metric Trends")
    chart_col1, chart_col2 = st.columns(2)

    for i, (metric_name, metric_info) in enumerate(metrics_data["metrics"].items()):
        df = pd.DataFrame(metric_info["values"])
        df["date"] = pd.to_datetime(df["date"])
        display_name = metric_name.replace("_", " ").title()

        with chart_col1 if i % 2 == 0 else chart_col2:
            st.markdown(f"**{display_name}** ({metric_info.get('unit', '')})")
            st.line_chart(df.set_index("date")["value"], height=200, use_container_width=True)

    st.markdown("### 💬 User Feedback Overview")
    sentiment = analyze_sentiment(feedback_data)
    dist = sentiment["distribution"]

    fcol1, fcol2, fcol3, fcol4 = st.columns(4)
    fcol1.metric("Total Feedback", dist["total"])
    fcol2.metric("Positive", f"{dist['positive']} ({dist['positive_pct']}%)")
    fcol3.metric("Negative", f"{dist['negative']} ({dist['negative_pct']}%)")
    fcol4.metric("Avg Rating", f"{sentiment['average_rating']} / 5.0")

    sent_df = pd.DataFrame({
        "Sentiment": ["Positive", "Neutral", "Negative"],
        "Count": [dist["positive"], dist["neutral"], dist["negative"]],
    })
    st.bar_chart(sent_df.set_index("Sentiment"), height=250, use_container_width=True)

    with st.expander("📋 View All Feedback Entries"):
        fb_df = pd.DataFrame(feedback_data["feedback"])
        st.dataframe(fb_df[["id", "date", "channel", "text", "rating"]], use_container_width=True, height=400)

def render_agent_results(metrics_data, feedback_data, release_notes):
    st.markdown("## 🤖 Multi-Agent War Room")

    if not os.getenv("GROQ_API_KEY"):
        st.error("❌ **GROQ_API_KEY** not set. Add it to your `.env` file to run agents.")
        return

    if st.button("🚀 Launch War Room Simulation", type="primary", use_container_width=True):
        final_decision, agent_outputs, trace = run_war_room(metrics_data, feedback_data, release_notes)

        st.session_state["final_decision"] = final_decision
        st.session_state["agent_outputs"] = agent_outputs
        st.session_state["trace"] = trace

    if "final_decision" not in st.session_state:
        st.info("👆 Click the button above to run the multi-agent simulation. It takes about 30-60 seconds.")
        return

    final_decision = st.session_state["final_decision"]
    agent_outputs = st.session_state["agent_outputs"]
    trace = st.session_state["trace"]

    st.markdown("---")
    dcol1, dcol2 = st.columns([2, 1])
    with dcol1:
        st.markdown("### 🏁 Final Decision")
        decision_text = final_decision.get("decision", "Unknown")
        st.markdown(get_decision_badge(decision_text), unsafe_allow_html=True)
        st.markdown(f"**Rationale:** {final_decision.get('rationale', 'N/A')}")
    with dcol2:
        st.markdown("### 🎯 Confidence")
        score = final_decision.get("confidence_score", 0)
        if isinstance(score, str):
            try:
                score = float(score)
            except ValueError:
                score = 0.5
        render_confidence_bar(score)

        if "what_would_increase_confidence" in final_decision:
            st.markdown("**Would increase confidence:**")
            for item in final_decision["what_would_increase_confidence"][:3]:
                st.markdown(f"- {item}")

    if "risk_register" in final_decision:
        st.markdown("### ⚠️ Risk Register")
        risk_data = []
        for r in final_decision["risk_register"]:
            severity = r.get("severity", "medium")
            icon = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🟢"}.get(severity, "⚪")
            risk_data.append({
                "Severity": f"{icon} {severity.upper()}",
                "Risk": r.get("risk", ""),
                "Likelihood": r.get("likelihood", ""),
                "Mitigation": r.get("mitigation", ""),
            })
        st.dataframe(pd.DataFrame(risk_data), use_container_width=True, hide_index=True)

    if "action_plan_24_48h" in final_decision:
        st.markdown("### 📋 Action Plan (24-48h)")
        action_data = []
        for a in final_decision["action_plan_24_48h"]:
            priority = a.get("priority", "P1")
            icon = {"P0": "🔴", "P1": "🟠", "P2": "🟡"}.get(priority, "⚪")
            action_data.append({
                "Priority": f"{icon} {priority}",
                "Action": a.get("action", ""),
                "Owner": a.get("owner", ""),
                "Timeline": a.get("timeline", ""),
            })
        st.dataframe(pd.DataFrame(action_data), use_container_width=True, hide_index=True)

    if "communication_plan" in final_decision:
        st.markdown("### 📣 Communication Plan")
        comm = final_decision["communication_plan"]
        ccol1, ccol2 = st.columns(2)
        with ccol1:
            st.markdown("**🏢 Internal**")
            st.info(comm.get("internal", "N/A"))
        with ccol2:
            st.markdown("**🌐 External**")
            st.info(comm.get("external_customer", comm.get("external", "N/A")))

        if "timing" in comm:
            st.markdown(f"**⏰ Timing:** {comm['timing']}")

    st.markdown("---")
    st.markdown("### 🕵️ Individual Agent Analyses")

    agent_display = {
        "DataAnalyst": ("📊 Data Analyst", "agent-data"),
        "MarketingComms": ("📣 Marketing & Comms", "agent-marketing"),
        "ProductManager": ("📋 Product Manager", "agent-pm"),
        "RiskCritic": ("⚠️ Risk / Critic", "agent-risk"),
    }

    for agent_key, (display_name, css_class) in agent_display.items():
        if agent_key in agent_outputs:
            with st.expander(f"{display_name} — Click to expand"):
                output = agent_outputs[agent_key]
                rec = output.get("recommendation", "N/A")
                st.markdown(f"**Recommendation:** `{rec}`")

                if "recommendation_reasoning" in output:
                    st.markdown(f"**Reasoning:** {output['recommendation_reasoning']}")

                st.json(output)

    if "next_review" in final_decision:
        st.markdown(f"### 🗓️ Next Review: {final_decision['next_review']}")

def render_trace():
    st.markdown("## 🔍 Execution Trace & Logs")

    if "trace" not in st.session_state:
        st.info("Run the war room simulation first to see execution traces.")
        return

    trace = st.session_state["trace"]

    st.markdown("### 🔄 Orchestration Flow")
    if "orchestration_flow" in trace:
        for entry in trace["orchestration_flow"]:
            ts = entry.get("timestamp", "")
            step = entry.get("step", "")
            detail = entry.get("detail", "")
            st.markdown(f"""<div class="trace-entry">
                <strong>{ts}</strong> | <code>{step}</code> | {detail}
            </div>""", unsafe_allow_html=True)

    st.markdown("### 🔧 Agent Tool Calls")
    if "agent_traces" in trace:
        for agent_name, agent_trace in trace["agent_traces"].items():
            tool_calls = agent_trace.get("tool_calls", [])
            if tool_calls:
                with st.expander(f"{agent_name} — {len(tool_calls)} tool calls"):
                    for tc in tool_calls:
                        st.markdown(f"**Tool:** `{tc.get('tool', '')}`")
                        st.json({"inputs": tc.get("inputs", {}), "output": tc.get("output_summary", "")})
                        st.markdown("---")

    with st.expander("📄 Full Trace JSON"):
        st.json(trace)

    st.markdown("### 📥 Download Outputs")
    dcol1, dcol2, dcol3 = st.columns(3)
    with dcol1:
        if "final_decision" in st.session_state:
            st.download_button(
                "⬇️ decision.json",
                json.dumps(st.session_state["final_decision"], indent=2, default=str),
                "decision.json", "application/json", use_container_width=True,
            )
    with dcol2:
        if "agent_outputs" in st.session_state:
            st.download_button(
                "⬇️ agent_outputs.json",
                json.dumps(st.session_state["agent_outputs"], indent=2, default=str),
                "agent_outputs.json", "application/json", use_container_width=True,
            )
    with dcol3:
        if "trace" in st.session_state:
            st.download_button(
                "⬇️ trace.json",
                json.dumps(st.session_state["trace"], indent=2, default=str),
                "trace.json", "application/json", use_container_width=True,
            )

def render_release_notes(release_notes):
    st.markdown("## 📝 Release Notes — Smart Checkout v2.0")
    st.markdown(release_notes)

def main():
    render_sidebar()

    st.markdown("""
    <div class="main-header">
        <h1>🚀 Product Launch War Room</h1>
        <p>Multi-Agent Decision System — Smart Checkout v2.0 | PurpleMerit Technologies</p>
    </div>
    """, unsafe_allow_html=True)

    metrics_data, feedback_data, release_notes = load_data()

    tab1, tab2, tab3, tab4 = st.tabs([
        "📊 Dashboard",
        "🤖 War Room",
        "🔍 Trace Logs",
        "📝 Release Notes",
    ])

    with tab1:
        render_dashboard(metrics_data, feedback_data)

    with tab2:
        render_agent_results(metrics_data, feedback_data, release_notes)

    with tab3:
        render_trace()

    with tab4:
        render_release_notes(release_notes)


if __name__ == "__main__":
    main()