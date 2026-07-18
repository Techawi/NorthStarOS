"""One-shot prioritization pipeline: a single GLM-5.2 call, then deterministic
Python ranking. Comprehensive output — every item, classified recurring/one-time.
"""
import json

from . import llm, prompts


# Deterministic, tunable priority formula — computed here, not by the LLM.
def priority_score(impact, urgency, effort):
    return round(impact * 2 + urgency * 1.5 - effort * 0.5, 1)


def _int(value, default=3):
    try:
        return max(1, min(5, int(value)))
    except (TypeError, ValueError):
        return default


def run(dump_text, carryover=None):
    """Full pipeline in one LLM call. Returns (items, plan_dict).

    items: every clarified item (for DB persistence), each with scores + status.
    plan_dict: the structured plan for rendering and storage.
    """
    if carryover:
        lines = "\n".join(f"- {c}" for c in carryover)
        block = ("UNFINISHED FROM LAST WEEK (include these as items, they carry "
                 f"over):\n{lines}\n")
    else:
        block = ""

    result = llm.chat_json(
        prompts.SYSTEM,
        prompts.PLAN.format(carryover_block=block, dump=dump_text),
        temperature=0.3,
    )

    summary = result.get("summary", "")
    raw_items = result.get("items", [])

    items = []
    for it in raw_items:
        actionable = bool(it.get("actionable", True)) and it.get("next_action")
        item = {
            "text": it.get("text", "").strip(),
            "kind": it.get("kind", "task"),
            "type": "recurring" if it.get("type") == "recurring" else "one-time",
            "next_action": it.get("next_action"),
            "when": it.get("when"),
            "why": it.get("why", ""),
            "depends_on": it.get("depends_on"),
        }
        if not item["text"]:
            continue
        if actionable:
            item["impact"] = _int(it.get("impact"))
            item["urgency"] = _int(it.get("urgency"))
            item["effort"] = _int(it.get("effort"))
            item["priority"] = priority_score(
                item["impact"], item["urgency"], item["effort"]
            )
            item["status"] = "in_plan"
        else:
            item["impact"] = item["urgency"] = item["effort"] = None
            item["priority"] = None
            item["status"] = "someday"
            item["type"] = "one-time"
        items.append(item)

    actionable = [i for i in items if i["status"] == "in_plan"]
    actionable.sort(key=lambda i: i["priority"], reverse=True)

    one_time = [i for i in actionable if i["type"] == "one-time"]
    recurring = [i for i in actionable if i["type"] == "recurring"]
    someday = [i for i in items if i["status"] == "someday"]

    plan = {
        "summary": summary,
        "top_focus": [i["text"] for i in actionable[:3]],
        "execution_order": [
            {
                "step": n,
                "item": i["text"],
                "action": i["next_action"],
                "when": i.get("when"),
                "why": i.get("why"),
                "impact": i["impact"],
                "urgency": i["urgency"],
                "effort": i["effort"],
                "priority": i["priority"],
            }
            for n, i in enumerate(one_time, start=1)
        ],
        "recurring": [
            {
                "item": i["text"],
                "action": i["next_action"],
                "when": i.get("when"),
                "why": i.get("why"),
            }
            for i in recurring
        ],
        "someday": [i["text"] for i in someday],
    }
    return items, plan


SAMPLE_DUMP = """Need to finish my CS50 final project video. Taxes are due soon
and I haven't started collecting documents. Want to start going to the gym again.
Thinking about whether to apply for that internship at the robotics lab. My laptop
fan is making noise, maybe clean it. Should really call grandma. Big idea: an app
that tracks reading habits. Learn Docker at some point. Dentist appointment needs
booking, tooth has been aching for two weeks. Reply to Marco about the weekend
trip. Redesign my whole personal website someday. Read 20 pages every night."""


if __name__ == "__main__":
    print(f"Running one-shot pipeline on sample dump with model {llm.MODEL}...")
    items, plan = run(SAMPLE_DUMP)
    print(json.dumps(plan, indent=2))
