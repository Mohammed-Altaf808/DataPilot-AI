import json


def build_sql_prompt(user_request, table_name, df):
    if df.empty:
        raise ValueError("Dataset is empty.")

    schema = {
        "table_name": table_name,
        "columns": [
            {
                "name": column,
                "type": str(df[column].dtype)
            }
            for column in df.columns
        ],
        "sample_data": df.head(3).to_dict(orient="records")
    }

    schema_json = json.dumps(
        schema,
        indent=2,
        default=str
    )

    return f"""
You are the SQL Agent of DataPilot AI.

USER REQUEST:
{user_request}

DATABASE INFORMATION:
{schema_json}

TASK:
Generate one SQL query to answer the user's request.

RULES:
1. Use only the table: {table_name}.
2. Use only columns that exist in the provided schema.
3. Generate only SELECT or WITH queries.
4. Never generate INSERT, UPDATE, DELETE, DROP, ALTER or CREATE.
5. Do not invent column names.
6. Use SQLite-compatible SQL.
7. Return JSON only.

RESPONSE FORMAT:
{{
    "sql_query": "SELECT ...",
    "explanation": "A simple explanation of the query."
}}
"""