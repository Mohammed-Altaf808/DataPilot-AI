
import json
import re
from typing import TypedDict, Literal

from tools.ollama_client import generate_ai_response


# 1. Define shared state
class DataPilotState(TypedDict, total=False):
    user_request: str
    selected_agent: str
    routing_reason: str
    result: str


# 2. Rule-based routing
def rule_based_routing(user_request):

    request = user_request.lower().strip()

    # Priority 1: Cleaning requests
    cleaning_patterns = [
        r"\bclean\b",
        r"\bmissing values?\b",
        r"\bduplicates?\b",
        r"\bremove.*null\b",
        r"\bfill.*missing\b",
        r"\bdata cleaning\b",
        r"\bremove.*duplicate\b",
        r"\bconvert.*data type\b"
    ]

    for pattern in cleaning_patterns:
        if re.search(pattern, request):
            return {
                "selected_agent": "cleaning",
                "routing_reason": (
                    "The user explicitly requested a data cleaning task."
                )
            }

    # Priority 2: SQL and database requests
    sql_patterns = [
        r"\bsql\b",
        r"\bquery\b",
        r"\bdatabase\b",
        r"\bselect\b",
        r"\bgroup by\b",
        r"\bjoin\b",
        r"\bexecute.*query\b",
        r"\brun.*query\b",
        r"\bretrieve.*records?\b",
        r"\bfetch.*records?\b",
        r"\bcalculate.*(sales|revenue|orders|quantity)\b",
        r"\b(total|sum|average|count).*(sales|revenue|orders)\b"
    ]

    for pattern in sql_patterns:
        if re.search(pattern, request):
            return {
                "selected_agent": "sql",
                "routing_reason": (
                    "The user requested a database or SQL calculation."
                )
            }

    # Priority 3: Business analytics requests
    analytics_patterns = [
        r"\banaly[sz]e\b",
        r"\banalysis\b",
        r"\bbusiness insights?\b",
        r"\binsights?\b",
        r"\btrends?\b",
        r"\btop[- ]performing\b",
        r"\bbest[- ]selling\b",
        r"\bcompare\b",
        r"\bperformance\b",
        r"\bprofit\b",
        r"\bforecast\b",
        r"\brecommendations?\b",
        r"\bexplain.*sales\b"
    ]

    for pattern in analytics_patterns:
        if re.search(pattern, request):
            return {
                "selected_agent": "analytics",
                "routing_reason": (
                    "The user requested business analysis or insights."
                )
            }

    # No clear rule found: use Ollama fallback
    return None


# 3. Supervisor decision function
def choose_agent(user_request: str):

    if not user_request or not user_request.strip():
        raise ValueError("User request cannot be empty.")

    # First: Try rule-based routing
    rule_decision = rule_based_routing(user_request)

    if rule_decision is not None:
        return rule_decision

    # Second: Use Ollama for ambiguous requests
    prompt = f"""
You are the Supervisor Agent of DataPilot AI.

Classify the user's request into exactly one agent.

AVAILABLE AGENTS:

1. cleaning
For missing values, duplicates, incorrect data,
data type conversion and data cleaning.

2. sql
For SQL queries, database operations,
retrieving records and SQL-based calculations.

3. analytics
For business performance, sales trends,
comparisons, forecasting and business insights.

RULES:
- Select only one agent.
- Do not invent another agent.
- Return valid JSON only.

USER REQUEST:
{user_request}

Return this JSON structure:

{{
    "selected_agent": "cleaning",
    "routing_reason": "Short explanation"
}}
"""

    response = generate_ai_response(
        prompt,
        system_prompt=(
            "You are a reliable task-routing supervisor. "
            "Return only valid JSON with selected_agent "
            "and routing_reason."
        )
    )

    try:
        response = response.strip()

        # Handle optional Markdown code fences
        if response.startswith("```"):
            response = re.sub(
                r"^```(?:json)?\s*|\s*```$",
                "",
                response
            ).strip()

        decision = json.loads(response)

    except (json.JSONDecodeError, TypeError) as e:
        raise ValueError(
            f"Supervisor returned invalid JSON: {response}"
        ) from e

    selected_agent = decision.get("selected_agent")
    routing_reason = decision.get("routing_reason")

    allowed_agents = {"cleaning", "sql", "analytics"}

    if selected_agent not in allowed_agents:
        raise ValueError("Supervisor selected an invalid agent.")

    if not isinstance(routing_reason, str) or not routing_reason.strip():
        raise ValueError(
            "Supervisor did not provide a valid reason."
        )

    return {
        "selected_agent": selected_agent,
        "routing_reason": routing_reason
    }


# 4. Supervisor Node
def supervisor_node(state: DataPilotState):

    decision = choose_agent(state["user_request"])

    print("\nSupervisor Decision:")
    print("Selected Agent:", decision["selected_agent"])
    print("Reason:", decision["routing_reason"])

    return {
        "selected_agent": decision["selected_agent"],
        "routing_reason": decision["routing_reason"]
    }


# 5. Routing function
def route_to_agent(
    state: DataPilotState
) -> Literal["cleaning", "sql", "analytics"]:

    selected_agent = state["selected_agent"]

    if selected_agent not in {"cleaning", "sql", "analytics"}:
        raise ValueError("Invalid agent selected by supervisor.")

    return selected_agent
