# Product Launch War Room — Multi-Agent Decision System

A multi-agent system that simulates a cross-functional "war room" during a product launch. The system analyzes a mock dashboard (metrics + user feedback) and produces a structured launch decision: **Proceed / Pause / Roll Back**, along with a concise action plan.

## Architecture

```
                    ┌─────────────┐
                    │ Coordinator │  (Orchestrator)
                    └──────┬──────┘
                           │
          ┌────────────────┼────────────────┐
          │                │                │
    ┌─────▼─────┐   ┌─────▼──────┐   ┌─────▼──────┐
    │   Round 1  │   │  Round 2   │   │  Round 3   │
    │ (parallel) │   │(sequential)│   │(sequential)│
    └─────┬──────┘   └─────┬──────┘   └─────┬──────┘
          │                │                │
   ┌──────┴──────┐         │                │
   │             │         │                │
┌──▼───┐  ┌─────▼──┐  ┌───▼────┐    ┌──────▼──────┐
│ Data │  │Marketing│  │Product │    │ Risk/Critic │
│Analyst│  │ Comms  │  │Manager │    │   Agent     │
└──┬───┘  └────┬───┘  └───┬────┘    └──────┬──────┘
   │           │           │               │
   ▼           ▼           ▼               ▼
 Tools:      Tools:      Tools:         Tools:
 - metric    - sentiment - compare      - anomaly
   report      summary    periods        detection
 - anomaly   - theme                   - sentiment
   detect      extract                   filter
 - compare   - sentiment
   periods     timeline
```

### Agent Roles

| Agent | Responsibility | Tools Used |
|-------|---------------|------------|
| **Data Analyst** | Quantitative metrics analysis, trends, anomalies | `full_metric_report`, `detect_anomalies`, `compare_periods` |
| **Marketing/Comms** | Customer perception, brand risk, messaging | `generate_feedback_summary`, `extract_themes`, `sentiment_over_time` |
| **Product Manager** | Success criteria, user impact, go/no-go framing | `compare_periods` |
| **Risk/Critic** | Challenge assumptions, flag risks, request evidence | `detect_anomalies`, `analyze_sentiment` |
| **Coordinator** | Orchestrates workflow, synthesizes final decision | LLM synthesis |

### Tools

1. **Metric Analyzer** (`tools/metric_analyzer.py`)
   - `aggregate_metric()` — mean, median, min, max, std, latest value
   - `detect_trend()` — overall and recent trend direction with change percentages
   - `detect_anomalies()` — z-score based anomaly detection with severity levels
   - `compare_periods()` — pre-launch vs post-launch comparison
   - `full_metric_report()` — comprehensive analysis across all metrics

2. **Sentiment Analyzer** (`tools/sentiment_analyzer.py`)
   - `analyze_sentiment()` — classify feedback entries, compute distribution
   - `extract_themes()` — identify recurring topics using pattern matching
   - `sentiment_over_time()` — track daily sentiment changes
   - `generate_feedback_summary()` — combined summary for agents

## Setup Instructions

### Prerequisites
- Python 3.10+
- An OpenAI API key ([get one here](https://platform.openai.com/api-keys))

### Installation

```bash
# Clone the repository
git clone <your-repo-url>
cd warroom

# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate        # Linux/Mac
# venv\Scripts\activate         # Windows

# Install dependencies
pip install -r requirements.txt

# Download TextBlob corpora (one-time)
python -m textblob.download_corpora
```

### Environment Variables

```bash
# Copy the example and add your key
cp .env.example .env
# Edit .env and set OPENAI_API_KEY=sk-your-key-here
```

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `OPENAI_API_KEY` | Yes | — | Your OpenAI API key |
| `OPENAI_MODEL` | No | `gpt-4o` | Model to use (gpt-4o, gpt-4o-mini, etc.) |

## How to Run

```bash
python main.py
```

The system will:
1. Load mock dashboard data (metrics, feedback, release notes)
2. Run 4 agents in sequence across 3 rounds
3. Synthesize a final decision
4. Save outputs to `output/` directory
5. Print the decision to console

**Expected runtime:** 30–90 seconds (depends on API response time)

### Example Output

```
══════════════════════════════════════════════════════════════
  PRODUCT LAUNCH WAR ROOM — Multi-Agent Decision System
  PurpleMerit Technologies | Smart Checkout v2.0 Launch
══════════════════════════════════════════════════════════════

▶ Loading mock dashboard data...
▶ ROUND 1: Independent Analysis
▶ ROUND 2: Product Decision Framing
▶ ROUND 3: Risk Challenge
▶ ROUND 4: Final Synthesis

══════════════════════════════════════════════════════════════
  FINAL DECISION
══════════════════════════════════════════════════════════════
  Decision:   Pause
  Confidence: 0.72
  ...
```

## Output Files

| File | Description |
|------|-------------|
| `output/decision.json` | Final structured decision (JSON) |
| `output/trace.json` | Full execution trace — agent steps + tool calls |
| `output/agent_outputs.json` | Individual agent analysis outputs |
| `output/warroom.log` | Detailed console log with timestamps |

## Traceability

Execution traces are saved to `output/trace.json` and `output/warroom.log`.

The trace file contains:
- **Orchestration flow**: timestamped steps showing the order of agent execution
- **Agent traces**: each agent's tool calls with inputs and outputs
- **Recommendation tally**: how each agent voted before final synthesis

The log file (`output/warroom.log`) contains the complete console output with timestamps, useful for debugging and verifying agent behavior.

## Mock Data

Located in `data/`:

- `metrics.json` — 10-day time series for 8 KPIs (3 pre-launch, 7 post-launch)
- `feedback.json` — 35 user feedback entries (mixed sentiment, multiple channels)
- `release_notes.md` — Feature description and 5 known issues

The scenario is intentionally ambiguous: DAU is up but crash rate tripled, API latency doubled, payment success dropped, and mobile users are severely affected while desktop works fine.

## Project Structure

```
warroom/
├── main.py                    # Entry point
├── llm_utils.py               # OpenAI API wrapper
├── agents/
│   ├── __init__.py
│   ├── base_agent.py          # Abstract base class
│   ├── coordinator.py         # Orchestrator
│   ├── data_analyst.py        # Data Analyst agent
│   ├── marketing_agent.py     # Marketing/Comms agent
│   ├── pm_agent.py            # Product Manager agent
│   └── risk_agent.py          # Risk/Critic agent
├── tools/
│   ├── __init__.py
│   ├── metric_analyzer.py     # Metric analysis tools
│   └── sentiment_analyzer.py  # Sentiment analysis tools
├── data/
│   ├── metrics.json
│   ├── feedback.json
│   └── release_notes.md
├── output/                    # Generated at runtime
├── requirements.txt
├── .env.example
└── README.md
```
