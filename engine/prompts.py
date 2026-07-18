"""Prompt template for the one-shot prioritization pipeline.

A single focused call (instead of three chained ones) keeps latency low while
still producing a comprehensive, ordered, classified plan. The deterministic
priority score is computed in Python afterwards from the impact/urgency/effort
the model returns.
"""

SYSTEM = (
    "You are a ruthless but kind prioritization coach. Your user suffers from "
    "analysis paralysis: too many floating concerns, no clear order. Your job is "
    "to convert a messy brain dump into a complete, concrete, actionable plan. "
    "You always respond with a single valid JSON object and nothing else — no "
    "prose, no markdown fences."
)

PLAN = """Here is my weekly brain dump — everything on my mind: tasks, habits,
projects, goals, decisions, ideas, worries, anything.

{carryover_block}

BRAIN DUMP:
\"\"\"
{dump}
\"\"\"

Turn this into a COMPLETE action plan. Cover EVERY concern I mentioned — do not
drop or summarize away items, and do not limit yourself to a handful. Merge only
true duplicates. For each item, apply GTD-style thinking: what is the single
concrete physical next step, startable in under 15 minutes.

Respond with JSON in exactly this shape:

{{
  "summary": "2-3 sentences naming the theme of this week and what winning looks like",
  "items": [
    {{
      "text": "short name of the concern, in my words",
      "kind": "task|habit|project|goal|decision|idea",
      "type": "one-time|recurring",
      "actionable": true,
      "next_action": "the exact concrete next step, specific and startable in <15 min, or null if not actionable",
      "when": "suggested slot, e.g. 'Mon morning', 'daily', 'this week', or null",
      "impact": 1-5,
      "urgency": 1-5,
      "effort": 1-5,
      "why": "one short sentence justifying the priority",
      "depends_on": "text of another item this is blocked by, or null"
    }}
  ]
}}

Rules:
- "type": "recurring" for habits, routines, and anything ongoing (gym, daily
  study, weekly review). "one-time" for tasks that are finished once done.
- Make next_action concrete and specific: "Call Dr. Lee's office at 555-0100 to
  book a cleaning", not "deal with dentist". Never vague.
- Vague worries or someday/maybe ideas with no clear next step get
  "actionable": false and kind "idea"; still include them so nothing is lost.
- impact: how much this moves my life/goals forward (5 = transformative).
- urgency: real deadline pressure or decaying opportunity (5 = this week or lost).
- effort: total work required (5 = many days). Lower effort is better.
- Respect real dependencies via depends_on.
- Be comprehensive but not redundant. Every actionable item must have a next_action."""
