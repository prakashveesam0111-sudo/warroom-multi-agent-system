import json
import logging
import os
import sys
from datetime import datetime
from pathlib import Path

from colorama import Fore, Style, init as colorama_init
from dotenv import load_dotenv

load_dotenv()

colorama_init(autoreset=True)

def setup_logging():
    """Configure logging to both console and file."""
    log_dir = Path("output")
    log_dir.mkdir(exist_ok=True)

    fmt = logging.Formatter(
        "%(asctime)s | %(name)-25s | %(levelname)-7s | %(message)s",
        datefmt="%H:%M:%S",
    )

    console = logging.StreamHandler(sys.stdout)
    console.setLevel(logging.INFO)
    console.setFormatter(fmt)

    file_handler = logging.FileHandler("output/warroom.log", mode="w")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(fmt)

    root = logging.getLogger("warroom")
    root.setLevel(logging.DEBUG)
    root.addHandler(console)
    root.addHandler(file_handler)

    return root

def load_json(path: str) -> dict:
    """Load a JSON file and return as dict."""
    with open(path, "r") as f:
        return json.load(f)


def load_text(path: str) -> str:
    """Load a text/markdown file and return as string."""
    with open(path, "r") as f:
        return f.read()

def print_banner():
    print(f"\n{Fore.MAGENTA}{'='*70}")
    print(f"  PRODUCT LAUNCH WAR ROOM — Multi-Agent Decision System")
    print(f"  PurpleMerit Technologies | Smart Checkout v2.0 Launch")
    print(f"{'='*70}{Style.RESET_ALL}\n")


def print_step(step: str, detail: str = ""):
    print(f"{Fore.CYAN}▶ {step}{Style.RESET_ALL} {detail}")


def print_agent(name: str, status: str):
    colors = {
        "DataAnalyst": Fore.BLUE,
        "MarketingComms": Fore.GREEN,
        "ProductManager": Fore.YELLOW,
        "RiskCritic": Fore.RED,
        "Coordinator": Fore.MAGENTA,
    }
    color = colors.get(name, Fore.WHITE)
    print(f"  {color}[{name}]{Style.RESET_ALL} {status}")


def print_decision(decision: dict):
    dec = decision.get("decision", "UNKNOWN")
    color = {"Proceed": Fore.GREEN, "Pause": Fore.YELLOW, "Roll Back": Fore.RED}.get(dec, Fore.WHITE)

    print(f"\n{Fore.MAGENTA}{'='*70}")
    print(f"  FINAL DECISION")
    print(f"{'='*70}{Style.RESET_ALL}")
    print(f"\n  Decision:   {color}{dec}{Style.RESET_ALL}")
    print(f"  Confidence: {decision.get('confidence_score', 'N/A')}")
    print(f"\n  Rationale:")
    print(f"  {decision.get('rationale', 'N/A')}")

    if "risk_register" in decision:
        print(f"\n  {Fore.RED}Risk Register:{Style.RESET_ALL}")
        for r in decision["risk_register"][:5]:
            sev = r.get("severity", "?")
            print(f"    • [{sev.upper()}] {r.get('risk', '?')} → {r.get('mitigation', '?')}")

    if "action_plan_24_48h" in decision:
        print(f"\n  {Fore.YELLOW}Action Plan (24-48h):{Style.RESET_ALL}")
        for a in decision["action_plan_24_48h"][:5]:
            print(f"    • [{a.get('priority', '?')}] {a.get('action', '?')} — {a.get('owner', '?')} ({a.get('timeline', '?')})")

    print(f"\n  Next Review: {decision.get('next_review', 'N/A')}")
    print(f"\n{Fore.MAGENTA}{'='*70}{Style.RESET_ALL}\n")

def main():
    print_banner()
    logger = setup_logging()

    provider = os.getenv("LLM_PROVIDER", "groq").lower()
    key_name = "GROQ_API_KEY" if provider == "groq" else "OPENAI_API_KEY"
    if not os.getenv(key_name):
        print(f"{Fore.RED}ERROR: {key_name} not set.")
        print(f"Copy .env.example to .env and add your API key.{Style.RESET_ALL}")
        sys.exit(1)
    print(f"  LLM Provider: {provider} | Model: {os.getenv('LLM_MODEL', 'default')}\n")

    Path("output").mkdir(exist_ok=True)

    print_step("Loading mock dashboard data...")
    try:
        metrics_data = load_json("data/metrics.json")
        feedback_data = load_json("data/feedback.json")
        release_notes = load_text("data/release_notes.md")
    except FileNotFoundError as e:
        print(f"{Fore.RED}ERROR: Data file not found: {e}{Style.RESET_ALL}")
        sys.exit(1)

    print(f"  Metrics loaded: {len(metrics_data.get('metrics', {}))} KPIs, "
          f"{len(list(metrics_data.get('metrics', {}).values())[0].get('values', []))} days")
    print(f"  Feedback loaded: {len(feedback_data.get('feedback', []))} entries")
    print(f"  Release notes loaded: {len(release_notes)} chars\n")

    context = {
        "metrics_data": metrics_data,
        "feedback_data": feedback_data,
        "release_notes": release_notes,
    }

    from agents.coordinator import CoordinatorAgent

    coordinator = CoordinatorAgent()

    print_step("ROUND 1: Independent Analysis")
    print_agent("DataAnalyst", "Analyzing metrics, trends, anomalies...")
    print_agent("MarketingComms", "Analyzing user sentiment and perception...")

    print_step("ROUND 2: Product Decision Framing")
    print_agent("ProductManager", "Defining success criteria and go/no-go framework...")

    print_step("ROUND 3: Risk Challenge")
    print_agent("RiskCritic", "Challenging assumptions, flagging risks...")

    print_step("ROUND 4: Final Synthesis")
    print_agent("Coordinator", "Synthesizing final decision from all agents...\n")

    print(f"{Fore.CYAN}Running agents... (this may take 30-60 seconds){Style.RESET_ALL}\n")

    try:
        final_decision = coordinator.analyze(context)
    except Exception as e:
        logger.error(f"Agent execution failed: {e}", exc_info=True)
        print(f"{Fore.RED}ERROR: Agent execution failed: {e}{Style.RESET_ALL}")
        sys.exit(1)

    print_step("Saving outputs...")

    output_path = "output/decision.json"
    with open(output_path, "w") as f:
        json.dump(final_decision, f, indent=2, default=str)
    print(f"  Final decision saved to: {output_path}")

    trace = coordinator.get_full_trace()
    trace_path = "output/trace.json"
    with open(trace_path, "w") as f:
        json.dump(trace, f, indent=2, default=str)
    print(f"  Execution trace saved to: {trace_path}")

    all_outputs = context.get("agent_outputs", {})
    all_outputs_path = "output/agent_outputs.json"
    with open(all_outputs_path, "w") as f:
        json.dump(all_outputs, f, indent=2, default=str)
    print(f"  Agent outputs saved to:  {all_outputs_path}")

    print_decision(final_decision)

    print(f"{Fore.GREEN}✓ War room simulation complete. All outputs saved to output/ directory.{Style.RESET_ALL}\n")

if __name__ == "__main__":
    main()
