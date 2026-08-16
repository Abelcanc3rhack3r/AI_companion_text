"""Week 3 — dynamic performance router.

Casual banter goes down a fast, lightweight path. Messages that need real
reasoning (math, planning, scheduling) escalate to the Thinking Agent path,
which gets a heavier "think step-by-step" instruction appended to the prompt.
"""

THINKING_KEYWORDS = (
    "calculate", "solve", "schedule", "plan", "compute",
    "math", "equation", "budget", "how many", "how much",
)


def route_input(user_input: str) -> str:
    text = user_input.lower()
    if any(keyword in text for keyword in THINKING_KEYWORDS):
        return "thinking_agent_path"
    return "fast_casual_path"
