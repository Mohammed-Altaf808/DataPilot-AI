
import json
import re

from tools.database import read_table, execute_sql_query
from tools.ollama_client import generate_ai_response
from tools.sql_prompts import build_sql_prompt


def run_sql_agent(user_request, table_name="cleaned_data"):

    if not isinstance(user_request, str) or not user_request.strip():
        raise ValueError("Please provide a SQL request.")

    # 1. Load dataset
    df = read_table(table_name)

    if df is None or df.empty:
        raise ValueError(
            f"The database table '{table_name}' is empty or unavailable."
        )

    # 2. Build prompt
    prompt = build_sql_prompt(
        user_request=user_request,
        table_name=table_name,
        df=df
    )

    # 3. Ask Ollama
    response = generate_ai_response(
        prompt=prompt,
        system_prompt=(
            "You are an expert SQLite SQL developer. "
            "Return only a valid JSON object. "
            "Do not return null, lists, or Markdown."
        )
    )

    if not isinstance(response, str) or not response.strip():
        raise ValueError("Ollama returned an empty response.")

    # 4. Extract JSON (also handles ```json fences)
    try:
        json_match = re.search(r"\{.*\}", response, re.DOTALL)

        if not json_match:
            raise ValueError("No JSON object found in AI response.")

        ai_result = json.loads(json_match.group())

    except (json.JSONDecodeError, ValueError) as e:
        raise ValueError(f"Could not parse AI SQL response: {e}") from e

    # IMPORTANT: Validate before using .get()
    if not isinstance(ai_result, dict):
        raise ValueError(
            "AI response must be a JSON object containing sql_query "
            "and explanation."
        )

    # 5. Extract fields
    sql_query = ai_result.get("sql_query")
    explanation = ai_result.get("explanation", "")

    if not isinstance(sql_query, str) or not sql_query.strip():
        raise ValueError("AI did not generate a valid SQL query.")

    query = sql_query.strip()

    # 6. Only allow SELECT or WITH queries
    if not re.match(r"^(SELECT|WITH)\b", query, re.IGNORECASE):
        raise ValueError("Only SELECT and WITH queries are allowed.")

    # Prevent multiple statements
    if ";" in query.rstrip(";"):
        raise ValueError("Multiple SQL statements are not allowed.")

    # Ensure the selected table is referenced
    if not re.search(
        rf"\b{re.escape(table_name)}\b",
        query,
        re.IGNORECASE
    ):
        raise ValueError(
            f"SQL query must use the '{table_name}' table."
        )

    # 7. Execute query
    result_df = execute_sql_query(query)

    if result_df is None:
        raise ValueError("SQL execution returned no result.")

    # 8. Return structured result
    return {
        "sql_query": query,
        "explanation": explanation,
        "result": result_df,
        "row_count": len(result_df)
    }
