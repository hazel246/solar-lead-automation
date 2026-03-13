"""
Solar AI Automation — Lead Scorer (Step 1: Production Ready)
============================================================
Features:
- Dynamic lead input (manual entry or batch from CSV)
- Multi-lead batch processing
- Results saved to CSV with timestamps
- Conversation memory (follow-up questions about any lead)
- Clean CLI interface
"""

from dotenv import load_dotenv
load_dotenv()

from anthropic import Anthropic
import json
import csv
import os
from datetime import datetime

# ─────────────────────────────────────────
# CONFIG
# ─────────────────────────────────────────
client = Anthropic()
MODEL  = "claude-sonnet-4-20250514"
OUTPUT_FILE = "scored_leads.csv"

SYSTEM_PROMPT = """
You are an expert solar lead qualifier with 10 years of experience in the US solar market.

You ALWAYS respond with valid JSON only. No extra text. No explanation. Just JSON.
Ensure all string values are properly escaped with no line breaks or special characters that would break JSON parsing.

Always use exactly this structure:
{
  "score": <number 1-10>,
  "tier": "<hot | warm | cold>",
  "call_today": <true | false>,
  "top_objection": "<one simple sentence describing the biggest risk>",
  "call_script": "<one sentence max - sales opening line>",
  "recommended_system_size": "<estimated kW system size e.g. 8kW>",
  "estimated_savings": "<estimated monthly savings e.g. $180/month>"
}

Scoring guide:
- 9-10: Homeowner, high bill ($200+), good credit, interested → HOT
- 6-8:  Homeowner, medium bill, maybe interested → WARM  
- 1-5:  Renter, low bill, bad credit, not interested → COLD
"""

# ─────────────────────────────────────────
# CORE FUNCTIONS
# ─────────────────────────────────────────

def score_lead(lead_data: dict) -> dict:
    """Send a single lead to Claude and return parsed JSON result."""
    lead_text = "\n".join([f"{k}: {v}" for k, v in lead_data.items()])
    
    # Use prefilling to guarantee JSON format - Claude starts with { and we stop after }
    messages = [
        {"role": "user", "content": f"Qualify this solar lead:\n\n{lead_text}"},
        {"role": "assistant", "content": "{"}  # Prefill: guide Claude to start JSON
    ]

    response = client.messages.create(
        model=MODEL,
        max_tokens=600,
        temperature=0.2,  # Low temperature for consistent lead scoring
        system=SYSTEM_PROMPT,
        messages=messages,
        stop_sequences=["}\n", "}"]  # Stop after closing brace
    )

    # Response is guaranteed clean JSON (no markdown, no explanations)
    raw = response.content[0].text.strip()
    # Remove newlines that might break JSON parsing
    raw = raw.replace('\n', ' ').replace('\r', '')
    clean_json = "{" + raw  # Restore the opening { from prefill
    
    # Handle incomplete JSON - find last closing brace
    if not clean_json.endswith("}"):
        last_brace = clean_json.rfind("}")
        if last_brace != -1:
            clean_json = clean_json[:last_brace + 1]
    
    try:
        return json.loads(clean_json)
    except json.JSONDecodeError as e:
        print(f"[ERROR] JSON parsing failed: {e}")
        print(f"[ERROR] Full response: {clean_json}")
        raise


def save_to_csv(lead_data: dict, result: dict):
    """Append a scored lead to the output CSV file."""
    file_exists = os.path.exists(OUTPUT_FILE)

    # Combine lead input + score result into one flat row
    row = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        **lead_data,
        **result
    }

    with open(OUTPUT_FILE, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=row.keys())
        if not file_exists:
            writer.writeheader()  # Write header only on first run
        writer.writerow(row)

    print(f"  ✅ Saved to {OUTPUT_FILE}")


def print_result(name: str, result: dict):
    """Pretty print a single lead result."""
    tier_emoji = {"hot": "🔥", "warm": "🌤️", "cold": "❄️"}.get(result["tier"], "")
    call_icon = "📞" if result["call_today"] else "⏳"

    print("\n" + "─" * 50)
    print(f"  Lead: {name}")
    print(f"  Score: {result['score']}/10   Tier: {tier_emoji} {result['tier'].upper()}")
    print(f"  Call Today? {call_icon} {'YES' if result['call_today'] else 'Not yet'}")
    print(f"  System Size: {result.get('recommended_system_size', 'N/A')}")
    print(f"  Est. Savings: {result.get('estimated_savings', 'N/A')}")
    print(f"  Top Objection: {result['top_objection']}")
    print(f"  Call Script: {result['call_script']}")
    print("─" * 50)


def follow_up_chat(lead_data: dict, result: dict):
    """
    Let the user ask follow-up questions about this lead.
    This uses conversation memory — Claude remembers the full context.
    This directly maps to the 'multi-turn conversation' concept.
    """
    lead_text = "\n".join([f"{k}: {v}" for k, v in lead_data.items()])
    result_text = json.dumps(result, indent=2)

    # Build initial conversation history with full context
    messages = [
        {
            "role": "user",
            "content": f"Qualify this solar lead:\n\n{lead_text}"
        },
        {
            "role": "assistant",
            "content": result_text
        }
    ]

    follow_up_system = """
    You are an expert solar sales coach. You already scored a lead and can now answer 
    follow-up questions about them in plain English (not JSON). Be concise and practical.
    """

    print("\n  💬 Ask follow-up questions about this lead (type 'done' to finish):")

    while True:
        question = input("  You: ").strip()
        if question.lower() in ["done", "exit", "quit", ""]:
            break

        messages.append({"role": "user", "content": question})

        # Use streaming for real-time response display
        print("  Claude: ", end="", flush=True)
        collected_answer = ""
        
        with client.messages.stream(
            model=MODEL,
            max_tokens=400,
            temperature=0.2,  # Maintain consistency in follow-up analysis
            system=follow_up_system,
            messages=messages
        ) as stream:
            for text in stream.text_stream:
                print(text, end="", flush=True)  # Display chunks immediately
                collected_answer += text
        
        print()  # Newline after response
        messages.append({"role": "assistant", "content": collected_answer})
        print()


# ─────────────────────────────────────────
# INPUT MODES
# ─────────────────────────────────────────

def get_lead_manually() -> dict:
    """Collect lead info from terminal input."""
    print("\n  Enter lead details (press Enter to skip optional fields):")
    fields = {
        "Name":                  input("  Name: ").strip(),
        "Homeowner":             input("  Homeowner? (Yes/No): ").strip() or "Unknown",
        "Monthly electricity bill": input("  Monthly electricity bill ($): ").strip() or "Unknown",
        "Location":              input("  Location (city/state): ").strip() or "Unknown",
        "Interested in solar":   input("  Interested in solar? (Yes/Maybe/No): ").strip() or "Maybe",
        "Credit":                input("  Credit score (Excellent/Good/Fair/Poor): ").strip() or "Unknown",
        "Notes":                 input("  Any extra notes (optional): ").strip() or ""
    }
    # Remove empty notes
    if not fields["Notes"]:
        del fields["Notes"]
    return fields


def load_leads_from_csv(filepath: str) -> list[dict]:
    """Load multiple leads from a CSV file."""
    leads = []
    with open(filepath, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            leads.append(dict(row))
    print(f"  📂 Loaded {len(leads)} leads from {filepath}")
    return leads


# ─────────────────────────────────────────
# SAMPLE DATA (for demo / testing)
# ─────────────────────────────────────────

SAMPLE_LEADS = [
    {
        "Name": "Ahmed",
        "Homeowner": "Yes",
        "Monthly electricity bill": "$280",
        "Location": "Texas",
        "Interested in solar": "Maybe",
        "Credit": "Good"
    },
    {
        "Name": "Sarah",
        "Homeowner": "Yes",
        "Monthly electricity bill": "$340",
        "Location": "Arizona",
        "Interested in solar": "Yes",
        "Credit": "Excellent"
    },
    {
        "Name": "James",
        "Homeowner": "No",
        "Monthly electricity bill": "$90",
        "Location": "Ohio",
        "Interested in solar": "No",
        "Credit": "Fair"
    }
]


# ─────────────────────────────────────────
# MAIN MENU
# ─────────────────────────────────────────

def main():
    print("\n" + "═" * 50)
    print("  ☀️  SOLAR AI — LEAD SCORER")
    print("═" * 50)

    print("""
  Choose a mode:
  [1] Score a single lead (manual input)
  [2] Score sample demo leads (3 leads)
  [3] Load leads from CSV file
  [q] Quit
    """)

    choice = input("  Your choice: ").strip().lower()

    if choice == "1":
        # ── Single lead ──
        lead = get_lead_manually()
        print("\n  ⏳ Scoring lead...")
        result = score_lead(lead)
        print_result(lead.get("Name", "Lead"), result)
        save_to_csv(lead, result)

        # Offer follow-up chat
        if input("\n  Ask follow-up questions? (y/n): ").strip().lower() == "y":
            follow_up_chat(lead, result)

    elif choice == "2":
        # ── Demo batch ──
        print(f"\n  ⏳ Scoring {len(SAMPLE_LEADS)} sample leads...\n")
        for lead in SAMPLE_LEADS:
            result = score_lead(lead)
            print_result(lead["Name"], result)
            save_to_csv(lead, result)

        # Offer follow-up on any lead
        print("\n  Which lead do you want to discuss?")
        for i, lead in enumerate(SAMPLE_LEADS):
            print(f"  [{i+1}] {lead['Name']}")
        print("  [0] Skip")

        pick = input("  Your choice: ").strip()
        if pick.isdigit() and 0 < int(pick) <= len(SAMPLE_LEADS):
            idx = int(pick) - 1
            # Re-score to get result back for chat context
            result = score_lead(SAMPLE_LEADS[idx])
            follow_up_chat(SAMPLE_LEADS[idx], result)

    elif choice == "3":
        # ── CSV batch ──
        filepath = input("  Enter path to your CSV file: ").strip()
        if not os.path.exists(filepath):
            print(f"  ❌ File not found: {filepath}")
            return
        leads = load_leads_from_csv(filepath)
        print(f"\n  ⏳ Scoring {len(leads)} leads...\n")
        for lead in leads:
            result = score_lead(lead)
            print_result(lead.get("Name", "Lead"), result)
            save_to_csv(lead, result)

    elif choice == "q":
        print("\n  Goodbye! ☀️\n")
        return
    else:
        print("  Invalid choice.")

    print(f"\n  📊 All results saved to: {OUTPUT_FILE}")
    print("  ─── Session complete ───\n")


if __name__ == "__main__":
    main()
