"""
parser.py — Uses Claude to parse natural language prescription instructions
into structured time-slot schedules.
"""

import json
import anthropic
from kincare.config import ANTHROPIC_API_KEY

client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

SLOT_MAP = {
    "morning": {"label": "Morning", "emoji": "☀️", "hint": "with breakfast"},
    "midday": {"label": "Midday", "emoji": "🕛", "hint": "with food"},
    "evening": {"label": "Evening", "emoji": "🌅", "hint": ""},
    "night": {"label": "Night", "emoji": "🌙", "hint": "after dinner"},
}


def parse_instructions(medications: list) -> dict:
    """
    Takes a list of medication dicts and returns a structured schedule:
    {
      "morning": [{ "name": "Metformin", "dose": "500mg", "form": "tablet", "quantity": 1 }],
      "midday":  [...],
      "night":   [...]
    }
    """
    med_descriptions = "\n".join([
        f"- {m['name']} {m['dose']}: \"{m['instructions']}\""
        for m in medications
        if m['instructions'].lower() != "as needed"
    ])

    prompt = f"""You are parsing medication schedule instructions into time slots.

The available time slots are: morning, midday, evening, night.

For each medication below, return which time slots it should appear in.
Only use these exact slot keys: morning, midday, evening, night.

Medications:
{med_descriptions}

Return ONLY a JSON object like this — no explanation, no markdown:
{{
  "morning": ["MedicationName1", "MedicationName2"],
  "midday": [],
  "evening": [],
  "night": ["MedicationName3"]
}}"""

    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=500,
        messages=[{"role": "user", "content": prompt}]
    )

    raw = response.content[0].text.strip()
    slot_names = json.loads(raw)

    # Build full schedule with medication details
    med_lookup = {m["name"]: m for m in medications}
    schedule = {slot: [] for slot in SLOT_MAP}

    for slot, names in slot_names.items():
        for name in names:
            if name in med_lookup:
                m = med_lookup[name]
                schedule[slot].append({
                    "id": m["id"],
                    "name": m["name"],
                    "dose": m["dose"],
                    "form": m["form"],
                    "quantity": m["quantity"],
                })

    return schedule


def get_as_needed_medications(medications: list) -> list:
    """Returns medications marked as 'as needed'."""
    return [m for m in medications if "as needed" in m["instructions"].lower()]
